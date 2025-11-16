# 日志管理模块

import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler

def setup_logger(log_dir: str = "logs", log_level: str = "INFO"):
    """设置日志系统"""
    
    # 创建日志目录
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # 设置日志格式
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    date_format = '%Y-%m-%d %H:%M:%S'
    
    # 创建日志器
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))
    
    # 清除现有的处理器
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter(log_format, date_format)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # 创建文件处理器（按日期分割）
    current_date = datetime.now().strftime("%Y%m%d")
    log_file = os.path.join(log_dir, f"wework_auto_{current_date}.log")
    
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=10*1024*1024,  # 10MB
        backupCount=30,          # 保留30天
        encoding='utf-8'
    )
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(log_format, date_format)
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)
    
    # 创建错误日志处理器
    error_log_file = os.path.join(log_dir, f"wework_error_{current_date}.log")
    error_handler = RotatingFileHandler(
        error_log_file,
        maxBytes=5*1024*1024,   # 5MB
        backupCount=30,
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(file_formatter)
    logger.addHandler(error_handler)
    
    logging.info("日志系统初始化完成")
    return logger

def get_logger(name: str = None):
    """获取日志器实例"""
    if name:
        return logging.getLogger(name)
    return logging.getLogger()

class TaskLogger:
    """任务执行日志记录器"""
    
    def __init__(self, task_id: str):
        self.task_id = task_id
        self.logger = get_logger(f"Task_{task_id}")
        self.log_entries = []
    
    def log_send_attempt(self, customer_name: str, message: str, success: bool, error_msg: str = None):
        """记录发送尝试"""
        status = "成功" if success else "失败"
        log_entry = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'customer': customer_name,
            'message': message[:50] + '...' if len(message) > 50 else message,
            'status': status,
            'error': error_msg
        }
        self.log_entries.append(log_entry)
        
        if success:
            self.logger.info(f"发送给 {customer_name}: {status}")
        else:
            self.logger.error(f"发送给 {customer_name}: {status} - {error_msg}")
    
    def log_task_start(self, total_customers: int):
        """记录任务开始"""
        self.logger.info(f"任务开始，共 {total_customers} 个客户")
        self.log_entries.append({
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'type': 'task_start',
            'total_customers': total_customers
        })
    
    def log_task_end(self, success_count: int, failure_count: int):
        """记录任务结束"""
        self.logger.info(f"任务结束，成功: {success_count}, 失败: {failure_count}")
        self.log_entries.append({
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'type': 'task_end',
            'success_count': success_count,
            'failure_count': failure_count
        })
    
    def get_statistics(self):
        """获取统计信息"""
        success_count = sum(1 for entry in self.log_entries 
                          if entry.get('status') == '成功')
        failure_count = sum(1 for entry in self.log_entries 
                          if entry.get('status') == '失败')
        total_count = success_count + failure_count
        
        return {
            'total': total_count,
            'success': success_count,
            'failure': failure_count,
            'success_rate': f"{(success_count/total_count*100):.1f}%" if total_count > 0 else "0%"
        }