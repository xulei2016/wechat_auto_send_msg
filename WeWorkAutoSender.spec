# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules

hiddenimports = ['pandas', 'openpyxl', 'pywinauto', 'uiautomation', 'pyautogui', 'pyperclip', 'tkinter', 'PIL']
hiddenimports += collect_submodules('src')
hiddenimports += collect_submodules('src.utils')
hiddenimports += collect_submodules('src.gui')
hiddenimports += collect_submodules('src.modules')


a = Analysis(
    ['main_tkinter.py'],
    pathex=['.', 'src'],
    binaries=[],
    datas=[('config.ini', '.'), ('examples/customers.xlsx', 'examples'), ('docs', 'docs')],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='WeWorkAutoSender',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['assets\\icon.ico'],
)
