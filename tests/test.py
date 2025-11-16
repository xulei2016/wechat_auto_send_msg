from pywinauto import Application, Desktop
from pywinauto.timings import wait_until
import time
import re

def _find_step(control, name, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        for crit in ({'title': name}, {'auto_id': name}, {'class_name': name}, {'control_type': name}):
            try:
                w = control.child_window(**crit)
                if w.exists():
                    return w.wrapper_object()
            except Exception:
                continue
        try:
            found = control.descendants(title=name)
            if found:
                return found[0].wrapper_object()
        except Exception:
            pass
        try:
            found = control.descendants(title_re=re.compile(re.escape(name)))
            if found:
                return found[0].wrapper_object()
        except Exception:
            pass
        try:
            for child in control.children():
                try:
                    if child.window_text() == name:
                        return child
                except Exception:
                    continue
            for desc in control.descendants():
                try:
                    if desc.window_text() == name:
                        return desc
                except Exception:
                    continue
        except Exception:
            pass
        time.sleep(0.5)
    return None

def locate_target_control(control, target_path, step_timeout=8):
    if not target_path:
        return control
    cur = control
    for name in target_path:
        nxt = _find_step(cur, name, timeout=step_timeout)
        if not nxt:
            return None
        cur = nxt
    return cur

def _debug_candidates(control, name, limit=30):
    try:
        cands = []
        for d in control.descendants():
            try:
                info = d.element_info
                t = getattr(d, 'window_text', lambda: '')()
                a = getattr(info, 'automation_id', '')
                ct = getattr(info, 'control_type', '')
                cn = getattr(info, 'class_name', '')
                if (t and name in t) or (a and name in a) or (cn and name in cn):
                    cands.append((t, a, ct, cn))
                    if len(cands) >= limit:
                        break
            except Exception:
                continue
        if cands:
            print("候选控件：")
            for i, (t, a, ct, cn) in enumerate(cands, 1):
                print(f"[{i}] title={t} auto_id={a} type={ct} class={cn}")
    except Exception:
        pass

def get_treeitem_value(control):
    """针对TreeItem控件提取值（优先从Legacy属性中获取）"""
    # 方法1：调用Legacy属性（TreeItem的实际值常存在这里）
    try:
        if hasattr(control, 'legacy_properties') and callable(control.legacy_properties):
            legacy_props = control.legacy_properties()  # 调用Legacy属性方法
            # 常见存储值的字段：'Value'、'Text'、'Content'
            for key in ['Value', 'Text', 'Content']:
                if key in legacy_props:
                    return legacy_props[key]
            return f"Legacy属性中未找到目标字段，所有字段：{legacy_props.keys()}"
    except Exception as e:
        print(f"Legacy属性获取失败：{str(e)}")
    
    # 方法2：检查父节点文本（TreeItem的父节点可能聚合值）
    try:
        if hasattr(control, 'parent') and control.parent:
            parent_text = control.parent.window_text()
            if parent_text and parent_text != control.window_text():
                return f"父节点文本：{parent_text}"
    except:
        pass
    
    # 方法3：兜底（控件自身文本）
    return control.window_text()

def get_pid_by_app_name(app_name):
    d = Desktop(backend="uia")
    try:
        w = d.window(title=app_name)
        if w.exists():
            return w.element_info.process_id
    except Exception:
        pass
    for w in d.windows():
        try:
            t = w.window_text()
            if t == app_name or (t and app_name in t):
                return w.element_info.process_id
        except Exception:
            continue
    return None

if __name__ == "__main__":
    app_name = "企业微信"
    target_pid = get_pid_by_app_name(app_name)
    if not target_pid:
        print("未找到应用进程ID")
        exit(1)
    target_path = [
        "clientbg",
        "WeWorkMainView",
        "clientarea",
        "rightpanel",
        "ContainerUI",
        "bg",
        "detailView",
        "frameContainer",
        "conversation_frame",
        "window_background",
        "ConversationRegion",
        "chat_head_view",
        "ChildLayoutUI",
        "UserInfoRegion",
        "VerticalLayoutUI",
        "TitleRegion",
        "title_info_and_external_region",
        "title_info_region",
        "title_label"
    ]

    try:
        app = Application(backend="uia").connect(process=target_pid)
        print(f"已连接到进程ID: {target_pid}")

        # 定位主窗口（类名更稳定）
        main_window = app.window(class_name="WeWorkWindow")
        wait_until(20, 0.5, main_window.exists)
        try:
            main_window.set_focus()
        except Exception:
            pass
        if not main_window.exists():
            print("未找到主窗口")
            exit(1)

        # 定位目标控件（TreeItem类型）
        target_control = locate_target_control(main_window, target_path)
        if not target_control:
            last = target_path[-1] if target_path else None
            if last:
                _debug_candidates(main_window, last)
                fallback = _find_step(main_window, last, timeout=5)
                if fallback:
                    target_control = fallback
            if not target_control:
                print("未找到目标控件")
                exit(1)

        # 获取目标值（针对TreeItem优化）
        target_value = get_treeitem_value(target_control)
        print(f"\n===== 成功获取目标值 =====")
        print(f"目标值：{target_value}")

    except Exception as e:
        print(f"\n操作失败：{str(e)}")