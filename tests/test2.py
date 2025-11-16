from pywinauto import Application
from pywinauto.timings import wait_until

def locate_target_control(control, target_path):
    """按路径定位目标控件"""
    if not target_path:
        return control
    current_step = target_path[0]
    for child in control.children():
        try:
            if child.window_text() == current_step:
                return locate_target_control(child, target_path[1:])
        except Exception as e:
            print(f"匹配子控件'{current_step}'时出错：{str(e)}（跳过）")
    return None

if __name__ == "__main__":
    target_pid = 18960
    # 你提供的修改后路径（假设已正确指向输入框）
    # 新的UI树路径，对应输入框的层级
    target_path = [
        "clientbg",
        "WeWorkMainView",
        "clientarea",
        "rightpanel",
        "ContainerUI",
        "bg",
        "conversation_list_border",
        "VerticalLayoutUI",
        "mainHubView",
        "conversation_search_layout",
        "HorizontalLayoutUI",
        "search_layout_border",
        "inner_search_layout",
        "searchedit",
    ]

    try:
        app = Application(backend="uia").connect(process=target_pid)
        print(f"已连接到进程ID: {target_pid}")

        # 定位主窗口
        main_window = app.window(class_name="WeWorkWindow")
        wait_until(10, 0.5, main_window.exists)
        if not main_window.exists():
            print("未找到主窗口")
            exit(1)

        # 定位目标输入框控件
        target_control = locate_target_control(main_window, target_path)
        if not target_control:
            print("未找到目标输入框控件，请检查路径是否正确")
            exit(1)

        # 操作逻辑：先激活控件，再设置值（兼容自定义输入框）
        try:
            # 1. 点击输入框使其获得焦点
            target_control.click_input()
            print("已激活输入框")

            # 2. 优先使用set_edit_text直接设置值（适用于大多数输入框）
            target_control.set_edit_text("毛小莉-118009533")
            print("已通过set_edit_text设置值：毛小莉-118009533")

        except Exception as e1:
            # 备选：若set_edit_text不支持，用type_keys模拟键盘输入
            try:
                target_control.type_keys("毛小莉-118009533")
                print("已通过type_keys输入值：毛小莉-118009533")
            except Exception as e2:
                print(f"输入失败：两种方法均不支持。错误1：{e1}，错误2：{e2}")

    except Exception as e:
        print(f"\n操作失败：{str(e)}")