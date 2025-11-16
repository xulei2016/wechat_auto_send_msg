# 企业微信客户端控制模块

import time
import logging
import pyautogui
import uiautomation as auto
from typing import Optional, Tuple, Dict, Any
import win32gui
import win32con
import win32api
from pywinauto import Application
from pywinauto.findwindows import find_window

try:
    import pyperclip
except ImportError:
    pyperclip = None

class WeWorkController:
    """企业微信客户端控制器"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        self.window_title = self.config.get('window_title', '企业微信')
        self.search_hotkey = self.config.get('search_hotkey', 'ctrl+f')
        self.backup_search_hotkey = self.config.get('backup_search_hotkey', 'ctrl+k')
        self.search_pause = self.config.get('search_pause', 0.3)
        self.send_pause = self.config.get('send_pause', 0.5)
        
        # PyAutoGUI设置
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = float(self.config.get('wework_op_interval', 0.1))
        
        self.app = None
        self.main_window = None
        self.is_connected = False
    
    def connect_to_wework(self) -> bool:
        """连接到企业微信客户端"""
        try:
            self.logger.info("正在连接企业微信客户端...")
            
            # 方法1：使用uiautomation
            windows = auto.WindowControl(searchDepth=1, Name=self.window_title)
            if windows.Exists():
                self.main_window = windows
                self.is_connected = True
                self.logger.info("通过uiautomation成功连接企业微信")
                return True
            
            # 方法2：使用pywinauto
            try:
                self.app = Application(backend='uia').connect(title_re=f".*{self.window_title}.*")
                self.main_window = self.app.window(title_re=f".*{self.window_title}.*")
                self.is_connected = True
                self.logger.info("通过pywinauto成功连接企业微信")
                return True
            except Exception as e:
                self.logger.warning(f"pywinauto连接失败: {e}")
            
            # 方法3：使用win32gui
            hwnd = win32gui.FindWindow(None, self.window_title)
            if hwnd:
                self.main_window_handle = hwnd
                self.is_connected = True
                self.logger.info("通过win32gui成功连接企业微信")
                return True
            
            self.logger.error("无法找到企业微信窗口")
            return False
            
        except Exception as e:
            self.logger.error(f"连接企业微信失败: {e}")
            return False
    
    def activate_wework_window(self) -> bool:
        """激活企业微信窗口"""
        try:
            if not self.is_connected:
                if not self.connect_to_wework():
                    return False
            
            if self.main_window:
                # 使用uiautomation激活窗口
                self.main_window.SetTopmost(True)
                self.main_window.Maximize()
                self.main_window.SetFocus()
                self.logger.info("企业微信窗口已激活")
                return True
            
            elif hasattr(self, 'main_window_handle'):
                # 使用win32gui激活窗口
                win32gui.ShowWindow(self.main_window_handle, win32con.SW_RESTORE)
                win32gui.SetForegroundWindow(self.main_window_handle)
                self.logger.info("企业微信窗口已激活")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"激活企业微信窗口失败: {e}")
            return False
    
    def search_customer(self, customer_name: str) -> bool:
        """搜索客户"""
        try:
            self.logger.info(f"搜索客户: {customer_name}")
            
            # 使用快捷键打开搜索
            if not self._send_search_hotkey():
                return False
            try:
                pyautogui.hotkey('ctrl', 'a')
                time.sleep(0.05)
                pyautogui.press('backspace')
                time.sleep(0.05)
            except Exception:
                pass
            
            # 输入客户名称：优先使用剪贴板粘贴以支持中文
            time.sleep(0.1)
            pasted = False
            try:
                if pyperclip is not None:
                    pyperclip.copy(customer_name)
                    time.sleep(0.05)
                    pyautogui.hotkey('ctrl', 'v')
                    pasted = True
            except Exception as e:
                self.logger.warning(f"搜索输入粘贴失败，改用键盘输入: {e}")
            if not pasted:
                interval = float(self.config.get('typing_interval', 0.02))
                pyautogui.typewrite(customer_name, interval=interval)
            time.sleep(0.2)
            pyautogui.press('enter')
            
            # 等待搜索结果
            time.sleep(self.search_pause)
            
            self.logger.info(f"客户搜索完成: {customer_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"搜索客户失败: {e}")
            return False
    
    def _send_search_hotkey(self) -> bool:
        """发送搜索快捷键"""
        try:
            # 主要搜索快捷键
            if self.search_hotkey == 'ctrl+f':
                pyautogui.hotkey('ctrl', 'f')
            elif self.search_hotkey == 'ctrl+k':
                pyautogui.hotkey('ctrl', 'k')
            else:
                # 自定义快捷键
                keys = self.search_hotkey.split('+')
                pyautogui.hotkey(*keys)
            
            return True
            
        except Exception as e:
            self.logger.warning(f"主要搜索快捷键失败: {e}")
            
            # 尝试备用快捷键
            try:
                if self.backup_search_hotkey == 'ctrl+f':
                    pyautogui.hotkey('ctrl', 'f')
                elif self.backup_search_hotkey == 'ctrl+k':
                    pyautogui.hotkey('ctrl', 'k')
                else:
                    keys = self.backup_search_hotkey.split('+')
                    pyautogui.hotkey(*keys)
                
                return True
                
            except Exception as e2:
                self.logger.error(f"备用搜索快捷键也失败: {e2}")
                return False
    
    def enter_chat_with_customer(self, customer_name: str) -> bool:
        """进入与客户的聊天窗口"""
        try:
            # 按回车进入聊天
            pyautogui.press('enter')
            time.sleep(0.3)
            
            # 验证是否进入正确的聊天窗口
            if self._verify_chat_window(customer_name):
                self.logger.info(f"成功进入与 '{customer_name}' 的聊天窗口")
                return True
            else:
                self.logger.warning(f"可能未进入正确的聊天窗口: {customer_name}")
                return False
                
        except Exception as e:
            self.logger.error(f"进入聊天窗口失败: {e}")
            return False
    
    def _verify_chat_window(self, expected_customer: str) -> bool:
        """验证聊天窗口是否正确"""
        try:
            # 这里可以添加更复杂的验证逻辑
            # 例如检查窗口标题、聊天对象名称等
            
            # 简单验证：等待一段时间后检查窗口状态
            time.sleep(0.2)
            
            # 尝试获取聊天顶部昵称并进行精确匹配
            nickname = self._get_current_chat_nickname()
            if nickname:
                match = nickname.strip() == expected_customer.strip()
                if not match:
                    self.logger.warning(f"客户信息不匹配: Excel='{expected_customer}' 当前='{nickname}'")
                return match
            
            # 如果无法验证，默认返回True（继续执行）
            return True
            
        except Exception as e:
            self.logger.warning(f"聊天窗口验证失败: {e}")
            return True  # 继续执行，不中断流程

    def _get_current_chat_nickname(self) -> Optional[str]:
        try:
            if not self.main_window:
                return None
            # 尝试在主窗口的子控件中找到可能的昵称文本
            for ctrl in self.main_window.GetChildren():
                try:
                    name = getattr(ctrl, 'Name', '')
                    self.logger.info(f"获取到聊天窗口昵称: {ctrl}")
                    if name and len(name) <= 50:
                        # 过滤常见非昵称文本
                        if name not in ("企业微信", "消息", "文件", "搜索"):
                            # 粗略基于位置的筛选（顶部区域）
                            rect = getattr(ctrl, 'BoundingRectangle', None)
                            self.logger.info(f"控件位置: {rect}")
                            if rect:
                                # 选择靠近窗口上方的文本控件
                                if rect.top - self.main_window.BoundingRectangle.top < 120:
                                    return name
                            else:
                                return name
                except Exception:
                    continue
            return None
        except Exception:
            return None
    
    def send_message(self, message: str) -> bool:
        """发送消息"""
        try:
            self.logger.info(f"准备发送消息: {message[:50]}...")
            
            # 优先使用剪贴板粘贴
            if self._paste_text(message):
                self.logger.info("使用剪贴板粘贴消息")
            else:
                # 回退到键盘输入
                self.logger.info("使用键盘输入消息")
                pyautogui.typewrite(message, interval=0.02)
            
            # 等待一下再发送
            time.sleep(self.send_pause)
            
            # 按回车发送消息
            pyautogui.press('enter')
            
            self.logger.info("消息发送完成")
            return True
            
        except Exception as e:
            self.logger.error(f"发送消息失败: {e}")
            return False
    
    def _paste_text(self, text: str) -> bool:
        """使用剪贴板粘贴文本"""
        try:
            if pyperclip is None:
                return False
            
            # 复制到剪贴板
            pyperclip.copy(text)
            time.sleep(0.1)
            
            # 粘贴
            pyautogui.hotkey('ctrl', 'v')
            time.sleep(0.1)
            
            return True
            
        except Exception as e:
            self.logger.warning(f"剪贴板粘贴失败: {e}")
            return False
    
    def send_message_to_customer(self, customer_name: str, message: str) -> Tuple[bool, str]:
        """向客户发送消息的完整流程"""
        try:
            self.logger.info(f"开始向客户 '{customer_name}' 发送消息")
            
            # 1. 激活企业微信窗口
            if not self.activate_wework_window():
                return False, "无法激活企业微信窗口"
            
            # 2. 搜索客户
            if not self.search_customer(customer_name):
                return False, "客户搜索失败"
            
            # 3. 进入聊天窗口
            if not self.enter_chat_with_customer(customer_name):
                return False, "进入聊天窗口失败"
            
            # 4. 发送消息
            if not self.send_message(message):
                return False, "消息发送失败"
            
            self.logger.info(f"成功向客户 '{customer_name}' 发送消息")
            return True, "发送成功"
            
        except Exception as e:
            error_msg = f"发送消息时发生异常: {e}"
            self.logger.error(error_msg)
            return False, error_msg
    
    def get_window_info(self) -> Dict[str, Any]:
        """获取企业微信窗口信息"""
        try:
            if self.main_window:
                return {
                    'title': self.main_window.Name,
                    'is_active': self.main_window.IsTopmost(),
                    'is_maximized': self.main_window.IsMaximized(),
                    'bounds': self.main_window.BoundingRectangle,
                    'connected': self.is_connected
                }
            elif hasattr(self, 'main_window_handle'):
                rect = win32gui.GetWindowRect(self.main_window_handle)
                return {
                    'title': win32gui.GetWindowText(self.main_window_handle),
                    'is_active': win32gui.GetForegroundWindow() == self.main_window_handle,
                    'bounds': rect,
                    'connected': self.is_connected
                }
            else:
                return {'connected': False}
                
        except Exception as e:
            self.logger.error(f"获取窗口信息失败: {e}")
            return {'connected': False, 'error': str(e)}
    
    def close_connection(self):
        """关闭连接"""
        try:
            self.is_connected = False
            self.app = None
            self.main_window = None
            self.logger.info("企业微信连接已关闭")
            
        except Exception as e:
            self.logger.error(f"关闭连接失败: {e}")

class WeWorkWindowDetector:
    """企业微信窗口检测器"""
    
    @staticmethod
    def find_wework_windows() -> list:
        """查找所有企业微信窗口"""
        windows = []
        
        def enum_window_callback(hwnd, window_list):
            if win32gui.IsWindowVisible(hwnd):
                window_text = win32gui.GetWindowText(hwnd)
                if '企业微信' in window_text:
                    window_list.append({
                        'hwnd': hwnd,
                        'title': window_text,
                        'rect': win32gui.GetWindowRect(hwnd)
                    })
            return True
        
        win32gui.EnumWindows(enum_window_callback, windows)
        return windows
    
    @staticmethod
    def is_wework_running() -> bool:
        """检查企业微信是否正在运行"""
        windows = WeWorkWindowDetector.find_wework_windows()
        return len(windows) > 0
