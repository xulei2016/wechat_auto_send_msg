# 单元测试 - Excel数据读取模块

import unittest
import pandas as pd
import os
import tempfile
from src.modules.excel_reader import ExcelDataReader
from src.utils.exceptions import ExcelReadException

class TestExcelDataReader(unittest.TestCase):
    """Excel数据读取器测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.test_data = {
            '客户昵称': ['张三', '李四', '王五', '赵六'],
            '消息内容': ['您好，这是第一条测试消息', '第二条测试消息', '第三条消息', '第四条消息'],
            '备注': ['VIP客户', '普通客户', '重要客户', '新客户']
        }
        
        # 创建临时Excel文件
        self.temp_dir = tempfile.mkdtemp()
        self.test_file = os.path.join(self.temp_dir, 'test_customers.xlsx')
        
        df = pd.DataFrame(self.test_data)
        df.to_excel(self.test_file, index=False)
    
    def tearDown(self):
        """测试后清理"""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        if os.path.exists(self.temp_dir):
            os.rmdir(self.temp_dir)
    
    def test_validate_file_success(self):
        """测试文件验证成功"""
        reader = ExcelDataReader(self.test_file)
        self.assertTrue(reader.validate_file())
    
    def test_validate_file_not_found(self):
        """测试文件不存在"""
        reader = ExcelDataReader('non_existent_file.xlsx')
        self.assertFalse(reader.validate_file())
    
    def test_validate_file_invalid_format(self):
        """测试无效文件格式"""
        # 创建一个非Excel文件
        invalid_file = os.path.join(self.temp_dir, 'invalid.txt')
        with open(invalid_file, 'w') as f:
            f.write('This is not an Excel file')
        
        reader = ExcelDataReader(invalid_file)
        self.assertFalse(reader.validate_file())
        
        os.remove(invalid_file)
    
    def test_read_data_success(self):
        """测试成功读取数据"""
        reader = ExcelDataReader(self.test_file)
        self.assertTrue(reader.read_data())
        self.assertIsNotNone(reader.df)
        self.assertEqual(len(reader.df), 4)
        self.assertEqual(len(reader.headers), 3)
    
    def test_detect_columns_success(self):
        """测试自动检测列"""
        reader = ExcelDataReader(self.test_file)
        reader.read_data()
        
        detected_columns = reader.detect_columns()
        self.assertIn('customer_name', detected_columns)
        self.assertIn('message_content', detected_columns)
        self.assertEqual(detected_columns['customer_name'], 0)  # 第一列
        self.assertEqual(detected_columns['message_content'], 1)  # 第二列
    
    def test_get_customer_data_success(self):
        """测试获取客户数据"""
        reader = ExcelDataReader(self.test_file)
        reader.read_data()
        
        customer_data = reader.get_customer_data()
        self.assertEqual(len(customer_data), 4)
        
        # 检查第一条数据
        first_customer = customer_data[0]
        self.assertEqual(first_customer['customer_name'], '张三')
        self.assertEqual(first_customer['message_content'], '您好，这是第一条测试消息')
        self.assertEqual(first_customer['row_index'], 0)
    
    def test_get_customer_data_with_start_row(self):
        """测试从指定行开始获取数据"""
        reader = ExcelDataReader(self.test_file)
        reader.read_data()
        
        customer_data = reader.get_customer_data(start_row=2)
        self.assertEqual(len(customer_data), 2)  # 从第3行开始，共2条数据
        
        first_customer = customer_data[0]
        self.assertEqual(first_customer['customer_name'], '王五')
        self.assertEqual(first_customer['row_index'], 2)
    
    def test_normalize_value(self):
        """测试数据标准化"""
        reader = ExcelDataReader(self.test_file)
        
        # 测试空值
        self.assertEqual(reader._normalize_value(None), '')
        self.assertEqual(reader._normalize_value(pd.NA), '')
        self.assertEqual(reader._normalize_value(float('nan')), '')
        
        # 测试字符串
        self.assertEqual(reader._normalize_value('  测试  '), '测试')
        self.assertEqual(reader._normalize_value('NaN'), '')
        self.assertEqual(reader._normalize_value('nan'), '')
    
    def test_update_send_result(self):
        """测试更新发送结果"""
        reader = ExcelDataReader(self.test_file)
        reader.read_data()
        
        # 更新第一条数据的发送结果
        result = reader.update_send_result(0, '发送成功')
        self.assertTrue(result)
        
        # 重新读取文件验证
        reader2 = ExcelDataReader(self.test_file)
        reader2.read_data()
        self.assertEqual(reader2.df.iloc[0]['发送结果'], '发送成功')
    
    def test_get_statistics(self):
        """测试获取统计信息"""
        reader = ExcelDataReader(self.test_file)
        reader.read_data()
        
        stats = reader.get_statistics()
        self.assertEqual(stats['total_rows'], 4)
        self.assertEqual(stats['columns'], 3)
        self.assertEqual(len(stats['headers']), 3)
        self.assertEqual(stats['file_path'], self.test_file)
    
    def test_validate_customer_data(self):
        """测试客户数据验证"""
        reader = ExcelDataReader(self.test_file)
        reader.read_data()
        
        customer_data = reader.get_customer_data()
        validation_errors = reader.validate_customer_data(customer_data)
        
        # 有效数据应该没有验证错误
        self.assertEqual(len(validation_errors), 0)
        
        # 测试无效数据
        invalid_data = [
            {'customer_name': '', 'message_content': '消息内容'},  # 空客户名
            {'customer_name': '客户', 'message_content': ''},      # 空消息内容
            {'customer_name': 'A' * 60, 'message_content': '消息'}, # 客户名过长
            {'customer_name': '客户', 'message_content': 'A' * 600}  # 消息内容过长
        ]
        
        validation_errors = reader.validate_customer_data(invalid_data)
        self.assertGreater(len(validation_errors), 0)

class TestExcelDataReaderEdgeCases(unittest.TestCase):
    """边界情况测试"""
    
    def test_empty_excel_file(self):
        """测试空Excel文件"""
        temp_dir = tempfile.mkdtemp()
        empty_file = os.path.join(temp_dir, 'empty.xlsx')
        
        # 创建空DataFrame
        df = pd.DataFrame()
        df.to_excel(empty_file, index=False)
        
        reader = ExcelDataReader(empty_file)
        self.assertTrue(reader.read_data())
        self.assertEqual(len(reader.df), 0)
        
        os.remove(empty_file)
        os.rmdir(temp_dir)
    
    def test_excel_with_missing_data(self):
        """测试包含缺失数据的Excel文件"""
        temp_dir = tempfile.mkdtemp()
        missing_data_file = os.path.join(temp_dir, 'missing_data.xlsx')
        
        # 创建包含缺失数据的DataFrame
        data = {
            '客户昵称': ['张三', None, '王五', ''],
            '消息内容': ['消息1', '消息2', None, '消息4']
        }
        df = pd.DataFrame(data)
        df.to_excel(missing_data_file, index=False)
        
        reader = ExcelDataReader(missing_data_file)
        reader.read_data()
        
        customer_data = reader.get_customer_data()
        # 应该只获取完整的数据
        self.assertEqual(len(customer_data), 1)  # 只有第4条数据是完整的
        self.assertEqual(customer_data[0]['customer_name'], '消息4')  # 注意这里会取到消息内容
        
        os.remove(missing_data_file)
        os.rmdir(temp_dir)
    
    def test_excel_with_special_characters(self):
        """测试包含特殊字符的Excel文件"""
        temp_dir = tempfile.mkdtemp()
        special_file = os.path.join(temp_dir, 'special_chars.xlsx')
        
        # 创建包含特殊字符的DataFrame
        data = {
            '客户昵称': ['张三', '李四@#$%', '王五', '赵六'],
            '消息内容': ['普通消息', '特殊字符消息!@#$%^&*()', '中文消息', 'Emoji消息 😊']
        }
        df = pd.DataFrame(data)
        df.to_excel(special_file, index=False)
        
        reader = ExcelDataReader(special_file)
        reader.read_data()
        
        customer_data = reader.get_customer_data()
        self.assertEqual(len(customer_data), 4)
        
        # 检查特殊字符是否正确处理
        second_customer = customer_data[1]
        self.assertEqual(second_customer['customer_name'], '李四@#$%')
        self.assertEqual(second_customer['message_content'], '特殊字符消息!@#$%^&*()')
        
        os.remove(special_file)
        os.rmdir(temp_dir)

if __name__ == '__main__':
    unittest.main()