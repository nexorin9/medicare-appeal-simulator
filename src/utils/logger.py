"""日志系统 - 医保申诉模拟器统一日志配置。

提供：
- 统一日志格式
- 控制台和文件双输出
- 日志轮转（RotatingFileHandler）
- 错误追踪和上下文信息
"""

import logging
import logging.handlers
import os
import sys
from datetime import datetime
from typing import Optional


# 日志目录
LOGS_DIR = os.environ.get('LOGS_DIR', 'logs')
LOG_FILE = os.path.join(LOGS_DIR, 'appeal_simulator.log')

# 确保日志目录存在
os.makedirs(LOGS_DIR, exist_ok=True)


# 自定义日志格式
class CustomFormatter(logging.Formatter):
    """自定义日志格式器，添加时间戳和上下文信息。"""

    FORMATS = {
        logging.DEBUG: "[%(asctime)s] [DEBUG] [%(name)s] [%(filename)s:%(lineno)d] %(message)s",
        logging.INFO: "[%(asctime)s] [INFO] [%(name)s] %(message)s",
        logging.WARNING: "[%(asctime)s] [WARNING] [%(name)s] %(message)s",
        logging.ERROR: "[%(asctime)s] [ERROR] [%(name)s] [%(filename)s:%(lineno)d] %(message)s",
        logging.CRITICAL: "[%(asctime)s] [CRITICAL] [%(name)s] [%(filename)s:%(lineno)d] %(message)s",
    }

    def format(self, record: logging.LogRecord) -> str:
        """格式化日志记录。

        Args:
            record: 日志记录对象

        Returns:
            格式化后的日志字符串
        """
        # 保存原始格式
        old_format = self._style._fmt
        # 设置对应的格式
        if record.levelno in self.FORMATS:
            self._style._fmt = self.FORMATS[record.levelno]
        # 添加异常信息
        if record.exc_info and not record.exc_text:
            record.exc_text = self.formatException(record.exc_info)
        if record.exc_text:
            if record.msg.endswith("\n"):
                record.msg = record.msg[:-1] + " [Exception: " + record.exc_text + "]"
            else:
                record.msg = record.msg + " [Exception: " + record.exc_text + "]"
        # 恢复原始格式
        self._style._fmt = old_format
        return super().format(record)


class ContextFilter(logging.Filter):
    """日志上下文过滤器，添加额外的上下文信息。"""

    def __init__(self):
        super().__init__()
        self.request_id = None
        self.user_id = None

    def filter(self, record: logging.LogRecord) -> bool:
        """添加上下文信息到日志记录。

        Args:
            record: 日志记录对象

        Returns:
            True（始终记录）
        """
        record.request_id = getattr(self, 'request_id', 'N/A')
        record.user_id = getattr(self, 'user_id', 'N/A')
        record.timestamp = datetime.now().isoformat()
        return True


# 全局日志配置
def init_logging(
    level: int = None,
    log_file: str = None,
    max_bytes: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5
) -> logging.Logger:
    """初始化全局日志系统。

    Args:
        level: 日志级别（默认 INFO）
        log_file: 日志文件路径（默认 data/logs/appeal_simulator.log）
        max_bytes: 单个日志文件最大大小（默认 10MB）
        backup_count: 日志轮转保留文件数（默认 5）

    Returns:
        根日志记录器
    """
    if level is None:
        level = logging.INFO

    if log_file is None:
        log_file = LOG_FILE

    # 获取根日志记录器
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # 清除已有的 handler
    root_logger.handlers.clear()

    # 创建上下文过滤器
    context_filter = ContextFilter()
    formatter = CustomFormatter()

    # 控制台处理器 - 输出到 stdout
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(context_filter)
    root_logger.addHandler(console_handler)

    # 文件处理器 - 输出到文件，带轮转
    file_handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    file_handler.addFilter(context_filter)
    root_logger.addHandler(file_handler)

    # LLM 调用专用日志
    llm_logger = logging.getLogger('llm_call')
    llm_logger.setLevel(logging.INFO)
    llm_logger.propagate = False
    llm_handler = logging.handlers.RotatingFileHandler(
        os.path.join(LOGS_DIR, 'llm_calls.log'),
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    llm_handler.setFormatter(CustomFormatter())
    llm_logger.addHandler(llm_handler)

    # Web 应用专用日志
    web_logger = logging.getLogger('webapp')
    web_logger.setLevel(logging.INFO)
    web_logger.propagate = False
    web_handler = logging.handlers.RotatingFileHandler(
        os.path.join(LOGS_DIR, 'webapp.log'),
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    web_handler.setFormatter(CustomFormatter())
    web_logger.addHandler(web_handler)

    # API 专用日志
    api_logger = logging.getLogger('api')
    api_logger.setLevel(logging.INFO)
    api_logger.propagate = False
    api_handler = logging.handlers.RotatingFileHandler(
        os.path.join(LOGS_DIR, 'api.log'),
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    api_handler.setFormatter(CustomFormatter())
    api_logger.addHandler(api_handler)

    # 分析器专用日志
    analyzer_logger = logging.getLogger('analyzer')
    analyzer_logger.setLevel(logging.INFO)
    analyzer_logger.propagate = False
    analyzer_handler = logging.handlers.RotatingFileHandler(
        os.path.join(LOGS_DIR, 'analyzer.log'),
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    analyzer_handler.setFormatter(CustomFormatter())
    analyzer_logger.addHandler(analyzer_handler)

    return root_logger


class ErrorTracker:
    """错误追踪器，记录和汇总错误信息。"""

    def __init__(self):
        """初始化错误追踪器。"""
        self.errors = []
        self.max_errors = 1000

    def track(self, error: Exception, context: dict = None) -> dict:
        """追踪一个错误。

        Args:
            error: 异常对象
            context: 上下文信息（可选）

        Returns:
            错误记录字典
        """
        error_record = {
            'timestamp': datetime.now().isoformat(),
            'type': type(error).__name__,
            'message': str(error),
            'context': context or {},
        }
        self.errors.append(error_record)
        # 限制错误记录数量
        if len(self.errors) > self.max_errors:
            self.errors = self.errors[-self.max_errors:]
        return error_record

    def get_recent_errors(self, count: int = 10) -> list:
        """获取最近的错误。

        Args:
            count: 返回的错误数量

        Returns:
            错误记录列表
        """
        return self.errors[-count:]

    def get_error_summary(self) -> dict:
        """获取错误摘要。

        Returns:
            错误摘要字典
        """
        if not self.errors:
            return {'total': 0, 'by_type': {}, 'by_hour': {}}

        by_type = {}
        by_hour = {}

        for error in self.errors:
            # 按类型统计
            error_type = error['type']
            by_type[error_type] = by_type.get(error_type, 0) + 1

            # 按小时统计
            hour = error['timestamp'][:13]  # '2024-01-01T10'
            by_hour[hour] = by_hour.get(hour, 0) + 1

        return {
            'total': len(self.errors),
            'by_type': by_type,
            'by_hour': by_hour,
            'last_error': self.errors[-1] if self.errors else None,
        }

    def clear(self):
        """清除所有错误记录。"""
        self.errors = []


# 全局错误追踪器实例
_global_error_tracker = None


def get_error_tracker() -> ErrorTracker:
    """获取全局错误追踪器。

    Returns:
        ErrorTracker 实例
    """
    global _global_error_tracker
    if _global_error_tracker is None:
        _global_error_tracker = ErrorTracker()
    return _global_error_tracker


def reset_error_tracker():
    """重置全局错误追踪器（用于测试）。"""
    global _global_error_tracker
    _global_error_tracker = None


# 数据库操作日志装饰器
def log_db_operation(operation_name: str):
    """数据库操作日志装饰器。

    Args:
        operation_name: 操作名称
    """

    def decorator(func):
        def wrapper(*args, **kwargs):
            logger = logging.getLogger('analyzer')
            logger.info(f"Database operation '{operation_name}' started")
            try:
                result = func(*args, **kwargs)
                logger.info(f"Database operation '{operation_name}' completed")
                return result
            except Exception as e:
                logger.error(f"Database operation '{operation_name}' failed: {e}")
                raise

        return wrapper

    return decorator


# LLM 调用日志装饰器
def log_llm_call(model: str, prompt_type: str = "unknown"):
    """LLM 调用日志装饰器。

    Args:
        model: 模型名称
        prompt_type: Prompt 类型
    """

    def decorator(func):
        llm_logger = logging.getLogger('llm_call')

        def wrapper(*args, **kwargs):
            llm_logger.info(
                f"[START] Model: {model}, Type: {prompt_type}, Args: {len(args)}, Kwargs: {list(kwargs.keys())}"
            )
            try:
                result = func(*args, **kwargs)
                llm_logger.info(f"[SUCCESS] Model: {model}, Type: {prompt_type}")
                return result
            except Exception as e:
                llm_logger.error(f"[ERROR] Model: {model}, Type: {prompt_type}, Error: {e}")
                raise

        return wrapper

    return decorator


# 上下文管理器
class LoggingContext:
    """日志上下文管理器，用于设置请求级别的日志上下文。"""

    def __init__(self, request_id: str = None, user_id: str = None):
        """初始化日志上下文。

        Args:
            request_id: 请求 ID
            user_id: 用户 ID
        """
        self.request_id = request_id or datetime.now().strftime("%Y%m%d%H%M%S%f")
        self.user_id = user_id or "anonymous"
        self.context_filter = None

    def __enter__(self):
        """进入上下文，设置日志过滤器的上下文信息。"""
        self.context_filter = ContextFilter()
        self.context_filter.request_id = self.request_id
        self.context_filter.user_id = self.user_id

        # 添加到所有 handler
        for handler in logging.getLogger().handlers:
            handler.addFilter(self.context_filter)

        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文，清理日志过滤器的上下文信息。"""
        if self.context_filter:
            for handler in logging.getLogger().handlers:
                try:
                    handler.removeFilter(self.context_filter)
                except ValueError:
                    pass
        return False


# 调用 init_logging 进行初始化（模块导入时）
init_logging()
