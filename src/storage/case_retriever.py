"""历史申诉案例检索 - 基于关键词和语义的案例检索。"""

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .case_store import AppealCase, CaseStore, get_case_store


@dataclass
class RetrievalResult:
    """检索结果数据模型。"""
    case: AppealCase  # 检索到的案例
    relevance_score: float  # 相关性评分 (0-100)
    match_reasons: List[str]  # 匹配原因
    keyword_matches: List[str]  # 匹配的关键词

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "case": self.case.to_dict(),
            "relevance_score": self.relevance_score,
            "match_reasons": self.match_reasons,
            "keyword_matches": self.keyword_matches,
        }


class CaseRetriever:
    """案例检索器 - 基于关键词和规则进行案例检索。"""

    # 拒付类型关键词映射
    DENIAL_TYPE_KEYWORDS = {
        "材料不全": ["材料不全", "资料不全", "缺项", "缺失", "缺少", "未提供", "不足"],
        "编码错误": ["编码错误", "编码不符", "编码不匹配", "编码超限", "编码不规范"],
        "超限用药": ["超限用药", "超剂量", "超范围", "超适应症", "超频次"],
        "重复检查": ["重复检查", "重复检验", "重复项目", "重复收费", "重复检验查"],
        "非适应症": ["非适应症", "适应症不符", "适应症不明确", "适应症缺失", "无适应症"],
        "超标准": ["超标准", "超限额", "超范围", "超额度", "超比例"],
        "非医保项目": ["非医保", "自费", "非报销", "不在目录", "目录外"],
        "资料问题": ["资料问题", "清真寺", "假材料", "伪造", "篡改"],
        "其他": ["其他", "其他原因", "其他问题"],
    }

    # 证据关键词
    EVIDENCE_KEYWORDS = [
        # 诊断相关
        "诊断", "诊断明确", "诊断依据", "诊断结论", "鉴别诊断",
        # 治疗相关
        "治疗", "手术", "手术记录", "治疗记录", "手术经过", "手术指征",
        # 术前相关
        "术前", "术前检查", "术前评估", "术前讨论", "术前准备",
        # 麻醉相关
        "麻醉", "麻醉记录", "麻醉同意书", "麻醉评估",
        # 术后相关
        "术后", "术后记录", "术后观察", "术后护理",
        # 病历相关
        "病历", "入院记录", "病程记录", " discharged", "出院记录", "出院小结",
        # 知情同意
        "知情", "同意", "签字", "告知", "签名", "患者签字",
        # 检查相关
        "检查", "检验", "检查报告", "检验报告", "影像", "化验", "实验室",
        # 医嘱相关
        "医嘱", "处方", "用药", "药物", "剂量", "用法",
        # 护理相关
        "护理", "护理记录", "生命体征", "体温", "血压", "心率",
        # 讨论记录
        "讨论", "病例讨论", "多学科", "MDT",
        # 手术相关
        "手术者", "主刀", "助手", "手术同意书", "手术知情",
    ]

    def __init__(self, store: Optional[CaseStore] = None):
        """初始化检索器。

        Args:
            store: CaseStore 实例
        """
        self.store = store or get_case_store()
        self._last_results: List[RetrievalResult] = []

    def retrieve_by_denial_type(self, denial_type: str, limit: int = 10) -> List[RetrievalResult]:
        """根据拒付类型检索案例。

        Args:
            denial_type: 拒付类型
            limit: 返回数量限制

        Returns:
            RetrievalResult 列表
        """
        # 获取匹配的关键词
        matched_keywords = self._find_denial_type_keywords(denial_type)

        # 获取该类型的案例
        cases = self.store.list_cases(denial_type=denial_type, limit=limit)

        # 计算相关性得分
        results = []
        for case in cases:
            score = self._calculate_denial_type_score(case, denial_type, matched_keywords)
            match_reasons = self._get_match_reasons(case, denial_type, "type")
            keyword_matches = matched_keywords if matched_keywords else [denial_type]

            results.append(RetrievalResult(
                case=case,
                relevance_score=score,
                match_reasons=match_reasons,
                keyword_matches=keyword_matches,
            ))

        # 按相关性排序
        results.sort(key=lambda x: x.relevance_score, reverse=True)
        self._last_results = results
        return results

    def retrieve_by_keywords(
        self,
        keywords: List[str],
        limit: int = 10,
        min_relevance: float = 0.0
    ) -> List[RetrievalResult]:
        """根据关键词检索案例。

        Args:
            keywords: 关键词列表
            limit: 返回数量限制
            min_relevance: 最低相关性阈值

        Returns:
            RetrievalResult 列表
        """
        # 获取所有案例
        all_cases = self.store.list_cases(limit=1000)

        # 计算每个案例的相关性得分
        results = []
        for case in all_cases:
            score, match_reasons, keyword_matches = self._calculate_keyword_score(
                case, keywords
            )

            if score >= min_relevance:
                results.append(RetrievalResult(
                    case=case,
                    relevance_score=score,
                    match_reasons=match_reasons,
                    keyword_matches=keyword_matches,
                ))

        # 按相关性排序
        results.sort(key=lambda x: x.relevance_score, reverse=True)
        results = results[:limit]
        self._last_results = results
        return results

    def retrieve_by_denial_reason(
        self,
        denial_reason: str,
        limit: int = 10
    ) -> List[RetrievalResult]:
        """根据拒付原因检索相似案例。

        Args:
            denial_reason: 拒付原因描述
            limit: 返回数量限制

        Returns:
            RetrievalResult 列表
        """
        # 提取拒付原因中的关键词
        extracted_keywords = self._extract_keywords_from_text(denial_reason)

        # 如果没有提取到足够关键词，添加常见拒付相关词
        if len(extracted_keywords) < 3:
            extracted_keywords.extend([
                "材料", "证据", "记录", "病历", "诊断", "手术", "检查", "费用"
            ])

        return self.retrieve_by_keywords(extracted_keywords, limit)

    def retrieve_by_evidence_requirements(
        self,
        required_evidence: List[str],
        limit: int = 10
    ) -> List[RetrievalResult]:
        """根据证据要求检索案例。

        Args:
            required_evidence: 所需证据列表
            limit: 返回数量限制

        Returns:
            RetrievalResult 列表
        """
        all_cases = self.store.list_cases(limit=1000)
        results = []

        for case in all_cases:
            score, match_reasons, keyword_matches = self._calculate_evidence_score(
                case, required_evidence
            )

            if score > 0:
                results.append(RetrievalResult(
                    case=case,
                    relevance_score=score,
                    match_reasons=match_reasons,
                    keyword_matches=keyword_matches,
                ))

        results.sort(key=lambda x: x.relevance_score, reverse=True)
        results = results[:limit]
        self._last_results = results
        return results

    def retrieve_by_success_pattern(
        self,
        denial_type: str,
        evidence_keywords: List[str],
        limit: int = 10
    ) -> List[RetrievalResult]:
        """根据成功模式检索案例。

        Args:
            denial_type: 拒付类型
            evidence_keywords: 证据关键词
            limit: 返回数量限制

        Returns:
            RetrievalResult 列表
        """
        # 先按拒付类型筛选
        cases = self.store.list_cases(denial_type=denial_type, appeal_result="成功", limit=100)

        # 按证据关键词评分
        results = []
        for case in cases:
            score, match_reasons, keyword_matches = self._calculate_evidence_score(
                case, evidence_keywords
            )

            # 成功案例的基础分更高
            base_score = 70.0  # 成功案例的基础分
            score = min(base_score + score, 100.0)

            if score > 0:
                results.append(RetrievalResult(
                    case=case,
                    relevance_score=score,
                    match_reasons=match_reasons,
                    keyword_matches=keyword_matches,
                ))

        results.sort(key=lambda x: x.relevance_score, reverse=True)
        results = results[:limit]
        self._last_results = results
        return results

    def retrieve_similar_cases(
        self,
        denial_type: str,
        denial_reason: str,
        limit: int = 10
    ) -> List[RetrievalResult]:
        """综合检索相似案例。

        Args:
            denial_type: 拒付类型
            denial_reason: 拒付原因
            limit: 返回数量限制

        Returns:
            RetrievalResult 列表
        """
        type_results = self.retrieve_by_denial_type(denial_type, limit=limit * 2)
        reason_results = self.retrieve_by_denial_reason(denial_reason, limit=limit * 2)

        # 合并结果，去重并加权
        combined = {}
        for result in type_results:
            case_id = result.case.case_id
            combined[case_id] = {
                "case": result.case,
                "type_score": result.relevance_score,
                "reason_score": 0,
            }

        for result in reason_results:
            case_id = result.case.case_id
            if case_id in combined:
                combined[case_id]["reason_score"] = result.relevance_score
            else:
                combined[case_id] = {
                    "case": result.case,
                    "type_score": 0,
                    "reason_score": result.relevance_score,
                }

        # 计算综合得分
        results = []
        for case_id, data in combined.items():
            # 综合得分：类型匹配 * 0.6 + 原因匹配 * 0.4
            综合_score = data["type_score"] * 0.6 + data["reason_score"] * 0.4

            # 合并匹配原因
            match_reasons = []
            keyword_matches = []
            if data["type_score"] > 0:
                match_reasons.append("拒付类型匹配")
                keyword_matches.append(denial_type)
            if data["reason_score"] > 0:
                match_reasons.append("拒付原因匹配")
                keyword_matches.extend(self._extract_keywords_from_text(denial_reason))

            results.append(RetrievalResult(
                case=data["case"],
                relevance_score=综合_score,
                match_reasons=match_reasons,
                keyword_matches=keyword_matches,
            ))

        results.sort(key=lambda x: x.relevance_score, reverse=True)
        results = results[:limit]
        self._last_results = results
        return results

    def get_last_results(self) -> List[RetrievalResult]:
        """获取上一次检索结果。

        Returns:
            RetrievalResult 列表
        """
        return self._last_results

    def _find_denial_type_keywords(self, denial_type: str) -> List[str]:
        """查找拒付类型的关键词。

        Args:
            denial_type: 拒付类型

        Returns:
            关键词列表
        """
        for key, keywords in self.DENIAL_TYPE_KEYWORDS.items():
            if denial_type in key or key in denial_type:
                return keywords
        return []

    def _calculate_denial_type_score(
        self,
        case: AppealCase,
        denial_type: str,
        type_keywords: List[str]
    ) -> float:
        """计算拒付类型匹配得分。

        Args:
            case: 案例
            denial_type: 拒付类型
            type_keywords: 类型关键词

        Returns:
            相关性得分 (0-100)
        """
        # 直接匹配类型
        if case.denial_type == denial_type:
            return 90.0

        # 部分匹配类型
        if case.denial_type in denial_type or denial_type in case.denial_type:
            return 70.0

        # 检查类型关键词
        match_count = 0
        for keyword in type_keywords:
            if keyword in case.denial_reason or keyword in case.argument_summary:
                match_count += 1

        if match_count > 0:
            return 50.0 + match_count * 10

        return 30.0

    def _calculate_keyword_score(
        self,
        case: AppealCase,
        keywords: List[str]
    ) -> tuple:
        """计算关键词匹配得分。

        Args:
            case: 案例
            keywords: 关键词列表

        Returns:
            (得分, 匹配原因, 匹配关键词) 元组
        """
        total_score = 0.0
        match_reasons = []
        keyword_matches = []

        for keyword in keywords:
            # 检查拒付原因
            if keyword in case.denial_reason:
                total_score += 15
                match_reasons.append(f"拒付原因中包含'{keyword}'")
                keyword_matches.append(keyword)

            # 检查论证摘要
            if keyword in case.argument_summary:
                total_score += 20
                if f"论证摘要中包含'{keyword}'" not in match_reasons:
                    match_reasons.append(f"论证摘要中包含'{keyword}'")
                if keyword not in keyword_matches:
                    keyword_matches.append(keyword)

            # 检查证据
            for evidence in case.evidence_provided:
                if keyword in evidence:
                    total_score += 10
                    if f"证据中提到'{keyword}'" not in match_reasons:
                        match_reasons.append(f"证据中提到'{keyword}'")
                    if keyword not in keyword_matches:
                        keyword_matches.append(keyword)

        # 限制最高得分
        total_score = min(total_score, 100.0)

        return total_score, match_reasons, keyword_matches

    def _calculate_evidence_score(
        self,
        case: AppealCase,
        required_evidence: List[str]
    ) -> tuple:
        """计算证据匹配得分。

        Args:
            case: 案例
            required_evidence: 所需证据列表

        Returns:
            (得分, 匹配原因, 匹配关键词) 元组
        """
        total_score = 0.0
        match_reasons = []
        keyword_matches = []

        for required in required_evidence:
            # 检查证据提供列表
            for evidence in case.evidence_provided:
                if required in evidence or evidence in required:
                    total_score += 20
                    match_reasons.append(f"提供相似证据: {evidence}")
                    if required not in keyword_matches:
                        keyword_matches.append(required)
                    break

            # 检查论证摘要
            if required in case.argument_summary:
                total_score += 10
                if f"论证中提及'{required}'" not in match_reasons:
                    match_reasons.append(f"论证中提及'{required}'")

        # 基础分：有证据即给分
        if case.evidence_provided:
            total_score += 30.0
            if "案例包含证据材料" not in match_reasons:
                match_reasons.insert(0, "案例包含证据材料")

        # 成功案例加分
        if case.appeal_result == "成功":
            total_score += 20.0
            if "历史申诉成功案例" not in match_reasons:
                match_reasons.insert(0, "历史申诉成功案例")

        total_score = min(total_score, 100.0)

        return total_score, match_reasons, keyword_matches

    def _extract_keywords_from_text(self, text: str, min_length: int = 2) -> List[str]:
        """从文本中提取关键词。

        Args:
            text: 输入文本
            min_length: 关键词最小长度

        Returns:
            关键词列表
        """
        keywords = []

        # 定义中文停用词
        stop_words = {
            "的", "了", "在", "是", "和", "与", "及", "或", "就", "都",
            "而", "及", "被", "对", "于", "把", "到", "之", "中", "为",
            "个", "上", "下", "左", "右", "前", "后", "高", "低", "长",
            "短", "大", "小", "多", "少", "同", "异", "各", "每", "些",
            "本", "此", "彼", "哪", "如果", "就", "都", "因", "由", "只",
            "才", "能", "须", "欲", "若", "如", "倘", "设" "rompt", "while",
            "and", "or", "but", "if", "then", "else", "for", "with", "in",
            "on", "at", "to", "from", "by", "about", "into", "through",
        }

        # 按中文词语切分（简单方法：按汉字连续序列）
        # 匹配中文词语
        chinese_pattern = r'[\u4e00-\u9fa5]{2,}'
        matches = re.findall(chinese_pattern, text)

        for match in matches:
            # 跳过停用词和过短的词
            if len(match) >= min_length and match not in stop_words:
                keywords.append(match)

        # 去重
        unique_keywords = list(dict.fromkeys(keywords))

        return unique_keywords[:20]  # 返回前20个

    def _get_match_reasons(
        self,
        case: AppealCase,
        denial_type: str,
        match_type: str
    ) -> List[str]:
        """获取匹配原因列表。

        Args:
            case: 案例
            denial_type: 拒付类型
            match_type: 匹配类型

        Returns:
            匹配原因列表
        """
        reasons = []

        if match_type == "type":
            if case.denial_type == denial_type:
                reasons.append("完全匹配的拒付类型")
            else:
                reasons.append("相似的拒付类型")

        # 成功案例
        if case.appeal_result == "成功":
            reasons.append("申诉成功案例")

        # 证据充分性
        if len(case.evidence_provided) >= 3:
            reasons.append("证据链较为完整")

        # 成功率高（基于历史数据）
        if case.denial_type == denial_type:
            reasons.append("同类案例申诉成功率较高")

        return reasons

    def get_case_analyzer(self, case: AppealCase):
        """获取案例分析器。

        Args:
            case: AppealCase 对象

        Returns:
            CaseAnalyzer 实例
        """
        return CaseAnalyzer(case)


class CaseAnalyzer:
    """案例分析器 - 对单个案例进行详细分析。"""

    def __init__(self, case: AppealCase):
        """初始化分析器。

        Args:
            case: AppealCase 对象
        """
        self.case = case
        self._analysis_cache: Dict[str, Any] = {}

    def analyze_suitability(self, denial_type: str, denial_reason: str) -> Dict[str, Any]:
        """分析案例对当前拒付的适用性。

        Args:
            denial_type: 当前拒付类型
            denial_reason: 当前拒付原因

        Returns:
            适用性分析结果
        """
        if denial_type in self._analysis_cache:
            return self._analysis_cache[denial_type]

        analysis = {
            "suitability_score": 0.0,
            "suitability_level": "未知",
            "similarities": [],
            "differences": [],
            "recommendation": "",
            "confidence": 0.0,
        }

        # 类型匹配
        type_score = 0.0
        if self.case.denial_type == denial_type:
            type_score = 100.0
            analysis["similarities"].append("拒付类型完全相同")
        elif self.case.denial_type in denial_type or denial_type in self.case.denial_type:
            type_score = 70.0
            analysis["similarities"].append("拒付类型相似")

        # 原因匹配
        reason_score = 0.0
        common_keywords = self._find_common_keywords(
            self.case.denial_reason, denial_reason
        )
        if common_keywords:
            reason_score = min(len(common_keywords) * 20, 100.0)
            analysis["similarities"].append(f"拒付原因关键词匹配: {', '.join(common_keywords)}")

        # 申诉步骤相似性
        step_score = self._compare_appeal_steps(denial_reason)
        if step_score > 0:
            analysis["similarities"].append("申诉步骤具有参考价值")

        # 综合评分
        总_score = type_score * 0.4 + reason_score * 0.3 + step_score * 0.3
        analysis["suitability_score"] = min(总_score, 100.0)

        # 适用性等级
        if analysis["suitability_score"] >= 80:
            analysis["suitability_level"] = "高度适用"
            analysis["confidence"] = 0.9
            analysis["recommendation"] = "此案例与当前情况高度相似，可作为主要参考。"
        elif analysis["suitability_score"] >= 60:
            analysis["suitability_level"] = "中度适用"
            analysis["confidence"] = 0.7
            analysis["recommendation"] = "此案例有一定参考价值，建议结合具体情况调整。"
        elif analysis["suitability_score"] >= 40:
            analysis["suitability_level"] = "低度适用"
            analysis["confidence"] = 0.5
            analysis["recommendation"] = "此案例参考价值有限，仅作辅助参考。"
        else:
            analysis["suitability_level"] = "不适用"
            analysis["confidence"] = 0.3
            analysis["recommendation"] = "此案例与当前情况差异较大，建议寻找更相似的案例。"

        # 记录差异
        if self.case.denial_type != denial_type:
            analysis["differences"].append(
                f"拒付类型不同: 案例为'{self.case.denial_type}'，当前为'{denial_type}'"
            )

        self._analysis_cache[denial_type] = analysis
        return analysis

    def _find_common_keywords(self, text1: str, text2: str, min_length: int = 2) -> List[str]:
        """ finding common keywords between two texts.

        Args:
            text1: 文本1
            text2: 文本2
            min_length: 关键词最小长度

        Returns:
            共同关键词列表
        """
        keywords1 = set(self._extract_keywords(text1, min_length))
        keywords2 = set(self._extract_keywords(text2, min_length))

        return list(keywords1 & keywords2)

    def _extract_keywords(self, text: str, min_length: int = 2) -> List[str]:
        """提取文本中的关键词。

        Args:
            text: 输入文本
            min_length: 关键词最小长度

        Returns:
            关键词列表
        """
        # 简单中文分词
        pattern = r'[\u4e00-\u9fa5]{2,}'
        matches = re.findall(pattern, text)
        return [m for m in matches if len(m) >= min_length]

    def _compare_appeal_steps(self, denial_reason: str) -> float:
        """比较申诉步骤相似性。

        Args:
            denial_reason: 当前拒付原因

        Returns:
            相似性得分 (0-100)
        """
        if not self.case.appeal_steps:
            return 0.0

        score = 30.0  # 基础分

        # 检查是否有申诉步骤
        if self.case.appeal_steps:
            score += 20.0

        # 检查步骤是否包含常见关键步骤
        key_steps = ["补充材料", "提供证明", "提交申诉", "沟通协调", "重新审核"]
        for step in self.case.appeal_steps:
            for key_step in key_steps:
                if key_step in step:
                    score += 10.0
                    break

        return min(score, 100.0)

    def extract_success_factors(self) -> Dict[str, Any]:
        """提取案例成功因素。

        Returns:
            成功因素字典
        """
        factors = {
            "evidence_factors": [],
            "argument_factors": [],
            "procedural_factors": [],
            "overall_assessment": "",
        }

        # 证据相关因素
        if len(self.case.evidence_provided) >= 3:
            factors["evidence_factors"].append("证据链完整")
        if "手术记录" in str(self.case.evidence_provided):
            factors["evidence_factors"].append("有完整的手术记录")
        if "知情同意" in str(self.case.evidence_provided):
            factors["evidence_factors"].append("知情同意书齐全")

        # 论证相关因素
        if "医保目录" in self.case.argument_summary:
            factors["argument_factors"].append("引用医保目录规定")
        if "临床规范" in self.case.argument_summary:
            factors["argument_factors"].append("强调临床规范性")
        if "必要性" in self.case.argument_summary:
            factors["argument_factors"].append("强调服务必要性")

        # 程序相关因素
        if self.case.appeal_steps:
            factors["procedural_factors"].append("申诉程序完整")
        if len(self.case.appeal_steps) >= 3:
            factors["procedural_factors"].append("申诉步骤详细")

        # 综合评估
        success_score = 0.0
        success_score += len(factors["evidence_factors"]) * 20
        success_score += len(factors["argument_factors"]) * 15
        success_score += len(factors["procedural_factors"]) * 10
        success_score = min(success_score, 100.0)

        if success_score >= 80:
            factors["overall_assessment"] = "案例成功因素突出，具有很强的参考价值。"
        elif success_score >= 60:
            factors["overall_assessment"] = "案例成功因素较为明显，具有较好的参考价值。"
        elif success_score >= 40:
            factors["overall_assessment"] = "案例有一定参考价值，但需结合具体情况。"
        else:
            factors["overall_assessment"] = "案例成功因素不明显，参考价值有限。"

        return factors

    def get_appeal_strategy(self) -> Dict[str, Any]:
        """获取申诉策略建议。

        Returns:
            申诉策略字典
        """
        strategy = {
            "evidence_collection": [],
            "argument_points": [],
            "procedure_steps": [],
            "risk_warning": [],
        }

        # 证据收集建议
        if "手术记录" not in str(self.case.evidence_provided):
            strategy["evidence_collection"].append("建议补充手术记录")
        if "知情同意" not in str(self.case.evidence_provided):
            strategy["evidence_collection"].append("建议完善知情同意书")

        # 论证要点
        if self.case.argument_summary:
            strategy["argument_points"].append(self.case.argument_summary)

        # 程序步骤
        if self.case.appeal_steps:
            strategy["procedure_steps"] = self.case.appeal_steps.copy()

        # 风险提示
        if self.case.denial_amount > 10000:
            strategy["risk_warning"].append("涉及金额较大，建议聘请专业律师")
        if self.case.appeal_result == "失败":
            strategy["risk_warning"].append("此类拒付历史申诉失败率较高，需准备充分证据")

        return strategy


# 全局默认检索器实例
_default_retriever: Optional[CaseRetriever] = None


def get_case_retriever(store: Optional[CaseStore] = None) -> CaseRetriever:
    """获取全局默认案例检索器。

    Args:
        store: CaseStore 实例

    Returns:
        CaseRetriever 实例
    """
    global _default_retriever
    if _default_retriever is None:
        _default_retriever = CaseRetriever(store=store)
    return _default_retriever


def retrieve_similar_cases(
    denial_type: str,
    denial_reason: str,
    store: Optional[CaseStore] = None,
    limit: int = 10
) -> List[RetrievalResult]:
    """便捷函数：检索相似案例。

    Args:
        denial_type: 拒付类型
        denial_reason: 拒付原因
        store: CaseStore 实例
        limit: 返回数量限制

    Returns:
        RetrievalResult 列表
    """
    retriever = get_case_retriever(store=store)
    return retriever.retrieve_similar_cases(denial_type, denial_reason, limit)
