#!/bin/bash
# Docker镜像构建脚本

set -e

# 配置变量
IMAGE_NAME="architecture-diagram-generator"
IMAGE_TAG="latest"
FULL_IMAGE_NAME="$IMAGE_NAME:$IMAGE_TAG"

echo "=== Docker镜像构建脚本 ==="
echo "镜像名称: $FULL_IMAGE_NAME"
echo ""

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo "❌ Docker未安装，请先安装Docker"
    exit 1
fi

# 检查Docker是否运行
if ! docker info &> /dev/null; then
    echo "❌ Docker服务未运行，请启动Docker服务"
    exit 1
fi

echo "✅ Docker环境检查通过"

# 清理旧镜像（可选）
read -p "是否清理旧镜像？(y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "清理旧镜像..."
    docker rmi $FULL_IMAGE_NAME 2>/dev/null || echo "没有找到旧镜像"
fi

# 构建镜像
echo "开始构建Docker镜像..."
echo "构建命令: docker build -t $FULL_IMAGE_NAME ."
echo ""

docker build \
    --tag $FULL_IMAGE_NAME \
    --build-arg BUILD_DATE=$(date -u +'%Y-%m-%dT%H:%M:%SZ') \
    --build-arg VCS_REF=$(git rev-parse --short HEAD 2>/dev/null || echo "unknown") \
    .

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Docker镜像构建成功！"
    echo ""
    echo "镜像信息:"
    docker images $IMAGE_NAME
    echo ""
    echo "使用方法:"
    echo "  1. 直接运行:"
    echo "     docker run -p 7860:7860 -p 8003:8003 $FULL_IMAGE_NAME"
    echo ""
    echo "  2. 使用docker-compose:"
    echo "     docker-compose up"
    echo ""
    echo "  3. 后台运行:"
    echo "     docker-compose up -d"
    echo ""
else
    echo "❌ Docker镜像构建失败"
    exit 1
fi