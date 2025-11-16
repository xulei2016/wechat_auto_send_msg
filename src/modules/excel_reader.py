# Excel数据读取模块

import pandas as pd
import os
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
import json
import time

class ExcelDataReader:
    """Excel数据读取器"""
    
    def __init__(self, file_path: str, sheet_name: Optional[str] = None):
        self.file_path = file_path
        self.sheet_name = sheet_name
        self.logger = logging.getLogger(__name__)
        self.df = None
        self.headers = []
        try:
            import threading
            self._lock = threading.Lock()
        except Exception:
            self._lock = None
        
    def validate_file(self) -> bool:
        """验证Excel文件"""
        try:
            if not os.path.exists(self.file_path):
                raise FileNotFoundError(f"文件不存在: {self.file_path}")
            
            if not self.file_path.lower().endswith(('.xlsx', '.xls')):
                raise ValueError("只支持.xlsx和.xls格式的Excel文件")
            
            # 尝试读取文件头
            with pd.ExcelFile(self.file_path) as xls:
                if self.sheet_name and self.sheet_name not in xls.sheet_names:
                    raise ValueError(f"工作表 '{self.sheet_name}' 不存在")
            
            return True
            
        except Exception as e:
            self.logger.error(f"文件验证失败: {e}")
            return False
    
    def read_data(self) -> bool:
        """读取Excel数据"""
        try:
            if not self.validate_file():
                return False
            
            # 读取Excel文件
            if self.sheet_name:
                self.df = pd.read_excel(self.file_path, sheet_name=self.sheet_name)
            else:
                self.df = pd.read_excel(self.file_path)
            
            # 处理返回字典的情况（某些pandas版本）
            if isinstance(self.df, dict):
                self.df = next(iter(self.df.values()))
            
            # 获取列名
            self.headers = list(self.df.columns)
            
            self.logger.info(f"成功读取Excel文件: {self.file_path}")
            self.logger.info(f"数据行数: {len(self.df)}, 列数: {len(self.df.columns)}")
            self.logger.info(f"列名: {', '.join(self.headers)}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"读取Excel文件失败: {e}")
            return False
    
    def detect_columns(self) -> Dict[str, int]:
        """自动识别客户昵称列和消息内容列"""
        if self.df is None:
            return {}
        
        detected_columns = {}
        
        # 关键词匹配
        name_keywords = ['昵称', '姓名', '客户', '联系人', 'name', 'customer', 'client']
        message_keywords = ['消息', '内容', '文本', 'message', 'content', 'text', 'msg']
        
        # 检测客户昵称列
        for i, col in enumerate(self.headers):
            col_str = str(col).lower()
            for keyword in name_keywords:
                if keyword in col_str:
                    detected_columns['customer_name'] = i
                    break
        
        # 检测消息内容列
        for i, col in enumerate(self.headers):
            col_str = str(col).lower()
            for keyword in message_keywords:
                if keyword in col_str:
                    detected_columns['message_content'] = i
                    break
        
        # 如果自动检测失败，使用前两个列作为默认
        if 'customer_name' not in detected_columns and len(self.headers) > 0:
            detected_columns['customer_name'] = 0
        
        if 'message_content' not in detected_columns and len(self.headers) > 1:
            detected_columns['message_content'] = 1
        
        self.logger.info(f"检测到的列: {detected_columns}")
        return detected_columns
    
    def get_customer_data(self, start_row: int = 0, detected_columns: Dict[str, int] = None) -> List[Dict[str, Any]]:
        """获取客户数据列表"""
        if self.df is None:
            return []
        
        if detected_columns is None:
            detected_columns = self.detect_columns()
        
        customer_name_idx = detected_columns.get('customer_name', 0)
        message_content_idx = detected_columns.get('message_content', 1)
        
        customers = []
        
        for i in range(start_row, len(self.df)):
            try:
                # 获取客户昵称和消息内容
                customer_name = self._normalize_value(self.df.iloc[i, customer_name_idx])
                message_content = self._normalize_value(self.df.iloc[i, message_content_idx])
                
                # 跳过空数据
                if not customer_name or not message_content:
                    self.logger.warning(f"第 {i+1} 行数据不完整，跳过")
                    continue
                
                customer_data = {
                    'row_index': i,
                    'customer_name': customer_name,
                    'message_content': message_content,
                    'raw_data': self.df.iloc[i].to_dict()
                }
                
                # 如果存在结果列，获取之前的发送结果
                if '发送结果' in self.df.columns:
                    send_result = self._normalize_value(self.df.iloc[i]['发送结果'])
                    customer_data['previous_result'] = send_result
                
                customers.append(customer_data)
                
            except Exception as e:
                self.logger.error(f"处理第 {i+1} 行数据时出错: {e}")
                continue
        
        self.logger.info(f"获取到 {len(customers)} 条有效客户数据")
        return customers
    
    def _normalize_value(self, value) -> str:
        """标准化数据值"""
        if pd.isna(value):
            return ''
        
        str_value = str(value).strip()
        if str_value.lower() == 'nan':
            return ''
        
        return str_value
    
    def update_send_result(self, row_index: int, result: str, result_column: str = '发送结果'):
        """更新发送结果到Excel文件"""
        try:
            if self.df is None or row_index >= len(self.df):
                return False
            
            # 确保结果列存在
            if result_column not in self.df.columns:
                self.df[result_column] = ''
            
            # 更新结果
            self.df.at[self.df.index[row_index], result_column] = result
            
            # 保存文件
            self.df.to_excel(self.file_path, index=False)
            
            self.logger.info(f"更新第 {row_index + 1} 行发送结果: {result}")
            return True
            
        except Exception as e:
            self.logger.error(f"更新发送结果失败: {e}")
            return False

    def update_status(self, row_index: int, status: str, remark: object = '', ts_column: str = '发送时间', status_column: str = '发送状态', remark_column: str = '备注') -> bool:
        try:
            if self.df is None or row_index >= len(self.df):
                return False
            # 确保列存在
            for col in (status_column, ts_column, remark_column):
                if col not in self.df.columns:
                    self.df[col] = ''
            # 写入值
            now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            self.df.at[self.df.index[row_index], status_column] = status
            self.df.at[self.df.index[row_index], ts_column] = now
            try:
                if isinstance(remark, (dict, list)):
                    remark_text = json.dumps(remark, ensure_ascii=False)
                else:
                    remark_text = str(remark)
            except Exception:
                remark_text = str(remark)
            self.df.at[self.df.index[row_index], remark_column] = remark_text
            ok = False
            for i in range(3):
                try:
                    if self._lock:
                        with self._lock:
                            self.df.to_excel(self.file_path, index=False)
                    else:
                        self.df.to_excel(self.file_path, index=False)
                    ok = True
                    break
                except Exception as e:
                    self.logger.warning(f"写入失败重试({i+1}/3): {e}")
                    time.sleep(0.2 * (i + 1))
            if not ok:
                try:
                    backup = self.file_path + ".tmp.xlsx"
                    self.df.to_excel(backup, index=False)
                    self.logger.warning(f"已写入备份文件: {backup}")
                except Exception:
                    pass
                return False
            try:
                verify_df = pd.read_excel(self.file_path)
                if status_column in verify_df.columns and remark_column in verify_df.columns and ts_column in verify_df.columns:
                    vrow = verify_df.iloc[row_index]
                    if str(vrow[status_column]) != status or str(vrow[remark_column]) != remark_text:
                        self.logger.warning("写入完整性验证失败")
                        return False
            except Exception:
                pass
            self.logger.info(f"回写第 {row_index + 1} 行状态: {status} 备注: {remark}")
            return True
        except Exception as e:
            self.logger.error(f"回写状态失败: {e}")
            return False
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取数据统计信息"""
        if self.df is None:
            return {}
        
        stats = {
            'total_rows': len(self.df),
            'columns': len(self.df.columns),
            'headers': self.headers,
            'file_path': self.file_path,
            'sheet_name': self.sheet_name or '默认工作表'
        }
        
        # 如果存在发送结果列，统计发送情况
        if '发送结果' in self.df.columns:
            results = self.df['发送结果'].fillna('').astype(str)
            success_count = sum(1 for result in results if '成功' in result)
            failure_count = sum(1 for result in results if '失败' in result)
            
            stats['success_count'] = success_count
            stats['failure_count'] = failure_count
            stats['pending_count'] = len(results) - success_count - failure_count
        
        return stats
    
    def validate_customer_data(self, customer_data: List[Dict[str, Any]]) -> List[str]:
        """验证客户数据的有效性"""
        validation_errors = []
        
        for i, customer in enumerate(customer_data):
            customer_name = customer.get('customer_name', '')
            message_content = customer.get('message_content', '')
            
            if not customer_name:
                validation_errors.append(f"第 {i+1} 条: 客户昵称为空")
            
            if not message_content:
                validation_errors.append(f"第 {i+1} 条: 消息内容为空")
            
            if len(customer_name) > 50:
                validation_errors.append(f"第 {i+1} 条: 客户昵称过长（超过50字符）")
            
            if len(message_content) > 500:
                validation_errors.append(f"第 {i+1} 条: 消息内容过长（超过500字符）")
        
        return validation_errors
