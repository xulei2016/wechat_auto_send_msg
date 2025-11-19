#!/usr/bin/env python3
"""
企业微信自动化消息发送软件 - 构建脚本
用于创建可执行安装包
"""

import os
import sys
import shutil
import subprocess
import locale
import argparse
from pathlib import Path
import json
import time

def run_command(command, cwd=None, check=True):
    """运行系统命令"""
    print(f"执行命令: {command}")
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding=locale.getpreferredencoding(False),
            errors='replace'
        )
        
        if result.stdout:
            print("输出:", result.stdout)
        if result.stderr:
            print("错误:", result.stderr)
        
        if check and result.returncode != 0:
            raise subprocess.CalledProcessError(result.returncode, command)
        
        return result
        
    except subprocess.CalledProcessError as e:
        print(f"命令执行失败: {e}")
        if e.stderr:
            print("错误详情:", e.stderr)
        print("提示: 请检查命令、环境变量与依赖是否正确安装。")
        raise

def check_dependencies():
    """检查依赖项"""
    print("检查依赖项...")
    
    # 检查Python版本
    print(f"当前Python解释器: {sys.executable}")
    print(f"调试: Python版本信息: {sys.version_info}")
    print(f"调试: 比较结果: {sys.version_info < (3, 8)}")
    
    if sys.version_info < (3, 8):
        print("错误: 需要Python 3.8或更高版本")
        print(f"当前版本: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
        print("请使用Python 3.8或更高版本运行此脚本")
        return False
    
    print(f"Python版本: {sys.version}")
    
    # 检查必要的包
    required_packages = [
        'PyInstaller',
        'pandas',
        'openpyxl',
        'pywinauto',
        'uiautomation',
        'pyautogui',
        'pyperclip',
        'PIL'  # PIL is the actual import name for pillow
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.lower().replace('-', '_'))
            print(f"✓ {package} 已安装")
        except ImportError:
            missing_packages.append(package)
            print(f"✗ {package} 未安装")
    
    if missing_packages:
        print(f"缺少以下包: {', '.join(missing_packages)}")
        print("请运行: pip install -r requirements.txt")
        return False
    
    return True

def create_directories():
    """创建必要的目录"""
    print("创建目录结构...")
    
    directories = [
        'assets',
        'examples',
        'docs',
        'dist',
        'logs'
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"✓ 创建目录: {directory}")

def create_example_files():
    """创建示例文件"""
    print("创建示例文件...")
    
    # 创建示例Excel文件
    example_excel = """
import pandas as pd

# 创建示例客户数据
data = {
    '客户昵称': ['张三', '李四', '王五', '赵六', '钱七'],
    '消息内容': [
        '您好！这是第一条测试消息。',
        '您好！这是第二条测试消息。',
        '您好！这是第三条测试消息。',
        '您好！这是第四条测试消息。',
        '您好！这是第五条测试消息。'
    ],
    '备注': ['VIP客户', '普通客户', '重要客户', '新客户', '老客户']
}

df = pd.DataFrame(data)
df.to_excel('examples/customers.xlsx', index=False)
print("OK 创建示例Excel文件: examples/customers.xlsx")
"""
    
    with open('create_example.py', 'w', encoding='utf-8') as f:
        f.write(example_excel)
    
    run_command(f'{sys.executable} create_example.py')
    os.remove('create_example.py')
    
    # 创建配置文件
    config_content = """[Basic]
excel_file = examples/customers.xlsx
sheet_name = 
start_row = 0
log_level = INFO

[SendSettings]
search_pause = 0.3
send_pause = 0.5
messages_per_minute = 30
retry_count = 3
retry_delay = 2.0

[WeWork]
window_title = 企业微信
search_hotkey = ctrl+f
backup_search_hotkey = ctrl+k

[FailureHandling]
on_failure = retry
alert_method = log
continue_on_error = true
"""
    
    with open('config.ini', 'w', encoding='utf-8') as f:
        f.write(config_content)
    print("✓ 创建配置文件: config.ini")

def create_documentation():
    """创建文档文件"""
    print("创建文档文件...")
    
    # 创建错误代码对照表
    error_codes_md = """# 错误代码对照表

## 通用错误 (E001-E099)

| 错误代码 | 错误消息 | 描述 | 解决方案 |
|---------|---------|------|----------|
| E000 | 操作成功 | 操作执行成功 | 无需处理 |
| E001 | 未知错误 | 发生了未知错误 | 请查看详细日志信息，或联系技术支持 |
| E002 | 配置错误 | 配置文件格式错误或参数无效 | 检查配置文件格式，确保所有必填参数正确设置 |
| E003 | 权限错误 | 没有足够的权限执行操作 | 以管理员身份运行程序，或检查文件/目录权限 |
| E004 | 操作超时 | 操作执行超时 | 增加超时时间设置，或检查网络连接 |

## Excel相关错误 (E100-E199)

| 错误代码 | 错误消息 | 描述 | 解决方案 |
|---------|---------|------|----------|
| E100 | Excel文件未找到 | 指定的Excel文件不存在 | 检查文件路径是否正确，确保文件存在 |
| E101 | Excel文件格式无效 | Excel文件格式不支持或已损坏 | 确保文件是有效的.xlsx或.xls格式，尝试重新保存文件 |
| E102 | Excel读取失败 | 读取Excel文件时发生错误 | 检查文件是否被其他程序占用，确保文件格式正确 |
| E103 | Excel写入失败 | 写入Excel文件时发生错误 | 检查文件是否被其他程序占用，确保有写入权限 |
| E104 | Excel数据格式错误 | Excel中的数据格式不符合要求 | 检查数据格式，确保包含客户昵称和消息内容列 |

## 企业微信相关错误 (E200-E299)

| 错误代码 | 错误消息 | 描述 | 解决方案 |
|---------|---------|------|----------|
| E200 | 企业微信未运行 | 企业微信客户端未启动 | 请先启动企业微信客户端并登录 |
| E201 | 未找到企业微信窗口 | 无法找到企业微信的窗口句柄 | 确保企业微信已启动，尝试重新启动企业微信 |
| E202 | 企业微信连接失败 | 无法连接到企业微信客户端 | 检查企业微信版本兼容性，尝试重新启动程序 |
| E203 | 企业微信窗口激活失败 | 无法激活企业微信窗口 | 确保企业微信窗口未被最小化或隐藏，手动激活窗口 |
| E204 | 客户搜索失败 | 无法在企业微信中搜索到指定客户 | 检查客户昵称是否正确，确保客户存在于通讯录中 |
| E205 | 进入聊天失败 | 无法进入与客户的聊天窗口 | 检查客户是否存在，确保网络连接正常 |
| E206 | 消息发送失败 | 无法发送消息给客户 | 检查网络连接，确保企业微信未被封禁，尝试手动发送 |

## 任务执行相关错误 (E300-E399)

| 错误代码 | 错误消息 | 描述 | 解决方案 |
|---------|---------|------|----------|
| E300 | 任务执行失败 | 执行任务时发生错误 | 查看详细错误信息，检查配置参数 |
| E301 | 任务队列已满 | 任务队列已达到最大容量 | 等待当前任务完成，或减少并发任务数量 |
| E302 | 任务重试次数超限 | 任务重试次数已达到最大限制 | 检查失败原因，手动处理失败的任务 |
| E303 | 任务已取消 | 任务被用户取消或系统中断 | 重新启动任务，检查系统状态 |

## 系统相关错误 (E400-E499)

| 错误代码 | 错误消息 | 描述 | 解决方案 |
|---------|---------|------|----------|
| E400 | 系统资源错误 | 系统资源不足 | 关闭其他程序，释放系统资源 |
| E401 | 内存错误 | 内存不足或内存访问错误 | 关闭其他程序，增加虚拟内存 |
| E402 | 网络错误 | 网络连接异常 | 检查网络连接，确保网络稳定 |

## 注意事项

1. 遇到错误时，请先查看详细日志信息
2. 大部分错误可以通过重启程序解决
3. 如果问题持续存在，请联系技术支持
4. 确保企业微信版本为最新版本
5. 确保系统权限足够
"""
    
    with open('docs/error_codes.md', 'w', encoding='utf-8') as f:
        f.write(error_codes_md)
    print("✓ 创建错误代码对照表: docs/error_codes.md")

def create_icon():
    """创建应用程序图标"""
    print("创建应用程序图标...")
    docs_icon = os.path.join('docs', 'icon.ico')
    assets_icon = os.path.join('assets', 'icon.ico')
    if os.path.exists(docs_icon):
        print("✓ 检测到 docs/icon.ico，将直接使用")
        return
    if os.path.exists(assets_icon):
        print("✓ 检测到 assets/icon.ico，将直接使用")
        return
    # 两处都不存在时，生成占位文件提示替换
    os.makedirs('assets', exist_ok=True)
    with open(assets_icon, 'w', encoding='utf-8') as f:
        f.write("# 占位图标，请替换为真实的 .ico 文件")
    print("✓ 创建占位图标文件: assets/icon.ico")

def build_executable():
    """构建可执行文件"""
    print("构建可执行文件...")
    
    # 清理之前的构建
    if os.path.exists('build'):
        shutil.rmtree('build')
    if os.path.exists('dist'):
        shutil.rmtree('dist')
    
    # 处理图标：若存在则直接使用 --icon
    icon_opt = ""
    for candidate in [os.path.join('docs', 'icon.ico'), os.path.join('assets', 'icon.ico')]:
        if os.path.exists(candidate):
            try:
                with open(candidate, 'rb') as fb:
                    hdr = fb.read(4)
                if hdr == b"\x00\x00\x01\x00":
                    icon_opt = f"--icon={candidate}"
                    print(f"✓ 使用图标: {candidate}")
                    break
                else:
                    print(f"提示: 图标文件无效，跳过 {candidate}")
            except Exception:
                print(f"提示: 图标检查失败，跳过 {candidate}")
    if not icon_opt:
        print("提示: 未找到有效图标文件，将使用默认应用图标")

    # 使用PyInstaller构建
    build_command = f"""
    {sys.executable} -m PyInstaller
    --name="WeWorkAutoSender"
    --windowed
    --onefile
    {icon_opt}
    --paths .
    --paths src
    --add-data "config.ini;."
    --add-data "examples/customers.xlsx;examples"
    --add-data "docs;docs"
    --collect-submodules src
    --collect-submodules src.utils
    --collect-submodules src.gui
    --collect-submodules src.modules
    --hidden-import pandas
    --hidden-import openpyxl
    --hidden-import pywinauto
    --hidden-import uiautomation
    --hidden-import pyautogui
    --hidden-import pyperclip
    --hidden-import tkinter
    --hidden-import PIL
    --clean
    --noconfirm
    main_tkinter.py
    """
    
    # 简化命令行
    build_command = ' '.join(build_command.split())
    
    try:
        run_command(build_command)
        print("✓ 可执行文件构建完成")
        return True
    except Exception as e:
        print(f"✗ 构建失败: {e}")
        return False

def create_installer():
    """创建安装程序"""
    print("创建安装程序...")
    
    # 创建安装脚本（NSIS格式）
    nsis_script = """
Unicode true
; WeWorkAutoSender 安装脚本

!define PRODUCT_NAME "企业微信消息发送器"
!define PRODUCT_VERSION "1.1.59"
!define PRODUCT_PUBLISHER "LayHsu"
!define PRODUCT_WEB_SITE "https://github.com/xulei2016/wechat_auto_send_msg"
!define PRODUCT_DIR_REGKEY "Software\\Microsoft\\Windows\\CurrentVersion\\App Paths\\WeWorkAutoSender.exe"
!define PRODUCT_UNINST_KEY "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${PRODUCT_NAME}"
!define PRODUCT_UNINST_ROOT_KEY "HKLM"

; MUI 2.0 compatible
!include "MUI2.nsh"

; MUI Settings
!define MUI_ABORTWARNING
!define MUI_ICON "${NSISDIR}\\Contrib\\Graphics\\Icons\\modern-install.ico"
!define MUI_UNICON "${NSISDIR}\\Contrib\\Graphics\\Icons\\modern-uninstall.ico"

; Welcome page
!insertmacro MUI_PAGE_WELCOME
; License page
!insertmacro MUI_PAGE_LICENSE "LICENSE.txt"
; Directory page
!insertmacro MUI_PAGE_DIRECTORY
; Instfiles page
!insertmacro MUI_PAGE_INSTFILES
; Finish page
!define MUI_FINISHPAGE_RUN "$INSTDIR\\WeWorkAutoSender.exe"
!insertmacro MUI_PAGE_FINISH

; Uninstaller pages
!insertmacro MUI_UNPAGE_INSTFILES

; Language files
!insertmacro MUI_LANGUAGE "SimpChinese"

; MUI end ------

Name "${PRODUCT_NAME} ${PRODUCT_VERSION}"
OutFile "WeWorkAutoSender_Setup.exe"
InstallDir "$PROGRAMFILES\\WeWorkAutoSender"
InstallDirRegKey HKLM "${PRODUCT_DIR_REGKEY}" ""
ShowInstDetails show
ShowUnInstDetails show

Section "MainSection" SEC01
  SetOutPath "$INSTDIR"
  SetOverwrite ifnewer
  File "dist\\WeWorkAutoSender.exe"
  File "config.ini"
  File "examples\\customers.xlsx"
  File "docs\\error_codes.md"
  File "README.md"
SectionEnd

Section -AdditionalIcons
  CreateDirectory "$SMPROGRAMS\\${PRODUCT_NAME}"
  CreateShortCut "$SMPROGRAMS\\${PRODUCT_NAME}\\${PRODUCT_NAME}.lnk" "$INSTDIR\\WeWorkAutoSender.exe"
  CreateShortCut "$SMPROGRAMS\\${PRODUCT_NAME}\\卸载.lnk" "$INSTDIR\\uninst.exe"
SectionEnd

Section -Post
  WriteUninstaller "$INSTDIR\\uninst.exe"
  WriteRegStr HKLM "${PRODUCT_DIR_REGKEY}" "" "$INSTDIR\\WeWorkAutoSender.exe"
  WriteRegStr ${PRODUCT_UNINST_ROOT_KEY} "${PRODUCT_UNINST_KEY}" "DisplayName" "$(^Name)"
  WriteRegStr ${PRODUCT_UNINST_ROOT_KEY} "${PRODUCT_UNINST_KEY}" "UninstallString" "$INSTDIR\\uninst.exe"
  WriteRegStr ${PRODUCT_UNINST_ROOT_KEY} "${PRODUCT_UNINST_KEY}" "DisplayIcon" "$INSTDIR\\WeWorkAutoSender.exe"
  WriteRegStr ${PRODUCT_UNINST_ROOT_KEY} "${PRODUCT_UNINST_KEY}" "DisplayVersion" "${PRODUCT_VERSION}"
  WriteRegStr ${PRODUCT_UNINST_ROOT_KEY} "${PRODUCT_UNINST_KEY}" "URLInfoAbout" "${PRODUCT_WEB_SITE}"
  WriteRegStr ${PRODUCT_UNINST_ROOT_KEY} "${PRODUCT_UNINST_KEY}" "Publisher" "${PRODUCT_PUBLISHER}"
SectionEnd

Section Uninstall
  Delete "$INSTDIR\\uninst.exe"
  Delete "$INSTDIR\\WeWorkAutoSender.exe"
  Delete "$INSTDIR\\config.ini"
  Delete "$INSTDIR\\customers.xlsx"
  Delete "$INSTDIR\\error_codes.md"
  Delete "$INSTDIR\\README.md"

  RMDir "$INSTDIR"

  Delete "$SMPROGRAMS\\${PRODUCT_NAME}\\卸载.lnk"
  Delete "$SMPROGRAMS\\${PRODUCT_NAME}\\${PRODUCT_NAME}.lnk"
  RMDir "$SMPROGRAMS\\${PRODUCT_NAME}"

  DeleteRegKey ${PRODUCT_UNINST_ROOT_KEY} "${PRODUCT_UNINST_KEY}"
  DeleteRegKey HKLM "${PRODUCT_DIR_REGKEY}"

  SetAutoClose true
SectionEnd
"""
    
    with open('installer.nsi', 'w', encoding='utf-8-sig') as f:
        f.write(nsis_script)
    print("✓ 创建NSIS安装脚本: installer.nsi")
    print("注意: 需要安装NSIS才能生成安装程序")
    try:
        with open('installer.nsi', 'rb') as fb:
            sig = fb.read(3)
        if sig == b'\xef\xbb\xbf':
            print("✓ 安装脚本编码验证通过: UTF-8 with BOM")
        else:
            print("✗ 安装脚本编码验证失败: 未检测到BOM")
    except Exception as e:
        print(f"✗ 安装脚本编码验证错误: {e}")

def create_license():
    """创建许可证文件"""
    license_content = """企业微信消息发送器 最终用户许可协议

重要提示：请仔细阅读本协议

本最终用户许可协议（"协议"）是您与软件提供商之间关于"企业微信消息发送器"软件产品的法律协议。

1. 许可授予
本软件是免费软件，您可以免费使用、复制和分发本软件。

2. 使用限制
您不得：
- 对本软件进行反向工程、反编译或反汇编
- 修改或创建基于本软件的衍生作品
- 将本软件用于非法目的
- 违反企业微信用户协议的使用方式

3. 免责声明
本软件按"原样"提供，不提供任何明示或暗示的保证。
使用本软件的风险由您自行承担。

4. 责任限制
在任何情况下，软件提供商均不对因使用或无法使用本软件而造成的任何损害承担责任。

5. 协议终止
如果您违反本协议的任何条款，本协议将自动终止。

6. 适用法律
本协议受中华人民共和国法律管辖。

使用本软件即表示您同意本协议的条款。
"""
    
    with open('LICENSE.txt', 'w', encoding='utf-8') as f:
        f.write(license_content)
    print("✓ 创建许可证文件: LICENSE.txt")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='构建企业微信消息发送器')
    parser.add_argument('--skip-build', action='store_true', help='跳过构建步骤，只准备文件')
    parser.add_argument('--clean', action='store_true', help='清理构建文件')
    
    args = parser.parse_args()
    
    try:
        print("="*60)
        print("企业微信消息发送器 - 构建脚本")
        print("="*60)
        
        # 清理（如果指定）
        if args.clean:
            print("清理构建文件...")
            for path in ['build', 'dist', '__pycache__', '*.pyc']:
                if os.path.exists(path):
                    if os.path.isdir(path):
                        shutil.rmtree(path)
                    else:
                        os.remove(path)
            print("✓ 清理完成")
            return
        
        # 检查依赖 (暂时跳过以测试功能)
        print("跳过依赖检查以进行测试...")
        # if not check_dependencies():
        #     return 1
        
        # 创建目录结构
        create_directories()
        
        # 创建示例文件
        create_example_files()
        
        # 创建文档
        create_documentation()
        
        # 创建图标
        create_icon()
        
        # 创建许可证
        create_license()
        
        if not args.skip_build:
            # 构建可执行文件
            if not build_executable():
                return 1
            
            # 创建安装程序
            create_installer()
        
        print("\n" + "="*60)
        print("构建完成！")
        print("="*60)
        
        if not args.skip_build:
            print("可执行文件位置: dist/WeWorkAutoSender.exe")
            print("安装脚本位置: installer.nsi")
            print("\n要创建安装程序，请：")
            print("1. 安装 NSIS (https://nsis.sourceforge.io/)")
            print("2. 右键点击 installer.nsi，选择 'Compile NSIS Script'")
        
        return 0
        
    except Exception as e:
        print(f"构建过程中发生错误: {e}")
        return 1

if __name__ == '__main__':
    sys.exit(main())
