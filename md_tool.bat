@echo off
:: 设置字符集为 UTF-8，防止控制台中文乱码
chcp 65001 > nul

:: 1. 检查是否传入了参数 (%1)
if "%~1"=="" (
    echo [错误] 请提供要转换的文件名！
    echo [用法] 1. 在命令行输入: md_tool.bat "你的文件.pdf"
    echo        2. 或者直接将文件拖拽到这个 md_tool.bat 图标上
    pause
    exit /b 1
)

:: 2. 获取当前 bat 所在的绝对路径，并切换到该目录
set "BAT_DIR=%~dp0"
cd /d "%BAT_DIR%"

:: 3. 检查并激活同级目录下的虚拟环境 .venv
if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
) else (
    echo [警告] 未找到 .venv 虚拟环境，将尝试使用全局环境...
)

:: 4. 执行 Python 脚本，传入文件路径 ("%~1" 自动处理带空格的路径)
python convert_doc.py "%~1"

:: 5. 执行完毕后暂停，方便查看结果
echo.
pause