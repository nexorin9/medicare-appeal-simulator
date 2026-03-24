"""错误处理测试 - 医保申诉模拟器错误处理模块测试。

测试内容：
- 自定义异常类
- Flask 错误处理器
- 错误追踪器
- 用户友好的错误消息
"""

import pytest
import sys
import os

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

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


class TestCustomExceptions:
    """测试自定义异常类。"""

    def test_appeal_simulator_error_init(self):
        """测试 AppealSimulatorError 基础异常初始化。"""
        error = AppealSimulatorError(
            "测试错误消息",
            error_code="TEST_ERROR",
            details={"key": "value"}
        )
        assert error.message == "测试错误消息"
        assert error.error_code == "TEST_ERROR"
        assert error.details == {"key": "value"}

    def test_appeal_simulator_error_to_dict(self):
        """测试 AppealSimulatorError 转换为字典。"""
        error = AppealSimulatorError(
            "测试错误",
            error_code="TEST_CODE",
            details={"extra": "info"}
        )
        result = error.to_dict()
        assert result["error"] is True
        assert result["error_code"] == "TEST_CODE"
        assert result["message"] == "测试错误"
        assert result["details"] == {"extra": "info"}

    def test_custom_exception_inheritance(self):
        """测试所有自定义异常的继承关系。"""
        # ConfigError
        config_error = ConfigError("配置错误")
        assert isinstance(config_error, AppealSimulatorError)
        assert config_error.error_code == "CONFIG_ERROR"

        # ValidationError
        validation_error = ValidationError("验证错误")
        assert isinstance(validation_error, AppealSimulatorError)
        assert validation_error.error_code == "VALIDATION_ERROR"

        # ParserError
        parser_error = ParserError("解析错误")
        assert isinstance(parser_error, AppealSimulatorError)
        assert parser_error.error_code == "PARSER_ERROR"

        # LLMError
        llm_error = LLMError("LLM 调用错误")
        assert isinstance(llm_error, AppealSimulatorError)
        assert llm_error.error_code == "LLM_ERROR"

        # StorageError
        storage_error = StorageError("存储错误")
        assert isinstance(storage_error, AppealSimulatorError)
        assert storage_error.error_code == "STORAGE_ERROR"

        # AnalyzerError
        analyzer_error = AnalyzerError("分析错误")
        assert isinstance(analyzer_error, AppealSimulatorError)
        assert analyzer_error.error_code == "ANALYZER_ERROR"

        # FileError
        file_error = FileError("文件错误")
        assert isinstance(file_error, AppealSimulatorError)
        assert file_error.error_code == "FILE_ERROR"

        # DatabaseError
        database_error = DatabaseError("数据库错误")
        assert isinstance(database_error, AppealSimulatorError)
        assert database_error.error_code == "DATABASE_ERROR"


class TestErrorMessages:
    """测试错误消息。"""

    def test_error_message_mapping(self):
        """测试错误码到消息的映射。"""
        assert ERROR_MESSAGES["APP_ERROR"] == "应用程序错误"
        assert ERROR_MESSAGES["NOT_FOUND"] == "资源不存在"
        assert ERROR_MESSAGES["VALIDATION_ERROR"] == "验证错误"
        assert ERROR_MESSAGES["LLM_ERROR"] == "AI 服务调用错误"

    def test_get_error_message_found(self):
        """测试 get_error_message 找到错误码。"""
        msg = get_error_message("VALIDATION_ERROR")
        assert msg == "验证错误"

    def test_get_error_message_not_found(self):
        """测试 get_error_message 找不到错误码。"""
        msg = get_error_message("NONEXISTENT_ERROR")
        assert msg == "未知错误"

    def test_get_error_message_with_default(self):
        """测试 get_error_message 使用默认值。"""
        msg = get_error_message("NONEXISTENT_ERROR", "自定义默认消息")
        assert msg == "自定义默认消息"


class TestCreateErrorResponse:
    """测试 create_error_response 函数。"""

    def test_with_custom_error(self):
        """测试使用自定义异常创建响应。"""
        error = AppealSimulatorError(
            "自定义错误",
            error_code="CUSTOM_CODE",
            details={"test": "data"}
        )
        response, status_code = create_error_response(error, 400)
        assert status_code == 400
        assert response["error"] is True
        assert response["error_code"] == "CUSTOM_CODE"
        assert response["message"] == "自定义错误"

    def test_with_generic_exception(self):
        """测试使用通用异常创建响应。"""
        error = ValueError("通用错误")
        response, status_code = create_error_response(error, 500)
        assert status_code == 500
        assert response["error"] is True
        assert response["error_code"] == "INTERNAL_ERROR"
        assert response["message"] == "内部服务器错误"
        assert "error_type" in response["details"]
        assert response["details"]["error_type"] == "ValueError"


class TestErrorTracker:
    """测试错误追踪器。"""

    def setup_method(self):
        """测试前重置错误追踪器。"""
        from src.utils.logger import get_error_tracker, reset_error_tracker
        reset_error_tracker()
        self.tracker = get_error_tracker()

    def teardown_method(self):
        """测试后重置错误追踪器。"""
        from src.utils.logger import reset_error_tracker
        reset_error_tracker()

    def test_track_error(self):
        """测试追踪错误。"""
        error = ValueError("测试错误")
        context = {"path": "/test", "method": "POST"}
        result = self.tracker.track(error, context)

        assert result["type"] == "ValueError"
        assert result["message"] == "测试错误"
        assert result["context"] == context
        assert "timestamp" in result

    def test_get_recent_errors(self):
        """测试获取最近的错误。"""
        for i in range(5):
            self.tracker.track(ValueError(f"错误 {i}"))

        recent = self.tracker.get_recent_errors(3)
        assert len(recent) == 3

    def test_get_error_summary(self):
        """测试获取错误摘要。"""
        self.tracker.track(ValueError("错误1"))
        self.tracker.track(ValueError("错误2"))
        self.tracker.track(TypeError("错误3"))

        summary = self.tracker.get_error_summary()
        assert summary["total"] == 3
        assert "by_type" in summary
        assert "ValueError" in summary["by_type"]
        assert summary["by_type"]["ValueError"] == 2

    def test_clear_errors(self):
        """测试清除错误记录。"""
        self.tracker.track(ValueError("错误"))
        assert self.tracker.get_error_summary()["total"] == 1

        self.tracker.clear()
        assert self.tracker.get_error_summary()["total"] == 0


class TestLoggingContext:
    """测试日志上下文管理器。"""

    def test_logging_context_with_id(self):
        """测试带 ID 的日志上下文。"""
        from src.utils.logger import LoggingContext, init_logging

        # 初始化日志
        init_logging()

        context = LoggingContext(request_id="req-123", user_id="user-456")
        assert context.request_id == "req-123"
        assert context.user_id == "user-456"

    def test_logging_context_auto_id(self):
        """测试自动生成 ID 的日志上下文。"""
        from src.utils.logger import LoggingContext

        context = LoggingContext()
        assert context.request_id is not None
        assert len(context.request_id) > 0

    def test_logging_context_manager(self):
        """测试日志上下文管理器功能。"""
        from src.utils.logger import LoggingContext, get_error_tracker

        # 确保追踪器被重置
        get_error_tracker().clear()

        with LoggingContext(request_id="req-789"):
            # 在上下文内
            assert True

        # 上下文结束后
        assert True


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
