# 任务执行引擎 - 消息队列管理和重试机制

import time
import threading
import logging
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
from queue import Queue, Empty
from datetime import datetime
import random

class TaskStatus(Enum):
    """任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    RETRYING = "retrying"
    CANCELLED = "cancelled"

class MessagePriority(Enum):
    """消息优先级枚举"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4

@dataclass
class MessageTask:
    """消息任务数据结构"""
    task_id: str
    customer_name: str
    message_content: str
    row_index: int
    priority: MessagePriority = MessagePriority.NORMAL
    status: TaskStatus = TaskStatus.PENDING
    retry_count: int = 0
    max_retries: int = 3
    created_time: datetime = field(default_factory=datetime.now)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    error_message: str = ""
    result_data: Dict[str, Any] = field(default_factory=dict)

class TaskExecutor:
    """任务执行器"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        
        # 任务队列
        self.task_queue = Queue()
        self.priority_queues = {
            MessagePriority.URGENT: Queue(),
            MessagePriority.HIGH: Queue(),
            MessagePriority.NORMAL: Queue(),
            MessagePriority.LOW: Queue()
        }
        
        # 任务状态管理
        self.tasks: Dict[str, MessageTask] = {}
        self.completed_tasks: List[MessageTask] = []
        self.failed_tasks: List[MessageTask] = []
        
        # 执行状态
        self.is_running = False
        self.is_paused = False
        self.current_task: Optional[MessageTask] = None
        
        # 线程管理
        self.worker_thread: Optional[threading.Thread] = None
        self.monitor_thread: Optional[threading.Thread] = None
        
        # 统计信息
        self.stats = {
            'total_tasks': 0,
            'completed_tasks': 0,
            'failed_tasks': 0,
            'retried_tasks': 0,
            'start_time': None,
            'end_time': None
        }
        
        # 速度控制
        self.min_interval = 0.0
        
        # 失败处理配置
        self.retry_delay = self.config.get('retry_delay', 2.0)
        self.max_retries = self.config.get('max_retries', 3)
        self.on_failure = self.config.get('on_failure', 'retry')  # retry/skip
        self.continue_on_error = self.config.get('continue_on_error', True)
        
        # 回调函数
        self.task_start_callback: Optional[Callable] = None
        self.task_complete_callback: Optional[Callable] = None
        self.task_fail_callback: Optional[Callable] = None
        self.progress_callback: Optional[Callable] = None
    
    def add_task(self, task: MessageTask):
        """添加任务到队列"""
        self.tasks[task.task_id] = task
        self.stats['total_tasks'] += 1
        
        # 根据优先级放入不同队列
        self.priority_queues[task.priority].put(task)
        self.task_queue.put(task)
        
        self.logger.info(f"添加任务: {task.task_id} - {task.customer_name}")
    
    def add_tasks(self, tasks: List[MessageTask]):
        """批量添加任务"""
        for task in tasks:
            self.add_task(task)
    
    def start_execution(self):
        """开始执行任务"""
        if self.is_running:
            self.logger.warning("任务执行器已在运行中")
            return False
        
        self.is_running = True
        self.is_paused = False
        self.stats['start_time'] = datetime.now()
        
        # 启动工作线程
        self.worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.worker_thread.start()
        
        # 启动监控线程
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        
        self.logger.info("任务执行器已启动")
        return True
    
    def pause_execution(self):
        """暂停执行"""
        self.is_paused = True
        self.logger.info("任务执行器已暂停")
    
    def resume_execution(self):
        """恢复执行"""
        self.is_paused = False
        self.logger.info("任务执行器已恢复")
    
    def stop_execution(self):
        """停止执行"""
        self.is_running = False
        self.is_paused = False
        self.logger.info("任务执行器正在停止...")
        
        # 等待线程结束
        if self.worker_thread and self.worker_thread.is_alive():
            self.worker_thread.join(timeout=5)
        
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)
        
        self.stats['end_time'] = datetime.now()
        self.logger.info("任务执行器已停止")
    
    def _worker_loop(self):
        """工作线程主循环"""
        self.logger.info("工作线程启动")
        
        while self.is_running:
            try:
                if self.is_paused:
                    time.sleep(0.1)
                    continue
                
                # 获取高优先级任务
                task = self._get_next_task()
                if task is None:
                    time.sleep(0.1)
                    continue
                
                # 执行任务
                self._execute_task(task)
                
                # 速度控制
                if self.min_interval > 0:
                    time.sleep(self.min_interval)
                
            except Exception as e:
                self.logger.error(f"工作线程异常: {e}")
                time.sleep(1)  # 异常后等待1秒
        
        self.logger.info("工作线程结束")
    
    def _get_next_task(self) -> Optional[MessageTask]:
        """获取下一个任务（按优先级）"""
        # 按优先级顺序获取任务
        for priority in [MessagePriority.URGENT, MessagePriority.HIGH, 
                        MessagePriority.NORMAL, MessagePriority.LOW]:
            try:
                task = self.priority_queues[priority].get_nowait()
                return task
            except Empty:
                continue
        
        return None
    
    def _execute_task(self, task: MessageTask):
        """执行单个任务"""
        self.current_task = task
        task.status = TaskStatus.RUNNING
        task.start_time = datetime.now()
        
        self.logger.info(f"开始执行任务: {task.task_id}")
        
        # 调用任务开始回调
        if self.task_start_callback:
            try:
                self.task_start_callback(task)
            except Exception as e:
                self.logger.error(f"任务开始回调异常: {e}")
        
        try:
            # 这里调用实际的消息发送函数
            success, result = self._send_message(task)
            
            task.end_time = datetime.now()
            
            if success:
                self._handle_task_success(task, result)
            else:
                self._handle_task_failure(task, result)
                
        except Exception as e:
            task.end_time = datetime.now()
            task.error_message = str(e)
            self._handle_task_failure(task, f"执行异常: {e}")
        
        self.current_task = None
    
    def _send_message(self, task: MessageTask) -> tuple[bool, str]:
        """发送消息（这里需要外部注入实际的WeWorkController）"""
        # 这个方法应该被外部重写或注入
        # 返回 (success, message)
        return True, "模拟发送成功"
    
    def _handle_task_success(self, task: MessageTask, result: str):
        """处理任务成功"""
        task.status = TaskStatus.SUCCESS
        task.result_data['message'] = result
        task.result_data.setdefault('remark', '成功')
        self.completed_tasks.append(task)
        self.stats['completed_tasks'] += 1
        
        self.logger.info(f"任务成功: {task.task_id} - {result}")
        
        # 调用任务完成回调
        if self.task_complete_callback:
            try:
                self.task_complete_callback(task, True, result)
            except Exception as e:
                self.logger.error(f"任务完成回调异常: {e}")
    
    def _handle_task_failure(self, task: MessageTask, error_message: str):
        """处理任务失败"""
        task.error_message = error_message
        task.result_data.setdefault('remark', error_message)
        
        # 检查是否需要重试
        if task.retry_count < task.max_retries and self.on_failure == 'retry':
            task.status = TaskStatus.RETRYING
            task.retry_count += 1
            self.stats['retried_tasks'] += 1
            
            # 延迟后重新加入队列
            time.sleep(self.retry_delay)
            self.priority_queues[task.priority].put(task)
            self.task_queue.put(task)
            
            self.logger.warning(f"任务失败，准备重试({task.retry_count}/{task.max_retries}): {task.task_id} - {error_message}")
            
            # 调用任务失败回调
            if self.task_fail_callback:
                try:
                    self.task_fail_callback(task, error_message, True)
                except Exception as e:
                    self.logger.error(f"任务失败回调异常: {e}")
        
        else:
            # 最终失败
            task.status = TaskStatus.FAILED
            task.end_time = datetime.now()
            self.failed_tasks.append(task)
            self.stats['failed_tasks'] += 1
            
            self.logger.error(f"任务最终失败: {task.task_id} - {error_message}")
            
            # 调用任务失败回调
            if self.task_fail_callback:
                try:
                    self.task_fail_callback(task, error_message, False)
                except Exception as e:
                    self.logger.error(f"任务失败回调异常: {e}")
    
    def _monitor_loop(self):
        """监控线程主循环"""
        self.logger.info("监控线程启动")
        
        while self.is_running:
            try:
                # 更新进度信息
                self._update_progress()
                
                # 检查队列状态
                self._check_queue_status()
                
                time.sleep(1)  # 每秒检查一次
                
            except Exception as e:
                self.logger.error(f"监控线程异常: {e}")
                time.sleep(5)  # 异常后等待5秒
        
        self.logger.info("监控线程结束")
    
    def _update_progress(self):
        """更新进度信息"""
        if self.progress_callback:
            try:
                progress_info = self.get_progress_info()
                self.progress_callback(progress_info)
            except Exception as e:
                self.logger.error(f"进度回调异常: {e}")
    
    def _check_queue_status(self):
        """检查队列状态"""
        # 可以在这里添加队列监控逻辑
        total_queued = sum(q.qsize() for q in self.priority_queues.values())
        
        if total_queued == 0 and self.stats['total_tasks'] > 0:
            # 所有任务完成
            if self.stats['completed_tasks'] + self.stats['failed_tasks'] >= self.stats['total_tasks']:
                self.logger.info("所有任务已完成")
                try:
                    if self.is_running:
                        self.stop_execution()
                except Exception:
                    pass
    
    def get_progress_info(self) -> Dict[str, Any]:
        """获取进度信息"""
        total_queued = sum(q.qsize() for q in self.priority_queues.values())
        total_processed = len(self.completed_tasks) + len(self.failed_tasks)
        
        if self.stats['total_tasks'] > 0:
            progress_percentage = (total_processed / self.stats['total_tasks']) * 100
        else:
            progress_percentage = 0
        
        return {
            'total_tasks': self.stats['total_tasks'],
            'completed_tasks': self.stats['completed_tasks'],
            'failed_tasks': self.stats['failed_tasks'],
            'retried_tasks': self.stats['retried_tasks'],
            'queued_tasks': total_queued,
            'progress_percentage': progress_percentage,
            'current_task': self.current_task,
            'is_running': self.is_running,
            'is_paused': self.is_paused
        }
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        stats = self.stats.copy()
        
        if stats['start_time'] and stats['end_time']:
            duration = stats['end_time'] - stats['start_time']
            stats['duration_seconds'] = duration.total_seconds()
            
            if stats['duration_seconds'] > 0:
                stats['average_speed'] = stats['total_tasks'] / stats['duration_seconds']
        
        # 成功率
        if stats['total_tasks'] > 0:
            stats['success_rate'] = (stats['completed_tasks'] / stats['total_tasks']) * 100
        else:
            stats['success_rate'] = 0
        
        return stats
    
    def set_callbacks(self, 
                     task_start_callback: Optional[Callable] = None,
                     task_complete_callback: Optional[Callable] = None,
                     task_fail_callback: Optional[Callable] = None,
                     progress_callback: Optional[Callable] = None):
        """设置回调函数"""
        self.task_start_callback = task_start_callback
        self.task_complete_callback = task_complete_callback
        self.task_fail_callback = task_fail_callback
        self.progress_callback = progress_callback
    
    def inject_send_function(self, send_function: Callable[[MessageTask], tuple[bool, str]]):
        """注入实际的消息发送函数"""
        """
        注入的消息发送函数应该接收一个MessageTask参数，
        返回一个元组：(success: bool, message: str)
        """
        self._send_message = send_function
