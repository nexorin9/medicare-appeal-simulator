"""Web 应用包 - 医保申诉模拟器 Web 服务。

提供 Flask Web 应用，包含以下模块：
- routes/main.py: 主页面路由
- routes/api.py: REST API 路由
- templates/: HTML 模板
- static/: 静态资源（CSS、JS）
"""

from .app import create_app, get_app, run

__all__ = ['create_app', 'get_app', 'run']
