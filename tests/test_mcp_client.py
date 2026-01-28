"""
MCP客户端模块的测试用例
采用TDD方式：先写测试，再实现功能
"""
import pytest
from unittest.mock import patch, MagicMock
import json
import requests

from core.mcp_client import MCPClient, MCPServiceError


class TestMCPClient:
    """MCP客户端测试类"""
    
    def test_init_mcp_client(self, test_config):
        """测试MCP客户端初始化"""
        client = MCPClient(test_config['mcp_service'])
        
        assert client.server_url == test_config['mcp_service']['server_url']
        assert client.timeout == test_config['mcp_service']['timeout']
    
    @patch('core.mcp_client.requests.post')
    def test_render_mermaid_success(self, mock_post, test_config, sample_mermaid_code, mock_mcp_response):
        """测试成功渲染Mermaid图表"""
        # 模拟请求响应
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_mcp_response
        mock_post.return_value = mock_response
        
        client = MCPClient(test_config['mcp_service'])
        
        # 提取Mermaid代码（去掉```mermaid和```）
        mermaid_code = sample_mermaid_code.replace('```mermaid', '').replace('```', '').strip()
        
        output_config = {
            'format': 'png',
            'theme': 'default'
        }
        
        result = client.render_mermaid(mermaid_code, output_config)
        
        # 验证结果
        assert result['success'] is True
        assert 'png' in result
        
        # 验证请求
        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        assert args[0].endswith('/render')
        assert 'json' in kwargs
        assert kwargs['json']['code'] == mermaid_code
        assert kwargs['json']['format'] == 'png'
    
    @patch('core.mcp_client.requests.post')
    def test_render_mermaid_error(self, mock_post, test_config, sample_mermaid_code):
        """测试渲染Mermaid图表失败"""
        # 模拟请求失败
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.json.return_value = {'error': 'Invalid Mermaid syntax'}
        mock_post.return_value = mock_response
        
        client = MCPClient(test_config['mcp_service'])
        
        # 提取Mermaid代码（去掉```mermaid和```）
        mermaid_code = sample_mermaid_code.replace('```mermaid', '').replace('```', '').strip()
        
        output_config = {
            'format': 'png',
            'theme': 'default'
        }
        
        with pytest.raises(MCPServiceError, match="渲染失败"):
            client.render_mermaid(mermaid_code, output_config)
    
    @patch('core.mcp_client.requests.post')
    def test_render_mermaid_connection_error(self, mock_post, test_config, sample_mermaid_code):
        """测试渲染Mermaid图表连接错误"""
        # 模拟连接错误
        mock_post.side_effect = requests.ConnectionError("Connection refused")
        
        client = MCPClient(test_config['mcp_service'])
        
        # 提取Mermaid代码（去掉```mermaid和```）
        mermaid_code = sample_mermaid_code.replace('```mermaid', '').replace('```', '').strip()
        
        output_config = {
            'format': 'png',
            'theme': 'default'
        }
        
        with pytest.raises(MCPServiceError, match="连接MCP服务失败"):
            client.render_mermaid(mermaid_code, output_config)
    
    @patch('core.mcp_client.MCPClient.render_mermaid')
    def test_batch_render(self, mock_render, test_config, sample_mermaid_code):
        """测试批量渲染"""
        # 模拟单个渲染结果
        mock_render.side_effect = lambda code, config: {
            'success': True,
            config['format']: f"fake_{config['format']}_data"
        }
        
        client = MCPClient(test_config['mcp_service'])
        
        # 提取Mermaid代码（去掉```mermaid和```）
        mermaid_code = sample_mermaid_code.replace('```mermaid', '').replace('```', '').strip()
        
        formats = ['png', 'svg', 'pdf']
        
        results = client.batch_render(mermaid_code, formats)
        
        # 验证结果
        assert 'png' in results
        assert 'svg' in results
        assert 'pdf' in results
        assert results['success'] is True
        
        # 验证调用次数
        assert mock_render.call_count == len(formats)
    
    @patch('core.mcp_client.requests.get')
    def test_get_available_themes(self, mock_get, test_config):
        """测试获取可用主题列表"""
        # 模拟请求响应
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'themes': ['default', 'dark', 'neutral', 'forest']
        }
        mock_get.return_value = mock_response
        
        client = MCPClient(test_config['mcp_service'])
        
        themes = client.get_available_themes()
        
        # 验证结果
        assert len(themes) == 4
        assert 'default' in themes
        assert 'dark' in themes
        
        # 验证请求
        mock_get.assert_called_once()
        args, kwargs = mock_get.call_args
        assert args[0].endswith('/themes')
    
    @patch('core.mcp_client.requests.get')
    def test_check_server_health(self, mock_get, test_config):
        """测试检查服务器健康状态"""
        # 模拟请求响应
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'status': 'healthy',
            'version': '1.0.0'
        }
        mock_get.return_value = mock_response
        
        client = MCPClient(test_config['mcp_service'])
        
        status = client.check_server_health()
        
        # 验证结果
        assert status['status'] == 'healthy'
        assert 'version' in status
        
        # 验证请求
        mock_get.assert_called_once()
        args, kwargs = mock_get.call_args
        assert args[0].endswith('/health')
    
    def test_validate_output_config(self, test_config):
        """测试验证输出配置"""
        client = MCPClient(test_config['mcp_service'])
        
        # 有效配置
        valid_config = {
            'format': 'png',
            'theme': 'default',
            'width': 1200,
            'height': 800
        }
        
        result = client.validate_output_config(valid_config)
        assert result is True
        
        # 无效格式
        invalid_format = {
            'format': 'invalid',
            'theme': 'default'
        }
        
        with pytest.raises(ValueError, match="不支持的输出格式"):
            client.validate_output_config(invalid_format)
        
        # 无效主题
        invalid_theme = {
            'format': 'png',
            'theme': 'invalid'
        }
        
        with pytest.raises(ValueError, match="不支持的主题"):
            client.validate_output_config(invalid_theme)
    
    @patch('core.mcp_client.requests.post')
    def test_retry_logic(self, mock_post, test_config, sample_mermaid_code):
        """测试重试逻辑"""
        # 前两次请求失败，第三次成功
        mock_error_response = MagicMock()
        mock_error_response.status_code = 500
        
        mock_success_response = MagicMock()
        mock_success_response.status_code = 200
        mock_success_response.json.return_value = {'success': True, 'png': 'fake_data'}
        
        mock_post.side_effect = [
            requests.ConnectionError("Connection refused"),
            mock_error_response,
            mock_success_response
        ]
        
        client = MCPClient(test_config['mcp_service'])
        client.retry_count = 3
        
        # 提取Mermaid代码（去掉```mermaid和```）
        mermaid_code = sample_mermaid_code.replace('```mermaid', '').replace('```', '').strip()
        
        output_config = {
            'format': 'png',
            'theme': 'default'
        }
        
        result = client.render_mermaid(mermaid_code, output_config)
        
        # 验证结果
        assert result['success'] is True
        assert 'png' in result
        
        # 验证调用次数
        assert mock_post.call_count == 3