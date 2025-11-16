# src包初始化文件

# 导入主要模块以方便使用
from .modules.excel_reader import ExcelDataReader
from .modules.wework_controller import WeWorkController, WeWorkWindowDetector
from .modules.task_engine import TaskExecutor, MessageTask, MessagePriority, TaskStatus
from .utils.config import Config
from .utils.logger import setup_logger, get_logger, TaskLogger
from .utils.error_codes import ErrorCode, ErrorMessageManager, handle_error
from .utils.exceptions import WeWorkAutoException

__version__ = "1.0.0"
__author__ = "Your Name"
__email__ = "your.email@example.com"

# 模块导出
__all__ = [
    # Excel读取模块
    'ExcelDataReader',
    
    # 企业微信控制模块
    'WeWorkController',
    'WeWorkWindowDetector',
    
    # 任务执行模块
    'TaskExecutor',
    'MessageTask',
    'MessagePriority',
    'TaskStatus',
    
    # 工具模块
    'Config',
    'setup_logger',
    'get_logger',
    'TaskLogger',
    
    # 错误处理模块
    'ErrorCode',
    'ErrorMessageManager',
    'handle_error',
    'WeWorkAutoException'
]