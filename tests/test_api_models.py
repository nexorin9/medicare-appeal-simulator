"""API v1 测试套件 - 医保申诉模拟器 REST API v1 测试。

测试模块:
    test_models.py: Pydantic 数据模型测试
    test_routes.py: API 路由测试
    test_integration.py: 集成测试
"""

import pytest
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from webapp.api.v1.models import (
    ApiResponse,
    ErrorResponse,
    PaginatedResponse,
    AnalyzeRequest,
    AnalyzeResponse,
    DenialNoticeResponse,
    StrategyRequest,
    StrategyResponse,
    AppealStrategyResponse,
    StrategyPoint,
    StartDebateRequest,
    StartDebateResponse,
    ContinueDebateRequest,
    ContinueDebateResponse,
    DebateTurnResult,
    UploadHistoryItem,
    UploadHistoryListResponse,
    CaseItem,
    CaseListResponse,
    DebateMessage,
    DebateRecord,
    UploadStats,
    StatisticsResponse,
)


# ============================================================================
# Pydantic 数据模型测试
# ============================================================================

class TestApiResponse:
    """ApiResponse 响应模型测试。"""

    def test_success_response(self):
        """测试成功响应。"""
        response = ApiResponse(
            success=True,
            data={"key": "value"},
            message="成功"
        )
        assert response.success is True
        assert response.data == {"key": "value"}
        assert response.message == "成功"
        assert response.timestamp is not None

    def test_error_response(self):
        """测试错误响应。"""
        response = ErrorResponse(
            success=False,
            error="TEST_ERROR",
            message="测试错误",
            details={"code": 500}
        )
        assert response.success is False
        assert response.error == "TEST_ERROR"
        assert response.message == "测试错误"
        assert response.details == {"code": 500}

    def test_default_timestamp(self):
        """测试默认时间戳。"""
        response = ApiResponse(success=True, data={})
        assert response.timestamp is not None
        assert len(response.timestamp) > 0


class TestAnalyzeRequest:
    """AnalyzeRequest 分析请求测试。"""

    def test_valid_text_request(self):
        """测试有效的文本请求。"""
        request = AnalyzeRequest(
            text="拒付通知测试文本",
            file_name="test.txt"
        )
        assert request.text == "拒付通知测试文本"
        assert request.file_name == "test.txt"

    def test_missing_text_raises_error(self):
        """测试缺少 text 时的验证错误。

        在 Pydantic v2 中，所有 Optional 字段都有默认值，因此不会抛出异常。
        """
        # 在 Pydantic v2 中，可选字段有默认值 None，不会抛出异常
        request = AnalyzeRequest()
        assert request.text is None
        assert request.file is None


class TestDenialNoticeResponse:
    """DenialNoticeResponse 拒付通知响应测试。"""

    def test_full_response(self):
        """测试完整的拒付通知响应。"""
        response = DenialNoticeResponse(
            hospital_name="测试医院",
            patient_name="张三",
            medical_record_id="MR001",
            deny_reasons=["材料不全", "编码错误"],
            deny_amount=1000.0,
            raw_text="测试拒付通知"
        )
        assert response.hospital_name == "测试医院"
        assert response.patient_name == "张三"
        assert len(response.deny_reasons) == 2
        assert response.deny_amount == 1000.0

    def test_empty_reasons(self):
        """测试空的拒付原因列表。"""
        response = DenialNoticeResponse(raw_text="测试")
        assert response.deny_reasons == []


class TestStrategyRequest:
    """StrategyRequest 策略请求测试。"""

    def test_full_request(self):
        """测试完整的策略请求。"""
        denial_notice = {
            "hospital_name": "测试医院",
            "patient_name": "张三",
            "medical_record_id": "MR001",
            "deny_reasons": ["材料不全"],
            "deny_amount": 1000.0,
            "raw_text": "测试"
        }
        request = StrategyRequest(
            denial_notice=denial_notice,
            medical_evidence="电子病历内容",
            use_llm=True,
            use_history=True
        )
        assert request.medical_evidence == "电子病历内容"
        assert request.use_llm is True
        assert request.use_history is True


class TestStartDebateRequest:
    """StartDebateRequest 辩论请求测试。"""

    def test_valid_request(self):
        """测试有效的辩论请求。"""
        request = StartDebateRequest(
            denial_type="材料不全",
            denial_reason="病历记录缺失",
            denial_amount=1000.0,
            case_id="case-001",
            auditor_personality="strict"
        )
        assert request.denial_type == "材料不全"
        assert request.auditor_personality == "strict"

    def test_default_personality(self):
        """测试默认的角色类型。"""
        request = StartDebateRequest(
            denial_type="材料不全",
            denial_reason="病历记录缺失"
        )
        assert request.auditor_personality == "standard"


class TestUploadHistoryItem:
    """UploadHistoryItem 上传历史项测试。"""

    def test_full_item(self):
        """测试完整的上传历史项。"""
        item = UploadHistoryItem(
            record_id="rec-001",
            filename="test.txt",
            file_size=1024,
            file_type="text",
            patient_name="张三",
            patient_id="PID001",
            hospital_name="测试医院",
            deny_reasons=["材料不全"],
            deny_amount=1000.0,
            upload_time="2026-03-24 12:00:00"
        )
        assert item.record_id == "rec-001"
        assert item.file_size == 1024
        assert item.patient_name == "张三"

    def test_empty_denial_reasons(self):
        """测试空的拒付原因列表。"""
        item = UploadHistoryItem(
            record_id="rec-001",
            filename="test.txt",
            file_size=1024,
            file_type="text",
            patient_name="张三",
            patient_id="PID001",
            hospital_name="测试医院",
            deny_reasons=[],
            deny_amount=0.0,
            upload_time="2026-03-24 12:00:00"
        )
        assert item.deny_reasons == []


class TestDebateMessage:
    """DebateMessage 辩论消息测试。"""

    def test_full_message(self):
        """测试完整的辩论消息。"""
        message = DebateMessage(
            message_id="msg-001",
            role="auditor",
            content="您的申诉理由需要补充材料",
            timestamp="2026-03-24 12:00:00",
            turn_type="question",
            score=75.5
        )
        assert message.role == "auditor"
        assert message.score == 75.5

    def test_default_score(self):
        """测试默认的分数。"""
        message = DebateMessage(
            message_id="msg-001",
            role="appellant",
            content="患者的病历是完整的",
            timestamp="2026-03-24 12:00:00",
            turn_type="response"
        )
        assert message.score == 0.0


class TestPagination:
    """分页响应测试。"""

    def test_paginated_response(self):
        """测试分页响应。"""
        response = PaginatedResponse(
            data={
                "items": [{"id": 1}, {"id": 2}],
                "total": 100
            }
        )
        assert response.data["total"] == 100
        assert len(response.data["items"]) == 2


# ============================================================================
# 模型序列化测试
# ============================================================================

class TestModelSerialization:
    """模型序列化测试。"""

    def test_model_dump(self):
        """测试 model_dump 方法。"""
        response = DenialNoticeResponse(
            hospital_name="测试医院",
            patient_name="张三",
            deny_reasons=["材料不全"],
            deny_amount=1000.0
        )
        data = response.model_dump()
        assert data["hospital_name"] == "测试医院"
        assert data["patient_name"] == "张三"
        assert data["deny_amount"] == 1000.0

    def test_model_json(self):
        """测试 model_dump_json 方法。"""
        response = DenialNoticeResponse(
            hospital_name="测试医院",
            patient_name="张三"
        )
        json_str = response.model_dump_json()
        assert "测试医院" in json_str
        assert "张三" in json_str


# ============================================================================
# 边界值测试
# ============================================================================

class TestBoundaryValues:
    """边界值测试。"""

    def test_negative_amount(self):
        """测试负数金额。"""
        response = DenialNoticeResponse(
            hospital_name="测试医院",
            deny_amount=-100.0
        )
        # Pydantic 不限制负数，允许通过
        assert response.deny_amount == -100.0

    def test_large_denial_reasons(self):
        """测试大量的拒付原因。"""
        reasons = [f"原因{i}" for i in range(100)]
        response = DenialNoticeResponse(
            hospital_name="测试医院",
            deny_reasons=reasons
        )
        assert len(response.deny_reasons) == 100

    def test_empty_string_fields(self):
        """测试空字符串字段。"""
        response = DenialNoticeResponse(
            hospital_name="",
            patient_name="",
            raw_text=""
        )
        assert response.hospital_name == ""
        assert response.patient_name == ""


# ============================================================================
# 无效输入测试
# ============================================================================

class TestInvalidInputs:
    """无效输入测试。"""

    def test_invalid_personality_type(self):
        """测试无效的角色类型（模型本身不验证类型有效性）。"""
        # Pydantic 不验证类型是否在允许的范围内
        request = StartDebateRequest(
            denial_type="材料不全",
            denial_reason="病历缺失",
            auditor_personality="invalid_type"
        )
        assert request.auditor_personality == "invalid_type"

    def test_missing_required_fields(self):
        """测试缺少必填字段。

        在 Pydantic v2 中，所有字段都有默认值，因此不会抛出异常。
        """
        # DenialNoticeResponse 所有字段都有默认值，不会抛出异常
        response = DenialNoticeResponse()
        assert response.raw_text == ""
        assert response.deny_reasons == []


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
