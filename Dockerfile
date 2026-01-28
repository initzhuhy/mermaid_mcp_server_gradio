# 系统架构图生成器 Docker镜像
FROM python:3.11-slim

# 设置维护者信息
LABEL maintainer="75271002@qq.com"
LABEL version="1.0.0"
LABEL description="AI-powered system architecture diagram generator"

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DEBIAN_FRONTEND=noninteractive

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    curl \
    wget \
    git \
    build-essential \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# 创建非root用户
RUN groupadd -r appuser && useradd -r -g appuser appuser

# 复制requirements文件并安装Python依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 创建必要的目录并设置权限
RUN mkdir -p logs temp && \
    chown -R appuser:appuser /app && \
    chmod +x start_app.py start_mcp_server.py

# 切换到非root用户
USER appuser

# 设置默认环境变量
ENV APP_PORT=7860 \
    APP_HOST=0.0.0.0 \
    MCP_SERVER_PORT=8003 \
    MCP_SERVER_HOST=0.0.0.0 \
    LOG_LEVEL=INFO \
    LOG_DIR=logs \
    ENABLE_FILE_LOG=true

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:${APP_PORT}/ || exit 1

# 暴露端口
EXPOSE ${APP_PORT} ${MCP_SERVER_PORT}

# 启动命令
CMD ["python", "start_app.py"]