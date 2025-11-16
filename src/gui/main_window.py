# 主窗口界面

import sys
import os
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QTabWidget, QPushButton, QLabel, QLineEdit, 
                             QSpinBox, QDoubleSpinBox, QComboBox, QGroupBox,
                             QTextEdit, QTableWidget, QTableWidgetItem, 
                             QProgressBar, QMessageBox, QFileDialog, QSplitter,
                             QHeaderView, QCheckBox, QFrame)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QThread, QObject
from PyQt5.QtGui import QFont, QIcon, QPalette, QColor

from src.utils.config import Config
from src.utils.logger import get_logger
from src.modules.excel_reader import ExcelDataReader
from src.modules.wework_controller import WeWorkController, WeWorkWindowDetector
from src.modules.task_engine import TaskExecutor, MessageTask, MessagePriority, TaskStatus
from src.utils.exceptions import WeWorkAutoException

class TaskWorker(QObject):
    """任务工作线程"""
    progress_updated = pyqtSignal(dict)
    task_started = pyqtSignal(dict)
    task_completed = pyqtSignal(dict)
    task_failed = pyqtSignal(dict)
    execution_finished = pyqtSignal(dict)
    
    def __init__(self, task_executor: TaskExecutor):
        super().__init__()
        self.task_executor = task_executor
        self.logger = get_logger(__name__)
    
    def start_execution(self, customer_data: list, config: dict):
        """开始执行任务"""
        try:
            # 创建任务
            tasks = []
            for i, customer in enumerate(customer_data):
                task = MessageTask(
                    task_id=f"task_{i+1}",
                    customer_name=customer['customer_name'],
                    message_content=customer['message_content'],
                    row_index=customer['row_index'],
                    max_retries=config.get('max_retries', 3)
                )
                tasks.append(task)
            
            # 注入发送函数
            self.task_executor.inject_send_function(self._send_message)
            
            # 设置回调
            self.task_executor.set_callbacks(
                task_start_callback=self._on_task_start,
                task_complete_callback=self._on_task_complete,
                task_fail_callback=self._on_task_fail,
                progress_callback=self._on_progress_update
            )
            
            # 添加任务
            self.task_executor.add_tasks(tasks)
            
            # 开始执行
            self.task_executor.start_execution()
            
            # 等待完成
            while self.task_executor.is_running:
                if self.task_executor.get_progress_info()['progress_percentage'] >= 100:
                    break
                time.sleep(1)
            
            # 获取最终结果
            stats = self.task_executor.get_statistics()
            self.execution_finished.emit(stats)
            
        except Exception as e:
            self.logger.error(f"任务执行异常: {e}")
            self.execution_finished.emit({'error': str(e)})
    
    def _send_message(self, task: MessageTask) -> tuple[bool, str]:
        """发送消息"""
        try:
            # 这里应该调用WeWorkController发送消息
            # 暂时返回模拟结果
            return True, "模拟发送成功"
        except Exception as e:
            return False, str(e)
    
    def _on_task_start(self, task: MessageTask):
        """任务开始回调"""
        self.task_started.emit({
            'task_id': task.task_id,
            'customer_name': task.customer_name,
            'message_content': task.message_content
        })
    
    def _on_task_complete(self, task: MessageTask, success: bool, message: str):
        """任务完成回调"""
        self.task_completed.emit({
            'task_id': task.task_id,
            'customer_name': task.customer_name,
            'success': success,
            'message': message
        })
    
    def _on_task_fail(self, task: MessageTask, error_message: str, will_retry: bool):
        """任务失败回调"""
        self.task_failed.emit({
            'task_id': task.task_id,
            'customer_name': task.customer_name,
            'error_message': error_message,
            'will_retry': will_retry,
            'retry_count': task.retry_count
        })
    
    def _on_progress_update(self, progress_info: dict):
        """进度更新回调"""
        self.progress_updated.emit(progress_info)

class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        self.config = Config()
        self.logger = get_logger(__name__)
        
        # 初始化组件
        self.excel_reader = None
        self.wework_controller = None
        self.task_executor = TaskExecutor()
        self.task_worker = None
        self.worker_thread = None
        
        # 当前数据
        self.customer_data = []
        self.current_file_path = ""
        
        self.init_ui()
        self.load_config()
        
        # 定时器
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_status)
        self.update_timer.start(1000)  # 每秒更新一次
    
    def init_ui(self):
        """初始化界面"""
        self.setWindowTitle("企业微信消息发送器 v1.0.0")
        self.setGeometry(100, 100, 1200, 800)
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QHBoxLayout(central_widget)
        
        # 左侧控制面板
        left_panel = self.create_left_panel()
        main_layout.addWidget(left_panel, 1)
        
        # 右侧标签页
        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget, 2)
        
        # 添加标签页
        self.tab_widget.addTab(self.create_config_tab(), "参数配置")
        self.tab_widget.addTab(self.create_monitor_tab(), "任务监控")
        self.tab_widget.addTab(self.create_log_tab(), "执行日志")
        
        # 状态栏
        self.status_bar = self.statusBar()
        self.status_label = QLabel("就绪")
        self.status_bar.addWidget(self.status_label)
        
        self.logger.info("主界面初始化完成")
    
    def create_left_panel(self):
        """创建左侧面板"""
        panel = QGroupBox("控制面板")
        layout = QVBoxLayout()
        
        # 文件选择
        file_group = QGroupBox("Excel文件")
        file_layout = QVBoxLayout()
        
        self.file_path_edit = QLineEdit()
        self.file_path_edit.setPlaceholderText("请选择Excel文件...")
        file_layout.addWidget(self.file_path_edit)
        
        file_btn_layout = QHBoxLayout()
        self.browse_btn = QPushButton("浏览...")
        self.browse_btn.clicked.connect(self.browse_file)
        self.load_btn = QPushButton("加载数据")
        self.load_btn.clicked.connect(self.load_excel_data)
        file_btn_layout.addWidget(self.browse_btn)
        file_btn_layout.addWidget(self.load_btn)
        file_layout.addLayout(file_btn_layout)
        
        file_group.setLayout(file_layout)
        layout.addWidget(file_group)
        
        # 数据统计
        stats_group = QGroupBox("数据统计")
        stats_layout = QVBoxLayout()
        
        self.total_customers_label = QLabel("总客户数: 0")
        self.loaded_customers_label = QLabel("已加载: 0")
        self.success_count_label = QLabel("发送成功: 0")
        self.failure_count_label = QLabel("发送失败: 0")
        
        stats_layout.addWidget(self.total_customers_label)
        stats_layout.addWidget(self.loaded_customers_label)
        stats_layout.addWidget(self.success_count_label)
        stats_layout.addWidget(self.failure_count_label)
        
        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)
        
        # 控制按钮
        control_group = QGroupBox("执行控制")
        control_layout = QVBoxLayout()
        
        self.start_btn = QPushButton("开始发送")
        self.start_btn.clicked.connect(self.start_sending)
        self.start_btn.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold;")
        
        self.pause_btn = QPushButton("暂停")
        self.pause_btn.clicked.connect(self.pause_sending)
        self.pause_btn.setEnabled(False)
        
        self.stop_btn = QPushButton("停止")
        self.stop_btn.clicked.connect(self.stop_sending)
        self.stop_btn.setEnabled(False)
        
        control_layout.addWidget(self.start_btn)
        control_layout.addWidget(self.pause_btn)
        control_layout.addWidget(self.stop_btn)
        
        control_group.setLayout(control_layout)
        layout.addWidget(control_group)
        
        # 企业微信状态
        wework_group = QGroupBox("企业微信状态")
        wework_layout = QVBoxLayout()
        
        self.wework_status_label = QLabel("状态: 未检测")
        self.wework_status_label.setStyleSheet("color: orange;")
        
        self.check_wework_btn = QPushButton("检测企业微信")
        self.check_wework_btn.clicked.connect(self.check_wework_status)
        
        wework_layout.addWidget(self.wework_status_label)
        wework_layout.addWidget(self.check_wework_btn)
        
        wework_group.setLayout(wework_layout)
        layout.addWidget(wework_group)
        
        layout.addStretch()
        panel.setLayout(layout)
        return panel
    
    def create_config_tab(self):
        """创建配置标签页"""
        tab = QWidget()
        layout = QVBoxLayout()
        
        # 发送设置
        send_group = QGroupBox("发送设置")
        send_layout = QVBoxLayout()
        
        # 发送速度
        speed_layout = QHBoxLayout()
        speed_layout.addWidget(QLabel("发送速度 (消息/分钟):"))
        self.speed_spinbox = QSpinBox()
        self.speed_spinbox.setRange(1, 120)
        self.speed_spinbox.setValue(30)
        speed_layout.addWidget(self.speed_spinbox)
        speed_layout.addStretch()
        send_layout.addLayout(speed_layout)
        
        # 重试设置
        retry_layout = QHBoxLayout()
        retry_layout.addWidget(QLabel("失败重试次数:"))
        self.retry_spinbox = QSpinBox()
        self.retry_spinbox.setRange(0, 10)
        self.retry_spinbox.setValue(3)
        retry_layout.addWidget(self.retry_spinbox)
        retry_layout.addStretch()
        send_layout.addLayout(retry_layout)
        
        # 重试延迟
        retry_delay_layout = QHBoxLayout()
        retry_delay_layout.addWidget(QLabel("重试延迟 (秒):"))
        self.retry_delay_spinbox = QDoubleSpinBox()
        self.retry_delay_spinbox.setRange(0.1, 10.0)
        self.retry_delay_spinbox.setValue(2.0)
        retry_delay_layout.addWidget(self.retry_delay_spinbox)
        retry_delay_layout.addStretch()
        send_layout.addLayout(retry_delay_layout)
        
        # 搜索等待时间
        search_wait_layout = QHBoxLayout()
        search_wait_layout.addWidget(QLabel("搜索等待时间 (秒):"))
        self.search_wait_spinbox = QDoubleSpinBox()
        self.search_wait_spinbox.setRange(0.1, 5.0)
        self.search_wait_spinbox.setValue(0.3)
        search_wait_layout.addWidget(self.search_wait_spinbox)
        search_wait_layout.addStretch()
        send_layout.addLayout(search_wait_layout)
        
        # 发送等待时间
        send_wait_layout = QHBoxLayout()
        send_wait_layout.addWidget(QLabel("发送等待时间 (秒):"))
        self.send_wait_spinbox = QDoubleSpinBox()
        self.send_wait_spinbox.setRange(0.1, 5.0)
        self.send_wait_spinbox.setValue(0.5)
        send_wait_layout.addWidget(self.send_wait_spinbox)
        send_wait_layout.addStretch()
        send_layout.addLayout(send_wait_layout)
        
        send_group.setLayout(send_layout)
        layout.addWidget(send_group)
        
        # 失败处理
        failure_group = QGroupBox("失败处理")
        failure_layout = QVBoxLayout()
        
        # 失败策略
        failure_policy_layout = QHBoxLayout()
        failure_policy_layout.addWidget(QLabel("失败处理策略:"))
        self.failure_policy_combo = QComboBox()
        self.failure_policy_combo.addItems(["重试", "跳过"])
        failure_policy_layout.addWidget(self.failure_policy_combo)
        failure_policy_layout.addStretch()
        failure_layout.addLayout(failure_policy_layout)
        
        # 出错时继续
        self.continue_on_error_checkbox = QCheckBox("出错时继续执行")
        self.continue_on_error_checkbox.setChecked(True)
        failure_layout.addWidget(self.continue_on_error_checkbox)
        
        # 提醒方式
        alert_layout = QHBoxLayout()
        alert_layout.addWidget(QLabel("失败提醒方式:"))
        self.alert_method_combo = QComboBox()
        self.alert_method_combo.addItems(["日志记录", "弹窗提醒", "声音提醒"])
        alert_layout.addWidget(self.alert_method_combo)
        alert_layout.addStretch()
        failure_layout.addLayout(alert_layout)
        
        failure_group.setLayout(failure_layout)
        layout.addWidget(failure_group)
        
        # 企业微信设置
        wework_group = QGroupBox("企业微信设置")
        wework_layout = QVBoxLayout()
        
        # 窗口标题
        window_title_layout = QHBoxLayout()
        window_title_layout.addWidget(QLabel("窗口标题:"))
        self.window_title_edit = QLineEdit("企业微信")
        window_title_layout.addWidget(self.window_title_edit)
        window_title_layout.addStretch()
        wework_layout.addLayout(window_title_layout)
        
        # 搜索快捷键
        search_hotkey_layout = QHBoxLayout()
        search_hotkey_layout.addWidget(QLabel("搜索快捷键:"))
        self.search_hotkey_combo = QComboBox()
        self.search_hotkey_combo.addItems(["Ctrl+F", "Ctrl+K"])
        search_hotkey_layout.addWidget(self.search_hotkey_combo)
        search_hotkey_layout.addStretch()
        wework_layout.addLayout(search_hotkey_layout)
        
        wework_group.setLayout(wework_layout)
        layout.addWidget(wework_group)
        
        # 保存按钮
        save_btn = QPushButton("保存配置")
        save_btn.clicked.connect(self.save_config)
        save_btn.setStyleSheet("background-color: #2196F3; color: white; font-weight: bold;")
        layout.addWidget(save_btn)
        
        layout.addStretch()
        tab.setLayout(layout)
        return tab
    
    def create_monitor_tab(self):
        """创建监控标签页"""
        tab = QWidget()
        layout = QVBoxLayout()
        
        # 进度条
        progress_group = QGroupBox("执行进度")
        progress_layout = QVBoxLayout()
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(True)
        progress_layout.addWidget(self.progress_bar)
        
        self.progress_label = QLabel("进度: 0% (0/0)")
        progress_layout.addWidget(self.progress_label)
        
        progress_group.setLayout(progress_layout)
        layout.addWidget(progress_group)
        
        # 当前任务
        current_group = QGroupBox("当前任务")
        current_layout = QVBoxLayout()
        
        self.current_task_label = QLabel("当前任务: 无")
        self.current_customer_label = QLabel("当前客户: 无")
        self.current_status_label = QLabel("状态: 待机")
        
        current_layout.addWidget(self.current_task_label)
        current_layout.addWidget(self.current_customer_label)
        current_layout.addWidget(self.current_status_label)
        
        current_group.setLayout(current_layout)
        layout.addWidget(current_group)
        
        # 任务队列
        queue_group = QGroupBox("任务队列")
        queue_layout = QVBoxLayout()
        
        self.task_table = QTableWidget()
        self.task_table.setColumnCount(5)
        self.task_table.setHorizontalHeaderLabels(["任务ID", "客户名称", "状态", "重试次数", "结果"])
        self.task_table.horizontalHeader().setStretchLastSection(True)
        
        queue_layout.addWidget(self.task_table)
        queue_group.setLayout(queue_layout)
        layout.addWidget(queue_group)
        
        tab.setLayout(layout)
        return tab
    
    def create_log_tab(self):
        """创建日志标签页"""
        tab = QWidget()
        layout = QVBoxLayout()
        
        # 日志显示
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QFont("Consolas", 9))
        
        # 日志控制
        log_control_layout = QHBoxLayout()
        
        self.clear_log_btn = QPushButton("清空日志")
        self.clear_log_btn.clicked.connect(self.clear_log)
        
        self.export_log_btn = QPushButton("导出日志")
        self.export_log_btn.clicked.connect(self.export_log)
        
        log_control_layout.addWidget(self.clear_log_btn)
        log_control_layout.addWidget(self.export_log_btn)
        log_control_layout.addStretch()
        
        layout.addWidget(self.log_text)
        layout.addLayout(log_control_layout)
        
        tab.setLayout(layout)
        return tab
    
    def browse_file(self):
        """浏览文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择Excel文件", "", "Excel文件 (*.xlsx *.xls)"
        )
        if file_path:
            self.file_path_edit.setText(file_path)
            self.current_file_path = file_path
    
    def load_excel_data(self):
        """加载Excel数据"""
        try:
            if not self.current_file_path:
                QMessageBox.warning(self, "警告", "请先选择Excel文件")
                return
            
            self.excel_reader = ExcelDataReader(self.current_file_path)
            if not self.excel_reader.read_data():
                QMessageBox.critical(self, "错误", "Excel文件读取失败")
                return
            
            # 获取客户数据
            detected_columns = self.excel_reader.detect_columns()
            self.customer_data = self.excel_reader.get_customer_data(
                start_row=0, 
                detected_columns=detected_columns
            )
            
            # 验证数据
            validation_errors = self.excel_reader.validate_customer_data(self.customer_data)
            if validation_errors:
                error_msg = "数据验证失败:\n" + "\n".join(validation_errors[:10])
                if len(validation_errors) > 10:
                    error_msg += f"\n... 还有 {len(validation_errors) - 10} 个错误"
                QMessageBox.warning(self, "数据验证", error_msg)
                return
            
            # 更新统计信息
            self.update_data_statistics()
            
            QMessageBox.information(self, "成功", f"成功加载 {len(self.customer_data)} 条客户数据")
            self.log_message(f"成功加载 {len(self.customer_data)} 条客户数据")
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载数据失败: {str(e)}")
            self.log_message(f"加载数据失败: {str(e)}", "error")
    
    def check_wework_status(self):
        """检查企业微信状态"""
        try:
            is_running = WeWorkWindowDetector.is_wework_running()
            if is_running:
                self.wework_status_label.setText("状态: 运行中")
                self.wework_status_label.setStyleSheet("color: green;")
                self.log_message("企业微信检测正常")
            else:
                self.wework_status_label.setText("状态: 未运行")
                self.wework_status_label.setStyleSheet("color: red;")
                self.log_message("企业微信未运行，请先启动企业微信", "warning")
            
        except Exception as e:
            self.wework_status_label.setText("状态: 检测失败")
            self.wework_status_label.setStyleSheet("color: red;")
            self.log_message(f"企业微信检测失败: {str(e)}", "error")
    
    def start_sending(self):
        """开始发送"""
        try:
            if not self.customer_data:
                QMessageBox.warning(self, "警告", "请先加载客户数据")
                return
            
            if not WeWorkWindowDetector.is_wework_running():
                QMessageBox.warning(self, "警告", "企业微信未运行，请先启动企业微信")
                return
            
            # 获取配置
            config = self.get_current_config()
            
            # 初始化WeWorkController
            self.wework_controller = WeWorkController(config)
            
            # 创建工作线程
            self.task_worker = TaskWorker(self.task_executor)
            
            # 连接信号
            self.task_worker.progress_updated.connect(self.update_progress)
            self.task_worker.task_started.connect(self.on_task_started)
            self.task_worker.task_completed.connect(self.on_task_completed)
            self.task_worker.task_failed.connect(self.on_task_failed)
            self.task_worker.execution_finished.connect(self.on_execution_finished)
            
            # 启动工作线程
            self.worker_thread = QThread()
            self.task_worker.moveToThread(self.worker_thread)
            self.worker_thread.started.connect(lambda: self.task_worker.start_execution(self.customer_data, config))
            self.worker_thread.start()
            
            # 更新UI状态
            self.start_btn.setEnabled(False)
            self.pause_btn.setEnabled(True)
            self.stop_btn.setEnabled(True)
            
            self.log_message("开始发送消息...")
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"启动发送失败: {str(e)}")
            self.log_message(f"启动发送失败: {str(e)}", "error")
    
    def pause_sending(self):
        """暂停发送"""
        try:
            self.task_executor.pause_execution()
            self.pause_btn.setText("继续")
            self.pause_btn.clicked.disconnect()
            self.pause_btn.clicked.connect(self.resume_sending)
            self.log_message("发送已暂停")
        except Exception as e:
            self.log_message(f"暂停失败: {str(e)}", "error")
    
    def resume_sending(self):
        """恢复发送"""
        try:
            self.task_executor.resume_execution()
            self.pause_btn.setText("暂停")
            self.pause_btn.clicked.disconnect()
            self.pause_btn.clicked.connect(self.pause_sending)
            self.log_message("发送已恢复")
        except Exception as e:
            self.log_message(f"恢复失败: {str(e)}", "error")
    
    def stop_sending(self):
        """停止发送"""
        try:
            reply = QMessageBox.question(self, "确认", "确定要停止发送吗？")
            if reply != QMessageBox.Yes:
                return
            
            self.task_executor.stop_execution()
            
            if self.worker_thread:
                self.worker_thread.quit()
                self.worker_thread.wait()
            
            # 更新UI状态
            self.start_btn.setEnabled(True)
            self.pause_btn.setEnabled(False)
            self.stop_btn.setEnabled(False)
            
            self.log_message("发送已停止")
            
        except Exception as e:
            self.log_message(f"停止失败: {str(e)}", "error")
    
    def update_progress(self, progress_info: dict):
        """更新进度"""
        try:
            total = progress_info.get('total_tasks', 0)
            completed = progress_info.get('completed_tasks', 0)
            failed = progress_info.get('failed_tasks', 0)
            percentage = progress_info.get('progress_percentage', 0)
            
            self.progress_bar.setValue(int(percentage))
            self.progress_label.setText(f"进度: {percentage:.1f}% ({completed + failed}/{total})")
            
            # 更新统计信息
            self.success_count_label.setText(f"发送成功: {completed}")
            self.failure_count_label.setText(f"发送失败: {failed}")
            
        except Exception as e:
            self.logger.error(f"更新进度失败: {e}")
    
    def on_task_started(self, task_info: dict):
        """任务开始"""
        self.current_task_label.setText(f"当前任务: {task_info['task_id']}")
        self.current_customer_label.setText(f"当前客户: {task_info['customer_name']}")
        self.current_status_label.setText("状态: 发送中")
        self.log_message(f"开始发送给: {task_info['customer_name']}")
    
    def on_task_completed(self, task_info: dict):
        """任务完成"""
        self.log_message(f"发送完成: {task_info['customer_name']} - {'成功' if task_info['success'] else '失败'}")
        if not task_info['success']:
            self.log_message(f"失败原因: {task_info['message']}", "warning")
    
    def on_task_failed(self, task_info: dict):
        """任务失败"""
        retry_info = f" (将重试，第{task_info['retry_count']}次)" if task_info['will_retry'] else " (不再重试)"
        self.log_message(f"发送失败: {task_info['customer_name']} - {task_info['error_message']}{retry_info}", "warning")
    
    def on_execution_finished(self, stats: dict):
        """执行完成"""
        self.log_message("消息发送任务完成")
        self.log_message(f"统计信息: {stats}")
        
        # 更新UI状态
        self.start_btn.setEnabled(True)
        self.pause_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)
        
        self.current_status_label.setText("状态: 完成")
        
        # 显示完成消息
        if 'error' in stats:
            QMessageBox.critical(self, "错误", f"任务执行失败: {stats['error']}")
        else:
            success_rate = stats.get('success_rate', 0)
            QMessageBox.information(self, "完成", f"消息发送完成！成功率: {success_rate:.1f}%")
    
    def update_data_statistics(self):
        """更新数据统计"""
        if self.excel_reader:
            stats = self.excel_reader.get_statistics()
            self.total_customers_label.setText(f"总客户数: {stats.get('total_rows', 0)}")
            self.loaded_customers_label.setText(f"已加载: {len(self.customer_data)}")
    
    def update_status(self):
        """更新状态"""
        # 这里可以添加定时更新状态的逻辑
        pass
    
    def log_message(self, message: str, level: str = "info"):
        """记录日志消息"""
        timestamp = pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")
        level_str = {"info": "INFO", "warning": "WARN", "error": "ERROR"}.get(level, "INFO")
        log_entry = f"[{timestamp}] {level_str}: {message}"
        
        self.log_text.append(log_entry)
        
        # 自动滚动到底部
        scrollbar = self.log_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def clear_log(self):
        """清空日志"""
        self.log_text.clear()
    
    def export_log(self):
        """导出日志"""
        try:
            file_path, _ = QFileDialog.getSaveFileName(
                self, "导出日志", "", "文本文件 (*.txt)"
            )
            if file_path:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(self.log_text.toPlainText())
                QMessageBox.information(self, "成功", "日志导出成功")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"日志导出失败: {str(e)}")
    
    def get_current_config(self) -> dict:
        """获取当前配置"""
        return {
            'messages_per_minute': self.speed_spinbox.value(),
            'max_retries': self.retry_spinbox.value(),
            'retry_delay': self.retry_delay_spinbox.value(),
            'search_pause': self.search_wait_spinbox.value(),
            'send_pause': self.send_wait_spinbox.value(),
            'on_failure': 'retry' if self.failure_policy_combo.currentText() == '重试' else 'skip',
            'continue_on_error': self.continue_on_error_checkbox.isChecked(),
            'alert_method': self.alert_method_combo.currentText(),
            'window_title': self.window_title_edit.text(),
            'search_hotkey': 'ctrl+f' if self.search_hotkey_combo.currentText() == 'Ctrl+F' else 'ctrl+k'
        }
    
    def save_config(self):
        """保存配置"""
        try:
            config = self.get_current_config()
            
            # 保存到配置文件
            settings = {
                'Basic': {
                    'excel_file': self.current_file_path,
                    'log_level': 'INFO'
                },
                'SendSettings': {
                    'messages_per_minute': str(config['messages_per_minute']),
                    'retry_count': str(config['max_retries']),
                    'retry_delay': str(config['retry_delay']),
                    'search_pause': str(config['search_pause']),
                    'send_pause': str(config['send_pause'])
                },
                'FailureHandling': {
                    'on_failure': config['on_failure'],
                    'alert_method': config['alert_method'].lower(),
                    'continue_on_error': str(config['continue_on_error']).lower()
                },
                'WeWork': {
                    'window_title': config['window_title'],
                    'search_hotkey': config['search_hotkey']
                }
            }
            
            self.config.update_settings(settings)
            QMessageBox.information(self, "成功", "配置保存成功")
            self.log_message("配置已保存")
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"配置保存失败: {str(e)}")
            self.log_message(f"配置保存失败: {str(e)}", "error")
    
    def load_config(self):
        """加载配置"""
        try:
            # 发送设置
            self.speed_spinbox.setValue(self.config.getint('SendSettings', 'messages_per_minute', 30))
            self.retry_spinbox.setValue(self.config.getint('SendSettings', 'retry_count', 3))
            self.retry_delay_spinbox.setValue(self.config.getfloat('SendSettings', 'retry_delay', 2.0))
            self.search_wait_spinbox.setValue(self.config.getfloat('SendSettings', 'search_pause', 0.3))
            self.send_wait_spinbox.setValue(self.config.getfloat('SendSettings', 'send_pause', 0.5))
            
            # 失败处理
            failure_policy = self.config.get('FailureHandling', 'on_failure', 'retry')
            self.failure_policy_combo.setCurrentText('重试' if failure_policy == 'retry' else '跳过')
            
            continue_on_error = self.config.getboolean('FailureHandling', 'continue_on_error', True)
            self.continue_on_error_checkbox.setChecked(continue_on_error)
            
            alert_method = self.config.get('FailureHandling', 'alert_method', 'log')
            alert_method_map = {'log': '日志记录', 'popup': '弹窗提醒', 'sound': '声音提醒'}
            self.alert_method_combo.setCurrentText(alert_method_map.get(alert_method, '日志记录'))
            
            # 企业微信设置
            window_title = self.config.get('WeWork', 'window_title', '企业微信')
            self.window_title_edit.setText(window_title)
            
            search_hotkey = self.config.get('WeWork', 'search_hotkey', 'ctrl+f')
            self.search_hotkey_combo.setCurrentText('Ctrl+F' if search_hotkey == 'ctrl+f' else 'Ctrl+K')
            
            # Excel文件路径
            excel_file = self.config.get('Basic', 'excel_file', '')
            if excel_file and os.path.exists(excel_file):
                self.file_path_edit.setText(excel_file)
                self.current_file_path = excel_file
            
            self.log_message("配置加载完成")
            
        except Exception as e:
            self.log_message(f"配置加载失败: {str(e)}", "error")