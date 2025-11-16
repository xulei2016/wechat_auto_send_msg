# 测试运行脚本

import unittest
import sys
import os

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

def run_all_tests():
    """运行所有测试"""
    # 创建测试套件
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # 添加测试模块
    test_modules = [
        'tests.test_excel_reader',
        'tests.test_wework_controller', 
        'tests.test_task_engine'
    ]
    
    for module_name in test_modules:
        try:
            module = __import__(module_name, fromlist=[''])
            tests = loader.loadTestsFromModule(module)
            suite.addTests(tests)
            print(f"✓ 加载测试模块: {module_name}")
        except ImportError as e:
            print(f"✗ 无法加载测试模块 {module_name}: {e}")
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 输出测试结果统计
    print("\n" + "="*60)
    print("测试结果统计:")
    print(f"运行测试数: {result.testsRun}")
    print(f"成功: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"失败: {len(result.failures)}")
    print(f"错误: {len(result.errors)}")
    
    if result.failures:
        print("\n失败的测试:")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback}")
    
    if result.errors:
        print("\n出错的测试:")
        for test, traceback in result.errors:
            print(f"- {test}: {traceback}")
    
    return result.wasSuccessful()

def run_specific_test(test_class_name):
    """运行特定测试类"""
    try:
        # 动态导入测试类
        module_name, class_name = test_class_name.rsplit('.', 1)
        module = __import__(module_name, fromlist=[class_name])
        test_class = getattr(module, class_name)
        
        # 创建测试套件并运行
        suite = unittest.TestLoader().loadTestsFromTestCase(test_class)
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        
        return result.wasSuccessful()
        
    except Exception as e:
        print(f"运行测试 {test_class_name} 失败: {e}")
        return False

if __name__ == '__main__':
    if len(sys.argv) > 1:
        # 运行特定测试
        test_class = sys.argv[1]
        success = run_specific_test(test_class)
    else:
        # 运行所有测试
        success = run_all_tests()
    
    # 退出码
    sys.exit(0 if success else 1)