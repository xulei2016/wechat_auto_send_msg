# 企业微信自动化消息发送软件 - Tkinter版本主程序入口

import sys
import os
import logging

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.append(project_root)
sys.path.append(os.path.join(project_root, 'src'))

# Import the main function from the tkinter module
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import the main function from the tkinter GUI module
from src.gui.main_window_tkinter import main as tkinter_main
from src.utils.logger import setup_logger

def main():
    """主函数入口 - Tkinter版本"""
    try:
        # 设置日志
        setup_logger()
        logging.info("企业微信自动化消息发送软件启动 (Tkinter版本)")
        
        # 调用tkinter主函数
        tkinter_main()
        
        logging.info("应用程序正常退出")
        
    except Exception as e:
        logging.error(f"应用程序启动失败: {e}")
        print(f"错误: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
