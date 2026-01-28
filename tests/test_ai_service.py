"""
AI服务模块的测试用例
采用TDD方式：先写测试，再实现功能
"""
import pytest
from unittest.mock import patch, MagicMock
import yaml
import os
import json

from core.ai_service import AIService, AIServiceError


class TestAIService:
    """AI服务测试类"""
    
    def test_init_ai_service(self, test_config):
        """测试AI服务初始化"""
        service = AIService(test_config['ai_service'])
        
        assert service.timeout == test_config['ai_service']['timeout']
        assert service.max_tokens == test_config['ai_service']['max_tokens']
        assert service.temperature == test_config['ai_service']['temperature']
    
    def test_load_prompts(self, monkeypatch):
        """测试加载提示词模板"""
        # 模拟配置文件
        mock_prompts = {
            'mermaid_generation': {
                'system_prompt': 'System prompt',
                'user_prompt_templates': {
                    'flowchart': 'Flowchart template {code_content}'
                }
            }
        }
        
        # 模拟yaml.safe_load函数
        def mock_yaml_load(*args, **kwargs):
            return mock_prompts
        
        # 模拟open函数
        mock_open = MagicMock()
        mock_open.return_value.__enter__.return_value = "mock file content"
        
        # 应用模拟
        monkeypatch.setattr('builtins.open', mock_open)
        monkeypatch.setattr('yaml.safe_load', mock_yaml_load)
        
        service = AIService({})
        prompts = service._load_prompts()
        
        assert prompts == mock_prompts
    
    @patch('core.ai_service.openai.ChatCompletion.create')
    def test_analyze_code_structure_openai(self, mock_create, test_config, sample_python_code, mock_ai_response):
        """测试使用OpenAI分析代码结构"""
        # 模拟OpenAI API响应
        mock_response = MagicMock()
        mock_response.choices[0].message.content = mock_ai_response
        mock_create.return_value = mock_response
        
        service = AIService(test_config['ai_service'])
        service.model_config = {'default_model': 'openai'}
        
        # 模拟提示词模板
        service.prompt_templates = {
            'mermaid_generation': {
                'system_prompt': 'System prompt',
                'user_prompt_templates': {
                    'flowchart': 'Flowchart template {code_content}'
                }
            }
        }
        
        result = service.analyze_code_structure(sample_python_code, 'flowchart')
        
        # 验证结果
        assert '```mermaid' in result
        assert 'graph TD' in result
        assert '```' in result
        
        # 验证API调用
        mock_create.assert_called_once()
    
    @patch('core.ai_service.anthropic.Anthropic')
    def test_analyze_code_structure_claude(self, mock_anthropic, test_config, sample_python_code, mock_ai_response):
        """测试使用Claude分析代码结构"""
        # 模拟Claude API响应
        mock_client = MagicMock()
        mock_client.messages.create.return_value.content[0].text = mock_ai_response
        mock_anthropic.return_value = mock_client
        
        service = AIService(test_config['ai_service'])
        service.model_config = {'default_model': 'claude'}
        
        # 模拟提示词模板
        service.prompt_templates = {
            'mermaid_generation': {
                'system_prompt': 'System prompt',
                'user_prompt_templates': {
                    'flowchart': 'Flowchart template {code_content}'
                }
            }
        }
        
        result = service.analyze_code_structure(sample_python_code, 'flowchart')
        
        # 验证结果
        assert '```mermaid' in result
        assert 'graph TD' in result
        assert '```' in result
        
        # 验证API调用
        mock_client.messages.create.assert_called_once()
    
    @patch('requests.post')
    def test_analyze_code_structure_siliconflow(self, mock_post, test_config, sample_python_code, mock_ai_response):
        """测试使用硅基流动分析代码结构"""
        # 模拟硅基流动API响应
        mock_response = MagicMock()
        mock_response.json.return_value = {
            'choices': [
                {
                    'message': {
                        'content': mock_ai_response
                    }
                }
            ]
        }
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response
        
        service = AIService(test_config['ai_service'])
        service.model_config = {'default_model': 'siliconflow'}
        service.siliconflow_key = 'test_key'
        service.siliconflow_base_url = 'https://api.siliconflow.cn/v1'
        
        # 模拟提示词模板
        service.prompt_templates = {
            'mermaid_generation': {
                'system_prompt': 'System prompt',
                'user_prompt_templates': {
                    'flowchart': 'Flowchart template {code_content}'
                }
            }
        }
        
        result = service.analyze_code_structure(sample_python_code, 'flowchart')
        
        # 验证结果
        assert '```mermaid' in result
        assert 'graph TD' in result
        assert '```' in result
        
        # 验证API调用
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        assert 'https://api.siliconflow.cn/v1/chat/completions' in call_args[0]
        assert call_args[1]['headers']['Authorization'] == 'Bearer test_key'
    
    @patch('requests.post')
    def test_analyze_code_structure_modelscope(self, mock_post, test_config, sample_python_code, mock_ai_response):
        """测试使用魔搭社区分析代码结构"""
        # 模拟魔搭社区API响应
        mock_response = MagicMock()
        mock_response.json.return_value = {
            'choices': [
                {
                    'message': {
                        'content': mock_ai_response
                    }
                }
            ]
        }
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response
        
        service = AIService(test_config['ai_service'])
        service.model_config = {'default_model': 'modelscope'}
        service.modelscope_key = 'test_key'
        service.modelscope_base_url = 'https://api-inference.modelscope.cn/v1'
        
        # 模拟提示词模板
        service.prompt_templates = {
            'mermaid_generation': {
                'system_prompt': 'System prompt',
                'user_prompt_templates': {
                    'flowchart': 'Flowchart template {code_content}'
                }
            }
        }
        
        result = service.analyze_code_structure(sample_python_code, 'flowchart')
        
        # 验证结果
        assert '```mermaid' in result
        assert 'graph TD' in result
        assert '```' in result
        
        # 验证API调用
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        assert 'https://api-inference.modelscope.cn/v1/chat/completions' in call_args[0]
        assert call_args[1]['headers']['Authorization'] == 'Bearer test_key'
    
    def test_validate_mermaid_syntax_valid(self, test_config, sample_mermaid_code):
        """测试验证有效的Mermaid语法"""
        service = AIService(test_config['ai_service'])
        
        # 提取Mermaid代码（去掉```mermaid和```）
        mermaid_code = sample_mermaid_code.replace('```mermaid', '').replace('```', '').strip()
        
        result = service.validate_mermaid_syntax(mermaid_code)
        assert result is True
    
    def test_validate_mermaid_syntax_invalid(self, test_config):
        """测试验证无效的Mermaid语法"""
        service = AIService(test_config['ai_service'])
        
        # 无效的Mermaid代码
        invalid_code = '''
        graph TD
            A --> B
            C -- Missing arrow
            D --> [Invalid node
        '''
        
        result = service.validate_mermaid_syntax(invalid_code)
        assert result is False
    
    def test_extract_mermaid_code(self, test_config):
        """测试从AI响应中提取Mermaid代码"""
        service = AIService(test_config['ai_service'])
        
        # 带有额外文本的响应
        response = '''
        这是一个系统架构图：
        
        ```mermaid
        graph TD
            A[Module A] --> B[Module B]
            B --> C[Module C]
        ```
        
        希望这对你有帮助！
        '''
        
        extracted = service.extract_mermaid_code(response)
        
        assert extracted.strip() == 'graph TD\n    A[Module A] --> B[Module B]\n    B --> C[Module C]'
    
    def test_extract_mermaid_code_no_code(self, test_config):
        """测试从不包含Mermaid代码的响应中提取"""
        service = AIService(test_config['ai_service'])
        
        # 不包含Mermaid代码的响应
        response = '''
        抱歉，我无法生成Mermaid代码，因为提供的代码结构不完整。
        请提供更多信息。
        '''
        
        with pytest.raises(AIServiceError, match="未找到有效的Mermaid代码"):
            service.extract_mermaid_code(response)
    
    def test_optimize_diagram(self, test_config, sample_mermaid_code):
        """测试优化图表布局"""
        service = AIService(test_config['ai_service'])
        
        # 提取Mermaid代码（去掉```mermaid和```）
        mermaid_code = sample_mermaid_code.replace('```mermaid', '').replace('```', '').strip()
        
        optimized = service.optimize_diagram(mermaid_code)
        
        # 验证优化后的代码仍然包含原始节点
        assert 'A[UserService]' in optimized
        assert 'B[Database]' in optimized
        assert '-->' in optimized
    
    @patch('core.ai_service.AIService._call_openai')
    @patch('core.ai_service.AIService._call_claude')
    def test_model_selection(self, mock_claude, mock_openai, test_config, sample_python_code):
        """测试模型选择逻辑"""
        service = AIService(test_config['ai_service'])
        
        # 模拟提示词模板
        service.prompt_templates = {
            'mermaid_generation': {
                'system_prompt': 'System prompt',
                'user_prompt_templates': {
                    'flowchart': 'Flowchart template {code_content}'
                }
            }
        }
        
        # 测试OpenAI模型
        service.model_config = {'default_model': 'openai'}
        mock_openai.return_value = "OpenAI response"
        
        result = service.analyze_code_structure(sample_python_code, 'flowchart')
        assert mock_openai.called
        assert not mock_claude.called
        
        # 重置模拟
        mock_openai.reset_mock()
        mock_claude.reset_mock()
        
        # 测试Claude模型
        service.model_config = {'default_model': 'claude'}
        mock_claude.return_value = "Claude response"
        
        result = service.analyze_code_structure(sample_python_code, 'flowchart')
        assert not mock_openai.called
        assert mock_claude.called
    
    def test_retry_logic(self, test_config):
        """测试重试逻辑"""
        service = AIService(test_config['ai_service'])
        service.retry_count = 3
        
        # 模拟一个总是失败的函数
        call_count = 0
        def failing_function(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            raise Exception("API error")
        
        # 替换_call_model方法
        service._call_model = failing_function
        
        # 模拟提示词模板
        service.prompt_templates = {
            'mermaid_generation': {
                'system_prompt': 'System prompt',
                'user_prompt_templates': {
                    'flowchart': 'Flowchart template {code_content}'
                }
            }
        }
        
        # 应该尝试调用3次后失败
        with pytest.raises(AIServiceError):
            service.analyze_code_structure("sample code", 'flowchart')
        
        assert call_count == 3  # 验证重试次数