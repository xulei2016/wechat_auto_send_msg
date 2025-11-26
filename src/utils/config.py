# 配置文件管理模块

import configparser
import os
import json
from typing import Dict, Any

class Config:
    """配置文件管理类"""
    
    def __init__(self, config_file: str = "config.ini"):
        self.config_file = config_file
        self.config = configparser.ConfigParser()
        self.load_config()
    
    def load_config(self):
        """加载配置文件"""
        if os.path.exists(self.config_file):
            self.config.read(self.config_file, encoding='utf-8')
        else:
            self.create_default_config()
    
    def create_default_config(self):
        """创建默认配置"""
        # 基本设置
        self.config['Basic'] = {
            'excel_file': 'customers.xlsx',
            'sheet_name': '',  # 空表示默认第一个sheet
            'start_row': '0',
            'log_level': 'INFO'
        }
        
        # 发送设置
        self.config['SendSettings'] = {
            'search_pause': '0.8',      # 搜索等待时间（秒）默认值
            'send_pause': '0.5',        # 发送等待时间（秒）
            'messages_per_minute': '30', # 每分钟发送消息数
            'retry_count': '3',         # 失败重试次数
            'retry_delay': '2.0'         # 重试间隔时间（秒）
        }
        
        # 企业微信设置
        self.config['WeWork'] = {
            'window_title': '企业微信',     # 窗口标题
            'search_hotkey': 'ctrl+f',     # 搜索快捷键
            'backup_search_hotkey': 'ctrl+k'  # 备用搜索快捷键
        }

        # Webhook通知设置
        self.config['Webhook'] = {
            'notify_on_finish': 'true',
            'admin_webhook_url': 'https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=916f424d-f869-4da7-8b09-b17ad824a095',
            'user_webhook_url': ''
        }

        # 快捷键设置
        self.config['Hotkeys'] = {
            'start_hotkey': 'Ctrl+Shift+S',
            'pause_hotkey': 'Ctrl+Shift+P',
            'main_hotkey': 'Ctrl+Shift+M'
        }

        # 操作与输入间隔设置
        self.config['Intervals'] = {
            'wework_op_interval': '0.1',
            'typing_interval': '0.02'
        }
        
        # 数据库配置
        self.config['Database'] = {
            'host': 'localhost',
            'port': '3306',
            'user': 'root',
            'password': 'root',
            'database': 'world'
        }
        
        # 失败处理
        self.config['FailureHandling'] = {
            'on_failure': 'retry',        # 失败处理策略: retry/skip
            'alert_method': 'log',        # 提醒方式: log/popup/sound
            'continue_on_error': 'true'     # 出错时是否继续
        }
        
        # 调试与标签API
        self.config['Debug'] = {
            'enabled': 'false'
        }
        self.config['TagAPI'] = {
            'url': ''
        }
        self.config['SalutationConfig'] = {
            'prefix': '',
            'suffix': '',
            'separator': '，'
        }
        
        # 保存配置
        self.save_config()
    
    def save_config(self):
        """保存配置到文件"""
        with open(self.config_file, 'w', encoding='utf-8') as f:
            self.config.write(f)
    
    def get(self, section: str, key: str, fallback: str = '') -> str:
        """获取配置值"""
        return self.config.get(section, key, fallback=fallback)
    
    def getint(self, section: str, key: str, fallback: int = 0) -> int:
        """获取整数配置值"""
        return self.config.getint(section, key, fallback=fallback)
    
    def getfloat(self, section: str, key: str, fallback: float = 0.0) -> float:
        """获取浮点数配置值"""
        return self.config.getfloat(section, key, fallback=fallback)
    
    def getboolean(self, section: str, key: str, fallback: bool = False) -> bool:
        """获取布尔配置值"""
        return self.config.getboolean(section, key, fallback=fallback)
    
    def set(self, section: str, key: str, value: Any):
        """设置配置值"""
        if not self.config.has_section(section):
            self.config.add_section(section)
        self.config.set(section, key, str(value))
    
    def get_all_settings(self) -> Dict[str, Dict[str, str]]:
        """获取所有配置"""
        settings = {}
        for section_name in self.config.sections():
            settings[section_name] = dict(self.config[section_name])
        return settings
    
    def update_settings(self, settings: Dict[str, Dict[str, str]]):
        """更新配置"""
        for section, options in settings.items():
            if not self.config.has_section(section):
                self.config.add_section(section)
            for key, value in options.items():
                self.config.set(section, key, str(value))
        self.save_config()
