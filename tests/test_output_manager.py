"""
输出管理模块的测试用例
采用TDD方式：先写测试，再实现功能
"""
import pytest
import os
import time
import shutil
from pathlib import Path
from unittest.mock import patch, MagicMock

from core.output_manager import OutputManager, OutputError


class TestOutputManager:
    """输出管理器测试类"""
    
    def test_init_output_manager(self, temp_dir):
        """测试输出管理器初始化"""
        manager = OutputManager(temp_dir)
        
        assert manager.temp_dir == temp_dir
        assert manager.cleanup_interval == 3600  # 默认1小时
        assert os.path.exists(temp_dir)
    
    def test_save_results_single_format(self, temp_dir):
        """测试保存单一格式的结果"""
        manager = OutputManager(temp_dir)
        
        session_id = "test_session_123"
        results = {
            'png': b'fake_png_data',
            'success': True
        }
        
        saved_files = manager.save_results(session_id, results)
        
        # 验证结果
        assert len(saved_files) == 1
        assert 'png' in saved_files
        assert os.path.exists(saved_files['png'])
        
        # 验证文件内容
        with open(saved_files['png'], 'rb') as f:
            content = f.read()
            assert content == b'fake_png_data'
    
    def test_save_results_multiple_formats(self, temp_dir):
        """测试保存多种格式的结果"""
        manager = OutputManager(temp_dir)
        
        session_id = "test_session_456"
        results = {
            'png': b'fake_png_data',
            'svg': '<svg>fake_svg_content</svg>',
            'pdf': b'fake_pdf_data',
            'success': True
        }
        
        saved_files = manager.save_results(session_id, results)
        
        # 验证结果
        assert len(saved_files) == 3
        assert 'png' in saved_files
        assert 'svg' in saved_files
        assert 'pdf' in saved_files
        
        # 验证文件存在
        for file_path in saved_files.values():
            assert os.path.exists(file_path)
    
    def test_save_results_empty(self, temp_dir):
        """测试保存空结果"""
        manager = OutputManager(temp_dir)
        
        session_id = "test_session_789"
        results = {
            'success': False
        }
        
        with pytest.raises(OutputError, match="没有可保存的结果"):
            manager.save_results(session_id, results)
    
    def test_create_download_links(self, temp_dir):
        """测试创建下载链接"""
        manager = OutputManager(temp_dir)
        
        session_id = "test_session_123"
        
        # 创建测试文件
        session_dir = os.path.join(temp_dir, session_id)
        os.makedirs(session_dir, exist_ok=True)
        
        test_files = {
            'png': os.path.join(session_dir, 'diagram.png'),
            'svg': os.path.join(session_dir, 'diagram.svg')
        }
        
        # 写入测试文件
        with open(test_files['png'], 'wb') as f:
            f.write(b'fake_png_data')
        with open(test_files['svg'], 'w') as f:
            f.write('<svg>fake_svg_content</svg>')
        
        links = manager.create_download_links(session_id)
        
        # 验证结果
        assert len(links) == 2
        assert 'png' in links
        assert 'svg' in links
        assert links['png'].endswith('.png')
        assert links['svg'].endswith('.svg')
    
    def test_create_download_links_nonexistent_session(self, temp_dir):
        """测试为不存在的会话创建下载链接"""
        manager = OutputManager(temp_dir)
        
        session_id = "nonexistent_session"
        
        with pytest.raises(OutputError, match="会话不存在"):
            manager.create_download_links(session_id)
    
    def test_cleanup_expired_files(self, temp_dir):
        """测试清理过期文件"""
        manager = OutputManager(temp_dir)
        manager.expiry_time = 0  # 立即过期
        
        # 创建测试会话目录
        session1 = os.path.join(temp_dir, "session1")
        session2 = os.path.join(temp_dir, "session2")
        
        os.makedirs(session1, exist_ok=True)
        os.makedirs(session2, exist_ok=True)
        
        # 创建测试文件
        with open(os.path.join(session1, "test.png"), 'wb') as f:
            f.write(b'test data')
        with open(os.path.join(session2, "test.svg"), 'w') as f:
            f.write('<svg>test</svg>')
        
        # 等待一小段时间确保文件创建时间戳不同
        time.sleep(0.1)
        
        # 清理过期文件
        manager.cleanup_expired_files()
        
        # 验证文件已被清理
        assert not os.path.exists(session1)
        assert not os.path.exists(session2)
    
    def test_get_file_info(self, temp_dir):
        """测试获取文件信息"""
        manager = OutputManager(temp_dir)
        
        # 创建测试文件
        test_file = os.path.join(temp_dir, "test.png")
        with open(test_file, 'wb') as f:
            f.write(b'test data')
        
        info = manager.get_file_info(test_file)
        
        # 验证结果
        assert info['name'] == 'test.png'
        assert info['extension'] == '.png'
        assert info['size'] == 9  # 'test data' 的长度
        assert info['path'] == test_file
    
    def test_create_zip_archive(self, temp_dir):
        """测试创建ZIP归档"""
        manager = OutputManager(temp_dir)
        
        session_id = "test_session_zip"
        session_dir = os.path.join(temp_dir, session_id)
        os.makedirs(session_dir, exist_ok=True)
        
        # 创建测试文件
        files = {
            'png': os.path.join(session_dir, 'diagram.png'),
            'svg': os.path.join(session_dir, 'diagram.svg')
        }
        
        with open(files['png'], 'wb') as f:
            f.write(b'fake_png_data')
        with open(files['svg'], 'w') as f:
            f.write('<svg>fake_svg_content</svg>')
        
        zip_path = manager.create_zip_archive(session_id)
        
        # 验证结果
        assert os.path.exists(zip_path)
        assert zip_path.endswith('.zip')
        
        # 验证ZIP文件大小大于0
        assert os.path.getsize(zip_path) > 0