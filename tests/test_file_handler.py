"""
文件处理模块的测试用例
采用TDD方式：先写测试，再实现功能
"""
import pytest
import os
from pathlib import Path
from unittest.mock import patch, mock_open

from core.file_handler import FileHandler, FileProcessingError


class TestFileHandler:
    """文件处理器测试类"""
    
    def test_init_file_handler(self, test_config):
        """测试文件处理器初始化"""
        handler = FileHandler(test_config['file_handler'])
        
        assert handler.max_file_size == test_config['file_handler']['max_file_size']
        assert handler.supported_extensions == test_config['file_handler']['supported_extensions']
        assert handler.encoding_detection == test_config['file_handler']['encoding_detection']
    
    def test_validate_file_success(self, temp_dir, create_test_file, test_config):
        """测试文件验证成功案例"""
        handler = FileHandler(test_config['file_handler'])
        
        # 创建有效的测试文件
        test_file = create_test_file("print('hello')", "test.py", temp_dir)
        
        result = handler.validate_file(test_file)
        assert result is True
    
    def test_validate_file_invalid_extension(self, temp_dir, create_test_file, test_config):
        """测试无效文件扩展名"""
        handler = FileHandler(test_config['file_handler'])
        
        # 创建不支持的文件类型
        test_file = create_test_file("content", "test.exe", temp_dir)
        
        with pytest.raises(FileProcessingError, match="不支持的文件类型"):
            handler.validate_file(test_file)
    
    def test_validate_file_too_large(self, temp_dir, test_config):
        """测试文件过大的情况"""
        handler = FileHandler(test_config['file_handler'])
        
        # 创建超大文件
        large_content = "x" * (test_config['file_handler']['max_file_size'] + 1)
        test_file = Path(temp_dir) / "large.py"
        test_file.write_text(large_content)
        
        with pytest.raises(FileProcessingError, match="文件大小超过限制"):
            handler.validate_file(str(test_file))
    
    def test_validate_file_not_exists(self, test_config):
        """测试文件不存在的情况"""
        handler = FileHandler(test_config['file_handler'])
        
        with pytest.raises(FileProcessingError, match="文件不存在"):
            handler.validate_file("nonexistent.py")
    
    def test_extract_code_content_single_file(self, temp_dir, create_test_file, 
                                            sample_python_code, test_config):
        """测试单文件代码内容提取"""
        handler = FileHandler(test_config['file_handler'])
        
        test_file = create_test_file(sample_python_code, "test.py", temp_dir)
        
        content = handler.extract_code_content([test_file])
        
        assert "class UserService" in content
        assert "def create_user" in content
        assert len(content.strip()) > 0
    
    def test_extract_code_content_multiple_files(self, temp_dir, create_test_file,
                                               sample_python_code, sample_javascript_code, 
                                               test_config):
        """测试多文件代码内容提取"""
        handler = FileHandler(test_config['file_handler'])
        
        py_file = create_test_file(sample_python_code, "test.py", temp_dir)
        js_file = create_test_file(sample_javascript_code, "test.js", temp_dir)
        
        content = handler.extract_code_content([py_file, js_file])
        
        assert "class UserService" in content
        assert "class ApiClient" in content
        assert "=== test.py ===" in content  # 文件分隔符
        assert "=== test.js ===" in content
    
    def test_extract_code_content_empty_file(self, temp_dir, create_test_file, test_config):
        """测试空文件处理"""
        handler = FileHandler(test_config['file_handler'])
        
        empty_file = create_test_file("", "empty.py", temp_dir)
        
        content = handler.extract_code_content([empty_file])
        
        assert content.strip() == ""
    
    def test_preprocess_content_remove_comments(self, test_config):
        """测试预处理：移除注释"""
        handler = FileHandler(test_config['file_handler'])
        
        code_with_comments = '''
# This is a comment
def hello():  # inline comment
    """docstring"""
    print("hello")  # another comment
    
# Another comment
class Test:
    pass
'''
        
        processed = handler.preprocess_content(code_with_comments)
        
        # 应该移除单行注释，但保留docstring
        assert "# This is a comment" not in processed
        assert "# inline comment" not in processed
        assert '"""docstring"""' in processed
        assert "def hello():" in processed
    
    def test_preprocess_content_remove_empty_lines(self, test_config):
        """测试预处理：移除多余空行"""
        handler = FileHandler(test_config['file_handler'])
        
        code_with_empty_lines = '''


def hello():
    pass



class Test:
    pass


'''
        
        processed = handler.preprocess_content(code_with_empty_lines)
        
        # 不应该有连续的空行
        assert "\n\n\n" not in processed
        assert "def hello():" in processed
        assert "class Test:" in processed
    
    def test_detect_encoding_utf8(self, temp_dir, test_config):
        """测试UTF-8编码检测"""
        handler = FileHandler(test_config['file_handler'])
        
        # 创建UTF-8文件
        test_file = Path(temp_dir) / "utf8.py"
        test_file.write_text("# 中文注释\nprint('hello')", encoding='utf-8')
        
        encoding = handler.detect_encoding(str(test_file))
        assert encoding.lower() in ['utf-8', 'utf8']
    
    def test_detect_encoding_gbk(self, temp_dir, test_config):
        """测试GBK编码检测"""
        handler = FileHandler(test_config['file_handler'])
        
        # 创建GBK文件
        test_file = Path(temp_dir) / "gbk.py"
        test_file.write_bytes("# 中文注释\nprint('hello')".encode('gbk'))
        
        encoding = handler.detect_encoding(str(test_file))
        assert encoding.lower() in ['gbk', 'gb2312', 'gb18030']
    
    def test_get_file_info(self, temp_dir, create_test_file, sample_python_code, test_config):
        """测试获取文件信息"""
        handler = FileHandler(test_config['file_handler'])
        
        test_file = create_test_file(sample_python_code, "test.py", temp_dir)
        
        info = handler.get_file_info(test_file)
        
        assert info['name'] == 'test.py'
        assert info['extension'] == '.py'
        assert info['size'] > 0
        assert 'encoding' in info
        assert info['line_count'] > 0
    
    def test_batch_validate_files(self, temp_dir, create_test_file, 
                                sample_python_code, test_config):
        """测试批量文件验证"""
        handler = FileHandler(test_config['file_handler'])
        
        # 创建多个测试文件
        valid_file = create_test_file(sample_python_code, "valid.py", temp_dir)
        invalid_file = create_test_file("content", "invalid.exe", temp_dir)
        
        valid_files, errors = handler.batch_validate_files([valid_file, invalid_file])
        
        assert len(valid_files) == 1
        assert len(errors) == 1
        assert valid_files[0] == valid_file
        assert "不支持的文件类型" in errors[0]