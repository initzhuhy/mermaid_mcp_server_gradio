#!/bin/bash
set -e

# 系统架构图生成器 Docker 入口脚本

echo "=== 系统架构图生成器 Docker 容器启动 ==="

# 检查Python版本
python --version

# 检查必要目录
echo "检查必要目录..."
mkdir -p logs temp
echo "✅ 目录检查完成"

# 检查配置文件
echo "检查配置文件..."
if [ ! -f "config/app_config.yaml" ]; then
    echo "❌ 配置文件 config/app_config.yaml 不存在"
    exit 1
fi

if [ ! -f "config/prompts.yaml" ]; then
    echo "❌ 配置文件 config/prompts.yaml 不存在"
    exit 1
fi
echo "✅ 配置文件检查完成"

# 检查AI API密钥
if [ -z "$AI_API_KEY" ]; then
    echo "⚠️  警告: AI_API_KEY 环境变量未设置，AI功能可能无法正常工作"
    echo "   请通过 -e AI_API_KEY=your_key 或 docker-compose 设置"
fi

# 显示配置信息
echo "容器配置信息:"
echo "  - 应用端口: $APP_PORT"
echo "  - 应用主机: $APP_HOST"
echo "  - MCP端口: $MCP_SERVER_PORT"
echo "  - MCP主机: $MCP_SERVER_HOST"
echo "  - 日志级别: $LOG_LEVEL"
echo "  - 日志目录: $LOG_DIR"

# 等待网络就绪
echo "等待网络就绪..."
sleep 2

# 启动应用
echo "启动系统架构图生成器..."
echo "访问地址: http://localhost:$APP_PORT"
echo "按 Ctrl+C 停止容器"
echo ""

# 执行传入的命令
exec "$@"