"""LLM 拒付原因分析器 - 使用大语言模型对医保拒付通知进行深度语义分析。"""

import json
import logging
import os
import re
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

# 使用 langchain-community 而不是 langchain（已弃用）
from langchain_community.chat_models import ChatOpenAI, ChatAnthropic
from langchain.prompts import ChatPromptTemplate
from langchain.schema import HumanMessage, AIMessage, SystemMessage

# 导入自定义模块
from src.utils.logger import get_error_tracker

# 配置日志
logger = logging.getLogger(__name__)


@dataclass
class LLMAnalysisResult:
    """LLM 分析结果数据模型。"""

    denial_code: str = ""  # 拒付编码
    denial_type: str = ""  # 拒付类型
    denial_reason: str = ""  # 拒付原因
    denial_amount: float = 0.0  # 拒付金额
    involved_date: str = ""  # 涉及日期
    patient_info: str = ""  # 患者信息
    appeal_keywords: List[str] = None  # 申诉关键词
    medical_explanation: str = ""  # 医学解释
    related_laws: List[str] = None  # 相关法规
    evidence_gap_analysis: str = ""  # 证据缺口分析
    appeal_suggestions: List[str] = None  # 申诉建议
    confidence_score: float = 0.0  # 分析置信度 (0-100)
    raw_response: str = ""  # 原始响应

    def __post_init__(self):
        if self.appeal_keywords is None:
            self.appeal_keywords = []
        if self.related_laws is None:
            self.related_laws = []
        if self.appeal_suggestions is None:
            self.appeal_suggestions = []

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典（使用中文键名）。"""
        return {
            "拒付编码": self.denial_code,
            "拒付类型": self.denial_type,
            "拒付原因": self.denial_reason,
            "拒付金额": self.denial_amount,
            "涉及日期": self.involved_date,
            "患者信息": self.patient_info,
            "申诉关键词": self.appeal_keywords,
            "医学解释": self.medical_explanation,
            "相关法规": self.related_laws,
            "证据缺口分析": self.evidence_gap_analysis,
            "申诉建议": self.appeal_suggestions,
            "confidence_score": self.confidence_score,
            "raw_response": self.raw_response,
        }


class LLMConnector:
    """LLM 连接器 - 统一管理不同 LLM 提供商的 API 调用。"""

    def __init__(
        self,
        api_type: str = "openai",
        model: str = "gpt-4",
        max_retries: int = 3,
        retry_delay: float = 1.0,
        retry_backoff: float = 2.0,
    ):
        """初始化 LLM 连接器。

        Args:
            api_type: API 类型，支持 'openai', 'anthropic', 'ollama'
            model: 模型名称
            max_retries: 最大重试次数
            retry_delay: 初始重试延迟（秒）
            retry_backoff: 重试延迟倍增因子
        """
        self.api_type = api_type
        self.model = model
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.retry_backoff = retry_backoff
        self.llm = None
        self._init_llm()

    def _init_llm(self) -> None:
        """初始化 LLM 客户端。"""
        try:
            if self.api_type == "openai":
                api_key = os.environ.get("OPENAI_API_KEY")
                api_base = os.environ.get("OPENAI_API_BASE", "https://api.openai.com/v1")
                # 如果没有 API key，禁用 LLM（用于测试和降级模式）
                if not api_key:
                    logger.warning("OPENAI_API_KEY 未设置，LLM 功能将被禁用")
                    self.llm = None
                    return
                self.llm = ChatOpenAI(
                    model=self.model,
                    openai_api_key=api_key,
                    openai_api_base=api_base,
                    temperature=0.3,
                    max_retries=3,
                )
            elif self.api_type == "anthropic":
                api_key = os.environ.get("ANTHROPIC_API_KEY")
                if not api_key:
                    logger.warning("ANTHROPIC_API_KEY 未设置，LLM 功能将被禁用")
                    self.llm = None
                    return
                self.llm = ChatAnthropic(
                    model=self.model,
                    anthropic_api_key=api_key,
                    temperature=0.3,
                    max_retries=3,
                )
            elif self.api_type == "ollama":
                api_base = os.environ.get("OLLAMA_API_BASE", "http://localhost:11434")
                self.llm = ChatOpenAI(
                    model=self.model,
                    openai_api_key="dummy",
                    openai_api_base=f"{api_base}/v1",
                    temperature=0.3,
                    max_retries=3,
                )
            else:
                raise ValueError(f"不支持的 API 类型: {self.api_type}")
        except Exception as e:
            logger.error(f"初始化 LLM 失败: {e}")
            self.llm = None  # 失败时设置为 None 以允许降级模式

    def call(self, messages: List[Dict[str, str]]) -> str:
        """调用 LLM API（带重试机制）。

        Args:
            messages: 消息列表，每个消息包含 role 和 content

        Returns:
            LLM 响应内容

        Raises:
            LLMError: 重试后仍失败时抛出
        """
        last_error = None
        attempt_num = 0

        while attempt_num <= self.max_retries:
            try:
                # 如果 LLM 未初始化（如缺少 API key），跳过调用
                if self.llm is None:
                    raise ValueError("LLM 未初始化，请设置 API Key")

                # 转换消息格式
                langchain_messages = []
                for msg in messages:
                    role = msg.get("role", "user")
                    content = msg.get("content", "")

                    if role == "system":
                        langchain_messages.append(SystemMessage(content=content))
                    elif role == "user":
                        langchain_messages.append(HumanMessage(content=content))
                    elif role == "assistant":
                        langchain_messages.append(AIMessage(content=content))

                # 调用 LLM
                response = self.llm(langchain_messages)
                return response.content

            except Exception as e:
                last_error = e
                attempt_num += 1
                logger.warning(
                    f"LLM API 调用失败 (尝试 {attempt_num}/{self.max_retries + 1}): {e}"
                )

                # 如果达到最大重试次数，记录错误并抛出
                if attempt_num > self.max_retries:
                    logger.error(f"LLM API 调用最终失败: {last_error}")
                    # 记录错误到追踪器
                    tracker = get_error_tracker()
                    tracker.track(last_error, {
                        'attempt': attempt_num,
                        'messages_count': len(messages),
                    })
                    raise

                # 应用指数退避延迟
                delay = self.retry_delay * (self.retry_backoff ** (attempt_num - 1))
                logger.info(f"等待 {delay:.2f} 秒后重试...")
                time.sleep(delay)

        # 理论上不会到达这里，但为了安全
        raise last_error


class LLMDenialAnalyzer:
    """LLM 拒付原因分析器 - 使用 LLM 对拒付通知进行深度语义分析。"""

    def __init__(self, api_type: str = "openai", model: str = "gpt-4"):
        """初始化分析器。

        Args:
            api_type: API 类型
            model: 模型名称
        """
        self.connector = LLMConnector(api_type=api_type, model=model)
        self.analysis_prompt = self._build_analysis_prompt()
        self.reasoning_prompt = self._build_reasoning_prompt()

    def _build_analysis_prompt(self) -> str:
        """构建拒付原因提取 Prompt。

        Returns:
            Prompt 模板
        """
        return """你是一个专业的医保拒付分析专家。请分析以下医保拒付通知文本，提取关键信息并进行深度语义分析。

**任务要求：**
1. 识别拒付编码和类型
2. 提取拒付原因的详细描述
3. 分析涉及的金额和日期
4. 提取患者基本信息
5. 识别申诉关键点
6. 提供医学专业解释
7. 列出相关法规依据
8. 分析证据缺口
9. 给出申诉建议

**输出格式（JSON）：**
{{
    "拒付编码": "字符串，拒付单号或编号",
    "拒付类型": "字符串，如：材料不全、编码错误、超限用药、重复检查、非适应症等",
    "拒付原因": "字符串，详细的拒付原因描述",
    "拒付金额": 数字，拒付的金额（元），
    "涉及日期": "字符串，如：2024-01-15 或 2024年1月",
    "患者信息": "字符串，患者姓名、性别、年龄等基本信息",
    "申诉关键词": ["关键词1", "关键词2", "..."],
    "医学解释": "字符串，从医学专业角度对拒付事项进行解释说明",
    "相关法规": ["法规名称1", "法规名称2", "..."],
    "证据缺口分析": "字符串，分析病历中可能缺失的证据或需要补充的材料",
    "申诉建议": ["建议1", "建议2", "..."],
    "confidence_score": 数字，0-100，分析结果的置信度
}}

**拒付通知文本：**
{denial_text}

**请严格按照 JSON 格式输出分析结果，不要包含其他内容：**"""

    def _build_reasoning_prompt(self) -> str:
        """构建拒付原因推理 Prompt。

        Returns:
            Prompt 模板
        """
        return """你是一个专业的医保拒付分析专家和临床医学专家。请深入分析以下医保拒付通知，进行多维度推理分析。

**分析维度：**
1. **拒付合理性评估**：分析拒付决定是否符合医保政策
2. **临床必要性评估**：评估医疗服务的临床必要性和合理性
3. **病历完整性评估**：评估病历记录是否充分支持医疗服务
4. **编码准确性评估**：评估诊断和操作编码的准确性
5. **指南符合性评估**：评估是否符合临床诊疗指南

**输出格式（JSON）：**
{{
    "拒付合理性评估": {{
        "判断": "合理/部分合理/不合理",
        "理由": "详细理由说明"
    }},
    "临床必要性评估": {{
        "判断": "必要/部分必要/不必要",
        "证据": "支持临床必要性的关键信息"
    }},
    "病历完整性评估": {{
        "判断": "完整/部分完整/缺失",
        "缺失内容": ["缺失项1", "缺失项2", "..."]
    }},
    "编码准确性评估": {{
        "判断": "准确/需要修正/不适用",
        "说明": "编码准确性说明"
    }},
    "指南符合性评估": {{
        "判断": "符合/基本符合/不符合",
        "依据": "相关临床指南引用"
    }},
    "深层拒付原因": "字符串，挖掘拒付背后的根本原因",
    "风险点识别": ["风险点1", "风险点2", "..."],
    "高级申诉策略": ["策略1", "策略2", "..."]
}}

**拒付通知文本：**
{denial_text}

**请严格按照 JSON 格式输出分析结果：**"""

    def _extract_json_from_response(self, response: str) -> Dict[str, Any]:
        """从 LLM 响应中提取 JSON 对象。

        Args:
            response: LLM 响应文本

        Returns:
            解析的 JSON 字典
        """
        try:
            # 尝试直接解析 JSON
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                return json.loads(json_match.group())
        except json.JSONDecodeError as e:
            logger.warning(f"JSON 解析失败: {e}")
            logger.warning(f"响应内容: {response[:500]}")

        # 如果直接解析失败，尝试返回空字典
        return {}

    def analyze_deny_notice(self, deny_text: str, use_reasoning: bool = True) -> LLMAnalysisResult:
        """分析拒付通知。

        Args:
            deny_text: 拒付通知文本
            use_reasoning: 是否使用深度推理模式

        Returns:
            LLMAnalysisResult 分析结果
        """
        # 如果 LLM 不可用，返回空结果
        if self.connector.llm is None:
            logger.warning("LLM 未初始化，返回空分析结果")
            return LLMAnalysisResult(
                denial_reason="LLM 未初始化（缺少 API Key）",
                medical_explanation="请设置 OPENAI_API_KEY 或 ANTHROPIC_API_KEY 以启用 LLM 功能",
                confidence_score=0.0,
            )

        # 构建基础分析 Prompt
        analysis_prompt = self.analysis_prompt.format(denial_text=deny_text)

        # 调用 LLM 进行基础分析
        try:
            messages = [
                {"role": "system", "content": "你是一个专业的医保拒付分析专家。请严格按要求输出 JSON 格式。"},
                {"role": "user", "content": analysis_prompt},
            ]
            response = self.connector.call(messages)

            # 解析响应
            result_dict = self._extract_json_from_response(response)
            result_dict["raw_response"] = response

            # 构建结果对象
            result = LLMAnalysisResult(
                denial_code=result_dict.get("拒付编码", ""),
                denial_type=result_dict.get("拒付类型", ""),
                denial_reason=result_dict.get("拒付原因", ""),
                denial_amount=float(result_dict.get("拒付金额", 0)),
                involved_date=result_dict.get("涉及日期", ""),
                patient_info=result_dict.get("患者信息", ""),
                appeal_keywords=result_dict.get("申诉关键词", []),
                medical_explanation=result_dict.get("医学解释", ""),
                related_laws=result_dict.get("相关法规", []),
                evidence_gap_analysis=result_dict.get("证据缺口分析", ""),
                appeal_suggestions=result_dict.get("申诉建议", []),
                confidence_score=float(result_dict.get("confidence_score", 0)),
                raw_response=response,
            )

            # 如果启用深度推理，进行二次分析
            if use_reasoning:
                reasoning_result = self._perform_reasoning(deny_text)
                evidence_gaps = reasoning_result.get("病历完整性评估", {}).get("缺失内容", [])
                if evidence_gaps:
                    result.evidence_gap_analysis = "\n".join(evidence_gaps)
                result.appeal_suggestions.extend(reasoning_result.get("高级申诉策略", []))

            return result

        except Exception as e:
            logger.error(f"拒付分析失败: {e}")
            # 返回部分结果即使分析失败
            return LLMAnalysisResult(
                denial_reason=f"分析失败: {str(e)}",
                raw_response=str(e),
                confidence_score=0.0,
            )

    def _perform_reasoning(self, deny_text: str) -> Dict[str, Any]:
        """执行深度推理分析。

        Args:
            deny_text: 拒付通知文本

        Returns:
            推理分析结果
        """
        reasoning_prompt = self.reasoning_prompt.format(denial_text=deny_text)

        messages = [
            {"role": "system", "content": "你是一个专业的医保拒付分析专家和临床医学专家。请严格按要求输出 JSON 格式。"},
            {"role": "user", "content": reasoning_prompt},
        ]

        try:
            response = self.connector.call(messages)
            return self._extract_json_from_response(response)
        except Exception as e:
            logger.error(f"深度推理分析失败: {e}")
            return {}

    def analyze_with_evidence(self, deny_text: str, evidence_text: str) -> LLMAnalysisResult:
        """结合证据进行拒付分析。

        Args:
            deny_text: 拒付通知文本
            evidence_text: 证据文本（如电子病历）

        Returns:
            LLMAnalysisResult 分析结果
        """
        prompt = """你是一个专业的医保拒付分析专家。请分析以下医保拒付通知，并结合提供的证据进行判断。

**拒付通知文本：**
{deny_text}

**证据文本：**
{evidence_text}

**任务要求：**
1. 对照拒付事项，检查证据是否充分
2. 识别证据中的支持点和薄弱点
3. 评估申诉成功的可能性
4. 给出针对性的申诉建议

**输出格式（JSON）：**
{{
    "拒付事项对照分析": {{}},
    "证据支持度评估": {{
        "整体评价": "字符串",
        "支持点": ["点1", "点2", "..."],
        "薄弱点": ["点1", "点2", "..."]
    }},
    "申诉成功率预测": {{
        "预测": "高/中/低",
        "置信度": 数字 0-100
    }},
    "针对性申诉建议": ["建议1", "建议2", "..."],
    "需要补充的证据": ["证据1", "证据2", "..."]
}}

请严格按照 JSON 格式输出：""".format(deny_text=deny_text, evidence_text=evidence_text)

        messages = [
            {"role": "system", "content": "你是一个专业的医保拒付分析专家。请严格按要求输出 JSON 格式。"},
            {"role": "user", "content": prompt},
        ]

        try:
            response = self.connector.call(messages)
            result_dict = self._extract_json_from_response(response)
            result_dict["raw_response"] = response

            result = LLMAnalysisResult(
                denial_reason="结合证据的综合分析",
                appeal_suggestions=result_dict.get("针对性申诉建议", []),
                evidence_gap_analysis="\n".join(result_dict.get("需要补充的证据", [])),
                raw_response=response,
            )
            return result

        except Exception as e:
            logger.error(f"带证据的分析失败: {e}")
            return LLMAnalysisResult(
                denial_reason=f"分析失败: {str(e)}",
                raw_response=str(e),
            )


# 推荐的默认配置
DEFAULT_API_TYPE = "openai"
DEFAULT_MODEL = "gpt-4"


def get_default_analyzer() -> LLMDenialAnalyzer:
    """获取默认配置的 LLM 分析器。

    Returns:
        LLMDenialAnalyzer 实例
    """
    api_type = os.environ.get("LLM_API_TYPE", DEFAULT_API_TYPE)
    model = os.environ.get("LLM_MODEL", DEFAULT_MODEL)
    return LLMDenialAnalyzer(api_type=api_type, model=model)


def analyze_deny_with_llm(deny_text: str, api_type: str = "", model: str = "") -> LLMAnalysisResult:
    """便捷函数：使用 LLM 分析拒付通知。

    Args:
        deny_text: 拒付通知文本
        api_type: API 类型（可选，覆盖环境变量）
        model: 模型名称（可选，覆盖环境变量）

    Returns:
        LLMAnalysisResult 分析结果
    """
    analyzer = get_default_analyzer()
    if api_type:
        analyzer.connector = LLMConnector(api_type=api_type, model=model or DEFAULT_MODEL)
    return analyzer.analyze_deny_notice(deny_text)
