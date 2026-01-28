@echo off
REM Mermaid MCP 服务器启动脚本 (Windows)

echo === Mermaid MCP 服务器启动器 ===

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
set MCP_SERVER_PORT=8003
set MCP_SERVER_HOST=0.0.0.0

REM 启动MCP服务器
echo 正在启动 Mermaid MCP 服务器...
echo 地址: http://%MCP_SERVER_HOST%:%MCP_SERVER_PORT%
echo 按 Ctrl+C 停止服务
echo.

python start_mcp_server.py

pause