def is_valid_wework_url(url: str) -> bool:
    if not url:
        return False
    return url.startswith("https://qyapi.weixin.qq.com")
