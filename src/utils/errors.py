"""自定义异常类 - 医保申诉模拟器异常体系。

提供：
- 自定义异常类层次结构
- 用户友好的错误消息
- 错误码系统
"""

from typing import Dict, Any, Optional


class AppealSimulatorError(Exception):
    """医保申诉模拟器基础异常类。"""

    def __init__(self, message: str, error_code: str = "APP_ERROR", details: Dict[str, Any] = None):
        """初始化异常。

        Args:
            message: 错误消息
            error_code: 错误码
            details: 详细信息字典（可选）
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.details = details or {}

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典（用于 API 响应）。

        Returns:
            错误信息字典
        """
        result = {
            "error": True,
            "error_code": self.error_code,
            "message": self.message,
        }
        if self.details:
            result["details"] = self.details
        return result


class ConfigError(AppealSimulatorError):
    """配置错误异常。"""

    def __init__(self, message: str, details: Dict[str, Any] = None):
        super().__init__(message, "CONFIG_ERROR", details)


class ValidationError(AppealSimulatorError):
    """验证错误异常。"""

    def __init__(self, message: str, details: Dict[str, Any] = None):
        super().__init__(message, "VALIDATION_ERROR", details)


class ParserError(AppealSimulatorError):
    """解析器错误异常。"""

    def __init__(self, message: str, details: Dict[str, Any] = None):
        super().__init__(message, "PARSER_ERROR", details)


class LLMError(AppealSimulatorError):
    """LLM API 调用错误异常。"""

    def __init__(self, message: str, details: Dict[str, Any] = None):
        super().__init__(message, "LLM_ERROR", details)


class StorageError(AppealSimulatorError):
    """存储错误异常。"""

    def __init__(self, message: str, details: Dict[str, Any] = None):
        super().__init__(message, "STORAGE_ERROR", details)


class AnalyzerError(AppealSimulatorError):
    """分析器错误异常。"""

    def __init__(self, message: str, details: Dict[str, Any] = None):
        super().__init__(message, "ANALYZER_ERROR", details)


class FileError(AppealSimulatorError):
    """文件操作错误异常。"""

    def __init__(self, message: str, details: Dict[str, Any] = None):
        super().__init__(message, "FILE_ERROR", details)


class DatabaseError(AppealSimulatorError):
    """数据库错误异常。"""

    def __init__(self, message: str, details: Dict[str, Any] = None):
        super().__init__(message, "DATABASE_ERROR", details)


# 常见错误码
ERROR_MESSAGES = {
    # 通用错误
    "APP_ERROR": "应用程序错误",
    "INVALID_REQUEST": "无效的请求",
    "UNAUTHORIZED": "未授权",
    "FORBIDDEN": "禁止访问",
    "NOT_FOUND": "资源不存在",
    "METHOD_NOT_ALLOWED": "不支持的请求方法",

    # 配置错误
    "CONFIG_ERROR": "配置错误",
    "MISSING_CONFIG": "缺少必要配置",
    "INVALID_CONFIG": "无效的配置值",

    # 验证错误
    "VALIDATION_ERROR": "验证错误",
    "MISSING_FIELD": "缺少必要字段",
    "INVALID_FIELD": "字段值无效",
    "FIELD_TOO_LONG": "字段值过长",
    "FIELD_TOO_SHORT": "字段值过短",

    # 解析器错误
    "PARSER_ERROR": "文件解析错误",
    "UNSUPPORTED_FORMAT": "不支持的文件格式",
    "PARSE_FAILED": "解析失败",

    # LLM 错误
    "LLM_ERROR": "AI 服务调用错误",
    "LLM_TIMEOUT": "AI 服务调用超时",
    "LLM_RATE_LIMIT": "AI 服务调用频率超限",
    "LLM_AUTH_ERROR": "AI 服务认证错误",
    "LLM_NO_RESPONSE": "AI 服务未返回有效响应",

    # 存储错误
    "STORAGE_ERROR": "存储操作错误",
    "STORAGE_NOT_FOUND": "存储的资源不存在",
    "STORAGE_ACCESS_DENIED": "存储访问被拒绝",

    # 分析器错误
    "ANALYZER_ERROR": "分析器错误",
    "ANALYSIS_FAILED": "分析失败",

    # 文件错误
    "FILE_ERROR": "文件操作错误",
    "FILE_NOT_FOUND": "文件不存在",
    "FILE_ACCESS_DENIED": "文件访问被拒绝",
    "FILE_WRITE_ERROR": "文件写入失败",
    "FILE_READ_ERROR": "文件读取失败",

    # 数据库错误
    "DATABASE_ERROR": "数据库操作错误",
    "DATABASE_CONNECTION": "数据库连接失败",
    "DATABASE_QUERY": "数据库查询失败",
    "DATABASE_TX": "数据库事务失败",
}


def get_error_message(error_code: str, default: str = None) -> str:
    """根据错误码获取用户友好的错误消息。

    Args:
        error_code: 错误码
        default: 默认消息（可选）

    Returns:
        用户友好的错误消息
    """
    return ERROR_MESSAGES.get(error_code, default or "未知错误")


def create_error_response(error: Exception, status_code: int = 500) -> tuple:
    """创建标准错误响应。

    Args:
        error: 异常对象
        status_code: HTTP 状态码

    Returns:
        (响应体字典, 状态码)
    """
    if isinstance(error, AppealSimulatorError):
        return error.to_dict(), status_code

    # 非自定义异常，转换为通用错误
    return {
        "error": True,
        "error_code": "INTERNAL_ERROR",
        "message": "内部服务器错误",
        "details": {
            "error_type": type(error).__name__,
            "error_message": str(error),
        },
    }, status_code
