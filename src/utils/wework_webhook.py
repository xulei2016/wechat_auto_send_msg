import json
import urllib.request
import urllib.error

def send_text(webhook_url: str, content: str) -> tuple[bool, str]:
    payload = {
        "msgtype": "text",
        "text": {
            "content": content
        }
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = resp.read().decode("utf-8")
            try:
                result = json.loads(body)
                if isinstance(result, dict) and result.get("errcode") == 0:
                    return True, "ok"
                return False, body
            except Exception:
                return False, body
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8")
        except Exception:
            body = str(e)
        return False, body
    except Exception as e:
        return False, str(e)
