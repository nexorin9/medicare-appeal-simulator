"""Flask Web 应用入口 - 医保申诉模拟器 Web 服务。

提供 Web 界面用于：
- 上传拒付文件
- 生成申诉策略
- 交互式辩论模拟
- 查看统计信息
"""

import os
import sys
import logging
from flask import Flask, jsonify, request
from dotenv import load_dotenv

# 导入版本信息
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from version import VERSION

# 加载环境变量
load_dotenv()

# 导入自定义模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils.logger import init_logging, get_error_tracker, LoggingContext
from src.utils.errors import create_error_response, AppealSimulatorError

# 初始化日志系统
init_logging()

# 导入路由模块（必须在 create_app 之前）
from webapp.routes import main  # noqa: E402
from webapp.api.v1 import api_v1_bp  # noqa: E402
from webapp.routes import admin_bp  # noqa: E402

# 获取应用日志
app_logger = logging.getLogger('webapp')


def create_app(config: dict = None) -> Flask:
    """创建 Flask 应用实例。

    Args:
        config: 配置字典（可选）

    Returns:
        Flask 应用实例
    """
    app = Flask(__name__, instance_relative_config=True)

    # 加载默认配置
    app.config.update({
        'SECRET_KEY': os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production'),
        'MAX_CONTENT_LENGTH': 16 * 1024 * 1024,  # 16MB 最大上传大小
        'UPLOAD_FOLDER': os.environ.get('UPLOAD_FOLDER', 'data/upload'),
        'OUTPUT_FOLDER': os.environ.get('OUTPUT_FOLDER', 'data/output'),
        'BASE_DIR': os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        # 版本信息
        'VERSION': VERSION,
    })

    # 合并自定义配置
    if config:
        app.config.update(config)

    # 创建必要的目录
    _ensure_folders(app.config)

    # 注册路由
    _register_routes(app)

    # 注册错误处理器
    _register_error_handlers(app)

    app_logger.info("Flask app created successfully")
    return app


def _ensure_folders(config: dict) -> None:
    """确保必要的文件夹存在。

    Args:
        config: 应用配置
    """
    folders = [
        config.get('UPLOAD_FOLDER'),
        config.get('OUTPUT_FOLDER'),
        os.path.join(config.get('BASE_DIR', ''), 'logs'),
    ]
    for folder in folders:
        if folder:
            os.makedirs(folder, exist_ok=True)


def _register_routes(app: Flask) -> None:
    """注册路由蓝本。

    Args:
        app: Flask 应用实例
    """
    # 注册主页面路由
    app.register_blueprint(main.bp)
    app.add_url_rule('/', endpoint='index')

    # 注册 API v1 路由
    app.register_blueprint(api_v1_bp)

    # 注册管理端路由
    app.register_blueprint(admin_bp)


def _register_error_handlers(app: Flask) -> None:
    """注册错误处理器。

    Args:
        app: Flask 应用实例
    """
    # 404 错误处理器
    @app.errorhandler(404)
    def not_found_error(error):
        app_logger.warning(f"404 Error: {request.path}")
        return jsonify({
            'error': True,
            'error_code': 'NOT_FOUND',
            'message': '请求的资源不存在',
            'path': request.path,
        }), 404

    # 405 错误处理器
    @app.errorhandler(405)
    def method_not_allowed_error(error):
        app_logger.warning(f"405 Error: {request.path} - Method not allowed")
        return jsonify({
            'error': True,
            'error_code': 'METHOD_NOT_ALLOWED',
            'message': '不支持的请求方法',
            'path': request.path,
        }), 405

    # 500 错误处理器
    @app.errorhandler(500)
    def internal_error(error):
        app_logger.error(f"500 Error: {error}")
        return jsonify({
            'error': True,
            'error_code': 'INTERNAL_ERROR',
            'message': '内部服务器错误',
        }), 500

    # 自定义异常错误处理器
    @app.errorhandler(AppealSimulatorError)
    def handle_app_error(error: AppealSimulatorError):
        """处理应用自定义异常。"""
        app_logger.warning(f"App Error [{error.error_code}]: {error.message}")
        return jsonify(error.to_dict()), 400

    # 通用异常处理器（捕获所有未处理的异常）
    @app.errorhandler(Exception)
    def handle_exception(error):
        """处理未预期的异常。"""
        # 将错误记录到错误追踪器
        tracker = get_error_tracker()
        tracker.track(error, {
            'path': request.path,
            'method': request.method,
            'user_agent': str(request.user_agent),
        })

        app_logger.error(f"Unhandled Exception: {type(error).__name__}: {error}", exc_info=True)

        # 如果是已知的自定义异常，使用其处理方式
        if isinstance(error, AppealSimulatorError):
            return jsonify(error.to_dict()), 400

        # 其他异常返回通用错误
        return jsonify({
            'error': True,
            'error_code': 'INTERNAL_ERROR',
            'message': '系统错误，请稍后重试',
            'details': {
                'error_type': type(error).__name__,
            },
        }), 500


# 全局应用实例
_app: Flask = None


def get_app() -> Flask:
    """获取全局 Flask 应用实例。

    Returns:
        Flask 应用实例
    """
    global _app
    if _app is None:
        _app = create_app()
    return _app


#  convenient function for direct execution
def run(DEBUG: bool = False, HOST: str = '127.0.0.1', PORT: int = 5000) -> None:
    """直接运行 Flask 应用（开发模式）。

    Args:
        DEBUG: 是否启用调试模式
        HOST: 监听地址
        PORT: 监听端口
    """
    app = create_app()
    app.run(debug=DEBUG, host=HOST, port=PORT)


if __name__ == '__main__':
    run(DEBUG=True)
