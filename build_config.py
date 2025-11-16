# PyInstaller 构建配置文件

import sys
import os
from pathlib import Path

# 获取项目根目录
project_root = Path(__file__).parent

# 基础配置
a = Analysis(
    ['main.py'],  # 主程序入口
    pathex=[str(project_root)],
    binaries=[],
    datas=[
        # 添加配置文件
        ('config.ini', '.'),
        # 添加示例Excel文件
        ('examples/customers.xlsx', 'examples'),
        # 添加图标文件
        ('assets/icon.ico', 'assets'),
        # 添加文档
        ('docs/user_manual.pdf', 'docs'),
        ('docs/error_codes.md', 'docs'),
    ],
    hiddenimports=[
        # PyQt5相关
        'PyQt5.QtCore',
        'PyQt5.QtGui', 
        'PyQt5.QtWidgets',
        'PyQt5.sip',
        
        # 数据处理相关
        'pandas',
        'openpyxl',
        'openpyxl.cell._writer',
        'openpyxl.reader.excel',
        'openpyxl.workbook',
        'openpyxl.worksheet',
        'openpyxl.writer',
        'openpyxl.writer.theme',
        
        # Windows自动化相关
        'pywinauto',
        'pywinauto.application',
        'pywinauto.controls',
        'pywinauto.controls.win32_controls',
        'pywinauto.controls.uia_controls',
        'pywinauto.findwindows',
        'pywinauto.timings',
        'pywinauto.win32functions',
        
        # UI自动化相关
        'uiautomation',
        'uiautomation.uiautomation',
        
        # 剪贴板相关
        'pyperclip',
        
        # 其他依赖
        'win32gui',
        'win32con',
        'win32api',
        'win32process',
        'win32event',
        'win32com',
        'win32com.client',
        'pythoncom',
        'threading',
        'queue',
        'logging',
        'configparser',
        'datetime',
        'time',
        'os',
        'sys',
        'pathlib',
        'typing',
        'enum',
        'dataclasses',
        'json',
        'tempfile',
        'shutil',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

# 纯Python库配置
pyz = PYZ(a.pure, a.zipped_data, cipher=None)

# 可执行文件配置
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='WeWorkAutoSender',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # 不显示控制台窗口
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/icon.ico',  # 应用程序图标
)

# 创建安装包配置文件
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='WeWorkAutoSender',
)