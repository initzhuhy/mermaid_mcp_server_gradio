#!/usr/bin/env python3
"""
MCP服务器启动脚本
检查依赖并启动服务
"""
import os
import sys
import subprocess
import importlib.util
import logging

# 配置日志
try:
    from core.logger_config import get_project_logger
    logger = get_project_logger('start_mcp_server')
except ImportError:
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

def check_dependency(package_name, install_command=None):
    """检查依赖是否安装"""
    try:
        if package_name == 'mermaid-cli':
            # 检查mermaid-cli是否安装
            result = subprocess.run(['mmdc', '--version'], capture_output=True, text=True)
            return result.returncode == 0
        else:
            # 检查Python包
            spec = importlib.util.find_spec(package_name)
            return spec is not None
    except:
        return False

def install_dependencies():
    """安装必要的依赖"""
    print("检查依赖...")
    
    # 检查Flask
    if not check_dependency('flask'):
        print("安装Flask...")
        subprocess.run([sys.executable, '-m', 'pip', 'install', 'flask', 'flask-cors'])
    
    # 检查Playwright（可选）
    if not check_dependency('playwright'):
        print("Playwright未安装，将使用mermaid-cli作为渲染引擎")
        print("如需安装Playwright: pip install playwright && playwright install chromium")
    
    # 检查mermaid-cli
    if not check_dependency('mermaid-cli'):
        print("检测到mermaid-cli未安装")
        print("请手动安装mermaid-cli:")
        print("  npm install -g @mermaid-js/mermaid-cli")
        print("或者使用Playwright作为渲染引擎")
        
        choice = input("是否继续启动服务？(y/n): ")
        if choice.lower() != 'y':
            sys.exit(1)

def main():
    """主函数"""
    logger.info("=== Mermaid MCP服务器启动器 ===")
    print("=== Mermaid MCP服务器启动器 ===")
    
    # 安装依赖
    logger.info("开始依赖检查")
    install_dependencies()
    
    # 设置环境变量
    port = os.environ.get('MCP_SERVER_PORT', '8003')
    host = os.environ.get('MCP_SERVER_HOST', '0.0.0.0')
    
    logger.info(f"准备启动MCP服务器 - 地址: {host}:{port}")
    print(f"\n启动MCP服务器...")
    print(f"地址: http://{host}:{port}")
    print(f"按 Ctrl+C 停止服务\n")
    
    # 启动服务器
    try:
        os.environ['MCP_SERVER_PORT'] = port
        os.environ['MCP_SERVER_HOST'] = host
        
        logger.info("正在启动MCP服务器")
        # 直接启动mermaid_mcp_server
        import mermaid_mcp_server
        mermaid_mcp_server.main()
    
    except KeyboardInterrupt:
        logger.info("用户中断，服务器停止")
        print("\n服务器已停止")
    except ImportError as e:
        logger.error(f"导入错误: {e}")
        print(f"导入错误: {e}")
        print("请确保mermaid_mcp_server.py文件存在")
    except Exception as e:
        logger.error(f"启动失败: {e}")
        print(f"启动失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()