"""LLM 拒付原因分析器单元测试。"""

import json
import os
import sys
import pytest
from unittest.mock import patch, MagicMock, Mock

# 添加项目目录到 Python 路径
project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_dir)

from src.analyzer.llm_analyzer import (
    LLMAnalysisResult,
    LLMConnector,
    LLMDenialAnalyzer,
    analyze_deny_with_llm,
    get_default_analyzer,
)


class TestLLMAnalysisResult:
    """测试 LLMAnalysisResult 数据模型。"""

    def test_init_default(self):
        """测试默认初始化。"""
        result = LLMAnalysisResult()
        assert result.denial_code == ""
        assert result.denial_type == ""
        assert result.denial_reason == ""
        assert result.denial_amount == 0.0
        assert result.appeal_keywords == []
        assert result.related_laws == []
        assert result.appeal_suggestions == []
        assert result.raw_response == ""

    def test_init_with_values(self):
        """测试带值初始化。"""
        result = LLMAnalysisResult(
            denial_code="DENY-2024-001",
            denial_type="材料不全",
            denial_reason="缺少术前检查记录",
            denial_amount=5000.0,
            involved_date="2024-01-15",
            patient_info="张三，男，45岁",
            appeal_keywords=["术前检查", "病历完整"],
            medical_explanation="术前检查是手术必要的前置条件",
            related_laws=["医保诊疗规范第X条"],
            evidence_gap_analysis="缺少术前检查记录",
            appeal_suggestions=["补充检查记录", "提供说明"],
            confidence_score=85.0,
            raw_response="test response",
        )
        assert result.denial_code == "DENY-2024-001"
        assert result.denial_type == "材料不全"
        assert result.denial_amount == 5000.0
        assert len(result.appeal_keywords) == 2

    def test_to_dict(self):
        """测试转换为字典（中文键）。"""
        result = LLMAnalysisResult(
            denial_code="DENY-2024-001",
            denial_type="材料不全",
            confidence_score=85.0,
        )
        result_dict = result.to_dict()

        assert result_dict["拒付编码"] == "DENY-2024-001"
        assert result_dict["拒付类型"] == "材料不全"
        assert result_dict["confidence_score"] == 85.0
        assert "raw_response" in result_dict


class TestLLMConnector:
    """测试 LLMConnector 连接器。"""

    @patch("src.analyzer.llm_analyzer.ChatOpenAI")
    def test_init_openai(self, mock_chat_openai):
        """测试 OpenAI 初始化。"""
        mock_llm = MagicMock()
        mock_chat_openai.return_value = mock_llm

        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            connector = LLMConnector(api_type="openai", model="gpt-4")
            assert connector.api_type == "openai"
            assert connector.model == "gpt-4"

    @patch("src.analyzer.llm_analyzer.ChatAnthropic")
    def test_init_anthropic(self, mock_chat_anthropic):
        """测试 Anthropic 初始化。"""
        mock_llm = MagicMock()
        mock_chat_anthropic.return_value = mock_llm

        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"}):
            connector = LLMConnector(api_type="anthropic", model="claude-3")
            assert connector.api_type == "anthropic"
            assert connector.model == "claude-3"

    @patch("src.analyzer.llm_analyzer.ChatOpenAI")
    def test_call_success(self, mock_chat_openai):
        """测试成功调用。"""
        mock_llm = MagicMock()
        mock_chat_openai.return_value = mock_llm

        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            connector = LLMConnector(api_type="openai")
            mock_llm.return_value.content = "测试响应"

            messages = [
                {"role": "system", "content": "你是专家"},
                {"role": "user", "content": "分析拒付通知"},
            ]
            response = connector.call(messages)
            assert response == "测试响应"

    def test_init_invalid_api_type(self):
        """测试无效的 API 类型。

        在当前实现中，无效的 api_type 不会抛出异常，而是会记录日志并将 llm 设置为 None。
        """
        # 当前实现：无效的 api_type 会被处理为 None，不抛出异常
        connector = LLMConnector(api_type="invalid")
        # 应该会记录日志但不会抛出异常
        assert connector.llm is None


class TestLLMDenialAnalyzer:
    """测试 LLMDenialAnalyzer 分析器。"""

    @patch("src.analyzer.llm_analyzer.LLMConnector")
    def test_init(self, mock_connector_class):
        """测试初始化（mock LLMConnector）。"""
        mock_connector = MagicMock()
        mock_connector_class.return_value = mock_connector

        analyzer = LLMDenialAnalyzer(api_type="openai", model="gpt-4")
        assert analyzer.connector == mock_connector

    @patch("src.analyzer.llm_analyzer.LLMConnector")
    def test_build_analysis_prompt(self, mock_connector_class):
        """测试构建分析 Prompt。"""
        mock_connector = MagicMock()
        mock_connector_class.return_value = mock_connector

        analyzer = LLMDenialAnalyzer(api_type="openai")
        prompt = analyzer.analysis_prompt
        assert "医保拒付分析专家" in prompt
        assert "拒付编码" in prompt
        assert "拒付类型" in prompt

    @patch("src.analyzer.llm_analyzer.LLMConnector")
    def test_build_reasoning_prompt(self, mock_connector_class):
        """测试构建推理 Prompt。"""
        mock_connector = MagicMock()
        mock_connector_class.return_value = mock_connector

        analyzer = LLMDenialAnalyzer(api_type="openai")
        prompt = analyzer.reasoning_prompt
        assert "医保拒付分析专家" in prompt
        assert "临床必要性评估" in prompt
        assert "病历完整性评估" in prompt

    @patch("src.analyzer.llm_analyzer.LLMConnector")
    def test_extract_json_from_response(self, mock_connector_class):
        """测试从响应中提取 JSON。"""
        mock_connector = MagicMock()
        mock_connector_class.return_value = mock_connector

        analyzer = LLMDenialAnalyzer(api_type="openai")

        # 测试有效 JSON
        response = '{"拒付编码": "DENY-001", "拒付类型": "材料不全"}'
        result = analyzer._extract_json_from_response(response)
        assert result["拒付编码"] == "DENY-001"
        assert result["拒付类型"] == "材料不全"

        # 测试包含额外文本的 JSON
        response_with_text = '这里是分析结果：\n\n{"拒付编码": "DENY-001"}'
        result = analyzer._extract_json_from_response(response_with_text)
        assert result["拒付编码"] == "DENY-001"

        # 测试无效 JSON
        invalid_response = "这不是 JSON"
        result = analyzer._extract_json_from_response(invalid_response)
        assert result == {}

    @patch("src.analyzer.llm_analyzer.LLMConnector")
    def test_analyze_deny_notice_success(self, mock_connector_class):
        """测试成功分析拒付通知。"""
        # 创建 mock 响应
        mock_response = json.dumps({
            "拒付编码": "DENY-2024-001",
            "拒付类型": "材料不全",
            "拒付原因": "缺少术前检查记录",
            "拒付金额": 5000.0,
            "涉及日期": "2024-01-15",
            "患者信息": "张三，男，45岁",
            "申诉关键词": ["术前检查", "病历完整"],
            "医学解释": "术前检查是手术必要的前置条件",
            "相关法规": ["医保诊疗规范第X条"],
            "证据缺口分析": "缺少术前检查记录",
            "申诉建议": ["补充检查记录", "提供说明"],
            "confidence_score": 85.0,
        })

        mock_connector = MagicMock()
        mock_connector_class.return_value = mock_connector
        mock_connector.call.return_value = mock_response

        analyzer = LLMDenialAnalyzer(api_type="openai")
        analyzer.connector = mock_connector

        deny_text = "拒付通知：患者张三的手术费用不予报销，原因是缺少术前检查记录。"
        result = analyzer.analyze_deny_notice(deny_text, use_reasoning=False)

        assert result.denial_code == "DENY-2024-001"
        assert result.denial_type == "材料不全"
        assert result.denial_amount == 5000.0
        assert result.confidence_score == 85.0

    @patch("src.analyzer.llm_analyzer.LLMConnector")
    def test_analyze_deny_notice_with_reasoning(self, mock_connector_class):
        """测试带深度推理的分析。"""
        main_response = json.dumps({
            "拒付编码": "DENY-2024-001",
            "拒付类型": "材料不全",
            "拒付原因": "缺少术前检查记录",
            "拒付金额": 5000.0,
            "申诉关键词": ["术前检查"],
            "医学解释": "术前检查是必要的",
            "相关法规": ["医保诊疗规范"],
            "证据缺口分析": "缺少术前检查记录",
            "申诉建议": ["补充检查记录"],
            "confidence_score": 85.0,
        })

        reasoning_response = json.dumps({
            "拒付合理性评估": {"判断": "部分合理", "理由": "部分有依据"},
            "临床必要性评估": {"判断": "必要", "证据": "有手术指征"},
            "病历完整性评估": {"判断": "缺失", "缺失内容": ["检查记录"]},
            "编码准确性评估": {"判断": "准确", "说明": "编码正确"},
            "指南符合性评估": {"判断": "符合", "依据": "符合指南"},
            "深层拒付原因": "医院管理问题",
            "风险点识别": ["审计风险"],
            "高级申诉策略": ["强调临床必要性"],
        })

        mock_connector = MagicMock()
        mock_connector_class.return_value = mock_connector
        mock_connector.call.side_effect = [main_response, reasoning_response]

        analyzer = LLMDenialAnalyzer(api_type="openai")
        analyzer.connector = mock_connector

        deny_text = "拒付通知：患者张三的手术费用不予报销。"
        result = analyzer.analyze_deny_notice(deny_text, use_reasoning=True)

        assert result.denial_code == "DENY-2024-001"
        # 深度推理会扩展申诉建议
        assert len(result.appeal_suggestions) >= 1

    @patch("src.analyzer.llm_analyzer.LLMConnector")
    def test_analyze_with_evidence(self, mock_connector_class):
        """测试结合证据的分析。"""
        mock_response = json.dumps({
            "拒付事项对照分析": {},
            "证据支持度评估": {
                "整体评价": "证据较充分",
                "支持点": ["有手术记录"],
                "薄弱点": ["缺少术前评估"]
            },
            "申诉成功率预测": {"预测": "中", "置信度": 70},
            "针对性申诉建议": ["补充术前评估"],
            "需要补充的证据": ["术前评估记录"]
        })

        mock_connector = MagicMock()
        mock_connector_class.return_value = mock_connector
        mock_connector.call.return_value = mock_response

        analyzer = LLMDenialAnalyzer(api_type="openai")
        analyzer.connector = mock_connector

        deny_text = "拒付通知：手术费用不予报销。"
        evidence_text = "手术记录显示：患者有明确手术指征..."

        result = analyzer.analyze_with_evidence(deny_text, evidence_text)

        assert result.denial_reason == "结合证据的综合分析"
        assert len(result.appeal_suggestions) >= 1

    @patch("src.analyzer.llm_analyzer.LLMConnector")
    def test_analyze_failure_handling(self, mock_connector_class):
        """测试分析失败处理。"""
        mock_connector = MagicMock()
        mock_connector_class.return_value = mock_connector
        mock_connector.call.side_effect = Exception("API 调用失败")

        analyzer = LLMDenialAnalyzer(api_type="openai")
        analyzer.connector = mock_connector

        deny_text = "拒付通知：测试。"
        result = analyzer.analyze_deny_notice(deny_text)

        assert result.denial_reason.startswith("分析失败:")
        assert result.confidence_score == 0.0


class TestUtilityFunctions:
    """测试工具函数。"""

    @patch("src.analyzer.llm_analyzer.get_default_analyzer")
    def test_analyze_deny_with_llm(self, mock_get_analyzer):
        """测试便捷分析函数。"""
        mock_analyzer = MagicMock()
        mock_get_analyzer.return_value = mock_analyzer

        mock_result = LLMAnalysisResult(
            denial_code="DENY-001",
            denial_type="材料不全",
        )
        mock_analyzer.analyze_deny_notice.return_value = mock_result

        deny_text = "拒付通知：测试。"
        result = analyze_deny_with_llm(deny_text)

        assert result.denial_code == "DENY-001"
        assert result.denial_type == "材料不全"

    @patch("src.analyzer.llm_analyzer.LLMConnector")
    @patch("src.analyzer.llm_analyzer.LLMDenialAnalyzer")
    def test_analyze_deny_with_custom_api(self, mock_analyzer_class, mock_connector_class):
        """测试使用自定义 API 的便捷函数。"""
        mock_analyzer = MagicMock()
        mock_analyzer_class.return_value = mock_analyzer

        mock_connector = MagicMock()
        mock_analyzer.connector = mock_connector

        mock_result = LLMAnalysisResult(
            denial_code="DENY-001",
        )
        mock_analyzer.analyze_deny_notice.return_value = mock_result

        deny_text = "拒付通知：测试。"
        result = analyze_deny_with_llm(deny_text, api_type="anthropic", model="claude-3")

        assert result.denial_code == "DENY-001"

    @patch("src.analyzer.llm_analyzer.LLMDenialAnalyzer")
    def test_get_default_analyzer(self, mock_analyzer_class):
        """测试获取默认分析器。"""
        mock_analyzer = MagicMock()
        mock_analyzer_class.return_value = mock_analyzer

        with patch.dict(os.environ, {"LLM_API_TYPE": "openai", "LLM_MODEL": "gpt-4"}):
            analyzer = get_default_analyzer()
            assert analyzer is not None
            assert mock_analyzer_class.called
            # 验证初始化时传入了正确的参数
            mock_analyzer_class.assert_called_once_with(api_type="openai", model="gpt-4")
