# 自定义异常类

class WeWorkAutoException(Exception):
    """企业微信自动化基础异常类"""
    
    def __init__(self, error_code: str, message: str, details: str = None):
        self.error_code = error_code
        self.message = message
        self.details = details
        super().__init__(f"[{error_code}] {message}")

class ExcelReadException(WeWorkAutoException):
    """Excel读取异常"""
    pass

class WeWorkConnectionException(WeWorkAutoException):
    """企业微信连接异常"""
    pass

class WeWorkWindowException(WeWorkAutoException):
    """企业微信窗口操作异常"""
    pass

class MessageSendException(WeWorkAutoException):
    """消息发送异常"""
    pass

class ConfigurationException(WeWorkAutoException):
    """配置异常"""
    pass

class TaskExecutionException(WeWorkAutoException):
    """任务执行异常"""
    pass