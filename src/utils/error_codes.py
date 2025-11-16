# 错误代码定义和处理

from enum import Enum
from typing import Dict, Any, Optional
import logging

class ErrorCode(Enum):
    """错误代码枚举"""
    # 通用错误 (E001-E099)
    SUCCESS = "E000"
    UNKNOWN_ERROR = "E001"
    CONFIGURATION_ERROR = "E002"
    PERMISSION_ERROR = "E003"
    TIMEOUT_ERROR = "E004"
    
    # Excel相关错误 (E100-E199)
    EXCEL_FILE_NOT_FOUND = "E100"
    EXCEL_FILE_INVALID = "E101"
    EXCEL_READ_ERROR = "E102"
    EXCEL_WRITE_ERROR = "E103"
    EXCEL_DATA_INVALID = "E104"
    
    # 企业微信相关错误 (E200-E299)
    WEWORK_NOT_RUNNING = "E200"
    WEWORK_WINDOW_NOT_FOUND = "E201"
    WEWORK_CONNECTION_FAILED = "E202"
    WEWORK_WINDOW_ACTIVATION_FAILED = "E203"
    WEWORK_SEARCH_FAILED = "E204"
    WEWORK_CHAT_ENTER_FAILED = "E205"
    WEWORK_MESSAGE_SEND_FAILED = "E206"
    
    # 任务执行相关错误 (E300-E399)
    TASK_EXECUTION_FAILED = "E300"
    TASK_QUEUE_FULL = "E301"
    TASK_RETRY_EXCEEDED = "E302"
    TASK_CANCELLED = "E303"
    
    # 系统相关错误 (E400-E499)
    SYSTEM_RESOURCE_ERROR = "E400"
    MEMORY_ERROR = "E401"
    NETWORK_ERROR = "E402"

class ErrorMessageManager:
    """错误消息管理器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.error_messages = {
            # 通用错误
            ErrorCode.SUCCESS: {
                "message": "操作成功",
                "description": "操作执行成功",
                "solution": "无需处理"
            },
            ErrorCode.UNKNOWN_ERROR: {
                "message": "未知错误",
                "description": "发生了未知错误",
                "solution": "请查看详细日志信息，或联系技术支持"
            },
            ErrorCode.CONFIGURATION_ERROR: {
                "message": "配置错误",
                "description": "配置文件格式错误或参数无效",
                "solution": "检查配置文件格式，确保所有必填参数正确设置"
            },
            ErrorCode.PERMISSION_ERROR: {
                "message": "权限错误",
                "description": "没有足够的权限执行操作",
                "solution": "以管理员身份运行程序，或检查文件/目录权限"
            },
            ErrorCode.TIMEOUT_ERROR: {
                "message": "操作超时",
                "description": "操作执行超时",
                "solution": "增加超时时间设置，或检查网络连接"
            },
            
            # Excel相关错误
            ErrorCode.EXCEL_FILE_NOT_FOUND: {
                "message": "Excel文件未找到",
                "description": "指定的Excel文件不存在",
                "solution": "检查文件路径是否正确，确保文件存在"
            },
            ErrorCode.EXCEL_FILE_INVALID: {
                "message": "Excel文件格式无效",
                "description": "Excel文件格式不支持或已损坏",
                "solution": "确保文件是有效的.xlsx或.xls格式，尝试重新保存文件"
            },
            ErrorCode.EXCEL_READ_ERROR: {
                "message": "Excel读取失败",
                "description": "读取Excel文件时发生错误",
                "solution": "检查文件是否被其他程序占用，确保文件格式正确"
            },
            ErrorCode.EXCEL_WRITE_ERROR: {
                "message": "Excel写入失败",
                "description": "写入Excel文件时发生错误",
                "solution": "检查文件是否被其他程序占用，确保有写入权限"
            },
            ErrorCode.EXCEL_DATA_INVALID: {
                "message": "Excel数据格式错误",
                "description": "Excel中的数据格式不符合要求",
                "solution": "检查数据格式，确保包含客户昵称和消息内容列"
            },
            
            # 企业微信相关错误
            ErrorCode.WEWORK_NOT_RUNNING: {
                "message": "企业微信未运行",
                "description": "企业微信客户端未启动",
                "solution": "请先启动企业微信客户端并登录"
            },
            ErrorCode.WEWORK_WINDOW_NOT_FOUND: {
                "message": "未找到企业微信窗口",
                "description": "无法找到企业微信的窗口句柄",
                "solution": "确保企业微信已启动，尝试重新启动企业微信"
            },
            ErrorCode.WEWORK_CONNECTION_FAILED: {
                "message": "企业微信连接失败",
                "description": "无法连接到企业微信客户端",
                "solution": "检查企业微信版本兼容性，尝试重新启动程序"
            },
            ErrorCode.WEWORK_WINDOW_ACTIVATION_FAILED: {
                "message": "企业微信窗口激活失败",
                "description": "无法激活企业微信窗口",
                "solution": "确保企业微信窗口未被最小化或隐藏，手动激活窗口"
            },
            ErrorCode.WEWORK_SEARCH_FAILED: {
                "message": "客户搜索失败",
                "description": "无法在企业微信中搜索到指定客户",
                "solution": "检查客户昵称是否正确，确保客户存在于通讯录中"
            },
            ErrorCode.WEWORK_CHAT_ENTER_FAILED: {
                "message": "进入聊天失败",
                "description": "无法进入与客户的聊天窗口",
                "solution": "检查客户是否存在，确保网络连接正常"
            },
            ErrorCode.WEWORK_MESSAGE_SEND_FAILED: {
                "message": "消息发送失败",
                "description": "无法发送消息给客户",
                "solution": "检查网络连接，确保企业微信未被封禁，尝试手动发送"
            },
            
            # 任务执行相关错误
            ErrorCode.TASK_EXECUTION_FAILED: {
                "message": "任务执行失败",
                "description": "执行任务时发生错误",
                "solution": "查看详细错误信息，检查配置参数"
            },
            ErrorCode.TASK_QUEUE_FULL: {
                "message": "任务队列已满",
                "description": "任务队列已达到最大容量",
                "solution": "等待当前任务完成，或减少并发任务数量"
            },
            ErrorCode.TASK_RETRY_EXCEEDED: {
                "message": "任务重试次数超限",
                "description": "任务重试次数已达到最大限制",
                "solution": "检查失败原因，手动处理失败的任务"
            },
            ErrorCode.TASK_CANCELLED: {
                "message": "任务已取消",
                "description": "任务被用户取消或系统中断",
                "solution": "重新启动任务，检查系统状态"
            },
            
            # 系统相关错误
            ErrorCode.SYSTEM_RESOURCE_ERROR: {
                "message": "系统资源错误",
                "description": "系统资源不足",
                "solution": "关闭其他程序，释放系统资源"
            },
            ErrorCode.MEMORY_ERROR: {
                "message": "内存错误",
                "description": "内存不足或内存访问错误",
                "solution": "关闭其他程序，增加虚拟内存"
            },
            ErrorCode.NETWORK_ERROR: {
                "message": "网络错误",
                "description": "网络连接异常",
                "solution": "检查网络连接，确保网络稳定"
            }
        }
    
    def get_error_message(self, error_code: ErrorCode) -> Dict[str, str]:
        """获取错误消息"""
        return self.error_messages.get(error_code, self.error_messages[ErrorCode.UNKNOWN_ERROR])
    
    def format_error_message(self, error_code: ErrorCode, details: str = None) -> str:
        """格式化错误消息"""
        error_info = self.get_error_message(error_code)
        
        message = f"[{error_code.value}] {error_info['message']}"
        
        if details:
            message += f"\n详细信息: {details}"
        
        message += f"\n描述: {error_info['description']}"
        message += f"\n解决方案: {error_info['solution']}"
        
        return message
    
    def log_error(self, error_code: ErrorCode, details: str = None, logger: logging.Logger = None):
        """记录错误日志"""
        if logger is None:
            logger = self.logger
        
        error_info = self.get_error_message(error_code)
        log_message = f"[{error_code.value}] {error_info['message']}"
        
        if details:
            log_message += f" - {details}"
        
        logger.error(log_message)
    
    def get_error_statistics(self, error_logs: list) -> Dict[str, Any]:
        """统计错误信息"""
        error_counts = {}
        
        for error_code in ErrorCode:
            error_counts[error_code.value] = 0
        
        # 统计错误出现次数
        for log_entry in error_logs:
            if 'error_code' in log_entry:
                error_code = log_entry['error_code']
                if error_code in error_counts:
                    error_counts[error_code] += 1
        
        # 计算百分比
        total_errors = sum(error_counts.values())
        error_percentages = {}
        
        for error_code, count in error_counts.items():
            if total_errors > 0:
                percentage = (count / total_errors) * 100
            else:
                percentage = 0
            error_percentages[error_code] = percentage
        
        return {
            'total_errors': total_errors,
            'error_counts': error_counts,
            'error_percentages': error_percentages,
            'most_common_errors': sorted(error_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        }

# 全局错误消息管理器实例
error_manager = ErrorMessageManager()

def handle_error(error_code: ErrorCode, details: str = None, logger: logging.Logger = None) -> str:
    """处理错误的便捷函数"""
    if logger is None:
        logger = logging.getLogger(__name__)
    
    # 记录错误日志
    error_manager.log_error(error_code, details, logger)
    
    # 返回格式化的错误消息
    return error_manager.format_error_message(error_code, details)