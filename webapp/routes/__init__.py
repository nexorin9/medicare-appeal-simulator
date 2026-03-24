"""路由模块 - 包含页面路由和 API 路由。"""

from .main import bp as main_bp
from .api import bp as api_bp
from .admin import bp as admin_bp

__all__ = ['main_bp', 'api_bp', 'admin_bp']
