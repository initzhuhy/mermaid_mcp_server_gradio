"""
pytest配置文件，定义测试夹具和共享配置
"""
import pytest
import tempfile
import os
from pathlib import Path
import yaml


@pytest.fixture
def temp_dir():
    """创建临时目录夹具"""
    with tempfile.TemporaryDirectory() as tmp_dir:
        yield tmp_dir


@pytest.fixture
def sample_python_code():
    """示例Python代码夹具"""
    return '''
class UserService:
    def __init__(self, db_connection):
        self.db = db_connection
    
    def create_user(self, user_data):
        user = User(**user_data)
        return self.db.save(user)
    
    def get_user(self, user_id):
        return self.db.find_by_id(user_id)

class User:
    def __init__(self, name, email):
        self.name = name
        self.email = email
    
    def validate(self):
        return "@" in self.email

def main():
    db = DatabaseConnection()
    service = UserService(db)
    user = service.create_user({"name": "John", "email": "john@example.com"})
    print(f"Created user: {user.name}")
'''


@pytest.fixture
def sample_javascript_code():
    """示例JavaScript代码夹具"""
    return '''
class ApiClient {
    constructor(baseUrl) {
        this.baseUrl = baseUrl;
    }
    
    async fetchUser(userId) {
        const response = await fetch(`${this.baseUrl}/users/${userId}`);
        return response.json();
    }
    
    async createUser(userData) {
        const response = await fetch(`${this.baseUrl}/users`, {
            method: 'POST',
            body: JSON.stringify(userData)
        });
        return response.json();
    }
}

class UserManager {
    constructor(apiClient) {
        this.api = apiClient;
    }
    
    async processUser(userId) {
        const user = await this.api.fetchUser(userId);
        return this.validateUser(user);
    }
    
    validateUser(user) {
        return user.email && user.name;
    }
}
'''


@pytest.fixture
def sample_mermaid_code():
    """示例Mermaid代码夹具"""
    return '''```mermaid
graph TD
    A[UserService] --> B[Database]
    A --> C[User]
    C --> D[Validation]
    E[Main] --> A
    E --> B
```'''


@pytest.fixture
def test_config():
    """测试配置夹具"""
    return {
        'file_handler': {
            'max_file_size': 1024 * 1024,  # 1MB for testing
            'supported_extensions': ['.py', '.js', '.txt'],
            'encoding_detection': True
        },
        'ai_service': {
            'timeout': 10,
            'max_tokens': 1000,
            'temperature': 0.1
        },
        'mcp_service': {
            'server_url': 'http://localhost:8000',
            'timeout': 10
        }
    }


@pytest.fixture
def mock_ai_response():
    """模拟AI响应夹具"""
    return '''```mermaid
graph TD
    A[UserService] --> B[Database]
    A --> C[User]
    C --> D[validate]
    E[main] --> A
```'''


@pytest.fixture
def mock_mcp_response():
    """模拟MCP服务响应夹具"""
    return {
        'png': b'fake_png_data',
        'svg': '<svg>fake_svg_content</svg>',
        'pdf': b'fake_pdf_data',
        'success': True
    }


@pytest.fixture
def create_test_file():
    """创建测试文件的工厂函数"""
    def _create_file(content, filename, temp_dir):
        file_path = Path(temp_dir) / filename
        file_path.write_text(content, encoding='utf-8')
        return str(file_path)
    return _create_file