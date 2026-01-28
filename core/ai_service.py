"""
AI服务模块
负责调用AI模型分析代码结构，生成Mermaid图表
"""
import os
import re
import time
import yaml
import json
from typing import Dict, Any, Optional, List
from pathlib import Path
import logging
from .logger_config import get_project_logger, log_execution_time

# 导入AI模型客户端
try:
    import openai
except ImportError:
    openai = None

try:
    import anthropic
except ImportError:
    anthropic = None


class AIServiceError(Exception):
    """AI服务异常类"""
    pass


class AIService:
    """AI服务类，负责调用AI模型分析代码结构"""
    
    def __init__(self, config: Dict):
        """
        初始化AI服务
        
        Args:
            config: 配置字典，包含AI服务相关配置
        """
        self.timeout = config.get('timeout', 30)
        self.max_tokens = config.get('max_tokens', 4000)
        self.temperature = config.get('temperature', 0.1)
        self.retry_count = config.get('retry_count', 3)
        self.model_config = config
        
        # 加载提示词模板
        self.prompt_templates = self._load_prompts()
        
        # 配置API密钥
        self._setup_api_keys()
    
    def _load_prompts(self) -> Dict:
        """
        加载提示词模板
        
        Returns:
            Dict: 提示词模板字典
        """
        try:
            # 尝试从配置文件加载
            prompts_path = Path(__file__).parent.parent / 'config' / 'prompts.yaml'
            with open(prompts_path, 'r', encoding='utf-8') as f:
                prompts = yaml.safe_load(f)
            return prompts
        except Exception as e:
            logging.warning(f"加载提示词模板失败: {e}")
            # 返回默认提示词
            return {
                'mermaid_generation': {
                    'system_prompt': '你是一个专业的系统架构分析师，负责将代码转换为Mermaid图表。只输出Mermaid代码，不要任何解释。',
                    'user_prompt_templates': {
                        'flowchart': '请分析以下代码并生成flowchart类型的Mermaid图表：\n\n{code_content}'
                    }
                }
            }
    
    def _setup_api_keys(self):
        """配置API密钥"""
        # OpenAI API密钥
        openai_key = os.environ.get('OPENAI_API_KEY')
        if openai and openai_key:
            openai.api_key = openai_key
        
        # Claude API密钥
        self.claude_key = os.environ.get('CLAUDE_API_KEY')
        
        # Kimi API密钥
        self.kimi_key = os.environ.get('KIMI_API_KEY')
        
        # 硅基流动API密钥
        self.siliconflow_key = os.environ.get('SILICONFLOW_API_KEY')
        self.siliconflow_base_url = os.environ.get('SILICONFLOW_BASE_URL', 'https://api.siliconflow.cn/v1')
        
        # 魔搭社区API密钥
        self.modelscope_key = os.environ.get('MODELSCOPE_API_KEY')
        self.modelscope_base_url = os.environ.get('MODELSCOPE_BASE_URL', 'https://api-inference.modelscope.cn/v1')
    
    def analyze_code_structure(self, code_content: str, diagram_type: str) -> str:
        """
        分析代码结构生成Mermaid代码
        
        Args:
            code_content: 代码内容
            diagram_type: 图表类型，如'flowchart', 'classDiagram'等
            
        Returns:
            str: 生成的Mermaid代码
            
        Raises:
            AIServiceError: AI服务调用失败
        """
        # 获取提示词模板
        templates = self.prompt_templates.get('mermaid_generation', {})
        system_prompt = templates.get('system_prompt', '')
        
        # 获取用户提示词模板
        user_templates = templates.get('user_prompt_templates', {})
        user_prompt_template = user_templates.get(diagram_type, '')
        
        if not user_prompt_template:
            # 使用默认模板
            user_prompt_template = f'请分析以下代码并生成{diagram_type}类型的Mermaid图表：\n\n{{code_content}}'
        
        # 填充代码内容
        user_prompt = user_prompt_template.format(code_content=code_content)
        
        # 调用AI模型
        response = self._call_model_with_retry(system_prompt, user_prompt)
        
        # 提取Mermaid代码
        mermaid_code = self.extract_mermaid_code(response)
        
        # 验证Mermaid语法
        if not self.validate_mermaid_syntax(mermaid_code):
            raise AIServiceError("生成的Mermaid代码语法无效")
        
        # 优化图表
        optimized_code = self.optimize_diagram(mermaid_code)
        
        return f"```mermaid\n{optimized_code}\n```"
    
    def _call_model_with_retry(self, system_prompt: str, user_prompt: str) -> str:
        """
        带重试的模型调用
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            
        Returns:
            str: 模型响应
            
        Raises:
            AIServiceError: 所有重试都失败
        """
        last_error = None
        
        for attempt in range(self.retry_count):
            try:
                return self._call_model(system_prompt, user_prompt)
            except Exception as e:
                last_error = e
                logging.warning(f"模型调用失败 (尝试 {attempt+1}/{self.retry_count}): {e}")
                time.sleep(2 ** attempt)  # 指数退避
        
        raise AIServiceError(f"模型调用失败，已重试{self.retry_count}次: {last_error}")
    
    def _call_model(self, system_prompt: str, user_prompt: str) -> str:
        """
        调用AI模型
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            
        Returns:
            str: 模型响应
        """
        model_name = self.model_config.get('default_model', 'openai')
        
        if model_name == 'openai':
            return self._call_openai(system_prompt, user_prompt)
        elif model_name == 'claude':
            return self._call_claude(system_prompt, user_prompt)
        elif model_name == 'kimi':
            return self._call_kimi(system_prompt, user_prompt)
        elif model_name == 'siliconflow':
            return self._call_siliconflow(system_prompt, user_prompt)
        elif model_name == 'modelscope':
            return self._call_modelscope(system_prompt, user_prompt)
        else:
            raise AIServiceError(f"不支持的模型: {model_name}")
    
    def _call_openai(self, system_prompt: str, user_prompt: str) -> str:
        """
        调用OpenAI API
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            
        Returns:
            str: 模型响应
        """
        if not openai:
            raise AIServiceError("OpenAI模块未安装")
        
        if not openai.api_key:
            raise AIServiceError("OpenAI API密钥未配置")
        
        try:
            response = openai.ChatCompletion.create(
                model=self.model_config.get('models', {}).get('openai', {}).get('model_name', 'gpt-4'),
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                timeout=self.timeout
            )
            
            return response.choices[0].message.content
        except Exception as e:
            raise AIServiceError(f"OpenAI API调用失败: {e}")
    
    def _call_claude(self, system_prompt: str, user_prompt: str) -> str:
        """
        调用Claude API
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            
        Returns:
            str: 模型响应
        """
        if not anthropic:
            raise AIServiceError("Anthropic模块未安装")
        
        if not self.claude_key:
            raise AIServiceError("Claude API密钥未配置")
        
        try:
            client = anthropic.Anthropic(api_key=self.claude_key)
            
            response = client.messages.create(
                model=self.model_config.get('models', {}).get('claude', {}).get('model_name', 'claude-3-sonnet-20240229'),
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            return response.content[0].text
        except Exception as e:
            raise AIServiceError(f"Claude API调用失败: {e}")
    
    def _call_kimi(self, system_prompt: str, user_prompt: str) -> str:
        """
        调用Kimi API
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            
        Returns:
            str: 模型响应
        """
        # 这里简化实现，实际应该使用Kimi的API客户端
        raise AIServiceError("Kimi API暂未实现")
    
    def _call_siliconflow(self, system_prompt: str, user_prompt: str) -> str:
        """
        调用硅基流动API
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            
        Returns:
            str: 模型响应
        """
        if not self.siliconflow_key:
            raise AIServiceError("硅基流动API密钥未配置")
        
        try:
            import requests
            
            model_name = self.model_config.get('models', {}).get('siliconflow', {}).get('model_name', 'deepseek-ai/DeepSeek-V3')
            
            headers = {
                'Authorization': f'Bearer {self.siliconflow_key}',
                'Content-Type': 'application/json'
            }
            
            data = {
                'model': model_name,
                'messages': [
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': user_prompt}
                ],
                'temperature': self.temperature,
                'max_tokens': self.max_tokens
            }
            
            response = requests.post(
                f'{self.siliconflow_base_url}/chat/completions',
                headers=headers,
                json=data,
                timeout=(60, self.timeout)  # 连接超时10秒，读取超时使用配置值
            )
            
            response.raise_for_status()
            result = response.json()
            
            if 'choices' not in result or not result['choices']:
                raise AIServiceError("硅基流动API返回格式错误")
            
            return result['choices'][0]['message']['content']
            
        except requests.exceptions.RequestException as e:
            raise AIServiceError(f"硅基流动API调用失败: {e}")
        except Exception as e:
            raise AIServiceError(f"硅基流动API调用异常: {e}")
    
    def _call_modelscope(self, system_prompt: str, user_prompt: str) -> str:
        """
        调用魔搭社区API
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            
        Returns:
            str: 模型响应
        """
        if not self.modelscope_key:
            raise AIServiceError("魔搭社区API密钥未配置")
        
        try:
            import requests
            
            model_name = self.model_config.get('models', {}).get('modelscope', {}).get('model_name', 'deepseek-ai/DeepSeek-V3')
            
            headers = {
                'Authorization': f'Bearer {self.modelscope_key}',
                'Content-Type': 'application/json'
            }
            
            data = {
                'model': model_name,
                'messages': [
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': user_prompt}
                ],
                'temperature': self.temperature,
                'max_tokens': self.max_tokens
            }
            
            response = requests.post(
                f'{self.modelscope_base_url}/chat/completions',
                headers=headers,
                json=data,
                timeout=(60, self.timeout)  # 连接超时10秒，读取超时使用配置值
            )
            
            response.raise_for_status()
            result = response.json()
            
            if 'choices' not in result or not result['choices']:
                raise AIServiceError("魔搭社区API返回格式错误")
            
            return result['choices'][0]['message']['content']
            
        except requests.exceptions.RequestException as e:
            # 如果魔搭社区API失败，自动切换到硅基流动
            logging.warning(f"魔搭社区API调用失败: {e}，自动切换到硅基流动API")
            try:
                return self._call_siliconflow(system_prompt, user_prompt)
            except Exception as fallback_error:
                logging.error(f"备用API也失败: {fallback_error}")
                raise AIServiceError(f"魔搭社区API调用失败: {e}，备用API也失败: {fallback_error}")
        except Exception as e:
            # 如果魔搭社区API失败，自动切换到硅基流动
            logging.warning(f"魔搭社区API调用异常: {e}，自动切换到硅基流动API")
            try:
                return self._call_siliconflow(system_prompt, user_prompt)
            except Exception as fallback_error:
                logging.error(f"备用API也失败: {fallback_error}")
                raise AIServiceError(f"魔搭社区API调用异常: {e}，备用API也失败: {fallback_error}")
    
    def extract_mermaid_code(self, response: str) -> str:
        """
        从AI响应中提取Mermaid代码
        
        Args:
            response: AI响应文本
            
        Returns:
            str: 提取的Mermaid代码
            
        Raises:
            AIServiceError: 未找到有效的Mermaid代码
        """
        # 使用正则表达式提取```mermaid和```之间的内容
        pattern = r'```mermaid\s*(.*?)\s*```'
        match = re.search(pattern, response, re.DOTALL)
        
        if not match:
            raise AIServiceError("未找到有效的Mermaid代码")
        
        return match.group(1).strip()
    
    def validate_mermaid_syntax(self, mermaid_code: str) -> bool:
        """
        验证Mermaid语法正确性
        
        Args:
            mermaid_code: Mermaid代码
            
        Returns:
            bool: 语法是否正确
        """
        # 简单的语法检查
        # 实际应该使用更复杂的验证逻辑或调用Mermaid解析器
        
        # 检查是否包含基本图表类型
        basic_types = ['graph', 'flowchart', 'sequenceDiagram', 'classDiagram', 'stateDiagram']
        has_type = any(mermaid_code.strip().startswith(t) for t in basic_types)
        
        # 检查箭头语法
        has_arrows = '-->' in mermaid_code or '---' in mermaid_code
        
        # 检查括号匹配
        brackets_match = mermaid_code.count('[') == mermaid_code.count(']')
        parens_match = mermaid_code.count('(') == mermaid_code.count(')')
        
        return has_type and has_arrows and brackets_match and parens_match
    
    def optimize_diagram(self, mermaid_code: str) -> str:
        """
        优化图表布局和可读性
        
        Args:
            mermaid_code: 原始Mermaid代码
            
        Returns:
            str: 优化后的Mermaid代码
        """
        # 这里简化实现，实际应该有更复杂的优化逻辑
        
        # 确保每个节点定义在单独一行
        lines = mermaid_code.split('\n')
        result_lines = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # 处理多个箭头在同一行的情况
            if line.count('-->') > 1 or line.count('---') > 1:
                parts = re.split(r'(-->|---)', line)
                current = parts[0]
                
                for i in range(1, len(parts), 2):
                    if i+1 < len(parts):
                        arrow = parts[i]
                        target = parts[i+1]
                        result_lines.append(f"{current.strip()} {arrow} {target.strip()}")
                        current = target
            else:
                result_lines.append(line)
        
        return '\n'.join(result_lines)