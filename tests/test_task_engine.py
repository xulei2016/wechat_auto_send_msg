# 单元测试 - 任务执行引擎

import unittest
import time
import threading
from unittest.mock import Mock, patch
from src.modules.task_engine import TaskExecutor, MessageTask, MessagePriority, TaskStatus

class TestMessageTask(unittest.TestCase):
    """消息任务测试类"""
    
    def test_message_task_creation(self):
        """测试消息任务创建"""
        task = MessageTask(
            task_id="test_001",
            customer_name="测试客户",
            message_content="测试消息",
            row_index=0
        )
        
        self.assertEqual(task.task_id, "test_001")
        self.assertEqual(task.customer_name, "测试客户")
        self.assertEqual(task.message_content, "测试消息")
        self.assertEqual(task.row_index, 0)
        self.assertEqual(task.priority, MessagePriority.NORMAL)
        self.assertEqual(task.status, TaskStatus.PENDING)
        self.assertEqual(task.retry_count, 0)
        self.assertEqual(task.max_retries, 3)
    
    def test_message_task_with_custom_priority(self):
        """测试自定义优先级的消息任务"""
        task = MessageTask(
            task_id="urgent_001",
            customer_name="重要客户",
            message_content="紧急消息",
            row_index=1,
            priority=MessagePriority.URGENT,
            max_retries=5
        )
        
        self.assertEqual(task.priority, MessagePriority.URGENT)
        self.assertEqual(task.max_retries, 5)

class TestTaskExecutor(unittest.TestCase):
    """任务执行器测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.config = {
            'messages_per_minute': 60,
            'retry_delay': 0.1,
            'max_retries': 3,
            'on_failure': 'retry',
            'continue_on_error': True
        }
        self.executor = TaskExecutor(self.config)
    
    def test_init(self):
        """测试初始化"""
        self.assertEqual(self.executor.messages_per_minute, 60)
        self.assertEqual(self.executor.retry_delay, 0.1)
        self.assertEqual(self.executor.max_retries, 3)
        self.assertFalse(self.executor.is_running)
        self.assertFalse(self.executor.is_paused)
    
    def test_add_task(self):
        """测试添加任务"""
        task = MessageTask(
            task_id="test_001",
            customer_name="测试客户",
            message_content="测试消息",
            row_index=0
        )
        
        self.executor.add_task(task)
        
        self.assertEqual(self.executor.stats['total_tasks'], 1)
        self.assertIn(task.task_id, self.executor.tasks)
    
    def test_add_tasks(self):
        """测试批量添加任务"""
        tasks = [
            MessageTask(f"test_{i}", f"客户{i}", f"消息{i}", i)
            for i in range(3)
        ]
        
        self.executor.add_tasks(tasks)
        
        self.assertEqual(self.executor.stats['total_tasks'], 3)
        for task in tasks:
            self.assertIn(task.task_id, self.executor.tasks)
    
    def test_start_execution(self):
        """测试开始执行"""
        result = self.executor.start_execution()
        
        self.assertTrue(result)
        self.assertTrue(self.executor.is_running)
        self.assertFalse(self.executor.is_paused)
        self.assertIsNotNone(self.executor.stats['start_time'])
    
    def test_start_execution_already_running(self):
        """测试已在运行时开始执行"""
        self.executor.start_execution()
        result = self.executor.start_execution()  # 再次启动
        
        self.assertFalse(result)  # 应该返回False
    
    def test_pause_execution(self):
        """测试暂停执行"""
        self.executor.start_execution()
        self.executor.pause_execution()
        
        self.assertTrue(self.executor.is_paused)
    
    def test_resume_execution(self):
        """测试恢复执行"""
        self.executor.start_execution()
        self.executor.pause_execution()
        self.executor.resume_execution()
        
        self.assertFalse(self.executor.is_paused)
    
    def test_stop_execution(self):
        """测试停止执行"""
        self.executor.start_execution()
        self.executor.stop_execution()
        
        self.assertFalse(self.executor.is_running)
        self.assertFalse(self.executor.is_paused)
        self.assertIsNotNone(self.executor.stats['end_time'])
    
    def test_get_progress_info_empty(self):
        """测试空队列时的进度信息"""
        progress = self.executor.get_progress_info()
        
        self.assertEqual(progress['total_tasks'], 0)
        self.assertEqual(progress['completed_tasks'], 0)
        self.assertEqual(progress['failed_tasks'], 0)
        self.assertEqual(progress['progress_percentage'], 0)
        self.assertFalse(progress['is_running'])
    
    def test_get_progress_info_with_tasks(self):
        """测试有任务时的进度信息"""
        # 添加任务
        tasks = [
            MessageTask(f"test_{i}", f"客户{i}", f"消息{i}", i)
            for i in range(5)
        ]
        self.executor.add_tasks(tasks)
        
        progress = self.executor.get_progress_info()
        
        self.assertEqual(progress['total_tasks'], 5)
        self.assertEqual(progress['progress_percentage'], 0)  # 还没有开始执行
    
    def test_get_statistics_empty(self):
        """测试空统计信息"""
        stats = self.executor.get_statistics()
        
        self.assertEqual(stats['total_tasks'], 0)
        self.assertEqual(stats['completed_tasks'], 0)
        self.assertEqual(stats['failed_tasks'], 0)
        self.assertEqual(stats['success_rate'], 0)
    
    def test_get_statistics_with_data(self):
        """测试有数据时的统计信息"""
        # 模拟一些完成的任务
        self.executor.stats['total_tasks'] = 10
        self.executor.stats['completed_tasks'] = 7
        self.executor.stats['failed_tasks'] = 3
        
        stats = self.executor.get_statistics()
        
        self.assertEqual(stats['total_tasks'], 10)
        self.assertEqual(stats['completed_tasks'], 7)
        self.assertEqual(stats['failed_tasks'], 3)
        self.assertEqual(stats['success_rate'], 70.0)  # 7/10 * 100
    
    def test_set_callbacks(self):
        """测试设置回调函数"""
        mock_start_callback = Mock()
        mock_complete_callback = Mock()
        mock_fail_callback = Mock()
        mock_progress_callback = Mock()
        
        self.executor.set_callbacks(
            task_start_callback=mock_start_callback,
            task_complete_callback=mock_complete_callback,
            task_fail_callback=mock_fail_callback,
            progress_callback=mock_progress_callback
        )
        
        self.assertEqual(self.executor.task_start_callback, mock_start_callback)
        self.assertEqual(self.executor.task_complete_callback, mock_complete_callback)
        self.assertEqual(self.executor.task_fail_callback, mock_fail_callback)
        self.assertEqual(self.executor.progress_callback, mock_progress_callback)
    
    def test_inject_send_function(self):
        """测试注入发送函数"""
        mock_send_function = Mock(return_value=(True, "发送成功"))
        
        self.executor.inject_send_function(mock_send_function)
        
        # 验证发送函数被注入
        task = MessageTask("test_001", "测试客户", "测试消息", 0)
        success, message = self.executor._send_message(task)
        
        self.assertTrue(success)
        self.assertEqual(message, "发送成功")
        mock_send_function.assert_called_once_with(task)

class TestTaskExecutionWithCallbacks(unittest.TestCase):
    """带回调的任务执行测试"""
    
    def setUp(self):
        """测试前准备"""
        self.config = {
            'messages_per_minute': 120,  # 快速执行测试
            'retry_delay': 0.01,
            'max_retries': 1,
            'on_failure': 'retry'
        }
        self.executor = TaskExecutor(self.config)
        
        # 创建模拟回调
        self.start_callback_calls = []
        self.complete_callback_calls = []
        self.fail_callback_calls = []
        self.progress_callback_calls = []
        
        def mock_start_callback(task):
            self.start_callback_calls.append(task)
        
        def mock_complete_callback(task, success, message):
            self.complete_callback_calls.append((task, success, message))
        
        def mock_fail_callback(task, error_message, will_retry):
            self.fail_callback_calls.append((task, error_message, will_retry))
        
        def mock_progress_callback(progress_info):
            self.progress_callback_calls.append(progress_info)
        
        self.executor.set_callbacks(
            task_start_callback=mock_start_callback,
            task_complete_callback=mock_complete_callback,
            task_fail_callback=mock_fail_callback,
            progress_callback=mock_progress_callback
        )
        
        # 注入模拟的发送函数
        def mock_send_function(task):
            if "失败" in task.customer_name:
                return False, "模拟发送失败"
            return True, "模拟发送成功"
        
        self.executor.inject_send_function(mock_send_function)
    
    def test_task_execution_with_successful_callbacks(self):
        """测试成功的任务执行和回调"""
        # 创建成功的任务
        task = MessageTask("success_001", "成功客户", "成功消息", 0)
        self.executor.add_task(task)
        
        # 开始执行
        self.executor.start_execution()
        
        # 等待执行完成
        time.sleep(0.5)
        self.executor.stop_execution()
        
        # 验证回调被调用
        self.assertEqual(len(self.start_callback_calls), 1)
        self.assertEqual(len(self.complete_callback_calls), 1)
        self.assertEqual(len(self.fail_callback_calls), 0)
        
        # 验证回调参数
        self.assertEqual(self.start_callback_calls[0].task_id, "success_001")
        completed_task, success, message = self.complete_callback_calls[0]
        self.assertEqual(completed_task.task_id, "success_001")
        self.assertTrue(success)
        self.assertEqual(message, "模拟发送成功")
    
    def test_task_execution_with_failure_callbacks(self):
        """测试失败的任务执行和回调"""
        # 创建失败的任务
        task = MessageTask("fail_001", "失败客户", "失败消息", 0)
        self.executor.add_task(task)
        
        # 开始执行
        self.executor.start_execution()
        
        # 等待执行完成
        time.sleep(1.0)  # 等待重试
        self.executor.stop_execution()
        
        # 验证回调被调用（包括重试）
        self.assertGreaterEqual(len(self.start_callback_calls), 1)
        self.assertGreaterEqual(len(self.fail_callback_calls), 1)
        
        # 验证失败回调参数
        failed_task, error_message, will_retry = self.fail_callback_calls[0]
        self.assertEqual(failed_task.task_id, "fail_001")
        self.assertEqual(error_message, "模拟发送失败")
        self.assertTrue(will_retry)  # 第一次失败会重试
    
    def test_progress_callback_during_execution(self):
        """测试执行过程中的进度回调"""
        # 创建多个任务
        tasks = [
            MessageTask(f"progress_{i}", f"客户{i}", f"消息{i}", i)
            for i in range(3)
        ]
        self.executor.add_tasks(tasks)
        
        # 开始执行
        self.executor.start_execution()
        
        # 等待执行
        time.sleep(0.5)
        self.executor.stop_execution()
        
        # 验证进度回调被调用
        self.assertGreater(len(self.progress_callback_calls), 0)
        
        # 验证进度信息格式
        if self.progress_callback_calls:
            progress_info = self.progress_callback_calls[0]
            self.assertIn('total_tasks', progress_info)
            self.assertIn('completed_tasks', progress_info)
            self.assertIn('failed_tasks', progress_info)
            self.assertIn('progress_percentage', progress_info)

if __name__ == '__main__':
    unittest.main()