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


def check_dependency(package_name):
    """检查依赖是否安装"""
    logger.debug(f"检查依赖: {package_name}")
    try:
        spec = importlib.util.find_spec(package_name)
        is_installed = spec is not None
        logger.debug(f"依赖 {package_name} {'已安装' if is_installed else '未安装'}")
        return is_installed
    except Exception as e:
        logger.warning(f"检查依赖 {package_name} 时发生错误: {e}")
        return False


def install_dependencies():
    """安装必要的依赖"""
    logger.info("开始检查依赖...")
    
    dependencies = [
        ('gradio', 'pip install gradio'),
        ('yaml', 'pip install pyyaml'),
        ('requests', 'pip install requests'),
        ('dotenv', 'pip install python-dotenv'),
    ]
    
    missing_deps = []
    
    for dep, install_cmd in dependencies:
        if not check_dependency(dep):
            missing_deps.append((dep, install_cmd))
            logger.warning(f"缺失依赖: {dep}")
    
    if missing_deps:
        logger.warning(f"发现 {len(missing_deps)} 个缺失的依赖")
        print(f"发现 {len(missing_deps)} 个缺失的依赖:")
        for dep, cmd in missing_deps:
            print(f"  - {dep}: {cmd}")
        
        choice = input("是否自动安装缺失的依赖？(y/n): ")
        if choice.lower() == 'y':
            for dep, cmd in missing_deps:
                logger.info(f"正在安装 {dep}...")
                print(f"安装 {dep}...")
                try:
                    subprocess.run(cmd.split(), check=True)
                    logger.info(f"{dep} 安装成功")
                    print(f"✅ {dep} 安装成功")
                except subprocess.CalledProcessError as e:
                    logger.error(f"{dep} 安装失败: {e}")
                    print(f"❌ {dep} 安装失败: {e}")
                    return False
        else:
            logger.warning("用户跳过依赖安装")
            print("跳过依赖安装，某些功能可能无法正常工作")
    else:
        logger.info("所有依赖检查通过")
    
    return True


def main():
    """主函数"""
    logger.info("=== 系统架构图生成器启动器 ===")
    print("=== 系统架构图生成器启动器 ===")
    
    # 检查Python版本
    python_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    logger.info(f"Python版本: {python_version}")
    
    if sys.version_info < (3, 8):
        logger.error("Python版本过低，需要3.8或更高版本")
        print("❌ 需要Python 3.8或更高版本")
        sys.exit(1)
    
    print(f"✅ Python版本: {sys.version}")
    
    # 安装依赖
    logger.info("开始依赖检查和安装")
    if not install_dependencies():
        logger.error("依赖安装失败")
        print("❌ 依赖安装失败")
        sys.exit(1)
    
    # 检查配置文件
    logger.info("检查配置文件")
    config_files = [
        'config/app_config.yaml',
        'config/prompts.yaml'
    ]
    
    for config_file in config_files:
        if not Path(config_file).exists():
            logger.error(f"配置文件不存在: {config_file}")
            print(f"❌ 配置文件不存在: {config_file}")
            sys.exit(1)
        else:
            logger.debug(f"配置文件存在: {config_file}")
    
    logger.info("配置文件检查通过")
    print("✅ 配置文件检查通过")
    
    # 设置环境变量
    port = os.environ.get('APP_PORT', '7860')
    host = os.environ.get('APP_HOST', '0.0.0.0')
    
    logger.info(f"准备启动Gradio应用 - 地址: {host}:{port}")
    print(f"\n启动Gradio应用...")
    print(f"地址: http://{host}:{port}")
    print(f"按 Ctrl+C 停止应用\n")
    
    # 启动应用
    try:
        # 设置环境变量
        os.environ['APP_PORT'] = port
        os.environ['APP_HOST'] = host
        
        logger.info("正在导入并启动应用模块")
        # 导入并运行应用
        import app
        app.main()
    
    except KeyboardInterrupt:
        logger.info("用户中断，应用停止")
        print("\n应用已停止")
    except ImportError as e:
        logger.error(f"导入错误: {e}")
        print(f"导入错误: {e}")
        print("请确保app.py文件存在且所有依赖已安装")
    except Exception as e:
        logger.error(f"启动失败: {e}")
        print(f"启动失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()