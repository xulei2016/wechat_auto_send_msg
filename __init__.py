# 项目根目录初始化文件

# 确保src目录被识别为Python包
import os
import sys

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 创建必要的目录
directories = [
    'logs',
    'config', 
    'data',
    'temp',
    'backup'
]

for directory in directories:
    if not os.path.exists(directory):
        os.makedirs(directory)

print(f"企业微信自动化消息发送软件 v1.1.59")
print(f"项目路径: {project_root}")
print(f"Python版本: {sys.version}")