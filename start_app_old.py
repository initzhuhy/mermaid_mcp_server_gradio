#!/usr/bin/env python3
"""
系统架构图生成器启动脚本
检查依赖并启动Gradio应用
"""
import os
import sys
import subprocess
import importlib.util
import logging
from pathlib import Path

# 配置日志
try:
    from core.logger_config import get_project_logger
    logger = get_project_logger('start_app')
except ImportError:
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

# 确保必要目录存在
os.makedirs('logs', exist_ok=True)
os.makedirs('temp', exist_ok=True)

# 全局变量
mcp_process = None
app_process = None
should_exit = False

def start_mcp_server():
    """启动 Mermaid MCP 服务器"""
    global mcp_process
    
    logger.info("正在启动 Mermaid MCP 服务器...")
    
    # 设置环境变量
    env = os.environ.copy()
    env['PORT'] = os.environ.get('MCP_SERVER_PORT', '8003')
    env['HOST'] = os.environ.get('MCP_SERVER_HOST', '0.0.0.0')
    
    # 启动 MCP 服务器
    try:
        mcp_process = subprocess.Popen(
            [sys.executable, 'mermaid_mcp_server.py', '--transport', 'stdio', '--debug'],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        logger.info(f"Mermaid MCP 服务器已启动，PID: {mcp_process.pid}")
        
        # stdio 模式不需要等待 HTTP 服务器启动，直接检查进程状态
        time.sleep(2)  # 给进程一点启动时间
        
        if mcp_process.poll() is None:
            logger.info("Mermaid MCP 服务器 (stdio 模式) 已就绪")
            return True
        else:
            logger.error(f"Mermaid MCP 服务器启动失败，返回码: {mcp_process.returncode}")
            return False
    except Exception as e:
        logger.error(f"启动 Mermaid MCP 服务器失败: {e}")
        return False

def wait_for_mcp_server():
    """等待 Mermaid MCP 服务器启动"""
    server_url = f"http://{os.environ.get('MCP_SERVER_HOST', '0.0.0.0')}:{os.environ.get('MCP_SERVER_PORT', '8003')}"
    health_url = f"{server_url}/health"
    
    logger.info(f"等待 Mermaid MCP 服务器就绪: {health_url}")
    
    max_retries = 10
    retry_interval = 1
    
    for i in range(max_retries):
        try:
            response = requests.get(health_url, timeout=2)
            if response.status_code == 200:
                logger.info("Mermaid MCP 服务器已就绪")
                return True
        except:
            pass
        
        logger.info(f"Mermaid MCP 服务器未就绪，重试 ({i+1}/{max_retries})...")
        time.sleep(retry_interval)
    
    logger.warning("Mermaid MCP 服务器可能未正常启动")
    return False

def start_main_app():
    """启动主应用"""
    global app_process
    
    logger.info("正在启动主应用...")
    
    # 设置环境变量
    env = os.environ.copy()
    env['APP_PORT'] = os.environ.get('APP_PORT', '7860')
    env['APP_HOST'] = os.environ.get('APP_HOST', '0.0.0.0')
    
    # 启动主应用
    try:
        app_process = subprocess.Popen(
            [sys.executable, 'app.py'],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        logger.info(f"主应用已启动，PID: {app_process.pid}")
        return True
    except Exception as e:
        logger.error(f"启动主应用失败: {e}")
        return False

def log_output(process, name):
    """记录进程输出"""
    while process.poll() is None and not should_exit:
        try:
            # 读取标准输出
            stdout_line = process.stdout.readline()
            if stdout_line:
                logger.info(f"[{name}] {stdout_line.strip()}")
            
            # 读取标准错误
            stderr_line = process.stderr.readline()
            if stderr_line:
                logger.error(f"[{name}] {stderr_line.strip()}")
            
            # 避免CPU占用过高
            if not stdout_line and not stderr_line:
                time.sleep(0.1)
        except:
            break

def cleanup():
    """清理进程"""
    global mcp_process, app_process, should_exit
    
    should_exit = True
    logger.info("正在关闭服务...")
    
    # 关闭主应用
    if app_process and app_process.poll() is None:
        logger.info("正在关闭主应用...")
        app_process.terminate()
        try:
            app_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            app_process.kill()
    
    # 关闭 MCP 服务器
    if mcp_process and mcp_process.poll() is None:
        logger.info("正在关闭 Mermaid MCP 服务器...")
        mcp_process.terminate()
        try:
            mcp_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            mcp_process.kill()
    
    logger.info("所有服务已关闭")

def signal_handler(sig, frame):
    """信号处理函数"""
    logger.info(f"收到信号: {sig}")
    cleanup()
    sys.exit(0)

def main():
    """主函数"""
    # 注册信号处理
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    logger.info("=== 系统架构图生成器启动器 ===")
    
    try:
        # 启动 MCP 服务器
        if not start_mcp_server():
            logger.error("Mermaid MCP 服务器启动失败，退出")
            return 1
        
        # 启动日志线程
        mcp_log_thread = threading.Thread(
            target=log_output,
            args=(mcp_process, "Mermaid MCP 服务器"),
            daemon=True
        )
        mcp_log_thread.start()
        
        # 启动主应用
        if not start_main_app():
            logger.error("主应用启动失败，退出")
            cleanup()
            return 1
        
        # 启动日志线程
        app_log_thread = threading.Thread(
            target=log_output,
            args=(app_process, "主应用"),
            daemon=True
        )
        app_log_thread.start()
        
        # 打印访问信息
        mcp_port = os.environ.get('MCP_SERVER_PORT', '8003')
        app_port = os.environ.get('APP_PORT', '7860')
        
        logger.info(f"Mermaid MCP 服务器已启动: http://localhost:{mcp_port}")
        logger.info(f"主应用已启动: http://localhost:{app_port}")
        logger.info("按 Ctrl+C 停止服务")
        
        # 等待进程结束
        while True:
            # 检查 MCP 服务器是否退出
            if mcp_process.poll() is not None:
                logger.error(f"Mermaid MCP 服务器已退出，返回码: {mcp_process.returncode}")
                break
            
            # 检查主应用是否退出
            if app_process.poll() is not None:
                logger.error(f"主应用已退出，返回码: {app_process.returncode}")
                break
            
            time.sleep(1)
        
        # 清理
        cleanup()
        return 0
    
    except KeyboardInterrupt:
        logger.info("收到中断信号，正在退出...")
        cleanup()
        return 0
    except Exception as e:
        logger.error(f"发生错误: {e}")
        cleanup()
        return 1

if __name__ == "__main__":
    sys.exit(main())