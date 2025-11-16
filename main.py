# 企业微信自动化消息发送软件 - 主程序入口

import sys
import os
import logging
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.append(project_root)

from src.gui.main_window import MainWindow
from src.utils.logger import setup_logger
from src.utils.config import Config

def main():
    """主函数入口"""
    try:
        # 设置日志
        setup_logger()
        logging.info("企业微信自动化消息发送软件启动")
        
        # 创建应用
        app = QApplication(sys.argv)
        app.setApplicationName("企业微信消息发送器")
        app.setApplicationVersion("1.0.0")
        
        # 设置应用程序样式
        app.setStyle('Fusion')
        
        # 创建主窗口
        main_window = MainWindow()
        main_window.show()
        
        # 运行应用
        return_code = app.exec_()
        
        logging.info("应用程序正常退出")
        sys.exit(return_code)
        
    except Exception as e:
        logging.error(f"应用程序启动失败: {e}")
        print(f"错误: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()