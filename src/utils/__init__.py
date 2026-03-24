"""工具模块 - 医保申诉模拟器工具函数集合。

提供：
- 日志系统 (logger)
- 自定义异常 (errors)
- 错误追踪器 (error_tracker)
"""

from src.utils.logger import (
    init_logging,
    get_error_tracker,
    LoggingContext,
    CustomFormatter,
    ContextFilter,
)

from src.utils.errors import (
    AppealSimulatorError,
    ConfigError,
    ValidationError,
    ParserError,
    LLMError,
    StorageError,
    AnalyzerError,
    FileError,
    DatabaseError,
    ERROR_MESSAGES,
    get_error_message,
    create_error_response,
)

__all__ = [
    # 日志系统
    'init_logging',
    'get_error_tracker',
    'LoggingContext',
    'CustomFormatter',
    'ContextFilter',
    # 错误处理
    'AppealSimulatorError',
    'ConfigError',
    'ValidationError',
    'ParserError',
    'LLMError',
    'StorageError',
    'AnalyzerError',
    'FileError',
    'DatabaseError',
    'ERROR_MESSAGES',
    'get_error_message',
    'create_error_response',
]
