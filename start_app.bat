@echo off
REM 系统架构图生成器启动脚本 (Windows)

echo === 系统架构图生成器启动器 ===

REM 检查Python是否安装
python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo Python未安装，请先安装Python 3.8或更高版本
    pause
    exit /b 1
)

REM 确保必要目录存在
if not exist logs mkdir logs
if not exist temp mkdir temp

REM 设置环境变量
set APP_PORT=7860
set APP_HOST=0.0.0.0

REM 启动应用
echo 正在启动系统架构图生成器...
echo 地址: http://%APP_HOST%:%APP_PORT%
echo 按 Ctrl+C 停止应用
echo.

python start_app.py

pause