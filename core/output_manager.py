"""
输出管理模块
负责生成结果的临时存储、文件下载链接管理和清理过期文件
"""
import os
import time
import shutil
import zipfile
import uuid
import base64
from pathlib import Path
from typing import Dict, List, Any, Optional
import logging


class OutputError(Exception):
    """输出管理异常类"""
    pass


class OutputManager:
    """输出管理器类，负责管理生成的图表文件"""
    
    def __init__(self, temp_dir: str = './temp'):
        """
        初始化输出管理器
        
        Args:
            temp_dir: 临时目录路径
        """
        self.temp_dir = temp_dir
        self.cleanup_interval = 3600  # 1小时清理一次
        self.expiry_time = 24 * 3600  # 24小时过期
        
        # 确保临时目录存在
        os.makedirs(self.temp_dir, exist_ok=True)
    
    def save_results(self, session_id: str, results: Dict) -> Dict[str, str]:
        """
        保存生成结果到临时目录
        
        Args:
            session_id: 会话ID
            results: 生成结果字典
            
        Returns:
            Dict[str, str]: 保存的文件路径字典
            
        Raises:
            OutputError: 保存失败
        """
        # 检查是否有可保存的结果
        formats = [fmt for fmt in results.keys() if fmt not in ['success', 'total', 'successful', 'format', 'theme', 'size']]
        if not formats:
            raise OutputError("没有可保存的结果")
        
        # 创建会话目录
        session_dir = os.path.join(self.temp_dir, session_id)
        os.makedirs(session_dir, exist_ok=True)
        
        saved_files = {}
        
        for fmt in formats:
            try:
                file_path = os.path.join(session_dir, f"diagram.{fmt}")
                
                # 获取数据
                data = results[fmt]
                
                # 根据格式不同，使用不同的写入模式
                if fmt in ['svg', 'html'] and isinstance(data, str):
                    # 文本格式
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(data)
                else:
                    # 二进制格式
                    with open(file_path, 'wb') as f:
                        # 如果是二进制数据，直接写入
                        if isinstance(data, bytes):
                            f.write(data)
                        # 如果是base64字符串，先解码
                        elif isinstance(data, str):
                            try:
                                binary_data = base64.b64decode(data)
                                f.write(binary_data)
                            except Exception as e:
                                logging.error(f"解码base64数据失败: {e}")
                                continue
                        else:
                            logging.error(f"不支持的数据类型: {type(data)}")
                            continue
                
                saved_files[fmt] = file_path
            except Exception as e:
                logging.error(f"保存{fmt}格式失败: {e}")
                continue
        
        if not saved_files:
            raise OutputError("所有格式保存失败")
        
        return saved_files
    
    def create_download_links(self, session_id: str) -> Dict[str, str]:
        """
        创建下载链接
        
        Args:
            session_id: 会话ID
            
        Returns:
            Dict[str, str]: 下载链接字典
            
        Raises:
            OutputError: 创建链接失败
        """
        session_dir = os.path.join(self.temp_dir, session_id)
        
        if not os.path.exists(session_dir):
            raise OutputError("会话不存在")
        
        links = {}
        
        # 遍历会话目录中的文件
        for file_name in os.listdir(session_dir):
            file_path = os.path.join(session_dir, file_name)
            if os.path.isfile(file_path):
                # 提取格式
                _, ext = os.path.splitext(file_name)
                fmt = ext[1:]  # 去掉点号
                
                # 在实际应用中，这里应该生成真实的下载URL
                # 这里简化为返回文件路径
                links[fmt] = file_path
        
        if not links:
            raise OutputError("没有可下载的文件")
        
        return links
    
    def cleanup_expired_files(self):
        """清理过期文件"""
        current_time = time.time()
        
        try:
            # 遍历临时目录
            for item in os.listdir(self.temp_dir):
                item_path = os.path.join(self.temp_dir, item)
                
                # 检查是否是目录
                if os.path.isdir(item_path):
                    # 检查目录修改时间
                    mod_time = os.path.getmtime(item_path)
                    if current_time - mod_time > self.expiry_time:
                        # 删除过期目录
                        shutil.rmtree(item_path, ignore_errors=True)
                        logging.info(f"已清理过期会话: {item}")
        except Exception as e:
            logging.error(f"清理过期文件失败: {e}")
    
    def get_file_info(self, file_path: str) -> Dict:
        """
        获取文件信息
        
        Args:
            file_path: 文件路径
            
        Returns:
            Dict: 文件信息字典
        """
        path = Path(file_path)
        
        return {
            'name': path.name,
            'extension': path.suffix,
            'size': path.stat().st_size,
            'path': str(path),
            'created': path.stat().st_ctime,
            'modified': path.stat().st_mtime
        }
    
    def create_zip_archive(self, session_id: str) -> str:
        """
        创建ZIP归档
        
        Args:
            session_id: 会话ID
            
        Returns:
            str: ZIP文件路径
            
        Raises:
            OutputError: 创建ZIP失败
        """
        session_dir = os.path.join(self.temp_dir, session_id)
        
        if not os.path.exists(session_dir):
            raise OutputError("会话不存在")
        
        # 创建ZIP文件
        zip_path = os.path.join(self.temp_dir, f"{session_id}.zip")
        
        try:
            with zipfile.ZipFile(zip_path, 'w') as zipf:
                # 遍历会话目录中的文件
                for file_name in os.listdir(session_dir):
                    file_path = os.path.join(session_dir, file_name)
                    if os.path.isfile(file_path):
                        # 添加到ZIP
                        zipf.write(file_path, file_name)
        except Exception as e:
            raise OutputError(f"创建ZIP归档失败: {e}")
        
        return zip_path
    
    def generate_session_id(self) -> str:
        """
        生成唯一会话ID
        
        Returns:
            str: 会话ID
        """
        return str(uuid.uuid4())