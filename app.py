"""
系统架构图生成器主应用
基于Gradio构建Web界面，集成各个核心模块
"""
import os
import sys
import yaml
import logging
import time
import uuid
from pathlib import Path
from typing import List, Dict, Any, Tuple

import gradio as gr
from dotenv import load_dotenv

# 导入核心模块
from core.file_handler import FileHandler, FileProcessingError
from core.ai_service import AIService, AIServiceError
from core.mermaid_mcp_client import MermaidMCPClient, MCPServiceError
from core.output_manager import OutputManager, OutputError
from core.logger_config import get_project_logger, log_execution_time

# 加载环境变量
load_dotenv()

# 配置日志
logger = get_project_logger('app')

# 确保日志目录存在
os.makedirs('logs', exist_ok=True)
os.makedirs('temp', exist_ok=True)


def load_config() -> Dict:
    """
    加载应用配置
    
    Returns:
        Dict: 配置字典
    """
    try:
        config_path = Path(__file__).parent / 'config' / 'app_config.yaml'
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        return config
    except Exception as e:
        logger.error(f"加载配置失败: {e}")
        # 返回默认配置
        return {
            'app': {
                'name': '系统架构图生成器',
                'version': '1.0.0',
                'debug': False,
                'temp_dir': './temp'
            },
            'file_handler': {
                'max_file_size': 10 * 1024 * 1024,
                'supported_extensions': ['.py', '.js', '.java', '.cpp', '.go', '.txt']
            },
            'ai_service': {
                'default_model': 'modelscope',
                'timeout': 30,
                'max_tokens': 4000,
                'temperature': 0.1
            },
            'mcp_service': {
                'server_url': 'http://localhost:8003',
                'timeout': 30,
                'retry_count': 3
            },
            'render': {
                'default_theme': 'default',
                'default_formats': ['png'],
                'themes': ['default', 'dark', 'neutral', 'forest'],
                'formats': ['png', 'jpg', 'svg', 'pdf'],
                'default_size': {
                    'width': 1200,
                    'height': 800
                }
            }
        }


def process_files(
    files: List[str],
    diagram_type: str,
    theme: str,
    formats: List[str],
    progress=gr.Progress()
) -> Tuple[str, str, List[str], str]:
    """
    处理文件并生成架构图
    
    Args:
        files: 上传的文件列表
        diagram_type: 图表类型
        theme: 主题
        formats: 输出格式列表
        progress: Gradio进度条
        
    Returns:
        Tuple[str, str, List[str], str]: (预览图片路径, Mermaid代码, 下载文件列表, 状态信息)
    """
    try:
        config = load_config()
        session_id = str(uuid.uuid4())
        
        # 1. 文件验证和内容提取 (20%)
        progress(0.1, "正在处理文件...")
        logger.info("开始文件验证和内容提取阶段")
        
        if not files:
            logger.warning("未上传任何文件")
            return None, None, None, "❌ 请上传至少一个代码文件"
        
        logger.info(f"收到 {len(files)} 个文件: {[f.name for f in files]}")
        
        file_handler = FileHandler(config['file_handler'])
        file_paths = [f.name for f in files]
        
        valid_files, errors = file_handler.batch_validate_files(file_paths)
        if not valid_files:
            logger.error(f"所有文件验证失败: {errors}")
            return None, None, None, f"❌ 所有文件验证失败: {', '.join(errors)}"
        
        logger.info(f"文件验证完成，有效文件: {len(valid_files)}, 错误: {len(errors)}")
        if errors:
            logger.warning(f"部分文件验证失败: {errors}")
        
        code_content = file_handler.extract_code_content(valid_files)
        logger.info(f"代码内容提取完成，总长度: {len(code_content)} 字符")
        
        # 验证代码内容
        if not code_content or not code_content.strip():
            return None, None, None, "❌ 提取的代码内容为空"
        
        # 验证输出格式
        if not formats:
            return None, None, None, "❌ 必须选择至少一种输出格式"
        
        supported_formats = ['png', 'jpg', 'svg', 'pdf']
        valid_formats = [fmt for fmt in formats if fmt in supported_formats]
        if not valid_formats:
            return None, None, None, f"❌ 不支持的格式: {formats}，支持的格式: {supported_formats}"
        
        # 2. AI分析生成Mermaid代码 (50%)
        progress(0.3, "AI正在分析代码结构...")
        
        ai_service = AIService(config['ai_service'])
        mermaid_code = ai_service.analyze_code_structure(code_content, diagram_type)
        
        # 验证生成的Mermaid代码
        if not mermaid_code or not mermaid_code.strip():
            return None, None, None, "❌ AI服务未能生成有效的Mermaid代码"
        
        # 提取纯Mermaid代码（去掉```mermaid和```）
        pure_mermaid = ai_service.extract_mermaid_code(mermaid_code)
        
        # 验证提取的Mermaid代码
        if not pure_mermaid or not pure_mermaid.strip():
            return None, mermaid_code, None, "❌ 提取的Mermaid代码为空"
        
        progress(0.5, "正在生成图表...")
        
        # 3. 渲染图表 (70%)
        mcp_client = MermaidMCPClient(config['mcp_service'])
        
        # 获取渲染配置
        render_config = config.get('render', {})
        width = render_config.get('default_size', {}).get('width', 1200)
        height = render_config.get('default_size', {}).get('height', 800)
        
        # 批量渲染图表
        render_results = {}
        failed_formats = []
        
        for fmt in valid_formats:
            output_config = {
                'format': fmt,
                'theme': theme,
                'width': width,
                'height': height
            }
            
            try:
                logger.info(f"正在渲染 {fmt} 格式的图表...")
                result = mcp_client.render_mermaid(pure_mermaid, output_config)
                
                if result.get('success'):
                    format_data = result.get(fmt)
                    if format_data and len(format_data) > 0:
                        render_results[fmt] = format_data
                        logger.info(f"成功渲染 {fmt} 格式的图表 ({len(format_data)} 字节)")
                    else:
                        failed_formats.append(fmt)
                        logger.error(f"渲染 {fmt} 格式失败: 结果数据为空")
                else:
                    failed_formats.append(fmt)
                    error_msg = result.get('error', '未知错误')
                    logger.error(f"渲染 {fmt} 格式失败: {error_msg}")
                    
            except MCPServiceError as e:
                failed_formats.append(fmt)
                logger.error(f"渲染 {fmt} 格式失败: {e}")
            except Exception as e:
                failed_formats.append(fmt)
                logger.error(f"渲染 {fmt} 格式时发生意外错误: {e}")
        
        if not render_results:
            error_details = f"失败的格式: {failed_formats}" if failed_formats else "未知原因"
            return None, mermaid_code, None, f"❌ 所有格式渲染失败 ({error_details})"
        
        if failed_formats:
            logger.warning(f"部分格式渲染失败: {failed_formats}")
        
        # 4. 保存结果 (90%)
        progress(0.7, "正在保存结果...")
        
        try:
            output_manager = OutputManager(config['app']['temp_dir'])
            saved_files = output_manager.save_results(session_id, render_results)
        except Exception as e:
            logger.error(f"保存结果失败: {e}")
            # 即使保存失败，也返回渲染结果
            saved_files = {}
        
        # 5. 准备输出
        progress(0.9, "准备输出...")
        
        # 准备状态消息
        success_formats = list(render_results.keys())
        status_msg = f"✅ 成功生成 {len(success_formats)} 种格式: {', '.join(success_formats)}"
        
        if failed_formats:
            status_msg += f" (失败: {', '.join(failed_formats)})"
        
        # 默认使用PNG预览
        preview_img = saved_files.get('png')
        if not preview_img and saved_files:
            # 如果没有PNG，使用第一个可用格式
            preview_img = next(iter(saved_files.values()))
        
        # 准备下载文件列表
        download_files = list(saved_files.values())
        
        # 如果有多个文件，创建ZIP归档
        if len(download_files) > 1:
            try:
                zip_path = output_manager.create_zip_archive(session_id)
                download_files.append(zip_path)
            except OutputError as e:
                logger.warning(f"创建ZIP归档失败: {e}")
        
        progress(1.0, status_msg)
        
        return preview_img, mermaid_code, download_files, status_msg
        
    except FileProcessingError as e:
        logger.error(f"文件处理错误: {e}")
        return None, None, None, f"❌ 文件处理失败: {str(e)}"
    except AIServiceError as e:
        logger.error(f"AI服务错误: {e}")
        return None, None, None, f"❌ AI分析失败: {str(e)}"
    except MCPServiceError as e:
        logger.error(f"MCP服务错误: {e}")
        return None, None, None, f"❌ 图表生成失败: {str(e)}"
    except Exception as e:
        logger.error(f"未知错误: {e}")
        return None, None, None, f"❌ 处理失败: {str(e)}"


def create_interface():
    """
    创建Gradio界面
    
    Returns:
        gr.Blocks: Gradio应用
    """
    config = load_config()
    render_config = config.get('render', {})
    
    # 图表类型中英文映射
    diagram_type_mapping = {
        "流程图 (Flowchart)": "flowchart",
        "类图 (Class Diagram)": "classDiagram", 
        "时序图 (Sequence Diagram)": "sequenceDiagram",
        "组件图 (Component Diagram)": "componentDiagram"
    }
    
    # 主题风格中英文映射
    theme_mapping = {
        "默认 (Default)": "default",
        "深色 (Dark)": "dark", 
        "中性 (Neutral)": "neutral",
        "森林 (Forest)": "forest"
    }
    
    # 输出格式中英文映射
    format_mapping = {
        "PNG图片": "png",
        "JPG图片": "jpg",
        "SVG矢量图": "svg", 
        "PDF文档": "pdf"
    }
    
    with gr.Blocks(title="系统架构图生成器", theme=gr.themes.Soft()) as app:
        gr.Markdown("# 🏗️ 系统架构图生成器")
        gr.Markdown("上传代码文件，AI自动生成系统架构图")
        
        with gr.Row():
            with gr.Column(scale=1):
                # 左侧：文件上传和配置
                file_upload = gr.Files(
                    label="上传代码文件",
                    file_types=[".py", ".js", ".java", ".cpp", ".go", ".txt"],
                    file_count="multiple"
                )
                
                diagram_type = gr.Dropdown(
                    choices=list(diagram_type_mapping.keys()),
                    value="流程图 (Flowchart)",
                    label="图表类型"
                )
                
                theme_select = gr.Dropdown(
                    choices=list(theme_mapping.keys()),
                    value="默认 (Default)",
                    label="主题风格"
                )
                
                format_select = gr.CheckboxGroup(
                    choices=list(format_mapping.keys()),
                    value=["PNG图片"],
                    label="输出格式"
                )
                
                generate_btn = gr.Button("🚀 生成架构图", variant="primary")
            
            with gr.Column(scale=2):
                # 右侧：结果展示
                with gr.Tabs():
                    with gr.Tab("预览"):
                        preview_image = gr.Image(label="架构图预览")
                    
                    with gr.Tab("Mermaid代码"):
                        mermaid_code = gr.Code(
                            language="javascript",  # Using javascript as a fallback since mermaid isn't supported
                            label="生成的Mermaid代码",
                            interactive=True
                        )
                    
                    with gr.Tab("下载"):
                        download_files = gr.Files(label="下载生成的文件")
        
        # 状态显示
        status_text = gr.Textbox(label="处理状态", interactive=False)
        
        # 创建包装函数来处理中英文映射转换
        def process_files_wrapper(files, diagram_type_cn, theme_cn, formats_cn, progress=gr.Progress()):
            # 将中文选项转换为英文值
            diagram_type_en = diagram_type_mapping.get(diagram_type_cn, "flowchart")
            theme_en = theme_mapping.get(theme_cn, "default") 
            formats_en = [format_mapping.get(fmt, fmt) for fmt in formats_cn]
            
            # 调用原始处理函数
            return process_files(files, diagram_type_en, theme_en, formats_en, progress)
        
        # 事件绑定
        generate_btn.click(
            fn=process_files_wrapper,
            inputs=[file_upload, diagram_type, theme_select, format_select],
            outputs=[preview_image, mermaid_code, download_files, status_text]
        )
    
    return app


def main():
    """主函数"""
    # 加载配置
    config = load_config()
    app_config = config.get('app', {})
    
    # 创建界面
    app = create_interface()
    
    # 启动应用
    app.launch(
        server_name=os.environ.get('APP_HOST', '0.0.0.0'),
        server_port=int(os.environ.get('APP_PORT', 7860)),
        debug=os.environ.get('APP_DEBUG', 'false').lower() == 'true'
    )


if __name__ == "__main__":
    main()