# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置：生成 DocFerry.exe（onedir）。"""

import os

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

project_root = os.path.abspath(os.path.join(SPECPATH, ".."))
icon_path = os.path.join(SPECPATH, "app.ico")
version_path = os.path.join(SPECPATH, "version_info.txt")

# magika 的 ONNX 模型与配置、markitdown 的动态导入转换器需要显式收集
datas = (
    collect_data_files("magika")
    + collect_data_files("markitdown")
    + collect_data_files("tkinterweb")
    + collect_data_files("tkinterweb_tkhtml")
)
hiddenimports = collect_submodules("markitdown") + collect_submodules("tkinterweb")
hiddenimports += [
    "markdown.extensions.tables",
    "markdown.extensions.fenced_code",
    "markdown.extensions.sane_lists",
]

a = Analysis(
    [os.path.join(project_root, "md_tool_gui.py")],
    pathex=[project_root],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    # 这些是 markitdown 的可选依赖（导入处已 try/except），不打包以减小体积
    excludes=["azure", "msal", "openai", "ollama", "IPython", "pytest"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="DocFerry",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=icon_path,
    version=version_path,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="DocFerry",
)
