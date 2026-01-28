"""
Mermaid MCP 客户端模块
负责与 mermaid_mcp_server 通信，渲染 Mermaid 图表
"""
import os
import time
import json
import base64
import logging
import subprocess
from typing import Dict, List, Any, Optional
import requests
from pathlib import Path
from .logger_config import get_project_logger, log_execution_time

# 导入 mermaid_mcp_server 模块，参考 app_zhongyao.py 的方式
try:
    import mermaid_mcp_server as mermaid_backend
except ImportError:
    mermaid_backend = None

class MCPServiceError(Exception):
    """MCP 服务异常类"""
    pass

class MermaidMCPClient:
    """Mermaid MCP 客户端类，负责与 mermaid_mcp_server 通信"""
    
    def __init__(self, config: Dict):
        """
        初始化 Mermaid MCP 客户端
        
        Args:
            config: 配置字典，包含 MCP 服务相关配置
        """
        self.server_url = config.get('server_url', 'http://localhost:8003')
        self.timeout = config.get('timeout', 30)
        self.retry_count = config.get('retry_count', 3)
        self.server_process = None
        
        # 支持的格式和主题
        self.supported_formats = ['png', 'jpg', 'svg', 'pdf']
        self.supported_themes = ['default', 'dark', 'neutral', 'forest']
        
        # 日志配置
        self.logger = get_project_logger('mcp_client')
        
        # 记录初始化信息
        self.logger.info(f"MCP客户端初始化 - 服务器URL: {self.server_url}")
        self.logger.debug(f"配置参数: 超时={self.timeout}s, 重试次数={self.retry_count}")
        self.logger.info(f"支持的格式: {self.supported_formats}")
        self.logger.info(f"支持的主题: {self.supported_themes}")
    
    def start_server(self):
        """
        启动 Mermaid MCP 服务器
        
        Returns:
            bool: 服务器是否成功启动
        """
        try:
            # 检查服务器是否已经在运行
            if self._check_server_running():
                self.logger.info("Mermaid MCP 服务器已经在运行")
                return True
            
            # 启动服务器进程
            self.logger.info("正在启动 Mermaid MCP 服务器...")
            
            # 构建命令
            cmd = [
                "python", 
                "mermaid_mcp_server.py", 
                "--transport", "sse",
                "--host", "0.0.0.0",
                "--port", str(self.server_url.split(':')[-1])
            ]
            
            # 启动进程
            self.server_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # 等待服务器启动
            time.sleep(2)
            
            # 检查服务器是否成功启动
            for i in range(10):  # 尝试10次
                if self._check_server_running():
                    self.logger.info(f"Mermaid MCP 服务器已启动，端口: {self.server_url.split(':')[-1]}")
                    return True
                time.sleep(1)
                
            self.logger.error("Mermaid MCP 服务器启动失败")
            return False
                
        except Exception as e:
            self.logger.error(f"启动 Mermaid MCP 服务器失败: {e}")
            return False
    
    def _check_server_running(self) -> bool:
        """
        检查 Mermaid MCP 服务器是否正在运行
        
        Returns:
            bool: 服务器是否正在运行
        """
        try:
            # 尝试调用服务器 API
            # FastMCP 服务器可能没有特定的健康检查端点，尝试访问根路径
            response = requests.get(
                f"{self.server_url}/",
                timeout=2
            )
            # 即使返回 404，只要服务器响应，我们就认为它在运行
            return response.status_code < 500
        except Exception as e:
            self.logger.warning(f"检查服务器状态失败: {e}")
            return False
    
    def stop_server(self):
        """停止 Mermaid MCP 服务器"""
        if self.server_process and self.server_process.poll() is None:
            self.logger.info("正在停止 Mermaid MCP 服务器...")
            self.server_process.terminate()
            try:
                self.server_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.server_process.kill()
            self.logger.info("Mermaid MCP 服务器已停止")
    
    def render_mermaid(self, mermaid_code: str, output_config: Dict) -> Dict:
        """
        调用 MCP 服务渲染 Mermaid 图表
        
        Args:
            mermaid_code: Mermaid 代码
            output_config: 输出配置，包含 format, theme 等
            
        Returns:
            Dict: 渲染结果
            
        Raises:
            MCPServiceError: MCP 服务调用失败
        """
        # 验证输出配置
        self._validate_output_config(output_config)
        
        # 优先使用直接调用方式（参考 app_zhongyao.py）
        if mermaid_backend:
            try:
                # 获取输出格式和主题
                output_format = output_config.get('format', 'png')
                theme = output_config.get('theme', 'default')
                width = output_config.get('width')
                height = output_config.get('height')
                background_color = output_config.get('background_color', '')
                
                self.logger.info(f"使用直接调用方式渲染 Mermaid 图表为 {output_format} 格式")
                
                # 直接调用 mermaid_backend 的转换函数
                result = mermaid_backend.convert_mermaid_to_image(
                    mermaid_code=mermaid_code,
                    output_format=output_format,
                    theme=theme,
                    background_color=background_color,
                    width=width,
                    height=height
                )
                
                if result.get('success'):
                    # 将 base64 数据转换为二进制数据
                    image_base64 = result['data']['image_base64']
                    binary_data = base64.b64decode(image_base64)
                    
                    self.logger.info(f"成功转换图表为 {output_format} 格式 ({len(binary_data)} 字节)")
                    
                    return {
                        'success': True,
                        output_format: binary_data,
                        'format': output_format,
                        'theme': theme,
                        'size': {
                            'width': width or 1200,
                            'height': height or 800
                        }
                    }
                else:
                    error_msg = result.get('error', '未知错误')
                    self.logger.error(f"Mermaid 转换失败: {error_msg}")
                    raise MCPServiceError(error_msg)
                    
            except Exception as e:
                self.logger.error(f"直接调用 mermaid_backend 失败: {e}")
                # 如果直接调用失败，回退到原来的 HTTP 方式
                pass
        
        # 回退方案：直接使用 mermaid.ink API 渲染图表
        try:
            # 清理 Mermaid 代码（移除 markdown 代码块标记）
            cleaned_code = mermaid_code.replace("```mermaid", "").replace("```", "").strip()
            
            # Base64 编码 Mermaid 代码
            encoded_diagram = base64.urlsafe_b64encode(cleaned_code.encode('utf-8')).decode('ascii')
            
            # 获取输出格式和主题
            output_format = output_config.get('format', 'png')
            theme = output_config.get('theme', 'default')
            width = output_config.get('width')
            height = output_config.get('height')
            background_color = output_config.get('background_color', '')
            
            # 构建 API URL
            url = self._build_api_url(encoded_diagram, output_format, theme, background_color, width, height)
            
            self.logger.info(f"使用回退方案，正在请求 mermaid.ink API: {url}")
            
            # 发送 HTTP 请求
            for attempt in range(self.retry_count):
                try:
                    response = requests.get(url, timeout=self.timeout)
                    
                    if response.status_code == 200:
                        # 获取二进制数据
                        binary_data = response.content
                        
                        self.logger.info(f"成功转换图表为 {output_format} 格式 ({len(binary_data)} 字节)")
                        
                        return {
                            'success': True,
                            output_format: binary_data,
                            'format': output_format,
                            'theme': theme,
                            'size': {
                                'width': width or 1200,
                                'height': height or 800
                            }
                        }
                    else:
                        if response.status_code == 400:
                            error_msg = "无效的 Mermaid 语法"
                        elif response.status_code == 413:
                            error_msg = "图表对于 API 来说太大了"
                        else:
                            error_msg = f"转换失败：HTTP {response.status_code}"
                        
                        if attempt == self.retry_count - 1:
                            raise MCPServiceError(error_msg)
                        
                        self.logger.warning(f"{error_msg}，正在重试 ({attempt+1}/{self.retry_count})")
                        time.sleep(2 ** attempt)
                
                except requests.Timeout:
                    error_msg = "转换超时 - mermaid.ink 响应时间过长"
                    if attempt == self.retry_count - 1:
                        raise MCPServiceError(error_msg)
                    
                    self.logger.warning(f"{error_msg}，正在重试 ({attempt+1}/{self.retry_count})")
                    time.sleep(2 ** attempt)
                    
                except requests.ConnectionError:
                    error_msg = "连接错误：无法访问 mermaid.ink 服务"
                    if attempt == self.retry_count - 1:
                        raise MCPServiceError(error_msg)
                    
                    self.logger.warning(f"{error_msg}，正在重试 ({attempt+1}/{self.retry_count})")
                    time.sleep(2 ** attempt)
                    
                except Exception as e:
                    error_msg = f"请求错误：{str(e)}"
                    if attempt == self.retry_count - 1:
                        raise MCPServiceError(error_msg)
                    
                    self.logger.warning(f"{error_msg}，正在重试 ({attempt+1}/{self.retry_count})")
                    time.sleep(2 ** attempt)
                
        except Exception as e:
            error_msg = f"转换过程中发生意外错误：{str(e)}"
            self.logger.error(error_msg)
            raise MCPServiceError(error_msg)
        
        # 不应该到达这里，但为了完整性
        raise MCPServiceError("渲染失败，已达到最大重试次数")
    
    def batch_render(self, mermaid_code: str, formats: List[str], theme: str = 'default') -> Dict:
        """
        批量生成多种格式
        
        Args:
            mermaid_code: Mermaid 代码
            formats: 输出格式列表，如['png', 'svg', 'pdf']
            theme: 主题
            
        Returns:
            Dict: 包含多种格式的渲染结果
        """
        results = {}
        success_count = 0
        
        for fmt in formats:
            try:
                output_config = {
                    'format': fmt,
                    'theme': theme
                }
                
                result = self.render_mermaid(mermaid_code, output_config)
                
                if result.get('success'):
                    results[fmt] = result.get(fmt)
                    success_count += 1
            except MCPServiceError as e:
                self.logger.error(f"渲染 {fmt} 格式失败: {e}")
                continue
        
        results['success'] = success_count > 0
        results['total'] = len(formats)
        results['successful'] = success_count
        
        return results
    
    def validate_mermaid_syntax(self, mermaid_code: str) -> Dict:
        """
        验证 Mermaid 语法
        
        Args:
            mermaid_code: Mermaid 代码
            
        Returns:
            Dict: 验证结果
        """
        # 优先使用直接调用方式
        if mermaid_backend:
            try:
                self.logger.info("使用直接调用方式验证 Mermaid 语法")
                result = mermaid_backend.validate_mermaid_syntax(mermaid_code)
                return result
            except Exception as e:
                self.logger.error(f"直接调用验证失败: {e}")
                # 回退到 HTTP 方式
                pass
        
        # 回退方案：HTTP 请求
        try:
            # 准备请求数据，符合 FastMCP API 格式
            request_data = {
                "input": {
                    "mermaid_code": mermaid_code
                }
            }
            
            response = requests.post(
                f"{self.server_url}/api/tools/validate_mermaid_syntax",
                json=request_data,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                # 从 FastMCP 响应中提取结果
                if result.get('output'):
                    return {
                        'valid': result['output'].get('valid', False),
                        'message': result['output'].get('message', ''),
                        'error': result['output'].get('error', '')
                    }
                return {
                    'valid': False,
                    'error': '无效的响应格式'
                }
            else:
                return {
                    'valid': False,
                    'error': f"验证失败: HTTP {response.status_code}"
                }
        except Exception as e:
            return {
                'valid': False,
                'error': f"验证失败: {e}"
            }
    
    def get_supported_options(self) -> Dict:
        """
        获取支持的选项
        
        Returns:
            Dict: 支持的主题和格式
        """
        # 优先使用直接调用方式
        if mermaid_backend:
            try:
                self.logger.info("使用直接调用方式获取支持的选项")
                result = mermaid_backend.get_supported_options()
                return result
            except Exception as e:
                self.logger.error(f"直接调用获取选项失败: {e}")
                # 回退到 HTTP 方式
                pass
        
        # 回退方案：HTTP 请求
        try:
            # 准备请求数据，符合 FastMCP API 格式
            request_data = {
                "input": {}  # 空输入，因为这个工具不需要输入参数
            }
            
            response = requests.post(
                f"{self.server_url}/api/tools/get_supported_options",
                json=request_data,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                # 从 FastMCP 响应中提取结果
                if result.get('output'):
                    return {
                        'themes': result['output'].get('themes', self.supported_themes),
                        'formats': result['output'].get('formats', self.supported_formats)
                    }
            
            # 如果请求失败或响应格式不正确，返回默认值
            return {
                'themes': self.supported_themes,
                'formats': self.supported_formats
            }
        except Exception as e:
            self.logger.warning(f"获取支持的选项失败: {e}")
            return {
                'themes': self.supported_themes,
                'formats': self.supported_formats
            }
    
    def _build_api_url(
        self,
        encoded_diagram: str, 
        output_format: str, 
        theme: str, 
        background_color: str, 
        width: Optional[int] = None, 
        height: Optional[int] = None
    ) -> str:
        """
        构建 mermaid.ink API URL
        
        Args:
            encoded_diagram: Base64 编码的 Mermaid 代码
            output_format: 输出格式 - png、jpg、svg 或 pdf
            theme: 主题 - default、dark、neutral 或 forest
            background_color: 背景颜色
            width: 图像宽度（像素）
            height: 图像高度（像素）
            
        Returns:
            str: API URL
        """
        # 根据格式选择不同的端点
        if output_format == "svg":
            base_url = f"https://mermaid.ink/svg/{encoded_diagram}"
        elif output_format == "pdf":
            base_url = f"https://mermaid.ink/pdf/{encoded_diagram}"
        else:  # png, jpg, jpeg
            base_url = f"https://mermaid.ink/img/{encoded_diagram}"
        
        # 构建查询参数
        params = {}
        
        # 格式特定参数
        if output_format in ["png", "jpg", "jpeg"]:
            params["type"] = output_format
            
        # 主题参数（仅适用于图像格式，不适用于 SVG/PDF）
        if theme and theme != "default" and output_format in ["png", "jpg", "jpeg"]:
            params["theme"] = theme
        
        # 背景颜色参数
        if background_color:
            if background_color.startswith("!"):
                params["bgColor"] = background_color
            else:
                color = background_color.lstrip("#")
                if len(color) == 6 and all(c in "0123456789ABCDEFabcdef" for c in color):
                    params["bgColor"] = color
        
        # 尺寸参数
        if width:
            params["width"] = str(width)
        if height:
            params["height"] = str(height)
        
        # 组合 URL 和参数
        if params:
            return f"{base_url}?{requests.compat.urlencode(params)}"
        else:
            return base_url
    
    def _validate_output_config(self, config: Dict) -> bool:
        """
        验证输出配置
        
        Args:
            config: 输出配置
            
        Returns:
            bool: 配置是否有效
            
        Raises:
            ValueError: 配置无效
        """
        # 验证格式
        fmt = config.get('format')
        if fmt and fmt not in self.supported_formats:
            raise ValueError(f"不支持的输出格式: {fmt}，支持的格式: {', '.join(self.supported_formats)}")
        
        # 验证主题
        theme = config.get('theme')
        if theme and theme not in self.supported_themes:
            raise ValueError(f"不支持的主题: {theme}，支持的主题: {', '.join(self.supported_themes)}")
        
        # 验证尺寸
        width = config.get('width')
        if width and (not isinstance(width, int) or width <= 0):
            raise ValueError(f"无效的宽度: {width}，应为正整数")
        
        height = config.get('height')
        if height and (not isinstance(height, int) or height <= 0):
            raise ValueError(f"无效的高度: {height}，应为正整数")
        
        return True