# 单元测试 - 企业微信控制器

import unittest
import time
from unittest.mock import Mock, patch, MagicMock
from src.modules.wework_controller import WeWorkController, WeWorkWindowDetector
from src.utils.error_codes import ErrorCode, handle_error

class TestWeWorkController(unittest.TestCase):
    """企业微信控制器测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.config = {
            'window_title': '企业微信',
            'search_hotkey': 'ctrl+f',
            'backup_search_hotkey': 'ctrl+k',
            'search_pause': 0.1,
            'send_pause': 0.1
        }
        self.controller = WeWorkController(self.config)
    
    def test_init(self):
        """测试初始化"""
        self.assertEqual(self.controller.window_title, '企业微信')
        self.assertEqual(self.controller.search_hotkey, 'ctrl+f')
        self.assertEqual(self.controller.search_pause, 0.1)
        self.assertFalse(self.controller.is_connected)
    
    @patch('src.modules.wework_controller.WeWorkWindowDetector.is_wework_running')
    def test_connect_to_wework_success(self, mock_is_running):
        """测试成功连接到企业微信"""
        mock_is_running.return_value = True
        
        # 模拟窗口连接成功
        with patch.object(self.controller, 'main_window', create=True) as mock_window:
            mock_window.Exists.return_value = True
            result = self.controller.connect_to_wework()
            
            self.assertTrue(result)
            self.assertTrue(self.controller.is_connected)
    
    @patch('src.modules.wework_controller.WeWorkWindowDetector.is_wework_running')
    def test_connect_to_wework_failure(self, mock_is_running):
        """测试连接到企业微信失败"""
        mock_is_running.return_value = False
        
        result = self.controller.connect_to_wework()
        
        self.assertFalse(result)
        self.assertFalse(self.controller.is_connected)
    
    def test_activate_wework_window_not_connected(self):
        """测试未连接时激活窗口"""
        result = self.controller.activate_wework_window()
        self.assertFalse(result)
    
    @patch('src.modules.wework_controller.time.sleep')
    @patch('src.modules.wework_controller.pyautogui')
    def test_search_customer_success(self, mock_pyautogui, mock_sleep):
        """测试搜索客户成功"""
        self.controller.is_connected = True
        
        result = self.controller.search_customer('测试客户')
        
        self.assertTrue(result)
        mock_pyautogui.hotkey.assert_called_with('ctrl', 'f')
        mock_pyautogui.typewrite.assert_called_with('测试客户', interval=0.01)
        mock_pyautogui.press.assert_called_with('enter')
    
    @patch('src.modules.wework_controller.time.sleep')
    @patch('src.modules.wework_controller.pyautogui')
    def test_search_customer_failure(self, mock_pyautogui, mock_sleep):
        """测试搜索客户失败"""
        self.controller.is_connected = True
        mock_pyautogui.hotkey.side_effect = Exception("快捷键失败")
        
        result = self.controller.search_customer('测试客户')
        
        self.assertFalse(result)
    
    @patch('src.modules.wework_controller.time.sleep')
    @patch('src.modules.wework_controller.pyautogui')
    def test_send_message_with_paste(self, mock_pyautogui, mock_sleep):
        """测试使用粘贴发送消息"""
        self.controller.is_connected = True
        
        # 模拟粘贴成功
        with patch.object(self.controller, '_paste_text', return_value=True):
            result = self.controller.send_message('测试消息')
            
            self.assertTrue(result)
            mock_pyautogui.press.assert_called_with('enter')
    
    @patch('src.modules.wework_controller.time.sleep')
    @patch('src.modules.wework_controller.pyautogui')
    def test_send_message_with_type(self, mock_pyautogui, mock_sleep):
        """测试使用键盘输入发送消息"""
        self.controller.is_connected = True
        
        # 模拟粘贴失败，回退到键盘输入
        with patch.object(self.controller, '_paste_text', return_value=False):
            result = self.controller.send_message('测试消息')
            
            self.assertTrue(result)
            mock_pyautogui.typewrite.assert_called_with('测试消息', interval=0.02)
            mock_pyautogui.press.assert_called_with('enter')
    
    @patch('src.modules.wework_controller.time.sleep')
    @patch('src.modules.wework_controller.pyautogui')
    def test_send_message_to_customer_full_flow(self, mock_pyautogui, mock_sleep):
        """测试向客户发送消息的完整流程"""
        self.controller.is_connected = True
        
        # 模拟各个步骤都成功
        with patch.object(self.controller, 'activate_wework_window', return_value=True), \
             patch.object(self.controller, 'search_customer', return_value=True), \
             patch.object(self.controller, 'enter_chat_with_customer', return_value=True), \
             patch.object(self.controller, 'send_message', return_value=True):
            
            success, message = self.controller.send_message_to_customer('测试客户', '测试消息')
            
            self.assertTrue(success)
            self.assertEqual(message, '发送成功')
    
    @patch('src.modules.wework_controller.time.sleep')
    @patch('src.modules.wework_controller.pyautogui')
    def test_send_message_to_customer_failure(self, mock_pyautogui, mock_sleep):
        """测试向客户发送消息失败"""
        self.controller.is_connected = True
        
        # 模拟激活窗口失败
        with patch.object(self.controller, 'activate_wework_window', return_value=False):
            success, message = self.controller.send_message_to_customer('测试客户', '测试消息')
            
            self.assertFalse(success)
            self.assertIn('无法激活企业微信窗口', message)
    
    def test_get_window_info_not_connected(self):
        """测试未连接时获取窗口信息"""
        info = self.controller.get_window_info()
        self.assertFalse(info['connected'])
    
    def test_close_connection(self):
        """测试关闭连接"""
        self.controller.is_connected = True
        self.controller.close_connection()
        
        self.assertFalse(self.controller.is_connected)
        self.assertIsNone(self.controller.app)
        self.assertIsNone(self.controller.main_window)

class TestWeWorkWindowDetector(unittest.TestCase):
    """企业微信窗口检测器测试类"""
    
    @patch('src.modules.wework_controller.win32gui')
    def test_find_wework_windows(self, mock_win32gui):
        """测试查找企业微信窗口"""
        # 模拟找到窗口
        mock_windows = [
            {'hwnd': 1234, 'title': '企业微信', 'rect': (0, 0, 800, 600)},
            {'hwnd': 5678, 'title': '企业微信 - 聊天', 'rect': (100, 100, 900, 700)}
        ]
        
        def mock_enum_windows(callback, param):
            for window in mock_windows:
                callback(window['hwnd'], param)
            return True
        
        mock_win32gui.EnumWindows = mock_enum_windows
        mock_win32gui.IsWindowVisible.return_value = True
        mock_win32gui.GetWindowText.side_effect = lambda hwnd: next(
            (w['title'] for w in mock_windows if w['hwnd'] == hwnd), ''
        )
        mock_win32gui.GetWindowRect.side_effect = lambda hwnd: next(
            (w['rect'] for w in mock_windows if w['hwnd'] == hwnd), (0, 0, 0, 0)
        )
        
        windows = WeWorkWindowDetector.find_wework_windows()
        
        self.assertEqual(len(windows), 2)
        self.assertEqual(windows[0]['title'], '企业微信')
        self.assertEqual(windows[1]['title'], '企业微信 - 聊天')
    
    @patch('src.modules.wework_controller.WeWorkWindowDetector.find_wework_windows')
    def test_is_wework_running_true(self, mock_find_windows):
        """测试企业微信正在运行"""
        mock_find_windows.return_value = [{'hwnd': 1234, 'title': '企业微信', 'rect': (0, 0, 800, 600)}]
        
        result = WeWorkWindowDetector.is_wework_running()
        
        self.assertTrue(result)
    
    @patch('src.modules.wework_controller.WeWorkWindowDetector.find_wework_windows')
    def test_is_wework_running_false(self, mock_find_windows):
        """测试企业微信未运行"""
        mock_find_windows.return_value = []
        
        result = WeWorkWindowDetector.is_wework_running()
        
        self.assertFalse(result)

class TestErrorHandling(unittest.TestCase):
    """错误处理测试类"""
    
    def test_error_code_definitions(self):
        """测试错误代码定义"""
        self.assertEqual(ErrorCode.SUCCESS.value, "E000")
        self.assertEqual(ErrorCode.WEWORK_NOT_RUNNING.value, "E200")
        self.assertEqual(ErrorCode.EXCEL_FILE_NOT_FOUND.value, "E100")
    
    def test_handle_error_success(self):
        """测试处理成功错误"""
        result = handle_error(ErrorCode.SUCCESS, "测试详情")
        self.assertIn("[E000] 操作成功", result)
        self.assertIn("详细信息: 测试详情", result)
    
    def test_handle_error_unknown(self):
        """测试处理未知错误"""
        result = handle_error(ErrorCode.UNKNOWN_ERROR, "测试未知错误")
        self.assertIn("[E001] 未知错误", result)
        self.assertIn("解决方案: 请查看详细日志信息，或联系技术支持", result)

if __name__ == '__main__':
    unittest.main()