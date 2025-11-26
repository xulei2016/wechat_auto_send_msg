# 主窗口界面 - 使用Tkinter替代PyQt5

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import tkinter.font as tkfont
import os
import sys
import pandas as pd
from datetime import datetime
import threading
import time
from PIL import Image, ImageTk

from src.utils.config import Config
from src.utils.logger import get_logger
from src.modules.excel_reader import ExcelDataReader
from src.modules.wework_controller import WeWorkController, WeWorkWindowDetector
from src.modules.task_engine import TaskExecutor, MessageTask, MessagePriority, TaskStatus
from src.utils.wework_webhook import send_text as send_wework_text
from src.utils.hotkeys import HotkeyManager
from src.utils.wework_webhook import send_text

class TaskWorker:
    """任务工作线程"""
    
    def __init__(self, task_executor: TaskExecutor, controller: WeWorkController = None, excel_reader: ExcelDataReader = None):
        self.task_executor = task_executor
        self.controller = controller
        self.excel_reader = excel_reader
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
                    try:
                        self.task_executor.stop_execution()
                    except Exception:
                        pass
                    break
                time.sleep(1)
            
            # 获取最终结果
            stats = self.task_executor.get_statistics()
            return stats
            
        except Exception as e:
            self.logger.error(f"任务执行异常: {e}")
            return {'error': str(e)}
    
    def _send_message(self, task: MessageTask) -> tuple[bool, str]:
        """发送消息"""
        try:
            if self.controller:
                return self.controller.send_message_to_customer(task.customer_name, task.message_content)
            return False, "未初始化控制器"
        except Exception as e:
            return False, str(e)
    
    def _on_task_start(self, task: MessageTask):
        """任务开始回调"""
        pass
    
    def _on_task_complete(self, task: MessageTask, success: bool, message: str):
        try:
            remark = '成功' if success else (message or '')
            task.result_data['remark'] = remark
            if self.excel_reader:
                self.excel_reader.update_status(task.row_index, '成功' if success else '失败', remark)
        except Exception:
            pass
    
    def _on_task_fail(self, task: MessageTask, error_message: str, will_retry: bool):
        try:
            remark = error_message or ('将重试' if will_retry else '失败')
            task.result_data['remark'] = remark
            if self.excel_reader:
                status = '重试' if will_retry else '失败'
                self.excel_reader.update_status(task.row_index, status, remark)
        except Exception:
            pass
    
    def _on_progress_update(self, progress_info: dict):
        """进度更新回调"""
        pass

class MainWindow:
    """主窗口类"""
    
    def __init__(self):
        self.config = Config()
        self.logger = get_logger(__name__)
        
        # 初始化组件
        self.excel_reader = None
        self.wework_controller = None
        self.task_executor = TaskExecutor()
        self.task_worker = None
        
        # 当前数据
        self.customer_data = []
        self.current_file_path = ""
        self.is_running = False
        
        # 创建主窗口
        self.root = tk.Tk()
        self.root.title("企业微信消息发送器 v1.2.4")
        self.root.geometry("1000x700")
        
        # 创建界面
        self.create_widgets()
        self.load_config()
        
        # 定时更新
        self.update_timer()
    
    def create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置grid权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
        # 左侧控制面板
        self.create_control_panel(main_frame)
        
        # 右侧标签页
        self.create_notebook(main_frame)
        
        # 状态栏
        self.create_status_bar()
        
        self.logger.info("主界面初始化完成")
    
    def create_control_panel(self, parent):
        """创建控制面板"""
        # 控制面板框架
        control_frame = ttk.LabelFrame(parent, text="控制面板", padding="10")
        control_frame.grid(row=0, column=0, rowspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 10))
        
        # 文件选择
        file_frame = ttk.LabelFrame(control_frame, text="Excel文件", padding="5")
        file_frame.pack(fill=tk.X, pady=(0, 10))

        topbar = ttk.Frame(file_frame)
        topbar.pack(fill=tk.X)
        link_font = tkfont.Font(family="Segoe UI", size=9, underline=False)
        self.template_link = ttk.Label(topbar, text="下载模版", foreground="#1890FF")
        self.template_link.pack(side=tk.RIGHT)
        self.template_link.bind("<Button-1>", lambda e: self.download_template())
        self.template_link.bind("<Enter>", lambda e: link_font.configure(underline=True))
        self.template_link.bind("<Leave>", lambda e: link_font.configure(underline=False))
        try:
            self.template_link.configure(cursor="hand2", font=link_font)
        except Exception:
            pass
        
        self.file_path_var = tk.StringVar()
        self.file_entry = ttk.Entry(file_frame, textvariable=self.file_path_var, width=30)
        self.file_entry.pack(fill=tk.X, pady=(0, 5))
        
        file_btn_frame = ttk.Frame(file_frame)
        file_btn_frame.pack(fill=tk.X)
        
        ttk.Button(file_btn_frame, text="浏览...", command=self.browse_file).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(file_btn_frame, text="加载数据", command=self.load_excel_data).pack(side=tk.LEFT)
        
        # 数据统计
        stats_frame = ttk.LabelFrame(control_frame, text="数据统计", padding="5")
        stats_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.total_customers_var = tk.StringVar(value="总客户数: 0")
        self.loaded_customers_var = tk.StringVar(value="已加载: 0")
        self.success_count_var = tk.StringVar(value="发送成功: 0")
        self.failure_count_var = tk.StringVar(value="发送失败: 0")
        
        ttk.Label(stats_frame, textvariable=self.total_customers_var).pack(anchor=tk.W)
        ttk.Label(stats_frame, textvariable=self.loaded_customers_var).pack(anchor=tk.W)
        ttk.Label(stats_frame, textvariable=self.success_count_var).pack(anchor=tk.W)
        ttk.Label(stats_frame, textvariable=self.failure_count_var).pack(anchor=tk.W)
        
        # 控制按钮
        control_btn_frame = ttk.LabelFrame(control_frame, text="执行控制", padding="5")
        control_btn_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.start_btn = ttk.Button(control_btn_frame, text="开始发送", command=self.start_sending, style="Accent.TButton")
        self.start_btn.pack(fill=tk.X, pady=(0, 5))
        
        self.pause_btn = ttk.Button(control_btn_frame, text="暂停", command=self.pause_sending, state=tk.DISABLED)
        self.pause_btn.pack(fill=tk.X, pady=(0, 5))
        
        self.stop_btn = ttk.Button(control_btn_frame, text="停止", command=self.stop_sending, state=tk.DISABLED)
        self.stop_btn.pack(fill=tk.X)
        
        # 企业微信状态
        wework_frame = ttk.LabelFrame(control_frame, text="企业微信状态", padding="5")
        wework_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.wework_status_var = tk.StringVar(value="状态: 未检测")
        self.wework_status_label = ttk.Label(wework_frame, textvariable=self.wework_status_var, foreground="orange")
        self.wework_status_label.pack(anchor=tk.W, pady=(0, 5))
        
        ttk.Button(wework_frame, text="检测企业微信", command=self.check_wework_status).pack(fill=tk.X)
    
    def create_notebook(self, parent):
        """创建标签页"""
        # 创建Notebook
        self.notebook = ttk.Notebook(parent)
        self.notebook.grid(row=0, column=1, rowspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        # 参数配置标签页
        self.config_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.config_frame, text="参数配置")
        self.create_config_tab()
        
        # 任务监控标签页
        self.monitor_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.monitor_frame, text="任务监控")
        self.create_monitor_tab()
        
        # 执行日志标签页
        self.log_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.log_frame, text="执行日志")
        self.create_log_tab()

        # 设置标签页
        self.settings_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.settings_frame, text="设置")
        self.create_settings_tab()

        # 准备话术页面（设置页之后）
        self.pre_speech_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.pre_speech_frame, text="准备话术")
        self.create_pre_speech_tab()

        # 软件说明标签页
        self.docs_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.docs_frame, text="软件说明")
        self.create_docs_tab()

    def resource_path(self, *parts):
        base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        return os.path.join(base, *parts)
    
    def create_config_tab(self):
        """创建配置标签页"""
        # 发送设置
        send_frame = ttk.LabelFrame(self.config_frame, text="发送设置", padding="10")
        send_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 重试次数
        ttk.Label(send_frame, text="失败重试次数:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.retry_spinbox = ttk.Spinbox(send_frame, from_=0, to=10, width=10)
        self.retry_spinbox.set(3)
        self.retry_spinbox.grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)
        
        # 重试延迟
        ttk.Label(send_frame, text="重试延迟 (秒):").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.retry_delay_spinbox = ttk.Spinbox(send_frame, from_=0.1, to=10.0, increment=0.1, width=10)
        self.retry_delay_spinbox.set(2.0)
        self.retry_delay_spinbox.grid(row=1, column=1, sticky=tk.W, padx=5, pady=2)
        
        # 搜索等待时间
        ttk.Label(send_frame, text="搜索等待时间 (秒):").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.search_wait_spinbox = ttk.Spinbox(send_frame, from_=0.1, to=5.0, increment=0.1, width=10)
        self.search_wait_spinbox.set(0.8)
        self.search_wait_spinbox.grid(row=2, column=1, sticky=tk.W, padx=5, pady=2)
        
        # 发送等待时间
        ttk.Label(send_frame, text="发送等待时间 (秒):").grid(row=3, column=0, sticky=tk.W, pady=2)
        self.send_wait_spinbox = ttk.Spinbox(send_frame, from_=0.1, to=5.0, increment=0.1, width=10)
        self.send_wait_spinbox.set(0.5)
        self.send_wait_spinbox.grid(row=3, column=1, sticky=tk.W, padx=5, pady=2)
        ttk.Label(send_frame, text="企业微信操作间隔 (秒):").grid(row=4, column=0, sticky=tk.W, pady=2)
        self.op_interval_spinbox = ttk.Spinbox(send_frame, from_=0.0, to=1.0, increment=0.01, width=10)
        self.op_interval_spinbox.set(0.1)
        self.op_interval_spinbox.grid(row=4, column=1, sticky=tk.W, padx=5, pady=2)
        ttk.Label(send_frame, text="文字输入间隔 (秒/字符):").grid(row=5, column=0, sticky=tk.W, pady=2)
        self.typing_interval_spinbox = ttk.Spinbox(send_frame, from_=0.0, to=0.2, increment=0.01, width=10)
        self.typing_interval_spinbox.set(0.02)
        self.typing_interval_spinbox.grid(row=5, column=1, sticky=tk.W, padx=5, pady=2)
        
        # 失败处理
        failure_frame = ttk.LabelFrame(self.config_frame, text="失败处理", padding="10")
        failure_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 失败策略
        ttk.Label(failure_frame, text="失败处理策略:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.failure_policy_combo = ttk.Combobox(failure_frame, values=["重试", "跳过"], width=15, state="readonly")
        self.failure_policy_combo.set("重试")
        self.failure_policy_combo.grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)
        
        # 出错时继续
        self.continue_on_error_var = tk.BooleanVar(value=True)
        self.continue_on_error_check = ttk.Checkbutton(failure_frame, text="出错时继续执行", variable=self.continue_on_error_var)
        self.continue_on_error_check.grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=2)
        
        # 提醒方式
        ttk.Label(failure_frame, text="失败提醒方式:").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.alert_method_combo = ttk.Combobox(failure_frame, values=["日志记录", "弹窗提醒", "声音提醒"], width=15, state="readonly")
        self.alert_method_combo.set("日志记录")
        self.alert_method_combo.grid(row=2, column=1, sticky=tk.W, padx=5, pady=2)
        
        # 企业微信设置
        wework_frame = ttk.LabelFrame(self.config_frame, text="企业微信设置", padding="10")
        wework_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 窗口标题
        ttk.Label(wework_frame, text="窗口标题:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.window_title_entry = ttk.Entry(wework_frame, width=20)
        self.window_title_entry.insert(0, "企业微信")
        self.window_title_entry.grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)
        
        # 搜索快捷键
        ttk.Label(wework_frame, text="搜索快捷键:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.search_hotkey_combo = ttk.Combobox(wework_frame, values=["Ctrl+F", "Ctrl+K"], width=15, state="readonly")
        self.search_hotkey_combo.set("Ctrl+F")
        self.search_hotkey_combo.grid(row=1, column=1, sticky=tk.W, padx=5, pady=2)
        
        # 保存按钮
        save_btn = ttk.Button(self.config_frame, text="保存配置", command=self.save_config, style="Accent.TButton")
        try:
            save_btn.configure(width=30)
        except Exception:
            pass
        save_btn.pack(pady=20)

        # 通知设置迁移至设置页
    
    def create_monitor_tab(self):
        """创建监控标签页"""
        # 进度条
        progress_frame = ttk.LabelFrame(self.monitor_frame, text="执行进度", padding="10")
        progress_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=(0, 5))
        
        self.progress_label_var = tk.StringVar(value="进度: 0% (0/0)")
        ttk.Label(progress_frame, textvariable=self.progress_label_var).pack()
        
        # 当前任务
        current_frame = ttk.LabelFrame(self.monitor_frame, text="当前任务", padding="10")
        current_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.current_task_var = tk.StringVar(value="当前任务: 无")
        self.current_customer_var = tk.StringVar(value="当前客户: 无")
        self.current_status_var = tk.StringVar(value="状态: 待机")
        
        ttk.Label(current_frame, textvariable=self.current_task_var).pack(anchor=tk.W)
        ttk.Label(current_frame, textvariable=self.current_customer_var).pack(anchor=tk.W)
        ttk.Label(current_frame, textvariable=self.current_status_var).pack(anchor=tk.W)
        
        # 任务队列
        queue_frame = ttk.LabelFrame(self.monitor_frame, text="任务队列", padding="10")
        queue_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建Treeview显示任务列表
        columns = ("任务ID", "客户名称", "状态", "重试次数", "备注")
        self.task_tree = ttk.Treeview(queue_frame, columns=columns, show="headings", height=10)
        
        # 定义列
        for col in columns:
            self.task_tree.heading(col, text=col)
            self.task_tree.column(col, width=100)
        
        self.task_tree.column("客户名称", width=150)
        self.task_tree.column("备注", width=200)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(queue_frame, orient=tk.VERTICAL, command=self.task_tree.yview)
        self.task_tree.configure(yscrollcommand=scrollbar.set)
        
        self.task_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def create_log_tab(self):
        """创建日志标签页"""
        # 日志显示
        log_display_frame = ttk.LabelFrame(self.log_frame, text="日志显示", padding="10")
        log_display_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_text = scrolledtext.ScrolledText(log_display_frame, width=80, height=20, font=("Consolas", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # 日志控制
        log_control_frame = ttk.Frame(self.log_frame)
        log_control_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(log_control_frame, text="清空日志", command=self.clear_log).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(log_control_frame, text="导出日志", command=self.export_log).pack(side=tk.LEFT)

    def create_docs_tab(self):
        top_frame = ttk.LabelFrame(self.docs_frame, text="版本说明", padding="10")
        top_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        bottom_frame = ttk.LabelFrame(self.docs_frame, text="软件操作说明", padding="10")
        bottom_frame.pack(fill=tk.BOTH, expand=True)

        self.version_text = scrolledtext.ScrolledText(top_frame, width=80, height=15, font=("Consolas", 10))
        self.version_text.pack(fill=tk.BOTH, expand=True)
        self.manual_text = scrolledtext.ScrolledText(bottom_frame, width=80, height=15, font=("Consolas", 10))
        self.manual_text.pack(fill=tk.BOTH, expand=True)

        btn_bar = ttk.Frame(self.docs_frame)
        btn_bar.pack(fill=tk.X, pady=(10, 0))
        ttk.Button(btn_bar, text="刷新说明", command=self.refresh_docs).pack(side=tk.LEFT)

        self.refresh_docs()

    def refresh_docs(self):
        try:
            version_path = self.resource_path('docs', 'version_notes.md')
            manual_path = self.resource_path('docs', 'software_manual.md')
            version_content = ""
            manual_content = ""
            if os.path.exists(version_path):
                with open(version_path, 'r', encoding='utf-8') as f:
                    version_content = f.read()
            else:
                version_content = "未找到版本说明文件"
            if os.path.exists(manual_path):
                with open(manual_path, 'r', encoding='utf-8') as f:
                    manual_content = f.read()
            else:
                manual_content = "未找到软件操作说明文件"
            self.version_text.configure(state=tk.NORMAL)
            self.version_text.delete(1.0, tk.END)
            self.version_text.insert(tk.END, version_content)
            self.version_text.configure(state=tk.DISABLED)
            self.manual_text.configure(state=tk.NORMAL)
            self.manual_text.delete(1.0, tk.END)
            self.manual_text.insert(tk.END, manual_content)
            self.manual_text.configure(state=tk.DISABLED)
        except Exception:
            pass
    
    def create_status_bar(self):
        """创建状态栏"""
        self.status_bar = ttk.Frame(self.root, relief=tk.SUNKEN)
        self.status_bar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        self.status_var = tk.StringVar(value="就绪")
        self.status_label = ttk.Label(self.status_bar, textvariable=self.status_var)
        self.status_label.pack(side=tk.LEFT, padx=5, pady=2)
        self.author_label = ttk.Label(self.status_bar, text="© 2025 LayHsu | 保留所有权利", foreground="blue")
        self.author_label.pack(side=tk.RIGHT, padx=5, pady=2)
        try:
            self.author_label.configure(cursor="hand2")
        except Exception:
            pass
        self.author_label.bind("<Button-1>", lambda e: self.show_author_qr())
    
    def browse_file(self):
        """浏览文件"""
        file_path = filedialog.askopenfilename(
            title="选择Excel文件",
            filetypes=[("Excel文件", "*.xlsx *.xls"), ("所有文件", "*.*")]
        )
        if file_path:
            self.file_path_var.set(file_path)
            self.current_file_path = file_path
    
    def load_excel_data(self):
        """加载Excel数据"""
        try:
            if not self.current_file_path:
                messagebox.showwarning("警告", "请先选择Excel文件")
                return
            
            self.excel_reader = ExcelDataReader(self.current_file_path)
            if not self.excel_reader.read_data():
                messagebox.showerror("错误", "Excel文件读取失败")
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
                messagebox.showwarning("数据验证", error_msg)
                return
            
            # 更新统计信息
            self.update_data_statistics()
            
            messagebox.showinfo("成功", f"成功加载 {len(self.customer_data)} 条客户数据")
            self.log_message(f"成功加载 {len(self.customer_data)} 条客户数据")
            
        except Exception as e:
            messagebox.showerror("错误", f"加载数据失败: {str(e)}")
            self.log_message(f"加载数据失败: {str(e)}", "error")
    
    def check_wework_status(self):
        """检查企业微信状态"""
        try:
            is_running = WeWorkWindowDetector.is_wework_running()
            if is_running:
                self.wework_status_var.set("状态: 运行中")
                self.wework_status_label.config(foreground="green")
                self.log_message("企业微信检测正常")
            else:
                self.wework_status_var.set("状态: 未运行")
                self.wework_status_label.config(foreground="red")
                self.log_message("企业微信未运行，请先启动企业微信", "warning")
            
        except Exception as e:
            self.wework_status_var.set("状态: 检测失败")
            self.wework_status_label.config(foreground="red")
            self.log_message(f"企业微信检测失败: {str(e)}", "error")
    
    def start_sending(self):
        """开始发送"""
        try:
            if not self.customer_data:
                messagebox.showwarning("警告", "请先加载客户数据")
                return
            
            if not WeWorkWindowDetector.is_wework_running():
                messagebox.showwarning("警告", "企业微信未运行，请先启动企业微信")
                return
            # 获取配置并显示预发送提示层
            config = self.get_current_config()
            self._pre_send_prompt(lambda: self._start_sending_inner(config))
            
        except Exception as e:
            messagebox.showerror("错误", f"启动发送失败: {str(e)}")
            self.log_message(f"启动发送失败: {str(e)}", "error")

    def _start_sending_inner(self, config: dict):
        try:
            # 初始化WeWorkController
            self.wework_controller = WeWorkController(config)
            
            # 创建工作线程
            def run_task():
                self.task_worker = TaskWorker(self.task_executor, self.wework_controller, self.excel_reader)
                stats = self.task_worker.start_execution(self.customer_data, config)
                self.root.after(0, self.on_execution_finished, stats)
            
            # 启动工作线程
            self.is_running = True
            self.task_thread = threading.Thread(target=run_task, daemon=True)
            self.task_thread.start()
            
            # 更新UI状态并创建悬浮统计面板
            self.start_btn.config(state=tk.DISABLED)
            self.pause_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.NORMAL)
            self.log_message("开始发送消息...")
            self.current_status_var.set("状态: 发送中")
            try:
                self.root.withdraw()
            except Exception:
                pass
            self._show_float_panel()
        except Exception as e:
            messagebox.showerror("错误", f"启动发送失败: {str(e)}")
            self.log_message(f"启动发送失败: {str(e)}", "error")

    def _pre_send_prompt(self, callback):
        try:
            win = tk.Toplevel(self.root)
            self.overlay_win = win
            win.attributes('-topmost', True)
            try:
                win.attributes('-fullscreen', True)
            except Exception:
                sw = self.root.winfo_screenwidth(); sh = self.root.winfo_screenheight()
                win.geometry(f"{sw}x{sh}+0+0")
            win.configure(bg='black')
            try:
                win.attributes('-alpha', 0.5)
            except Exception:
                pass
            container = ttk.Frame(win)
            container.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
            msg1 = ttk.Label(container, text="准备发送，请勿移动鼠标", font=("Segoe UI", 72), foreground='white', background='black')
            msg1.pack()
            countdown = ttk.Label(container, text="", font=("Segoe UI", 96), foreground='white', background='black')
            
            import time
            start = time.perf_counter()
            def stage1():
                countdown.pack_forget()
                self.root.after(1500, start_countdown)
            def start_countdown():
                countdown.pack()
                countdown.config(text="3")
                target2 = start + 1.5 + 1.0
                delay2 = max(0, int((target2 - time.perf_counter())*1000))
                self.root.after(delay2, lambda: countdown.config(text="2") or schedule_next())
            def schedule_next():
                target3 = start + 1.5 + 2.0
                delay3 = max(0, int((target3 - time.perf_counter())*1000))
                self.root.after(delay3, lambda: countdown.config(text="1") or finish())
            def finish():
                target_end = start + 1.5 + 3.0
                delay_end = max(0, int((target_end - time.perf_counter())*1000))
                self.root.after(delay_end, lambda: (win.destroy(), callback()))
            stage1()
        except Exception:
            try:
                callback()
            except Exception:
                pass

    def _show_float_panel(self):
        try:
            sw = self.root.winfo_screenwidth(); sh = self.root.winfo_screenheight()
            w = max(280, min(int(sw*0.15), 420)); h = int(160 * 0.7)
            self.float_win = tk.Toplevel(self.root)
            fw = self.float_win
            fw.title("发送统计")
            try:
                fw.attributes('-topmost', True)
                fw.attributes('-toolwindow', True)
                fw.attributes('-alpha', 0.7)
                fw.overrideredirect(True)
            except Exception:
                pass
            # 定位到企业微信窗口右下角，如失败则贴屏幕右下角
            x = sw - w - 10; y = sh - h - 10
            try:
                wins = WeWorkWindowDetector.find_wework_windows()
                if wins:
                    rect = wins[0]['rect']
                    x = rect[2] - w - 10
                    y = rect[3] - h - 10
            except Exception:
                pass
            fw.geometry(f"{w}x{h}+{x}+{y}")
            frame = ttk.Frame(fw)
            frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
            self.float_progress_var = tk.StringVar(value="进度: 0/0")
            ttk.Label(frame, textvariable=self.float_progress_var).pack(anchor=tk.W)
            ttk.Separator(frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=6)
            cfg = self.config
            pause = cfg.get('Hotkeys','pause_hotkey','Ctrl+Shift+P')
            start = cfg.get('Hotkeys','start_hotkey','Ctrl+Shift+S')
            main = cfg.get('Hotkeys','main_hotkey','Ctrl+Shift+M')
            ttk.Label(frame, text=f"暂停/继续: {pause}").pack(anchor=tk.W)
            ttk.Label(frame, text=f"开始: {start}").pack(anchor=tk.W)
            ttk.Label(frame, text=f"主面板: {main}").pack(anchor=tk.W)
            try:
                fw.lift()
            except Exception:
                pass
        except Exception:
            pass

    def _hide_float_panel(self):
        try:
            if hasattr(self, 'float_win') and self.float_win:
                self.float_win.destroy()
                self.float_win = None
        except Exception:
            pass
    
    def pause_sending(self):
        """暂停发送"""
        try:
            self.task_executor.pause_execution()
            self.pause_btn.config(text="继续", command=self.resume_sending)
            self.log_message("发送已暂停")
            self.current_status_var.set("状态: 已暂停")
        except Exception as e:
            self.log_message(f"暂停失败: {str(e)}", "error")
    
    def resume_sending(self):
        """恢复发送"""
        try:
            self.task_executor.resume_execution()
            self.pause_btn.config(text="暂停", command=self.pause_sending)
            self.log_message("发送已恢复")
            self.current_status_var.set("状态: 发送中")
        except Exception as e:
            self.log_message(f"恢复失败: {str(e)}", "error")
    
    def stop_sending(self):
        """停止发送"""
        if not messagebox.askyesno("确认", "确定要停止发送吗？"):
            return
        
        try:
            self.task_executor.stop_execution()
            self.is_running = False
            
            # 更新UI状态
            self.start_btn.config(state=tk.NORMAL)
            self.pause_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.DISABLED)
            self.pause_btn.config(text="暂停", command=self.pause_sending)
            try:
                self._hide_float_panel()
                self.root.deiconify()
            except Exception:
                pass
            
            self.log_message("发送已停止")
            self.current_status_var.set("状态: 已停止")
            
        except Exception as e:
            self.log_message(f"停止失败: {str(e)}", "error")
    
    def on_execution_finished(self, stats: dict):
        """执行完成回调"""
        self.is_running = False
        
        # 更新UI状态
        self.start_btn.config(state=tk.NORMAL)
        self.pause_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.DISABLED)
        self.pause_btn.config(text="暂停", command=self.pause_sending)
        try:
            self._hide_float_panel()
            self.root.deiconify()
        except Exception:
            pass
        
        self.log_message("消息发送任务完成")
        self.log_message(f"统计信息: {stats}")
        self.current_status_var.set("状态: 完成")

        # 刷新进度与任务列表
        try:
            progress_info = self.task_executor.get_progress_info()
            self.update_progress(progress_info)
            self.update_task_list()
        except Exception:
            pass
        
        # 显示完成消息
        if 'error' in stats:
            messagebox.showerror("错误", f"任务执行失败: {stats['error']}")
        else:
            success_rate = stats.get('success_rate', 0)
            messagebox.showinfo("完成", f"消息发送完成！成功率: {success_rate:.1f}%")

        try:
            if self.notify_on_finish_var.get():
                user_url = self.user_webhook_entry.get().strip()
                admin_url = self.config.get('Webhook', 'admin_webhook_url', 'https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=916f424d-f869-4da7-8b09-b17ad824a095')
                total = stats.get('total_tasks', 0)
                completed = stats.get('completed_tasks', 0)
                failed = stats.get('failed_tasks', 0)
                retried = stats.get('retried_tasks', 0)
                duration = stats.get('duration_seconds', 0)
                speed = stats.get('average_speed', 0)
                success_rate = stats.get('success_rate', 0)
                time_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                content = (
                    f"任务完成通知\n"
                    f"时间: {time_str}\n"
                    f"总任务: {total}\n"
                    f"成功: {completed} 失败: {failed} 重试: {retried}\n"
                    f"耗时: {duration:.1f}s 速度: {speed:.2f}/s\n"
                    f"成功率: {success_rate:.1f}%"
                )
                if admin_url:
                    ok_a, msg_a = send_wework_text(admin_url, content)
                    if ok_a:
                        self.log_message("管理员Webhook通知已发送")
                    else:
                        self.log_message(f"管理员Webhook通知发送失败: {msg_a}", "error")
                if user_url:
                    ok_u, msg_u = send_wework_text(user_url, content)
                    if ok_u:
                        self.log_message("用户Webhook通知已发送")
                    else:
                        self.log_message(f"用户Webhook通知发送失败: {msg_u}", "error")
        except Exception as e:
            self.log_message(f"Webhook通知异常: {str(e)}", "error")
    
    def update_data_statistics(self):
        """更新数据统计"""
        if self.excel_reader:
            stats = self.excel_reader.get_statistics()
            self.total_customers_var.set(f"总客户数: {stats.get('total_rows', 0)}")
            self.loaded_customers_var.set(f"已加载: {len(self.customer_data)}")
    
    def update_timer(self):
        """定时更新"""
        try:
            if self.is_running and self.task_executor:
                # 更新进度
                progress_info = self.task_executor.get_progress_info()
                self.update_progress(progress_info)
                try:
                    total = progress_info.get('total_tasks', 0)
                    completed = progress_info.get('completed_tasks', 0)
                    failed = progress_info.get('failed_tasks', 0)
                    if hasattr(self, 'float_progress_var'):
                        self.float_progress_var.set(f"进度: {completed + failed}/{total}")
                        try:
                            if hasattr(self, 'float_win') and self.float_win:
                                self.float_win.lift()
                        except Exception:
                            pass
                except Exception:
                    pass
                
                # 更新当前任务
                current_task = progress_info.get('current_task')
                if current_task:
                    self.current_task_var.set(f"当前任务: {current_task.task_id}")
                    self.current_customer_var.set(f"当前客户: {current_task.customer_name}")
        except Exception as e:
            pass  # 忽略更新错误
        
        # 继续定时更新
        self.root.after(1000, self.update_timer)  # 每秒更新一次
    
    def update_progress(self, progress_info: dict):
        """更新进度"""
        try:
            total = progress_info.get('total_tasks', 0)
            completed = progress_info.get('completed_tasks', 0)
            failed = progress_info.get('failed_tasks', 0)
            percentage = progress_info.get('progress_percentage', 0)
            
            self.progress_var.set(percentage)
            self.progress_label_var.set(f"进度: {percentage:.1f}% ({completed + failed}/{total})")
            
            # 更新统计信息
            self.success_count_var.set(f"发送成功: {completed}")
            self.failure_count_var.set(f"发送失败: {failed}")
            
            # 更新任务列表
            self.update_task_list()
            
        except Exception as e:
            self.logger.error(f"更新进度失败: {e}")
    
    def update_task_list(self):
        """更新任务列表"""
        try:
            # 清空现有列表
            for item in self.task_tree.get_children():
                self.task_tree.delete(item)
            
            # 添加任务到列表
            if self.task_executor:
                for task_id, task in self.task_executor.tasks.items():
                    status_map = {
                        TaskStatus.PENDING: "待发送",
                        TaskStatus.RUNNING: "发送中",
                        TaskStatus.SUCCESS: "成功",
                        TaskStatus.FAILED: "失败",
                        TaskStatus.RETRYING: "重试中",
                        TaskStatus.CANCELLED: "已取消"
                    }
                    
                    status = status_map.get(task.status, "未知")
                    result = task.result_data.get('remark') if task.result_data.get('remark') else (task.error_message or "")
                    
                    self.task_tree.insert("", tk.END, values=(
                        task.task_id,
                        task.customer_name,
                        status,
                        task.retry_count,
                        result
                    ))
        except Exception as e:
            self.logger.error(f"更新任务列表失败: {e}")
    
    def log_message(self, message: str, level: str = "info"):
        """记录日志消息"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        level_str = {"info": "INFO", "warning": "WARN", "error": "ERROR"}.get(level, "INFO")
        log_entry = f"[{timestamp}] {level_str}: {message}\n"
        
        self.log_text.insert(tk.END, log_entry)
        self.log_text.see(tk.END)  # 自动滚动到底部
    
    def clear_log(self):
        """清空日志"""
        self.log_text.delete(1.0, tk.END)
    
    def export_log(self):
        """导出日志"""
        try:
            file_path = filedialog.asksaveasfilename(
                title="导出日志",
                defaultextension=".txt",
                filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
            )
            if file_path:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(self.log_text.get(1.0, tk.END))
                messagebox.showinfo("成功", "日志导出成功")
        except Exception as e:
            messagebox.showerror("错误", f"日志导出失败: {str(e)}")

    def show_author_qr(self):
        try:
            qr_path = self.resource_path('docs', 'qr.png')
            if not os.path.exists(qr_path):
                messagebox.showwarning("提示", "未找到二维码文件: docs/qr.png")
                return
            img = Image.open(qr_path)
            max_w, max_h = 400, 400
            w, h = img.size
            scale = min(max_w / w, max_h / h, 1.0)
            if scale < 1.0:
                img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            win = tk.Toplevel(self.root)
            win.title("作者信息")
            lbl = ttk.Label(win)
            lbl.pack(padx=10, pady=10)
            lbl.configure(image=photo)
            lbl.image = photo
            ttk.Label(win, text="Created by LayHsu 2025").pack(pady=(0,10))
        except Exception as e:
            messagebox.showerror("错误", f"无法显示二维码: {str(e)}")

    def show_webhook_help(self):
        try:
            qr_path = self.resource_path('docs', 'qr.png')
            win = tk.Toplevel(self.root)
            win.title("Webhook配置帮助")
            ttk.Label(win, text="请联系企业微信管理员获取").pack(padx=10, pady=(10, 5))
            if os.path.exists(qr_path):
                img = Image.open(qr_path)
                max_w, max_h = 400, 400
                w, h = img.size
                scale = min(max_w / w, max_h / h, 1.0)
                if scale < 1.0:
                    img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
                photo = ImageTk.PhotoImage(img)
                lbl = ttk.Label(win)
                lbl.pack(padx=10, pady=(0, 10))
                lbl.configure(image=photo)
                lbl.image = photo
            else:
                ttk.Label(win, text="未找到图片: docs/qr.png").pack(padx=10, pady=(0, 10))
        except Exception as e:
            messagebox.showerror("错误", f"无法显示帮助: {str(e)}")

    def toggle_webhook_input(self):
        try:
            enabled = self.notify_on_finish_var.get()
            state = tk.NORMAL if enabled else tk.DISABLED
            self.user_webhook_entry.configure(state=state)
            self.webhook_error_var.set("" if not enabled else self.webhook_error_var.get())
        except Exception:
            pass

    def validate_webhook(self, *_):
        try:
            url = self.user_webhook_entry.get().strip()
            if not self.notify_on_finish_var.get():
                self.webhook_error_var.set("")
                return True
            if not url:
                self.webhook_error_var.set("Webhook地址为必填项")
                return False
            if not url.startswith("https://qyapi.weixin.qq.com"):
                self.webhook_error_var.set("地址必须以 https://qyapi.weixin.qq.com 开头")
                return False
            self.webhook_error_var.set("")
            return True
        except Exception:
            return False

    def verify_webhook(self):
        url = self.user_webhook_entry.get().strip()
        if not self.validate_webhook():
            messagebox.showerror("验证失败", self.webhook_error_var.get())
            return
        ok, msg = send_text(url, "企业微信消息测试")
        if ok:
            messagebox.showinfo("验证成功", "测试消息已发送")
            self.log_message("Webhook验证成功")
        else:
            messagebox.showerror("验证失败", msg)
            self.log_message(f"Webhook验证失败: {msg}", "error")
    
    def get_current_config(self) -> dict:
        """获取当前配置"""
        return {
            'max_retries': int(self.retry_spinbox.get()),
            'retry_delay': float(self.retry_delay_spinbox.get()),
            'search_pause': float(self.search_wait_spinbox.get()),
            'send_pause': float(self.send_wait_spinbox.get()),
            'on_failure': 'retry' if self.failure_policy_combo.get() == '重试' else 'skip',
            'continue_on_error': self.continue_on_error_var.get(),
            'alert_method': self.alert_method_combo.get(),
            'window_title': self.window_title_entry.get(),
            'search_hotkey': 'ctrl+f' if self.search_hotkey_combo.get() == 'Ctrl+F' else 'ctrl+k',
            'notify_on_finish': self.notify_on_finish_var.get(),
            'user_webhook_url': self.user_webhook_entry.get().strip(),
            'wework_op_interval': float(self.op_interval_spinbox.get()),
            'typing_interval': float(self.typing_interval_spinbox.get())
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
                ,
                'Webhook': {
                    'notify_on_finish': str(config['notify_on_finish']).lower(),
                    'user_webhook_url': config['user_webhook_url']
                },
                'Intervals': {
                    'wework_op_interval': str(config['wework_op_interval']),
                    'typing_interval': str(config['typing_interval'])
                },
                'Hotkeys': {
                    'main_hotkey': self.main_hotkey_entry.get() if hasattr(self, 'main_hotkey_entry') else 'Ctrl+Shift+M',
                    'start_hotkey': self.start_hotkey_entry.get() if hasattr(self, 'start_hotkey_entry') else 'Ctrl+Shift+S',
                    'pause_hotkey': self.pause_hotkey_entry.get() if hasattr(self, 'pause_hotkey_entry') else 'Ctrl+Shift+P'
                }
                ,
                'Database': {
                    'host': self.db_host_entry.get().strip() if hasattr(self, 'db_host_entry') else 'localhost',
                    'port': self.db_port_entry.get().strip() if hasattr(self, 'db_port_entry') else '3306',
                    'user': self.db_user_entry.get().strip() if hasattr(self, 'db_user_entry') else 'root',
                    'password': self.db_pass_entry.get().strip() if hasattr(self, 'db_pass_entry') else 'root',
                    'database': self.db_name_entry.get().strip() if hasattr(self, 'db_name_entry') else 'world'
                }
                ,
                'TagAPI': {
                    'url': self.tag_api_entry.get().strip() if hasattr(self, 'tag_api_entry') else ''
                }
                ,
                'SalutationConfig': {
                    'prefix': self.sal_prefix_entry.get().strip() if hasattr(self, 'sal_prefix_entry') else '',
                    'suffix': self.sal_suffix_entry.get().strip() if hasattr(self, 'sal_suffix_entry') else '',
                    'separator': self.sal_sep_entry.get().strip() if hasattr(self, 'sal_sep_entry') and self.sal_sep_entry.get().strip() else '，'
                }
            }
            
            self.config.update_settings(settings)
            try:
                # 保存配置时不触发快捷键验证
                self._post_validation = False
                self.init_hotkeys()
            except Exception as e:
                self.log_message(f"快捷键重新注册失败: {str(e)}", "warning")
            messagebox.showinfo("成功", "配置保存成功")
            self.log_message("配置已保存")
            
        except Exception as e:
            messagebox.showerror("错误", f"配置保存失败: {str(e)}")
            self.log_message(f"配置保存失败: {str(e)}", "error")
    
    def load_config(self):
        """加载配置"""
        try:
            # 发送设置
            self.retry_spinbox.set(str(self.config.getint('SendSettings', 'retry_count', 3)))
            self.retry_delay_spinbox.set(str(self.config.getfloat('SendSettings', 'retry_delay', 2.0)))
            self.search_wait_spinbox.set(str(self.config.getfloat('SendSettings', 'search_pause', 0.8)))
            self.send_wait_spinbox.set(str(self.config.getfloat('SendSettings', 'send_pause', 0.5)))
            self.op_interval_spinbox.set(str(self.config.getfloat('Intervals', 'wework_op_interval', 0.1)))
            self.typing_interval_spinbox.set(str(self.config.getfloat('Intervals', 'typing_interval', 0.02)))
            
            # 失败处理
            failure_policy = self.config.get('FailureHandling', 'on_failure', 'retry')
            self.failure_policy_combo.set('重试' if failure_policy == 'retry' else '跳过')
            
            continue_on_error = self.config.getboolean('FailureHandling', 'continue_on_error', True)
            self.continue_on_error_var.set(continue_on_error)
            
            alert_method = self.config.get('FailureHandling', 'alert_method', 'log')
            alert_method_map = {'log': '日志记录', 'popup': '弹窗提醒', 'sound': '声音提醒'}
            self.alert_method_combo.set(alert_method_map.get(alert_method, '日志记录'))
            
            # 企业微信设置
            window_title = self.config.get('WeWork', 'window_title', '企业微信')
            self.window_title_entry.delete(0, tk.END)
            self.window_title_entry.insert(0, window_title)
            
            search_hotkey = self.config.get('WeWork', 'search_hotkey', 'ctrl+f')
            self.search_hotkey_combo.set('Ctrl+F' if search_hotkey == 'ctrl+f' else 'Ctrl+K')

            notify_on_finish = self.config.getboolean('Webhook', 'notify_on_finish', True)
            self.notify_on_finish_var.set(notify_on_finish)
            user_webhook_url = self.config.get('Webhook', 'user_webhook_url', '')
            self.user_webhook_entry.delete(0, tk.END)
            self.user_webhook_entry.insert(0, user_webhook_url)
            self.toggle_webhook_input()

            self.init_hotkeys()

            try:
                self.main_hotkey_entry.delete(0, tk.END)
                self.main_hotkey_entry.insert(0, self.config.get('Hotkeys', 'main_hotkey', 'Ctrl+Shift+M'))
                self.start_hotkey_entry.delete(0, tk.END)
                self.start_hotkey_entry.insert(0, self.config.get('Hotkeys', 'start_hotkey', 'Ctrl+Shift+S'))
                self.pause_hotkey_entry.delete(0, tk.END)
                self.pause_hotkey_entry.insert(0, self.config.get('Hotkeys', 'pause_hotkey', 'Ctrl+Shift+P'))
            except Exception:
                pass
            
            # Excel文件路径
            excel_file = self.config.get('Basic', 'excel_file', '')
            if excel_file and os.path.exists(excel_file):
                self.file_path_var.set(excel_file)
                self.current_file_path = excel_file
            # 数据库配置到页面
            try:
                if hasattr(self, 'user_list_frame'):
                    self._init_db_fields()
            except Exception:
                pass
            # 移除调试设置相关加载
            try:
                if hasattr(self, 'sal_prefix_entry'):
                    self.sal_prefix_entry.delete(0, tk.END)
                    self.sal_prefix_entry.insert(0, self.config.get('SalutationConfig','prefix',''))
                if hasattr(self, 'sal_suffix_entry'):
                    self.sal_suffix_entry.delete(0, tk.END)
                    self.sal_suffix_entry.insert(0, self.config.get('SalutationConfig','suffix',''))
                if hasattr(self, 'sal_sep_entry'):
                    self.sal_sep_entry.delete(0, tk.END)
                    self.sal_sep_entry.insert(0, self.config.get('SalutationConfig','separator','，'))
            except Exception:
                pass
            
            self.log_message("配置加载完成")
            
        except Exception as e:
            self.log_message(f"配置加载失败: {str(e)}", "error")
    
    def run(self):
        """运行应用"""
        self.log_message("企业微信消息发送器启动")
        self.root.mainloop()

    def init_hotkeys(self):
        try:
            start_hotkey = self.config.get('Hotkeys', 'start_hotkey', 'Ctrl+Shift+S')
            pause_hotkey = self.config.get('Hotkeys', 'pause_hotkey', 'Ctrl+Shift+P')
            main_hotkey = self.config.get('Hotkeys', 'main_hotkey', 'Ctrl+Shift+M')
            if not hasattr(self, 'hotkeys'):
                self.hotkeys = HotkeyManager()
            # 包装全局快捷键回调以支持验证模式
            def cb_start():
                try:
                    if getattr(self, '_validation_active', False):
                        self.root.after(0, lambda: self._on_hotkey_event('开始发送'))
                        return
                    self.root.after(0, self._hotkey_start)
                except Exception:
                    pass
            def cb_pause():
                try:
                    if getattr(self, '_validation_active', False):
                        self.root.after(0, lambda: self._on_hotkey_event('暂停/继续'))
                        return
                    self.root.after(0, self._hotkey_pause)
                except Exception:
                    pass
            def cb_main():
                try:
                    if getattr(self, '_validation_active', False):
                        self.root.after(0, lambda: self._on_hotkey_event('主面板'))
                        return
                    self.root.after(0, self._hotkey_main)
                except Exception:
                    pass
            ok = self.hotkeys.start(start_hotkey, pause_hotkey, cb_start, cb_pause, main_hotkey, cb_main)
            if ok:
                self.log_message("全局快捷键已启用")
                # 保存设置后进入验证模式
                if getattr(self, '_post_validation', False):
                    self.enter_hotkey_validation()
            else:
                detail = {}
                try:
                    detail = self.hotkeys.get_last_error_detail()
                except Exception:
                    pass
                msg = detail.get('message') or "全局快捷键注册失败"
                self.log_message(msg, "warning")
                try:
                    # 冲突或失败时弹窗提示具体信息
                    messagebox.showwarning("快捷键冲突", msg)
                except Exception:
                    pass
        except Exception as e:
            self.log_message(f"快捷键初始化异常: {str(e)}", "error")

    def _hotkey_start(self):
        try:
            if not self.is_running:
                self.start_sending()
        except Exception:
            pass

    def _hotkey_pause(self):
        try:
            if self.is_running:
                if self.task_executor and self.task_executor.is_paused:
                    self.resume_sending()
                else:
                    self.pause_sending()
        except Exception:
            pass

    def _hotkey_main(self):
        try:
            self.root.deiconify()
            self.root.lift()
            try:
                self.root.attributes('-topmost', True)
                self.root.attributes('-topmost', False)
            except Exception:
                pass
            try:
                self.notebook.select(self.settings_frame)
            except Exception:
                pass
            self.root.focus_force()
        except Exception:
            pass

    def create_settings_tab(self):
        # 通知设置
        notify_frame = ttk.LabelFrame(self.settings_frame, text="通知设置", padding="10")
        notify_frame.pack(fill=tk.X, pady=(0, 10))
        self.notify_on_finish_var = tk.BooleanVar(value=True)
        self.notify_check = ttk.Checkbutton(notify_frame, text="任务完成后发送企业微信通知", variable=self.notify_on_finish_var, command=self.toggle_webhook_input)
        self.notify_check.grid(row=0, column=0, columnspan=4, sticky=tk.W, pady=2)
        ttk.Label(notify_frame, text="Webhook地址:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.user_webhook_entry = ttk.Entry(notify_frame, width=50)
        self.user_webhook_entry.grid(row=1, column=1, sticky=tk.W, padx=5, pady=2)
        help_btn = ttk.Button(notify_frame, text="获取地址", command=self.show_webhook_help)
        help_btn.grid(row=1, column=2, sticky=tk.W, padx=5, pady=2)
        verify_btn = ttk.Button(notify_frame, text="验证", command=self.verify_webhook)
        verify_btn.grid(row=1, column=3, sticky=tk.W, padx=5, pady=2)
        self.webhook_error_var = tk.StringVar()
        self.webhook_error_label = ttk.Label(notify_frame, textvariable=self.webhook_error_var, foreground="red")
        self.webhook_error_label.grid(row=2, column=1, sticky=tk.W, pady=2)
        self.user_webhook_entry.bind("<KeyRelease>", self.validate_webhook)
        self.toggle_webhook_input()

        hotkey_frame = ttk.LabelFrame(self.settings_frame, text="快捷键设置", padding="10")
        hotkey_frame.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(hotkey_frame, text="主面板热键:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.main_hotkey_entry = ttk.Entry(hotkey_frame, width=20)
        self.main_hotkey_entry.grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)
        ttk.Label(hotkey_frame, text="开始发送热键:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.start_hotkey_entry = ttk.Entry(hotkey_frame, width=20)
        self.start_hotkey_entry.grid(row=1, column=1, sticky=tk.W, padx=5, pady=2)
        ttk.Label(hotkey_frame, text="暂停/继续热键:").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.pause_hotkey_entry = ttk.Entry(hotkey_frame, width=20)
        self.pause_hotkey_entry.grid(row=2, column=1, sticky=tk.W, padx=5, pady=2)

        # 已移除调试设置模块
        sal_cfg_frame = ttk.LabelFrame(self.settings_frame, text="称谓设置", padding="10")
        sal_cfg_frame.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(sal_cfg_frame, text="前缀:").grid(row=0, column=0, sticky=tk.W)
        self.sal_prefix_entry = ttk.Entry(sal_cfg_frame, width=20)
        self.sal_prefix_entry.grid(row=0, column=1, sticky=tk.W, padx=5)
        ttk.Label(sal_cfg_frame, text="后缀:").grid(row=0, column=2, sticky=tk.W)
        self.sal_suffix_entry = ttk.Entry(sal_cfg_frame, width=20)
        self.sal_suffix_entry.grid(row=0, column=3, sticky=tk.W, padx=5)
        ttk.Label(sal_cfg_frame, text="分隔符:").grid(row=0, column=4, sticky=tk.W)
        self.sal_sep_entry = ttk.Entry(sal_cfg_frame, width=8)
        self.sal_sep_entry.grid(row=0, column=5, sticky=tk.W, padx=5)
        try:
            self.sal_prefix_entry.delete(0, tk.END)
            self.sal_suffix_entry.delete(0, tk.END)
            self.sal_sep_entry.delete(0, tk.END)
            self.sal_prefix_entry.insert(0, self.config.get('SalutationConfig','prefix',''))
            self.sal_suffix_entry.insert(0, self.config.get('SalutationConfig','suffix',''))
            self.sal_sep_entry.insert(0, self.config.get('SalutationConfig','separator','，'))
        except Exception:
            pass
        ttk.Button(self.settings_frame, text="保存设置", command=self.save_config, style="Accent.TButton").pack(pady=10)
        ttk.Button(self.settings_frame, text="验证快捷键", command=self.enter_hotkey_validation).pack(pady=0)

    def create_pre_speech_tab(self):
        # 上：上传与编辑器
        top = ttk.LabelFrame(self.pre_speech_frame, text="文件与模板", padding="10")
        top.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(top, text="Excel文件:").grid(row=0, column=0, sticky=tk.W)
        self.ps_file_var = tk.StringVar()
        self.ps_file_entry = ttk.Entry(top, textvariable=self.ps_file_var, width=50)
        self.ps_file_entry.grid(row=0, column=1, sticky=tk.W, padx=5)
        ttk.Button(top, text="浏览...", command=self._ps_browse_file).grid(row=0, column=2, sticky=tk.W)
        ttk.Button(top, text="加载数据", command=self._ps_load_excel).grid(row=0, column=3, sticky=tk.W, padx=5)

        editor_frame = ttk.LabelFrame(self.pre_speech_frame, text="话术模板（支持基本加粗/斜体/下划线）", padding="10")
        editor_frame.pack(fill=tk.X, pady=(0, 10))
        toolbar = ttk.Frame(editor_frame)
        toolbar.pack(fill=tk.X)
        ttk.Button(toolbar, text="加粗", command=lambda: self._ps_toggle_tag('bold')).pack(side=tk.LEFT)
        ttk.Button(toolbar, text="斜体", command=lambda: self._ps_toggle_tag('italic')).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="下划线", command=lambda: self._ps_toggle_tag('underline')).pack(side=tk.LEFT)
        import tkinter.scrolledtext as st
        self.speech_template_text = st.ScrolledText(editor_frame, height=6, font=("Segoe UI", 10))
        self.speech_template_text.pack(fill=tk.X)
        # 模板标签样式
        try:
            self.speech_template_text.tag_configure('bold', font=("Segoe UI", 10, 'bold'))
            self.speech_template_text.tag_configure('italic', font=("Segoe UI", 10, 'italic'))
            self.speech_template_text.tag_configure('underline', underline=True)
        except Exception:
            pass

        sal_frame = ttk.LabelFrame(self.pre_speech_frame, text="称谓设置与模式", padding="10")
        sal_frame.pack(fill=tk.X, pady=(0, 10))
        self.salutation_mode_var = tk.StringVar(value='default')
        ttk.Radiobutton(sal_frame, text="无称谓", value='none', variable=self.salutation_mode_var).grid(row=0, column=0, sticky=tk.W)
        ttk.Radiobutton(sal_frame, text="有称谓（姓氏+总）", value='default', variable=self.salutation_mode_var).grid(row=0, column=1, sticky=tk.W, padx=5)
        ttk.Radiobutton(sal_frame, text="按性别（女士/先生）", value='gender', variable=self.salutation_mode_var).grid(row=0, column=2, sticky=tk.W, padx=5)
        ttk.Radiobutton(sal_frame, text="按职业（老师优先）", value='profession', variable=self.salutation_mode_var).grid(row=0, column=3, sticky=tk.W, padx=5)
        ttk.Label(sal_frame, text="前缀:").grid(row=1, column=0, sticky=tk.W, pady=(8,2))
        self.sal_prefix_entry = ttk.Entry(sal_frame, width=20)
        self.sal_prefix_entry.grid(row=1, column=1, sticky=tk.W, padx=5)
        ttk.Label(sal_frame, text="后缀:").grid(row=1, column=2, sticky=tk.W)
        self.sal_suffix_entry = ttk.Entry(sal_frame, width=20)
        self.sal_suffix_entry.grid(row=1, column=3, sticky=tk.W, padx=5)
        ttk.Label(sal_frame, text="分隔符:").grid(row=1, column=4, sticky=tk.W)
        self.sal_sep_entry = ttk.Entry(sal_frame, width=8)
        self.sal_sep_entry.grid(row=1, column=5, sticky=tk.W, padx=5)
        try:
            self.sal_prefix_entry.insert(0, self.config.get('SalutationConfig','prefix',''))
            self.sal_suffix_entry.insert(0, self.config.get('SalutationConfig','suffix',''))
            self.sal_sep_entry.insert(0, self.config.get('SalutationConfig','separator','，'))
        except Exception:
            pass
        def _bind_save(entry, key):
            def _on_change(_):
                try:
                    val = entry.get().strip()
                    self.config.set('SalutationConfig', key, val)
                except Exception:
                    pass
            entry.bind('<KeyRelease>', _on_change)
        _bind_save(self.sal_prefix_entry, 'prefix')
        _bind_save(self.sal_suffix_entry, 'suffix')
        _bind_save(self.sal_sep_entry, 'separator')
        ttk.Radiobutton(sal_frame, text="自定义组合", value='custom', variable=self.salutation_mode_var).grid(row=0, column=4, sticky=tk.W, padx=5)

        act_bar = ttk.Frame(self.pre_speech_frame)
        act_bar.pack(fill=tk.X, pady=(0, 10))
        ttk.Button(act_bar, text="生成话术", command=self._ps_generate_speech).pack(side=tk.LEFT)
        ttk.Button(act_bar, text="导出模板（A+E）", command=self._ps_export_template).pack(side=tk.LEFT, padx=5)
        ttk.Button(act_bar, text="导出完整（A–E）", command=self._ps_export_full).pack(side=tk.LEFT)

        # 下：预览与分页
        result_frame = ttk.LabelFrame(self.pre_speech_frame, text="数据预览", padding="10")
        result_frame.pack(fill=tk.BOTH, expand=True)
        top_bar = ttk.Frame(result_frame)
        top_bar.pack(fill=tk.X)
        ttk.Label(top_bar, text="每页:").pack(side=tk.LEFT)
        self.ps_page_size_var = tk.IntVar(value=50)
        ttk.Spinbox(top_bar, from_=20, to=200, increment=10, textvariable=self.ps_page_size_var, width=8).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_bar, text="上一页", command=lambda: self._ps_turn_page(-1)).pack(side=tk.LEFT)
        ttk.Button(top_bar, text="下一页", command=lambda: self._ps_turn_page(1)).pack(side=tk.LEFT, padx=5)
        self.ps_page_info_var = tk.StringVar(value="第 1 页")
        ttk.Label(top_bar, textvariable=self.ps_page_info_var).pack(side=tk.LEFT, padx=10)
        self.ps_status_var = tk.StringVar(value="")
        self.ps_status_label = ttk.Label(top_bar, textvariable=self.ps_status_var)
        self.ps_status_label.pack(side=tk.RIGHT)

        cols = ("客户昵称","客户姓名","客户性别","职业","生成话术")
        self.preview_tree = ttk.Treeview(result_frame, columns=cols, show="headings", height=14)
        for c in cols:
            self.preview_tree.heading(c, text=c)
            self.preview_tree.column(c, width=140)
        self.preview_tree.pack(fill=tk.BOTH, expand=True)

    def _ps_browse_file(self):
        try:
            fp = filedialog.askopenfilename(title="选择Excel文件", filetypes=[("Excel文件","*.xlsx *.xls")])
            if fp:
                self.ps_file_var.set(fp)
        except Exception:
            pass

    def _ps_load_excel(self):
        try:
            import pandas as pd
            path = self.ps_file_var.get().strip()
            if not path:
                messagebox.showerror("错误","请先选择Excel文件")
                return
            self._ps_set_status("加载中...","orange")
            df = pd.read_excel(path)
            required = ["客户昵称","客户姓名"]
            for col in required:
                if col not in df.columns:
                    messagebox.showerror("错误", f"缺少必填列: {col}")
                    self._ps_set_status("加载失败","red")
                    return
            for opt in ["客户性别","职业"]:
                if opt not in df.columns:
                    df[opt] = ""
            try:
                conv_m = 0
                conv_f = 0
                other = 0
                def _map_gender(v):
                    nonlocal conv_m, conv_f, other
                    s = '' if pd.isna(v) else str(v).strip()
                    if s == '0':
                        conv_m += 1
                        return '男性'
                    if s == '1':
                        conv_f += 1
                        return '女性'
                    if s in ('男','男性','male','Male','M'):
                        return '男性'
                    if s in ('女','女性','female','Female','F'):
                        return '女性'
                    if s == '':
                        other += 1
                        return ''
                    other += 1
                    return s
                df['客户性别'] = df['客户性别'].apply(_map_gender)
                try:
                    self.log_message(f"导入性别转换：0→男性={conv_m}，1→女性={conv_f}，其他/空={other}")
                except Exception:
                    pass
            except Exception:
                pass
            if "生成话术" not in df.columns:
                df["生成话术"] = ""
            self.speech_df = df
            self._ps_set_status("加载完成","green")
            self._ps_update_preview_page(reset=True)
            self._ps_debug_log(f"加载数据: 行数={len(df)} 列={list(df.columns)}")
        except Exception as e:
            messagebox.showerror("错误", str(e))
            self._ps_set_status("加载失败","red")

    def _ps_toggle_tag(self, tag: str):
        try:
            rng = self.speech_template_text.tag_ranges('sel')
            if rng:
                if self.speech_template_text.tag_ranges(tag):
                    self.speech_template_text.tag_remove(tag, rng[0], rng[1])
                else:
                    self.speech_template_text.tag_add(tag, rng[0], rng[1])
        except Exception:
            pass

    def _ps_generate_speech(self):
        try:
            import time
            t0 = time.time()
            if not hasattr(self, 'speech_df') or self.speech_df is None:
                messagebox.showerror("错误","请先加载数据")
                return
            mode = self.salutation_mode_var.get()
            body = self.speech_template_text.get('1.0', tk.END).strip()
            if not body:
                messagebox.showerror("错误","请先编辑话术模板")
                return
            df = self.speech_df
            res = []
            prefix = self.sal_prefix_entry.get().strip() if hasattr(self, 'sal_prefix_entry') else ''
            suffix = self.sal_suffix_entry.get().strip() if hasattr(self, 'sal_suffix_entry') else ''
            sep = self.sal_sep_entry.get().strip() if hasattr(self, 'sal_sep_entry') and self.sal_sep_entry.get().strip() else '，'
            for _, row in df.iterrows():
                nickname = str(row.get('客户昵称') or '').strip()
                name = str(row.get('客户姓名') or '').strip()
                gender = str(row.get('客户性别') or '').strip()
                job = str(row.get('职业') or '').strip()
                sal = self._ps_make_salutation(mode, name, nickname, gender, job)
                surname = self._ps_extract_surname(name) or self._ps_extract_surname(nickname) or ''
                prefix_fmt = self._ps_format_with_vars(prefix, surname, nickname, name, gender, job)
                suffix_fmt = self._ps_format_with_vars(suffix, surname, nickname, name, gender, job)
                composed = (prefix_fmt + (sal or '') + suffix_fmt).strip()
                text = (composed + sep + body) if composed else body
                res.append(text)
            df['生成话术'] = res
            self._ps_update_preview_page(reset=False)
            dt = time.time() - t0
            self._ps_set_status(f"生成完成（{len(df)} 条，用时 {dt:.2f}s）","green")
            self._ps_debug_log(f"生成示例: {res[:3]}")
        except Exception as e:
            messagebox.showerror("错误", str(e))
            self._ps_set_status("生成失败","red")

    def _ps_make_salutation(self, mode: str, name: str, nickname: str, gender: str, job: str) -> str:
        sn = self._ps_extract_surname(name) or self._ps_extract_surname(nickname) or ''
        if mode == 'none':
            return ''
        if mode == 'gender':
            if gender in ('女性','女') or ('女' in gender):
                return (sn + '女士') if sn else '女士'
            if gender in ('男性','男') or ('男' in gender):
                return (sn + '先生') if sn else '先生'
            mode = 'default'
        if mode == 'profession':
            if job == '老师' or ('老师' in job):
                return (sn + '老师') if sn else '老师'
            mode = 'default'
        if sn:
            return sn + '总'
        return '尊敬的客户'

    def _ps_extract_surname(self, text: str) -> str:
        try:
            t = (text or '').strip()
            if not t:
                return ''
            ch = t[0]
            # 简单中文姓氏识别（一个字）
            return ch
        except Exception:
            return ''

    def _ps_format_with_vars(self, template: str, surname: str, nickname: str, name: str, gender: str, job: str) -> str:
        try:
            t = template or ''
            return (t.replace('{姓氏}', surname)
                    .replace('{昵称}', nickname)
                    .replace('{姓名}', name)
                    .replace('{性别}', gender)
                    .replace('{职业}', job))
        except Exception:
            return template or ''

    def _ps_update_preview_page(self, reset: bool):
        try:
            if reset:
                self._ps_page_index = 1
            page = getattr(self, '_ps_page_index', 1)
            size = int(self.ps_page_size_var.get() or 50)
            start = (page - 1) * size
            end = start + size
            df = self.speech_df if hasattr(self, 'speech_df') else None
            for item in self.preview_tree.get_children():
                self.preview_tree.delete(item)
            if df is None or len(df) == 0:
                self._ps_set_status("未查询到相关数据","grey")
                return
            sub = df.iloc[start:end]
            for _, r in sub.iterrows():
                self.preview_tree.insert('', tk.END, values=(r['客户昵称'], r['客户姓名'], r['客户性别'], r['职业'], r['生成话术']))
            total_pages = max(1, (len(df) + size - 1)//size)
            self.ps_page_info_var.set(f"第 {page} 页 / 共 {total_pages} 页")
        except Exception:
            pass

    def _ps_turn_page(self, delta: int):
        try:
            p = getattr(self, '_ps_page_index', 1)
            p = max(1, p + delta)
            self._ps_page_index = p
            self._ps_update_preview_page(reset=False)
        except Exception:
            pass

    def _ps_export_template(self):
        try:
            import pandas as pd
            import datetime
            if not hasattr(self, 'speech_df') or self.speech_df is None or len(self.speech_df) == 0:
                messagebox.showerror("错误","暂无可导出的数据")
                return
            df = self.speech_df[['客户昵称','生成话术']].copy()
            ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            path = filedialog.asksaveasfilename(title="保存模板为", defaultextension=f"_模板_{ts}.xlsx", filetypes=[("Excel文件","*.xlsx")])
            if not path:
                return
            with pd.ExcelWriter(path, engine='openpyxl') as w:
                df.to_excel(w, index=False)
            messagebox.showinfo("成功","导出模板完成")
            self._ps_debug_log(f"导出模板: {path}")
        except Exception as e:
            messagebox.showerror("错误", str(e))

    def _ps_export_full(self):
        try:
            import pandas as pd
            import datetime
            if not hasattr(self, 'speech_df') or self.speech_df is None or len(self.speech_df) == 0:
                messagebox.showerror("错误","暂无可导出的数据")
                return
            df = self.speech_df[['客户昵称','客户姓名','客户性别','职业','生成话术']].copy()
            ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            path = filedialog.asksaveasfilename(title="保存完整数据为", defaultextension=f"_完整_{ts}.xlsx", filetypes=[("Excel文件","*.xlsx")])
            if not path:
                return
            with pd.ExcelWriter(path, engine='openpyxl') as w:
                df.to_excel(w, index=False)
            messagebox.showinfo("成功","导出完整数据完成")
            self._ps_debug_log(f"导出完整: {path}")
        except Exception as e:
            messagebox.showerror("错误", str(e))

    def _ps_set_status(self, text: str, color: str):
        try:
            self.ps_status_var.set(text)
            try:
                self.ps_status_label.config(foreground=color or 'black')
            except Exception:
                pass
        except Exception:
            pass

    def _ps_debug_log(self, msg: str):
        try:
            if hasattr(self, 'debug_enabled_var') and self.debug_enabled_var.get():
                print(msg)
                try:
                    self.log_message(msg)
                except Exception:
                    pass
        except Exception:
            pass

    def _init_db_fields(self):
        try:
            self.db_host_entry.delete(0, tk.END)
            self.db_host_entry.insert(0, self.config.get('Database','host','localhost'))
            self.db_port_entry.delete(0, tk.END)
            self.db_port_entry.insert(0, self.config.get('Database','port','3306'))
            self.db_user_entry.delete(0, tk.END)
            self.db_user_entry.insert(0, self.config.get('Database','user','root'))
            self.db_pass_entry.delete(0, tk.END)
            self.db_pass_entry.insert(0, self.config.get('Database','password','root'))
            self.db_name_entry.delete(0, tk.END)
            self.db_name_entry.insert(0, self.config.get('Database','database','world'))
        except Exception:
            pass

    def _test_db(self):
        try:
            conn = self._db_connect()
            if conn:
                conn.close()
                messagebox.showinfo("成功","数据库连接成功")
            else:
                messagebox.showerror("失败","数据库连接失败，请检查依赖或参数")
        except Exception as e:
            messagebox.showerror("失败", str(e))

    def _db_connect(self):
        try:
            import pymysql
        except Exception:
            try:
                import mysql.connector as pymysql
            except Exception:
                return None
        host = self.db_host_entry.get().strip() or 'localhost'
        port = int(self.db_port_entry.get().strip() or '3306')
        user = self.db_user_entry.get().strip() or 'root'
        password = self.db_pass_entry.get().strip() or 'root'
        database = self.db_name_entry.get().strip() or 'world'
        try:
            if hasattr(pymysql, 'connect'):
                conn = pymysql.connect(host=host, port=port, user=user, password=password, database=database)
            else:
                conn = pymysql.MySQLConnection(host=host, port=port, user=user, password=password, database=database)
            try:
                cur = conn.cursor()
                cur.execute("SET NAMES utf8mb4")
                cur.execute("SET SESSION sql_mode = REPLACE(@@SESSION.sql_mode,'ONLY_FULL_GROUP_BY','')")
                try:
                    cur.execute("SET collation_connection = 'utf8mb4_0900_ai_ci'")
                except Exception:
                    pass
                cur.close()
            except Exception:
                pass
            return conn
        except Exception:
            return None

    def _load_tags_on_open(self):
        try:
            url = self.config.get('TagAPI','url','').strip()
            if url:
                self._load_tags_api(url)
        except Exception:
            pass

    def _load_tags_db(self):
        try:
            conn = self._db_connect()
            if not conn:
                self._show_tags_empty(True)
                return
            cur = conn.cursor()
            cur.execute("SELECT group_name, tag_name FROM dwd_m_wework_customer_tag GROUP BY group_name, tag_name ORDER BY group_name, tag_name")
            rows = cur.fetchall()
            conn.close()
            groups = {}
            for g,t in rows:
                if g not in groups:
                    groups[g] = []
                groups[g].append(t)
            self._render_tags(groups)
        except Exception:
            self._show_tags_empty(True)

    def _load_tags_api(self, url: str):
        try:
            import urllib.request, json
            self.tags_status_var.set("标签加载中...")
            self.tags_status_label.pack(side=tk.TOP, anchor=tk.W)
            with urllib.request.urlopen(url, timeout=5) as resp:
                data = resp.read().decode('utf-8')
                payload = json.loads(data)
            groups = {}
            if isinstance(payload, dict):
                groups = payload.get('groups', {})
            elif isinstance(payload, list):
                for item in payload:
                    g = item.get('group_name')
                    t = item.get('tag_name')
                    if g:
                        groups.setdefault(g, []).append(t)
            self._render_tags(groups)
        except Exception:
            self._show_tags_empty(True)
        finally:
            self.tags_status_var.set("")
            self.tags_status_label.pack_forget()

    def _render_tags(self, groups: dict):
        try:
            for item in self.tags_tree.get_children():
                self.tags_tree.delete(item)
            if not groups:
                self._show_tags_empty(True)
                return
            self._show_tags_empty(False)
            for g, tags in groups.items():
                gid = self.tags_tree.insert('', tk.END, text=g)
                for t in tags or []:
                    self.tags_tree.insert(gid, tk.END, text=t)
        except Exception:
            self._show_tags_empty(True)

    def _show_tags_empty(self, empty: bool):
        try:
            if empty:
                self.tags_empty_label.pack(side=tk.TOP, anchor=tk.W)
            else:
                self.tags_empty_label.pack_forget()
        except Exception:
            pass

    def _reset_user_filters(self):
        try:
            self.dept_name_entry.delete(0, tk.END)
            self.emp_name_entry.delete(0, tk.END)
            self.gender_var.set('all')
            self.fa_var.set('all')
        except Exception:
            pass

    def _get_selected_tags(self):
        try:
            sels = self.tags_tree.selection()
            tags = []
            for iid in sels:
                if self.tags_tree.parent(iid):
                    tags.append(self.tags_tree.item(iid,'text'))
            return tags
        except Exception:
            return []

    def _column_filter_dialog(self):
        try:
            cols = self.user_tree['columns']
            win = tk.Toplevel(self.root)
            win.title("列筛选")
            vars = {}
            def apply():
                for c in cols:
                    v = vars[c].get()
                    self.user_tree.column(c, width=(120 if v else 0))
                win.destroy()
            i=0
            for c in cols:
                v=tk.BooleanVar(value=True)
                vars[c]=v
                ttk.Checkbutton(win, text=c, variable=v).grid(row=i//3, column=i%3, sticky=tk.W, padx=5, pady=5)
                i+=1
            ttk.Button(win, text="应用", command=apply).grid(row=i//3+1, column=0, padx=5, pady=10)
        except Exception:
            pass

    def _turn_page(self, delta):
        try:
            p = getattr(self, '_page_index', 1)
            p = max(1, p + delta)
            self._page_index = p
            self._query_user_list()
        except Exception:
            pass

    def _query_user_list(self):
        try:
            self._set_query_status("查询中...", "orange")
            try:
                self.query_btn.config(state=tk.DISABLED)
            except Exception:
                pass
            conn = self._db_connect()
            if not conn:
                messagebox.showerror("失败","数据库连接失败，请检查依赖或参数")
                self._set_query_status("查询失败", "red")
                return
            cur = conn.cursor()
            dept = self.dept_name_entry.get().strip()
            emp = self.emp_name_entry.get().strip()
            gender = self.gender_var.get()
            fa = self.fa_var.get()
            tags = self._get_selected_tags()
            where = ["1=1"]
            params = []
            if dept:
                where.append("d.name LIKE %s")
                params.append(f"%{dept}%")
            if emp:
                where.append("y.name LIKE %s")
                params.append(f"%{emp}%")
            if gender and gender != 'all':
                where.append("c.gender=%s")
                params.append(int(gender))
            if fa == 'bound':
                where.append("c.fund_account IS NOT NULL AND c.fund_account<>''")
            elif fa == 'unbound':
                where.append("(c.fund_account IS NULL OR c.fund_account='')")
            if tags:
                where.append(
                    "c.external_userid IN ("
                    "SELECT t.external_userid COLLATE utf8mb4_0900_ai_ci "
                    "FROM dwd_m_wework_customer_tag t "
                    "WHERE t.tag_name IN (" + ",".join(["%s"]*len(tags)) + ")"
                    ")"
                )
                params.extend(tags)
            where_sql = " AND ".join(where)
            sort_col = self.sort_col_var.get() or 'update_at'
            sort_dir = self.sort_dir_var.get() or 'DESC'
            page_size = int(self.page_size_var.get() or 20)
            page = getattr(self, '_page_index', 1)
            offset = (page-1)*page_size
            count_sql = (
                "SELECT COUNT(DISTINCT c.external_userid) "
                "FROM dwd_m_wework_customerinfo c "
                "LEFT JOIN dwd_m_wework_yginfo y ON y.userid=c.userid "
                "LEFT JOIN dwd_m_wework_deptinfo d ON d.id=y.main_department "
                f"WHERE {where_sql}"
            )
            self._debug_print_sql(count_sql, params)
            cur.execute(count_sql, params)
            total = cur.fetchone()[0]
            self.total_label_var.set(f"总数: {total}")
            self.page_info_var.set(f"第 {page} 页")
            sql = (
                "SELECT c.external_userid,c.name,c.gender,c.fund_account,c.corp_name,c.corp_full_name,c.position,c.unionid,c.update_at,"
                "y.name AS employee_name,d.name AS dept_name "
                "FROM dwd_m_wework_customerinfo c "
                "LEFT JOIN dwd_m_wework_yginfo y ON y.userid=c.userid "
                "LEFT JOIN dwd_m_wework_deptinfo d ON d.id=y.main_department "
                f"WHERE {where_sql} "
                f"ORDER BY {sort_col} {sort_dir} "
                "LIMIT %s OFFSET %s"
            )
            self._debug_print_sql(sql, params + [page_size, offset])
            cur.execute(sql, params + [page_size, offset])
            rows = cur.fetchall()
            conn.close()
            for item in self.user_tree.get_children():
                self.user_tree.delete(item)
            if not rows:
                self._set_query_status("未查询到相关数据", "grey")
                messagebox.showinfo("提示", "未查询到相关数据")
            else:
                for r in rows:
                    self.user_tree.insert('', tk.END, values=r)
                self._set_query_status("", "")
        except Exception as e:
            messagebox.showerror("失败", str(e))
            self._set_query_status("查询失败", "red")
        finally:
            try:
                self.query_btn.config(state=tk.NORMAL)
            except Exception:
                pass

    def _set_query_status(self, text: str, color: str):
        try:
            if not hasattr(self, 'query_status_var'):
                self.query_status_var = tk.StringVar(value="")
                if hasattr(self, 'user_list_frame'):
                    bar = ttk.Frame(self.user_list_frame)
                    bar.pack(fill=tk.X, pady=(0, 0))
                    self.query_status_label = ttk.Label(bar, textvariable=self.query_status_var)
                    self.query_status_label.pack(side=tk.LEFT)
            self.query_status_var.set(text)
            try:
                self.query_status_label.config(foreground=color or "black")
            except Exception:
                pass
        except Exception:
            pass

    def _debug_print_sql(self, sql: str, params: list):
        try:
            if self.debug_enabled_var.get():
                def q(v):
                    if isinstance(v, (int, float)):
                        return str(v)
                    return "'" + str(v).replace("'","''") + "'"
                s = sql
                out = s + "\nParams: [" + ", ".join(q(p) for p in params) + "]"
                print(out)
                try:
                    self.log_message(out)
                except Exception:
                    pass
        except Exception:
            pass

    def enter_hotkey_validation(self):
        """进入快捷键监听验证模式"""
        try:
            self._validation_active = True
            self._validation_confirmed = False
            self._show_validation_window()
        except Exception:
            pass

    def _show_validation_window(self):
        """显示验证提示窗并等待按键"""
        try:
            if hasattr(self, 'validation_win') and self.validation_win and tk.Toplevel.winfo_exists(self.validation_win):
                return
            self.validation_win = tk.Toplevel(self.root)
            self.validation_win.title("快捷键验证")
            ttk.Label(self.validation_win, text="请按下刚设置的任意快捷键进行验证").pack(padx=10, pady=(10, 5))
            self.validation_status_var = tk.StringVar(value="等待按键...")
            ttk.Label(self.validation_win, textvariable=self.validation_status_var, foreground="orange").pack(padx=10, pady=(0, 10))
            self.validation_confirm_btn = ttk.Button(self.validation_win, text="确认", command=self._confirm_validation, state=tk.DISABLED)
            self.validation_confirm_btn.pack(padx=10, pady=(0, 10))
            try:
                self.validation_win.attributes('-topmost', True)
                self.validation_win.attributes('-topmost', False)
            except Exception:
                pass
        except Exception:
            pass

    def _on_hotkey_event(self, name: str):
        """收到热键事件后更新提示"""
        try:
            if getattr(self, '_validation_active', False) and not getattr(self, '_validation_confirmed', False):
                self.validation_status_var.set("快捷键监听成功")
                try:
                    self.validation_confirm_btn.configure(state=tk.NORMAL)
                except Exception:
                    pass
        except Exception:
            pass

    def _confirm_validation(self):
        """确认验证成功后关闭提示窗"""
        try:
            self._validation_confirmed = True
            self._validation_active = False
            try:
                if hasattr(self, 'validation_win'):
                    self.validation_win.destroy()
            except Exception:
                pass
            self.log_message("快捷键监听成功，设置完成")
        except Exception:
            pass

    def download_template(self):
        try:
            src_path = self.resource_path('examples', 'customers.xlsx')
            if not os.path.exists(src_path):
                messagebox.showerror("错误", "未找到模板: examples/customers.xlsx")
                return
            target = filedialog.asksaveasfilename(title="保存模板为", defaultextension=".xlsx", initialfile="customers.xlsx", filetypes=[("Excel文件", "*.xlsx")])
            if not target:
                return
            win = tk.Toplevel(self.root)
            win.title("下载模板")
            pvar = tk.DoubleVar(value=0)
            ttk.Label(win, text="下载进度").pack(padx=10, pady=(10,5))
            pbar = ttk.Progressbar(win, variable=pvar, maximum=100)
            pbar.pack(fill=tk.X, padx=10, pady=(0,10))
            def worker():
                try:
                    total = os.path.getsize(src_path)
                    copied = 0
                    with open(src_path, 'rb') as rf, open(target, 'wb') as wf:
                        while True:
                            chunk = rf.read(1024 * 64)
                            if not chunk:
                                break
                            wf.write(chunk)
                            copied += len(chunk)
                            pct = (copied / total) * 100 if total else 100
                            self.root.after(0, pvar.set, pct)
                    self.root.after(0, win.destroy)
                    self.root.after(0, lambda: messagebox.showinfo("完成", "模板下载完成"))
                    self.log_message("模板下载完成")
                except Exception as e:
                    self.root.after(0, win.destroy)
                    self.root.after(0, lambda: messagebox.showerror("错误", f"下载失败: {str(e)}"))
                    self.log_message(f"模板下载失败: {str(e)}", "error")
            threading.Thread(target=worker, daemon=True).start()
            self.log_message("开始下载模板")
        except Exception as e:
            messagebox.showerror("错误", f"下载失败: {str(e)}")
            self.log_message(f"下载失败: {str(e)}", "error")

def main():
    """主函数"""
    try:
        # 创建应用
        app = MainWindow()
        
        # 运行应用
        app.run()
        
    except Exception as e:
        print(f"应用程序启动失败: {e}")
        messagebox.showerror("错误", f"应用程序启动失败: {e}")

if __name__ == '__main__':
    main()
