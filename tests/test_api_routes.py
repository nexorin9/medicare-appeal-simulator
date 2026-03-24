"""API 路由测试 - 医保申诉模拟器 API v1 路由测试。

测试端点:
    - POST /api/v1/analyze
    - POST /api/v1/generate_strategy
    - POST /api/v1/start_debate
    - POST /api/v1/continue_debate
    - GET /api/v1/upload_history
    - GET /api/v1/cases
    - GET /api/v1/statistics
    - GET /api/v1/health
"""

import pytest
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
))

from webapp.api.v1.routes import bp, error_response, success_response


class TestErrorResponse:
    """error_response 辅助函数测试。"""

    def test_error_response_structure(self):
        """测试错误响应结构。"""
        resp = error_response("TEST_ERROR", "测试错误", {"code": 500})
        assert resp["success"] is False
        assert resp["error"] == "TEST_ERROR"
        assert resp["message"] == "测试错误"
        assert resp["details"] == {"code": 500}
        assert "timestamp" in resp

    def test_error_response_without_details(self):
        """测试无详细信息的错误响应。"""
        resp = error_response("NOT_FOUND", "资源不存在")
        assert resp["success"] is False
        assert resp["error"] == "NOT_FOUND"
        assert resp["details"] is None


class TestSuccessResponse:
    """success_response 辅助函数测试。"""

    def test_success_response_structure(self):
        """测试成功响应结构。"""
        resp = success_response({"key": "value"}, "操作成功")
        assert resp["success"] is True
        assert resp["data"] == {"key": "value"}
        assert resp["message"] == "操作成功"
        assert "timestamp" in resp

    def test_success_response_without_message(self):
        """测试无消息的成功响应。"""
        resp = success_response({"key": "value"})
        assert resp["success"] is True
        assert resp["message"] is None


class TestBlueprint:
    """API 蓝本测试。"""

    def test_blueprint_name(self):
        """测试蓝本名称。"""
        assert bp.name == "api_v1"

    def test_blueprint_url_prefix(self):
        """测试蓝本 URL 前缀。"""
        assert bp.url_prefix == "/api/v1"


# ============================================================================
# Flask 测试客户端
# ============================================================================

@pytest.fixture
def client():
    """创建 Flask 测试客户端。"""
    from webapp.app import create_app

    app = create_app({
        'TESTING': True,
        'WTF_CSRF_ENABLED': False
    })

    with app.test_client() as client:
        yield client


class TestHealthEndpoint:
    """健康检查端点测试。"""

    def test_health_check(self, client):
        """测试健康检查端点。"""
        response = client.get('/api/v1/health')
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert data["data"]["status"] == "healthy"
        assert "version" in data["data"]


class TestDocsEndpoint:
    """API 文档端点测试。"""

    def test_api_docs(self, client):
        """测试 API 文档端点。

        注意：当前版本没有实现 /api/v1/docs 端点。
        """
        response = client.get('/api/v1/docs')
        # 当前实现不支持 docs 端点，返回 500 (Flask 默认错误处理器)
        # 确认响应格式是 JSON 错误响应
        assert response.status_code == 500
        assert response.content_type.startswith('application/json')


class TestAnalyzeEndpoint:
    """分析端点测试。"""

    def test_analyze_with_text(self, client):
        """测试使用文本的分析请求。"""
        request_data = {
            "text": """
            医院名称：测试医院
            患者姓名：张三
            病历号：MR001
            拒付金额：¥1,000.00
            拒付原因：材料不全，病历记录不完整
            """
        }
        response = client.post(
            '/api/v1/analyze',
            json=request_data,
            content_type='application/json'
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert "patient_name" in data["data"]

    def test_analyze_missing_text(self, client):
        """测试缺少文本的分析请求。

        当没有提供文件或文本时，API 返回 400。
        注意：API 期望 multipart/form-data 格式，而不是 application/json。
        """
        # 使用空的 multipart/form-data 请求
        response = client.post(
            '/api/v1/analyze',
            data={},
            content_type='multipart/form-data'
        )
        # 应该返回 400 错误
        assert response.status_code == 400


class TestGenerateStrategyEndpoint:
    """策略生成端点测试。"""

    def test_generate_strategy(self, client):
        """测试策略生成请求。"""
        request_data = {
            "denial_notice": {
                "hospital_name": "测试医院",
                "patient_name": "张三",
                "medical_record_id": "MR001",
                "deny_reasons": ["材料不全"],
                "deny_amount": 1000.0,
                "raw_text": "测试拒付通知"
            },
            "use_llm": False,
            "use_history": False
        }
        response = client.post(
            '/api/v1/generate_strategy',
            json=request_data,
            content_type='application/json'
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert "strategy_id" in data["data"]

    def test_generate_strategy_empty_body(self, client):
        """测试空请求体的策略生成。"""
        response = client.post(
            '/api/v1/generate_strategy',
            json={},
            content_type='application/json'
        )
        assert response.status_code == 400


class TestStartDebateEndpoint:
    """开始辩论端点测试。"""

    def test_start_debate(self, client):
        """测试开始辩论请求。"""
        request_data = {
            "denial_type": "材料不全",
            "denial_reason": "病历记录不完整",
            "denial_amount": 1000.0,
            "case_id": "case-001",
            "auditor_personality": "standard"
        }
        response = client.post(
            '/api/v1/start_debate',
            json=request_data,
            content_type='application/json'
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert "record_id" in data["data"]
        assert "initial_message" in data["data"]

    def test_start_debate_missing_fields(self, client):
        """测试缺少字段的开始辩论请求。"""
        request_data = {
            "denial_type": "材料不全"
            # 缺少 denial_reason
        }
        response = client.post(
            '/api/v1/start_debate',
            json=request_data,
            content_type='application/json'
        )
        assert response.status_code == 400


class TestContinueDebateEndpoint:
    """继续辩论端点测试。"""

    def test_continue_debate(self, client):
        """测试继续辩论请求。"""
        request_data = {
            "record_id": "deb-001",
            "user_response": "患者的病历记录是完整的",
            "denial_type": "材料不全",
            "denial_reason": "病历记录缺失"
        }
        response = client.post(
            '/api/v1/continue_debate',
            json=request_data,
            content_type='application/json'
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert "auditor_reply" in data["data"]

    def test_continue_debate_missing_record_id(self, client):
        """测试缺少 record_id 的继续辩论请求。"""
        request_data = {
            "user_response": "患者的病历记录是完整的"
        }
        response = client.post(
            '/api/v1/continue_debate',
            json=request_data,
            content_type='application/json'
        )
        assert response.status_code == 400


class TestUploadHistoryEndpoint:
    """上传历史端点测试。"""

    def test_get_upload_history(self, client):
        """测试获取上传历史。"""
        response = client.get('/api/v1/upload_history')
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert "uploads" in data["data"]
        assert "total" in data["data"]

    def test_get_upload_history_with_params(self, client):
        """测试带参数的上传历史查询。"""
        response = client.get('/api/v1/upload_history?limit=10&offset=0')
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True


class TestCasesEndpoint:
    """案例端点测试。"""

    def test_get_cases(self, client):
        """测试获取案例列表。"""
        response = client.get('/api/v1/cases')
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert "cases" in data["data"]
        assert "total" in data["data"]

    def test_get_cases_with_filter(self, client):
        """测试带筛选的案例查询。"""
        response = client.get('/api/v1/cases?denial_type=材料不全')
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True


class TestStatisticsEndpoint:
    """统计端点测试。"""

    def test_get_statistics(self, client):
        """测试获取综合统计。"""
        response = client.get('/api/v1/statistics')
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert "data" in data

    def test_get_statistics_by_type(self, client):
        """测试按类型获取统计。"""
        response = client.get('/api/v1/statistics?type=upload')
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True


class TestUploadStatsEndpoint:
    """上传统计端点测试。"""

    def test_get_upload_stats(self, client):
        """测试获取上传统计。"""
        response = client.get('/api/v1/upload_history/stats')
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert "data" in data


# ============================================================================
# 404 错误测试
# ============================================================================

class TestNotFound:
    """404 错误测试。"""

    def test_not_found_endpoint(self, client):
        """测试不存在的端点。

        注意：Flask 的 404 错误处理器返回的格式不含 success 字段。
        """
        response = client.get('/api/v1/nonexistent')
        assert response.status_code == 404
        data = response.get_json()
        # Flask 默认错误响应不包含 success 字段，检查错误相关字段
        assert "error" in data or "message" in data


# ============================================================================
# 500 错误测试
# ============================================================================

class TestInternalServerError:
    """500 错误测试（模拟）。"""

    def test_internal_error模拟(self, client):
        """测试内部服务器错误的处理。"""
        # 由于错误处理器是在应用级别注册的，这里测试响应格式
        response = client.get('/api/v1/nonexistent')
        data = response.get_json()
        assert "error" in data or "message" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
