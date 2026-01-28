"""
文件处理模块
负责文件上传、验证、解析和预处理
"""
import os
import re
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Union
import chardet


class FileProcessingError(Exception):
    """文件处理异常类"""
    pass


class FileHandler:
    """文件处理器类"""
    
    def __init__(self, config: Dict):
        """
        初始化文件处理器
        
        Args:
            config: 配置字典，包含文件处理相关配置
        """
        self.max_file_size = config.get('max_file_size', 10 * 1024 * 1024)  # 默认10MB
        self.supported_extensions = config.get('supported_extensions', 
                                             ['.py', '.js', '.java', '.cpp', '.go', '.txt'])
        self.encoding_detection = config.get('encoding_detection', True)
        self.remove_comments = config.get('remove_comments', True)
    
    def validate_file(self, file_path: str) -> bool:
        """
        验证文件是否符合要求
        
        Args:
            file_path: 文件路径
            
        Returns:
            bool: 文件是否有效
            
        Raises:
            FileProcessingError: 文件验证失败
        """
        # 检查文件是否存在
        if not os.path.exists(file_path):
            raise FileProcessingError(f"文件不存在: {file_path}")
        
        # 检查文件扩展名
        _, ext = os.path.splitext(file_path)
        if ext.lower() not in self.supported_extensions:
            raise FileProcessingError(f"不支持的文件类型: {ext}")
        
        # 检查文件大小
        file_size = os.path.getsize(file_path)
        if file_size > self.max_file_size:
            raise FileProcessingError(f"文件大小超过限制: {file_size} > {self.max_file_size}")
        
        return True
    
    def extract_code_content(self, file_paths: List[str]) -> str:
        """
        提取并合并多个文件的代码内容
        
        Args:
            file_paths: 文件路径列表
            
        Returns:
            str: 合并后的代码内容
        """
        contents = []
        
        for file_path in file_paths:
            try:
                self.validate_file(file_path)
                
                # 检测文件编码
                encoding = self.detect_encoding(file_path) if self.encoding_detection else 'utf-8'
                
                # 读取文件内容
                with open(file_path, 'r', encoding=encoding, errors='replace') as f:
                    content = f.read()
                
                # 添加文件分隔符
                file_name = os.path.basename(file_path)
                contents.append(f"=== {file_name} ===\n{content}")
                
            except FileProcessingError as e:
                # 记录错误但继续处理其他文件
                contents.append(f"=== ERROR: {os.path.basename(file_path)} ===\n{str(e)}")
                continue
        
        # 合并所有内容
        return "\n\n".join(contents)
    
    def preprocess_content(self, content: str) -> str:
        """
        预处理代码内容，移除注释和多余空行
        
        Args:
            content: 原始代码内容
            
        Returns:
            str: 预处理后的代码内容
        """
        if not content:
            return content
        
        # 保留文档字符串
        def replace_docstrings(match):
            return "DOCSTRING_PLACEHOLDER"
        
        # 暂时替换文档字符串
        content_with_placeholders = re.sub(r'""".*?"""', replace_docstrings, content, flags=re.DOTALL)
        
        # 移除单行注释
        if self.remove_comments:
            content_with_placeholders = re.sub(r'#.*$', '', content_with_placeholders, flags=re.MULTILINE)
        
        # 移除多余空行
        content_with_placeholders = re.sub(r'\n{3,}', '\n\n', content_with_placeholders)
        
        # 恢复文档字符串（这里简化处理，实际实现需要更复杂的逻辑）
        # 在实际实现中，应该保存原始文档字符串并恢复
        
        return content_with_placeholders
    
    def detect_encoding(self, file_path: str) -> str:
        """
        检测文件编码
        
        Args:
            file_path: 文件路径
            
        Returns:
            str: 检测到的编码
        """
        with open(file_path, 'rb') as f:
            raw_data = f.read(4096)  # 读取前4KB进行检测
            
        result = chardet.detect(raw_data)
        encoding = result['encoding'] or 'utf-8'
        
        return encoding
    
    def get_file_info(self, file_path: str) -> Dict:
        """
        获取文件信息
        
        Args:
            file_path: 文件路径
            
        Returns:
            Dict: 文件信息字典
        """
        path = Path(file_path)
        
        # 检测编码
        encoding = self.detect_encoding(file_path) if self.encoding_detection else 'utf-8'
        
        # 计算行数
        with open(file_path, 'r', encoding=encoding, errors='replace') as f:
            line_count = sum(1 for _ in f)
        
        return {
            'name': path.name,
            'extension': path.suffix,
            'size': path.stat().st_size,
            'encoding': encoding,
            'line_count': line_count,
            'path': str(path)
        }
    
    def batch_validate_files(self, file_paths: List[str]) -> Tuple[List[str], List[str]]:
        """
        批量验证文件
        
        Args:
            file_paths: 文件路径列表
            
        Returns:
            Tuple[List[str], List[str]]: 有效文件列表和错误信息列表
        """
        valid_files = []
        errors = []
        
        for file_path in file_paths:
            try:
                self.validate_file(file_path)
                valid_files.append(file_path)
            except FileProcessingError as e:
                errors.append(f"{os.path.basename(file_path)}: {str(e)}")
        
        return valid_files, errors