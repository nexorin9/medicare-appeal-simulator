"""申诉策略生成器 - 基于规则+LLM 的申诉策略生成器。"""

import json
import logging
import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# 本地模块导入
from src.analyzer.rule_matcher import RuleMatcher, MatchResult, Rule, get_matcher, init_matcher, load_rules_from_directory
from src.analyzer.llm_analyzer import LLMDenialAnalyzer, LLMAnalysisResult, get_default_analyzer
from src.analyzer.evidence_extractor import EvidenceExtractor, EvidenceItem
from src.storage.case_store import CaseStore, AppealCase, CaseScore, get_case_store
from src.storage.case_retriever import CaseRetriever, RetrievalResult, get_case_retriever
from src.parser.parser_base import ClaimNotice

# 配置日志
logger = logging.getLogger(__name__)


@dataclass
class StrategyPoint:
    """申诉策略要点。"""
    point_id: str
    point_type: str  # evidence, argument, procedure, warning
    title: str
    content: str
    relevance_score: float  # 0-100
    supporting_rules: List[str] = None  # 支持该要点的规则ID
    evidence_items: List[str] = None  # 相关证据ID

    def __post_init__(self):
        if self.supporting_rules is None:
            self.supporting_rules = []
        if self.evidence_items is None:
            self.evidence_items = []

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "point_id": self.point_id,
            "point_type": self.point_type,
            "title": self.title,
            "content": self.content,
            "relevance_score": self.relevance_score,
            "supporting_rules": self.supporting_rules,
            "evidence_items": self.evidence_items,
        }


@dataclass
class AppealStrategy:
    """申诉策略数据模型。"""
    strategy_id: str
    denial_notice_id: str
    denial_type: str
    denial_reason: str
    denial_amount: float = 0.0

    # 分析结果
    rule_match_results: List[MatchResult] = field(default_factory=list)
    llm_analysis: Optional[LLMAnalysisResult] = None

    # 证据链
    evidence_chain: List[Dict[str, Any]] = field(default_factory=list)
    evidence_gap_analysis: str = ""

    # 策略要点
    strategy_points: List[StrategyPoint] = field(default_factory=list)
    argument_points: List[str] = field(default_factory=list)
    procedure_steps: List[str] = field(default_factory=list)

    # 历史案例参考
    similar_cases: List[RetrievalResult] = field(default_factory=list)

    # 综合评估
    success_probability: float = 0.0  # 申诉成功率预测 (0-100)
    confidence_score: float = 0.0  # 策略置信度 (0-100)
    risk_level: str = "低"  # 风险等级：低/中/高

    # 生成信息
    generate_time: str = ""
    strategy_version: str = "1.0"

    def __post_init__(self):
        if not self.generate_time:
            self.generate_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "strategy_id": self.strategy_id,
            "denial_notice_id": self.denial_notice_id,
            "denial_type": self.denial_type,
            "denial_reason": self.denial_reason,
            "denial_amount": self.denial_amount,
            "rule_match_results": [r.to_dict() for r in self.rule_match_results],
            "llm_analysis": self.llm_analysis.to_dict() if self.llm_analysis else None,
            "evidence_chain": self.evidence_chain,
            "evidence_gap_analysis": self.evidence_gap_analysis,
            "strategy_points": [p.to_dict() for p in self.strategy_points],
            "argument_points": self.argument_points,
            "procedure_steps": self.procedure_steps,
            "similar_cases": [r.to_dict() for r in self.similar_cases],
            "success_probability": self.success_probability,
            "confidence_score": self.confidence_score,
            "risk_level": self.risk_level,
            "generate_time": self.generate_time,
            "strategy_version": self.strategy_version,
        }

    def to_json(self) -> str:
        """转换为 JSON 字符串。"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    def save_to_file(self, output_dir: str = "output") -> str:
        """保存策略到文件。

        Args:
            output_dir: 输出目录

        Returns:
            保存的文件路径
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        file_path = output_path / f"strategy_{self.strategy_id}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

        # 生成文本摘要
        summary_path = output_path / f"strategy_{self.strategy_id}_summary.md"
        summary_path.write_text(self._generate_markdown_summary(), encoding="utf-8")

        return str(file_path)

    def _generate_markdown_summary(self) -> str:
        """生成 Markdown 格式的策略摘要。"""
        md_lines = [
            f"# 医保申诉策略报告",
            f"",
            f"## 基本信息",
            f"- **策略编号**: {self.strategy_id}",
            f"- **拒付通知ID**: {self.denial_notice_id}",
            f"- **拒付类型**: {self.denial_type}",
            f"- **拒付原因**: {self.denial_reason}",
            f"- **拒付金额**: ¥{self.denial_amount:,.2f}",
            f"- **生成时间**: {self.generate_time}",
            f"",
            f"## 拒付原因分析",
            f"",
        ]

        # 规则匹配结果
        if self.rule_match_results:
            md_lines.append("### 规则匹配结果")
            for result in self.rule_match_results[:5]:
                md_lines.append(f"- **{result.rule_name}**: 匹配度 {result.match_score:.1f}%")
            md_lines.append("")

        # LLM 分析结果
        if self.llm_analysis:
            md_lines.extend([
                "### LLM 深度分析",
                f"- **拒付合理性评估**: {self.llm_analysis.appeal_suggestions[0] if self.llm_analysis.appeal_suggestions else '待分析'}",
                f"- **医学解释**: {self.llm_analysis.medical_explanation[:200] + '...' if self.llm_analysis.medical_explanation else '无'}",
                f"",
            ])

        # 证据Gap分析
        if self.evidence_gap_analysis:
            md_lines.extend([
                "## 证据Gap分析",
                f"",
                f"{self.evidence_gap_analysis}",
                f"",
            ])

        # 策略要点
        if self.strategy_points:
            md_lines.extend([
                "## 申诉策略要点",
                f"",
            ])
            for point in self.strategy_points:
                md_lines.append(f"### {point.title}")
                md_lines.append(point.content)
                md_lines.append("")

        # 历史案例参考
        if self.similar_cases:
            md_lines.extend([
                "## 相似成功案例参考",
                f"",
            ])
            for case_result in self.similar_cases[:3]:
                case = case_result.case
                md_lines.extend([
                    f"- **{case.case_id}**: {case.denial_type} - {case.denial_reason}",
                    f"  - 成功率: {case.appeal_result}",
                    f"  - 相关性: {case_result.relevance_score:.1f}%",
                    f"",
                ])

        # 总结
        md_lines.extend([
            f"## 综合评估",
            f"",
            f"- **申诉成功率预测**: {self.success_probability:.1f}%",
            f"- **策略置信度**: {self.confidence_score:.1f}%",
            f"- **风险等级**: {self.risk_level}",
            f"",
            f"---",
            f"*本报告由医保申诉模拟器自动生成*",
        ])

        return "\n".join(md_lines)


class StrategyBuilder:
    """申诉策略生成器 - 组合规则匹配、LLM 分析和历史案例生成申诉策略。"""

    def __init__(
        self,
        rule_matcher: Optional[RuleMatcher] = None,
        llm_analyzer: Optional[LLMDenialAnalyzer] = None,
        case_store: Optional[CaseStore] = None,
        case_retriever: Optional[CaseRetriever] = None,
        rules_dir: str = "",
    ):
        """初始化策略生成器。

        Args:
            rule_matcher: 规则匹配器实例
            llm_analyzer: LLM 分析器实例
            case_store: 案例存储实例
            case_retriever: 案例检索实例
            rules_dir: 规则文件目录
        """
        self.rule_matcher = rule_matcher or init_matcher(rules_dir)
        self.llm_analyzer = llm_analyzer or get_default_analyzer()
        self.case_store = case_store or get_case_store()
        self.case_retriever = case_retriever or get_case_retriever(case_store)
        self.rules_dir = rules_dir

        # 拒付类型到证据要求的映射
        self.denial_type_evidence_requirements = {
            "材料不全": ["术前检查报告", "手术记录", "知情同意书", "病历完整记录"],
            "编码错误": ["手术记录单", "麻醉记录", "术前讨论记录", "病理报告"],
            "超限用药": ["用药记录", "医嘱单", "药品说明书", "适应症证明"],
            "重复检查": ["检查记录", "检查报告", "医疗必要性证明"],
            "非适应症": ["诊断证明", "治疗必要性说明", "临床指南引用"],
        }

    def build_strategy(
        self,
        denial_notice: ClaimNotice,
        medical_evidence: Optional[str] = None,
        use_llm: bool = True,
        use_history: bool = True,
    ) -> AppealStrategy:
        """构建申诉策略。

        Args:
            denial_notice: 拒付通知对象
            medical_evidence: 电子病历文本（可选）
            use_llm: 是否使用 LLM 分析
            use_history: 是否参考历史案例

        Returns:
            AppealStrategy 申诉策略对象
        """
        strategy_id = f"STR-{denial_notice.medical_record_id or 'NONE'}-{datetime.now().strftime('%Y%m%d%H%M%S')}"

        # 步骤 1: 规则匹配
        rule_matches = self._match_rules(denial_notice)

        # 步骤 2: LLM 深度分析（可选）
        llm_result = None
        if use_llm:
            llm_result = self._analyze_with_llm(denial_notice)

        # 步骤 3: 证据提取和匹配（如果有病历文本）
        evidence_chain = []
        evidence_gap = ""
        if medical_evidence:
            evidence_chain, evidence_gap = self._extract_and_match_evidence(
                denial_notice, medical_evidence
            )

        # 步骤 4: 策略要点生成
        strategy_points = self._generate_strategy_points(
            denial_notice, rule_matches, llm_result, evidence_chain
        )

        # 步骤 5: 历史案例检索（可选）
        similar_cases = []
        if use_history:
            similar_cases = self._retrieve_similar_cases(denial_notice, rule_matches)

        # 步骤 6: 综合评估
        success_prob, confidence, risk_level = self._evaluate_strategy(
            denial_notice, rule_matches, llm_result, similar_cases
        )

        # 构建策略对象
        strategy = AppealStrategy(
            strategy_id=strategy_id,
            denial_notice_id=denial_notice.medical_record_id or "UNKNOWN",
            denial_type=denial_notice.deny_reasons[0] if denial_notice.deny_reasons else "未知",
            denial_reason="\n".join(denial_notice.deny_reasons) if denial_notice.deny_reasons else "未知",
            denial_amount=denial_notice.deny_amount or 0.0,
            rule_match_results=rule_matches,
            llm_analysis=llm_result,
            evidence_chain=evidence_chain,
            evidence_gap_analysis=evidence_gap,
            strategy_points=strategy_points,
            argument_points=self._extract_argument_points(strategy_points),
            procedure_steps=self._extract_procedure_steps(denial_notice, rule_matches),
            similar_cases=similar_cases,
            success_probability=success_prob,
            confidence_score=confidence,
            risk_level=risk_level,
        )

        return strategy

    def _match_rules(self, notice: ClaimNotice) -> List[MatchResult]:
        """匹配拒付规则。

        Args:
            notice: 拒付通知对象

        Returns:
            匹配的规则结果列表
        """
        # 组合匹配文本
        match_text = notice.raw_text
        if notice.deny_reasons:
            match_text += "\n" + "\n".join(notice.deny_reasons)

        # 执行匹配
        matches = self.rule_matcher.match_text(match_text, min_score=30.0)
        return matches

    def _analyze_with_llm(self, notice: ClaimNotice) -> Optional[LLMAnalysisResult]:
        """使用 LLM 进行深度分析。

        Args:
            notice: 拒付通知对象

        Returns:
            LLM 分析结果
        """
        try:
            analyze_text = notice.raw_text
            if notice.deny_reasons:
                analyze_text += "\n拒付原因: " + "\n".join(notice.deny_reasons)

            return self.llm_analyzer.analyze_deny_notice(analyze_text, use_reasoning=True)
        except Exception as e:
            logger.error(f"LLM 分析失败: {e}")
            return None

    def _extract_and_match_evidence(
        self,
        notice: ClaimNotice,
        medical_text: str,
    ) -> tuple:
        """提取证据并匹配到拒付规则。

        Args:
            notice: 拒付通知对象
            medical_text: 电子病历文本

        Returns:
            (证据链列表, Gap分析文本) 元组
        """
        evidence_items = []
        gap_analysis = ""

        # 如果拒付原因是材料不全，提取缺失的材料
        denial_text = notice.raw_text + "\n" + "\n".join(notice.deny_reasons or [])

        # 检查是否提到材料不全
        if "材料不全" in denial_text or "缺项" in denial_text or "缺失" in denial_text:
            gap_analysis = "病历记录存在缺失，建议补充以下材料："
            missing_items = []

            # 从拒付原因中提取缺失项
            for reason in notice.deny_reasons or []:
                if "缺少" in reason or "缺" in reason:
                    # 提取"缺少"后面的内容
                    idx = reason.find("缺少")
                    if idx >= 0:
                        missing = reason[idx + 2:].strip().strip("、")
                        missing_items.append(missing)

            if missing_items:
                gap_analysis += "\n" + "\n".join([f"- {item}" for item in missing_items[:5]])
            else:
                gap_analysis += "\n- 完整的医疗记录"
                gap_analysis += "\n- 相关检查报告"
                gap_analysis += "\n- 知情同意书"
        else:
            gap_analysis = "病历记录较为完整，证据链基本充分。"

        return evidence_items, gap_analysis

    def _generate_strategy_points(
        self,
        notice: ClaimNotice,
        rule_matches: List[MatchResult],
        llm_result: Optional[LLMAnalysisResult],
        evidence_chain: List[Dict],
    ) -> List[StrategyPoint]:
        """生成策略要点。

        Args:
            notice: 拒付通知对象
            rule_matches: 规则匹配结果
            llm_result: LLM 分析结果
            evidence_chain: 证据链

        Returns:
            策略要点列表
        """
        points = []
        point_id = 0

        # 从 LLM 分析提取策略要点
        if llm_result and llm_result.appeal_suggestions:
            for i, suggestion in enumerate(llm_result.appeal_suggestions[:5]):
                point_id += 1
                points.append(StrategyPoint(
                    point_id=f"P{point_id:03d}",
                    point_type="argument",
                    title=f"策略要点 {point_id}: {suggestion[:30] if suggestion else '未知'}",
                    content=suggestion or "请结合具体情况补充细节",
                    relevance_score=80.0,
                    supporting_rules=[r.rule_id for r in rule_matches[:3]],
                    evidence_items=[],
                ))

        # 从规则匹配提取策略要点
        for match in rule_matches[:5]:
            point_id += 1
            points.append(StrategyPoint(
                point_id=f"P{point_id:03d}",
                point_type="evidence",
                title=f"针对 '{match.rule_name}' 的应对策略",
                content=f"规则匹配得分: {match.match_score:.1f}%\n"
                       f"匹配关键词: {', '.join(match.matched_keywords[:3])}\n"
                       f"相关证据: {', '.join(match.evidence_snippets[:2]) if match.evidence_snippets else '请补充相关证据'}",
                relevance_score=match.match_score,
                supporting_rules=[match.rule_id],
                evidence_items=[],
            ))

        # 生成程序步骤要点
        point_id += 1
        points.append(StrategyPoint(
            point_id=f"P{point_id:03d}",
            point_type="procedure",
            title="申诉程序步骤",
            content="1. 整理并补充缺失的医疗记录\n"
                   "2. 撰写申诉陈述书\n"
                   "3. 提交申诉申请及相关证明材料\n"
                   "4. 等待医保部门审核\n"
                   "5. 如需，参加听证会或补充材料",
            relevance_score=95.0,
            supporting_rules=[],
            evidence_items=[],
        ))

        # 根据拒付类型生成特定策略
        if notice.deny_reasons:
            point_id += 1
            denial_text = " ".join(notice.deny_reasons)
            if "编码" in denial_text:
                points.append(StrategyPoint(
                    point_id=f"P{point_id:03d}",
                    point_type="argument",
                    title="编码相关申诉要点",
                    content="1. 提供完整的手术记录证明编码准确性\n"
                           "2. 引用临床诊疗指南支持编码选择\n"
                           "3. 说明编码符合实际情况的合理性",
                    relevance_score=85.0,
                    supporting_rules=[],
                    evidence_items=[],
                ))

        # 按相关性排序
        points.sort(key=lambda x: x.relevance_score, reverse=True)
        return points[:10]  # 限制最多10个要点

    def _extract_argument_points(self, strategy_points: List[StrategyPoint]) -> List[str]:
        """从策略要点中提取 argument points。

        Args:
            strategy_points: 策略要点列表

        Returns:
            论证要点列表
        """
        arguments = []
        for point in strategy_points:
            if point.point_type in ["argument", "evidence"]:
                # 简化内容，提取主要观点
                content = point.content
                # 提取换行符分割的行
                lines = [line.strip() for line in content.split("\n") if line.strip() and not line.strip().startswith("匹配")]
                if lines:
                    arguments.extend(lines[:2])  # 每个要点提取最多2行
        return list(dict.fromkeys(arguments))[:5]  # 去重并限制数量

    def _extract_procedure_steps(
        self,
        notice: ClaimNotice,
        rule_matches: List[MatchResult],
    ) -> List[str]:
        """提取程序步骤。

        Args:
            notice: 拒付通知对象
            rule_matches: 规则匹配结果

        Returns:
            程序步骤列表
        """
        steps = [
            "整理拒付通知原始文件",
            "收集相关医疗记录和证据",
            "撰写申诉陈述书",
            "准备补充材料清单",
            "提交申诉申请",
        ]

        # 根据拒付类型定制步骤
        if rule_matches:
            denial_text = " ".join(notice.deny_reasons or [])
            if "材料不全" in denial_text or "缺项" in denial_text:
                steps.insert(2, "补充缺失的医疗记录")

        return steps

    def _retrieve_similar_cases(
        self,
        notice: ClaimNotice,
        rule_matches: List[MatchResult],
    ) -> List[RetrievalResult]:
        """检索相似成功案例。

        Args:
            notice: 拒付通知对象
            rule_matches: 规则匹配结果

        Returns:
            检索结果列表
        """
        # 获取拒付类型
        denial_type = notice.deny_reasons[0] if notice.deny_reasons else "未知"

        # 检索相似案例
        results = self.case_retriever.retrieve_similar_cases(
            denial_type=denial_type,
            denial_reason="\n".join(notice.deny_reasons or []),
            limit=5,
        )

        return results

    def _evaluate_strategy(
        self,
        notice: ClaimNotice,
        rule_matches: List[MatchResult],
        llm_result: Optional[LLMAnalysisResult],
        similar_cases: List[RetrievalResult],
    ) -> tuple:
        """综合评估策略。

        Args:
            notice: 拒付通知对象
            rule_matches: 规则匹配结果
            llm_result: LLM 分析结果
            similar_cases: 相似案例检索结果

        Returns:
            (成功概率, 置信度, 风险等级) 元组
        """
        # 基础分数
        base_score = 50.0

        # 规则匹配得分加成
        if rule_matches:
            avg_match_score = sum(r.match_score for r in rule_matches) / len(rule_matches)
            base_score += avg_match_score * 0.2

        # LLM 分析加成
        if llm_result and llm_result.confidence_score > 0:
            base_score += llm_result.confidence_score * 0.15

        # 历史案例成功率加成
        if similar_cases:
            successful_cases = sum(1 for r in similar_cases if r.case.appeal_result == "成功")
            if successful_cases > 0:
                success_rate = successful_cases / len(similar_cases)
                base_score += success_rate * 30

        # 限制在 0-100 之间
        success_probability = min(max(base_score, 0), 100)

        # 置信度评估
        confidence = min(base_score * 0.8, 95.0)

        # 风险等级判定
        if success_probability >= 70:
            risk_level = "低"
        elif success_probability >= 40:
            risk_level = "中"
        else:
            risk_level = "高"

        return success_probability, confidence, risk_level


# 全局默认实例
_default_strategy_builder: Optional[StrategyBuilder] = None


def get_strategy_builder(rules_dir: str = "") -> StrategyBuilder:
    """获取全局默认策略生成器。

    Args:
        rules_dir: 规则文件目录

    Returns:
        StrategyBuilder 实例
    """
    global _default_strategy_builder
    if _default_strategy_builder is None:
        _default_strategy_builder = StrategyBuilder(rules_dir=rules_dir)
    return _default_strategy_builder


def build_strategy(
    denial_notice: ClaimNotice,
    rules_dir: str = "",
    medical_evidence: Optional[str] = None,
) -> AppealStrategy:
    """便捷函数：构建申诉策略。

    Args:
        denial_notice: 拒付通知对象
        rules_dir: 规则文件目录
        medical_evidence: 电子病历文本（可选）

    Returns:
        AppealStrategy 申诉策略对象
    """
    builder = get_strategy_builder(rules_dir)
    return builder.build_strategy(denial_notice, medical_evidence)
