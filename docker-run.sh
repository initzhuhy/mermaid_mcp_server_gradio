#!/bin/bash
# Docker容器运行脚本

set -e

# 配置变量
IMAGE_NAME="architecture-diagram-generator:latest"
CONTAINER_NAME="architecture-diagram-generator"
APP_PORT=7860
MCP_PORT=8003

echo "=== Docker容器运行脚本 ==="
echo "镜像名称: $IMAGE_NAME"
echo "容器名称: $CONTAINER_NAME"
echo ""

# 检查镜像是否存在
if ! docker images | grep -q "architecture-diagram-generator"; then
    echo "❌ 镜像不存在，请先构建镜像:"
    echo "   ./docker-build.sh"
    exit 1
fi

# 停止并删除已存在的容器
if docker ps -a | grep -q $CONTAINER_NAME; then
    echo "停止并删除已存在的容器..."
    docker stop $CONTAINER_NAME 2>/dev/null || true
    docker rm $CONTAINER_NAME 2>/dev/null || true
fi

# 检查端口是否被占用
check_port() {
    local port=$1
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1; then
        echo "⚠️  警告: 端口 $port 已被占用"
        return 1
    fi
    return 0
}

echo "检查端口占用情况..."
if ! check_port $APP_PORT; then
    echo "应用端口 $APP_PORT 被占用，请选择其他端口或停止占用进程"
fi

if ! check_port $MCP_PORT; then
    echo "MCP端口 $MCP_PORT 被占用，请选择其他端口或停止占用进程"
fi

# 创建本地目录
echo "创建本地目录..."
mkdir -p logs temp

# 检查AI API密钥
if [ -z "$AI_API_KEY" ]; then
    echo "⚠️  警告: AI_API_KEY 环境变量未设置"
    echo "   AI功能可能无法正常工作"
    echo "   请设置环境变量: export AI_API_KEY=your_api_key"
    echo ""
fi

# 运行容器
echo "启动Docker容器..."
echo "访问地址: http://localhost:$APP_PORT"
echo "按 Ctrl+C 停止容器"
echo ""

docker run \
    --name $CONTAINER_NAME \
    --rm \
    -p $APP_PORT:7860 \
    -p $MCP_PORT:8003 \
    -v "$(pwd)/logs:/app/logs" \
    -v "$(pwd)/temp:/app/temp" \
    -v "$(pwd)/config:/app/config:ro" \
    -e AI_API_KEY="${AI_API_KEY:-}" \
    -e LOG_LEVEL="${LOG_LEVEL:-INFO}" \
    $IMAGE_NAME