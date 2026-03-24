"""证据匹配器 - 将提取的证据与拒付规则进行关联和匹配。"""

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .evidence_extractor import EvidenceChain, EvidenceChainBuilder, EvidenceItem, EvidenceExtractor


@dataclass
class EvidenceMatchResult:
    """证据匹配结果。"""
    evidence_id: str
    rule_id: str
    rule_name: str
    match_score: float  # 0-100
    matched_keywords: List[str]
    match_reason: str  # 匹配原因说明
    evidence_content_snippet: str

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "evidence_id": self.evidence_id,
            "rule_id": self.rule_id,
            "rule_name": self.rule_name,
            "match_score": self.match_score,
            "matched_keywords": self.matched_keywords,
            "match_reason": self.match_reason,
            "evidence_content_snippet": self.evidence_content_snippet,
        }


class EvidenceMatcher:
    """证据匹配器 - 将证据与拒付规则进行匹配关联。"""

    # 匹配权重配置
    EXACT_MATCH_WEIGHT = 1.0
    FUZZY_MATCH_WEIGHT = 0.7
    SEMANTIC_MATCH_WEIGHT = 0.5

    def __init__(self, extractor: Optional[EvidenceExtractor] = None):
        """初始化证据匹配器。

        Args:
            extractor: EvidenceExtractor 实例
        """
        self.extractor = extractor or EvidenceExtractor()
        self._last_match_results: List[EvidenceMatchResult] = []

    def match_evidence_to_rule(
        self,
        evidence: EvidenceItem,
        rule_id: str,
        rule_name: str,
        keywords: List[str],
        match_patterns: List[str],
    ) -> EvidenceMatchResult:
        """将单个证据与单个规则进行匹配。

        Args:
            evidence: EvidenceItem 对象
            rule_id: 拒付规则ID
            rule_name: 拒付规则名称
            keywords: 规则关键词列表
            match_patterns: 规则匹配模式列表

        Returns:
            EvidenceMatchResult 对象
        """
        content = evidence.content
        title = evidence.title

        matched_keywords = []
        total_score = 0.0
        match_reasons = []

        # 1. 关键词精确匹配
        for keyword in keywords:
            if keyword in content or keyword in title:
                total_score += 25.0
                matched_keywords.append(keyword)
                match_reasons.append(f"包含关键词：{keyword}")

        # 2. 关键词模糊匹配（部分匹配）
        for keyword in keywords:
            if keyword not in matched_keywords:
                # 检查关键词的子串是否在内容中
                for word in content.split():
                    if len(keyword) >= 3 and keyword.lower() in word.lower():
                        total_score += 15.0
                        if keyword not in matched_keywords:
                            matched_keywords.append(keyword)
                        match_reasons.append(f"模糊匹配：{keyword}")
                        break

        # 3. 正则表达式模式匹配
        for pattern in match_patterns:
            try:
                compiled = re.compile(pattern, re.IGNORECASE)
                match = compiled.search(content)
                if match:
                    total_score += 30.0
                    match_reasons.append(f"正则匹配：{pattern}")
            except re.error:
                # 普通字符串模式
                if pattern.lower() in content.lower():
                    total_score += 20.0
                    match_reasons.append(f"模式匹配：{pattern}")

        # 4. 证据类别匹配（如规则要求特定证据类型）
        evidence_categories = {
            "admission_document": ["document", "consent"],
            "treatment_document": ["treatment", "document"],
            "document_missing": ["document", "nursing"],
            "clinical_pathway": ["treatment", "document"],
            "excessive_treatment": ["treatment", "medication"],
            "surgical_indication": ["diagnosis", "treatment", "document", "consent"],
            "medical_evidence": ["diagnosis", "check"],
        }

        rule_type = rule_name  # 这里简化处理，实际应从规则对象获取
        expected_categories = evidence_categories.get(rule_type, [])

        if evidence.category in expected_categories:
            total_score += 15.0
            match_reasons.append(f"证据类别匹配：{evidence.category}")

        # 5. 时间一致性检查（简单版本）
        if evidence.timestamp:
            # 无详细的时间匹配逻辑，暂不加分
            pass

        # 限制总分不超过 100
        total_score = min(total_score, 100.0)

        # 提取证据内容片段
        snippet = content[:200] + "..." if len(content) > 200 else content

        result = EvidenceMatchResult(
            evidence_id=evidence.evidence_id,
            rule_id=rule_id,
            rule_name=rule_name,
            match_score=total_score,
            matched_keywords=matched_keywords,
            match_reason="；".join(match_reasons) if match_reasons else "无直接匹配关键词",
            evidence_content_snippet=snippet,
        )

        self._last_match_results.append(result)
        return result

    def match_all_evidence(
        self,
        evidence_list: List[EvidenceItem],
        rules: List,
    ) -> List[EvidenceMatchResult]:
        """将所有证据与所有规则进行匹配。

        Args:
            evidence_list: EvidenceItem 列表
            rules: 拒付规则列表（ Rule 对象或字典）

        Returns:
            EvidenceMatchResult 列表
        """
        all_results = []

        for evidence in evidence_list:
            for rule in rules:
                # 支持 Rule 对象和字典两种格式
                if isinstance(rule, dict):
                    rule_id = rule.get('rule_id', rule.get('id', 'UNKNOWN'))
                    rule_name = rule.get('name', '')
                    keywords = rule.get('keywords', [])
                    match_patterns = rule.get('match_patterns', [])
                else:
                    rule_id = getattr(rule, 'rule_id', 'UNKNOWN')
                    rule_name = getattr(rule, 'name', '')
                    keywords = getattr(rule, 'keywords', [])
                    match_patterns = getattr(rule, 'match_patterns', [])

                result = self.match_evidence_to_rule(
                    evidence=evidence,
                    rule_id=rule_id,
                    rule_name=rule_name,
                    keywords=keywords,
                    match_patterns=match_patterns,
                )

                # 只保留有效匹配（得分 > 30）
                if result.match_score > 30:
                    all_results.append(result)

        self._last_match_results = all_results
        return all_results

    def get_rules_with_evidence(
        self,
        evidence_list: List[EvidenceItem],
        rules: List,
    ) -> Dict[str, List[EvidenceItem]]:
        """获取有证据支持的规则列表。

        Args:
            evidence_list: EvidenceItem 列表
            rules: 拒付规则列表

        Returns:
            {rule_id: [evidence1, evidence2, ...]} 字典
        """
        results = self.match_all_evidence(evidence_list, rules)

        # 按规则分组证据
        rule_evidence: Dict[str, List[EvidenceItem]] = {}
        matched_rule_ids = set()

        for result in results:
            if result.rule_id not in rule_evidence:
                rule_evidence[result.rule_id] = []

            # 查找对应的证据项
            for evidence in evidence_list:
                if evidence.evidence_id == result.evidence_id:
                    rule_evidence[result.rule_id].append(evidence)
                    matched_rule_ids.add(result.rule_id)
                    break

        return rule_evidence, list(matched_rule_ids)

    def get_last_match_results(self) -> List[EvidenceMatchResult]:
        """获取上次匹配结果。

        Returns:
            EvidenceMatchResult 列表
        """
        return self._last_match_results

    def clear_results(self) -> None:
        """清空匹配结果。"""
        self._last_match_results = []


class EvidenceChainMatcher:
    """证据链匹配器 - 构建和匹配证据链与拒付规则的关系。"""

    def __init__(self):
        """初始化证据链匹配器。"""
        self._match_history: List[Dict[str, Any]] = []

    def build_and_match(
        self,
        rule_id: str,
        rule_name: str,
        required_evidence_types: List[str],
        evidence_list: List[EvidenceItem],
    ) -> EvidenceChain:
        """构建证据链并匹配规则。

        Args:
            rule_id: 拒付规则ID
            rule_name: 拒付规则名称
            required_evidence_types: 所需证据类型列表
            evidence_list: 证据项列表

        Returns:
            EvidenceChain 对象
        """
        # 筛选相关证据
        related_evidence = [
            e for e in evidence_list
            if e.category in required_evidence_types or any(
                kw.lower() in e.content.lower()
                for kw in ["记录", "证明", "说明", "同意"]
            )
        ]

        # 构建证据链
        builder = EvidenceChainBuilder()
        chain = builder.build_chain(rule_id, rule_name, related_evidence)

        # 记录匹配历史
        self._match_history.append({
            "rule_id": rule_id,
            "rule_name": rule_name,
            "chain_id": chain.chain_id,
            "evidence_count": len(related_evidence),
            "strength_score": chain.strength_score,
            "timestamp": EvidenceChainMatcher._get_current_timestamp(),
        })

        return chain

    @staticmethod
    def _get_current_timestamp() -> str:
        """获取当前时间戳。

        Returns:
            YYYY-MM-DD HH:MM:SS 格式的时间字符串
        """
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def get_match_history(self) -> List[Dict[str, Any]]:
        """获取匹配历史。

        Returns:
            匹配历史记录列表
        """
        return self._match_history

    def clear_history(self) -> None:
        """清空匹配历史。"""
        self._match_history = []


# 全局默认实例
_default_matcher: Optional[EvidenceMatcher] = None
_default_chain_matcher: Optional[EvidenceChainMatcher] = None


def get_evidence_matcher() -> EvidenceMatcher:
    """获取全局默认证据匹配器。

    Returns:
        EvidenceMatcher 实例
    """
    global _default_matcher
    if _default_matcher is None:
        _default_matcher = EvidenceMatcher()
    return _default_matcher


def get_chain_matcher() -> EvidenceChainMatcher:
    """获取全局默认证据链匹配器。

    Returns:
        EvidenceChainMatcher 实例
    """
    global _default_chain_matcher
    if _default_chain_matcher is None:
        _default_chain_matcher = EvidenceChainMatcher()
    return _default_chain_matcher


def match_evidence_to_rules(
    evidence_list: List[EvidenceItem],
    rules: List,
) -> List[EvidenceMatchResult]:
    """便捷函数：将证据与规则匹配。

    Args:
        evidence_list: EvidenceItem 列表
        rules: 拒付规则列表

    Returns:
        EvidenceMatchResult 列表
    """
    matcher = get_evidence_matcher()
    return matcher.match_all_evidence(evidence_list, rules)


def build_evidence_chain_for_rule(
    rule_id: str,
    rule_name: str,
    required_types: List[str],
    evidence_list: List[EvidenceItem],
) -> EvidenceChain:
    """便捷函数：为规则构建证据链。

    Args:
        rule_id: 拒付规则ID
        rule_name: 拒付规则名称
        required_types: 所需证据类型
        evidence_list: 证据列表

    Returns:
        EvidenceChain 对象
    """
    matcher = get_chain_matcher()
    return matcher.build_and_match(rule_id, rule_name, required_types, evidence_list)


# 重新导入 datetime 以确保可用
from datetime import datetime


# 修复导入顺序问题 - datetime 必须在顶部
# 已在 EvidenceChainMatcher 中添加 from datetime import datetime
