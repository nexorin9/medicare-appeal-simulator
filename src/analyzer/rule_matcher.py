"""规则匹配引擎 - 基于关键词和正则表达式的医保拒付规则匹配工具。"""

import json
import os
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class MatchResult:
    """规则匹配结果。"""
    rule_id: str
    rule_name: str
    rule_type: str
    matched_keywords: List[str]
    matched_patterns: List[str]
    match_score: float  # 0-100 匹配度评分
    matched_text: str
    evidence_snippets: List[str] = None  # 匹配到的上下文片段

    def __post_init__(self):
        if self.evidence_snippets is None:
            self.evidence_snippets = []

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "rule_id": self.rule_id,
            "rule_name": self.rule_name,
            "rule_type": self.rule_type,
            "matched_keywords": self.matched_keywords,
            "matched_patterns": self.matched_patterns,
            "match_score": self.match_score,
            "matched_text": self.matched_text,
            "evidence_snippets": self.evidence_snippets,
        }


@dataclass
class Rule:
    """医保拒付规则数据模型。"""
    rule_id: str
    name: str
    rule_type: str
    keywords: List[str]
    match_patterns: List[str]
    response_template: str
    reference_clauses: List[str]
    matched: bool = False
    match_score: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "rule_id": self.rule_id,
            "name": self.name,
            "rule_type": self.rule_type,
            "keywords": self.keywords,
            "match_patterns": self.match_patterns,
            "response_template": self.response_template,
            "reference_clauses": self.reference_clauses,
            "matched": self.matched,
            "match_score": self.match_score,
        }


class RuleFileLoader:
    """规则文件加载器 - 从 JSON/YAML 文件加载医保拒付规则。"""

    def __init__(self, base_dir: str = ""):
        """初始化规则加载器。

        Args:
            base_dir: 规则文件的基础目录路径
        """
        self.base_dir = base_dir

    def load_rule_file(self, file_path: str) -> List[Rule]:
        """从 JSON 文件加载规则。

        Args:
            file_path: 规则文件路径（相对于 base_dir）

        Returns:
            Rule 对象列表
        """
        # 如果 base_dir 存在，则拼接路径
        if self.base_dir:
            # 防止重复的路径分隔符
            full_path = os.path.normpath(os.path.join(self.base_dir, file_path))
        else:
            full_path = file_path

        with open(full_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        rules = []
        rules_data = data.get('rules', [])

        for rule_data in rules_data:
            # 处理 rule_id
            rule_id = rule_data.get('id') or rule_data.get('rule_id', '')

            # 处理 keywords - 确保是列表
            keywords = rule_data.get('keywords', [])
            if isinstance(keywords, str):
                keywords = [keywords]

            # 处理 match_patterns - 确保是列表
            match_patterns = rule_data.get('match_patterns', [])
            if not match_patterns:
                pattern = rule_data.get('pattern', '')
                if isinstance(pattern, str):
                    match_patterns = [pattern] if pattern else []
                else:
                    match_patterns = pattern if isinstance(pattern, list) else []
            if not isinstance(match_patterns, list):
                match_patterns = [match_patterns]

            # 处理 reference_clauses - 确保是列表
            reference_clauses = rule_data.get('reference_clauses', [])
            if not reference_clauses:
                ref_clause = rule_data.get('reference_clause', '')
                if isinstance(ref_clause, str) and ref_clause:
                    reference_clauses = [ref_clause]
                else:
                    reference_clauses = reference_clauses if isinstance(reference_clauses, list) else []
            if not isinstance(reference_clauses, list):
                reference_clauses = [reference_clauses]

            rule = Rule(
                rule_id=rule_id,
                name=rule_data.get('name', ''),
                rule_type=rule_data.get('type') or rule_data.get('rule_type', 'unknown'),
                keywords=keywords,
                match_patterns=match_patterns,
                response_template=rule_data.get('response_template', ''),
                reference_clauses=reference_clauses,
            )
            rules.append(rule)

        return rules

    def load_all_rules(self, rule_files: List[str]) -> Dict[str, List[Rule]]:
        """加载多个规则文件。

        Args:
            rule_files: 规则文件路径列表

        Returns:
            按规则类型分组的规则字典
        """
        all_rules: Dict[str, List[Rule]] = {}

        for file_path in rule_files:
            rules = self.load_rule_file(file_path)
            for rule in rules:
                rule_type = rule.rule_type
                if rule_type not in all_rules:
                    all_rules[rule_type] = []
                all_rules[rule_type].append(rule)

        return all_rules


class RuleMatcher:
    """规则匹配引擎 - 执行基于关键词和正则表达式的规则匹配。"""

    # 匹配权重配置
    EXACT_KEYWORD_WEIGHT = 1.0
    FUZZY_KEYWORD_WEIGHT = 0.7
    PATTERN_EXACT_WEIGHT = 0.9
    PATTERN_FUZZY_WEIGHT = 0.5

    def __init__(self, rules: Optional[List[Rule]] = None):
        """初始化规则匹配器。

        Args:
            rules: Rule 对象列表，如果为空则需要后续通过 load_rules 加载
        """
        self.rules: List[Rule] = rules or []
        self._compiled_patterns: Dict[str, re.Pattern] = {}  # 缓存编译的正则表达式
        self._last_match_results: List[MatchResult] = []

    def compile_patterns(self) -> None:
        """预编译所有规则中的正则表达式模式。"""
        for rule in self.rules:
            for pattern in rule.match_patterns:
                if pattern not in self._compiled_patterns:
                    try:
                        self._compiled_patterns[pattern] = re.compile(pattern, re.IGNORECASE)
                    except re.error:
                        # 如果不是有效的正则表达式，作为普通字符串处理
                        self._compiled_patterns[pattern] = None

    def add_rule(self, rule: Rule) -> None:
        """添加单个规则。

        Args:
            rule: Rule 对象
        """
        self.rules.append(rule)

    def add_rules(self, rules: List[Rule]) -> None:
        """添加多个规则。

        Args:
            rules: Rule 对象列表
        """
        self.rules.extend(rules)

    def _calculate_keyword_match_score(self, rule: Rule, text: str) -> Tuple[float, List[str]]:
        """计算关键词匹配得分。

        Args:
            rule: 规则对象
            text: 待匹配文本

        Returns:
            (得分, 匹配的关键词列表)
        """
        matched_keywords = []
        total_score = 0.0

        for keyword in rule.keywords:
            # 先尝试精确匹配
            if keyword.lower() in text.lower():
                total_score += self.EXACT_KEYWORD_WEIGHT * 10
                matched_keywords.append(keyword)
            else:
                # 再尝试模糊匹配（关键词部分匹配）
                for word in text.split():
                    if len(keyword) >= 3 and keyword.lower() in word.lower():
                        total_score += self.FUZZY_KEYWORD_WEIGHT * 5
                        if keyword not in matched_keywords:
                            matched_keywords.append(keyword)
                        break

        return total_score, matched_keywords

    def _calculate_pattern_match_score(self, rule: Rule, text: str) -> Tuple[float, List[str]]:
        """计算正则表达式模式匹配得分。

        Args:
            rule: 规则对象
            text: 待匹配文本

        Returns:
            (得分, 匹配的模式列表)
        """
        matched_patterns = []
        total_score = 0.0

        for pattern in rule.match_patterns:
            compiled = self._compiled_patterns.get(pattern)

            if compiled is not None:
                # 已编译的正则表达式
                match = compiled.search(text)
                if match:
                    total_score += self.PATTERN_EXACT_WEIGHT * 15
                    matched_patterns.append(pattern)
            else:
                # 普通字符串模式
                if pattern.lower() in text.lower():
                    total_score += self.PATTERN_FUZZY_WEIGHT * 10
                    matched_patterns.append(pattern)

        return total_score, matched_patterns

    def _extract_evidence_snippets(self, rule: Rule, text: str, context_chars: int = 50) -> List[str]:
        """从文本中提取匹配证据的上下文片段。

        Args:
            rule: 规则对象
            text: 原始文本
            context_chars: 上下文字符数

        Returns:
            上下文片段列表
        """
        snippets = []
        combined_keywords = rule.keywords + rule.match_patterns

        for keyword_or_pattern in combined_keywords:
            pattern = self._compiled_patterns.get(keyword_or_pattern)

            if pattern is not None:
                # 查找所有匹配
                for match in pattern.finditer(text):
                    start = max(0, match.start() - context_chars)
                    end = min(len(text), match.end() + context_chars)
                    snippet = text[start:end].strip()
                    if snippet and len(snippet) > 10:
                        snippets.append(snippet)
            else:
                # 普通字符串
                keyword = keyword_or_pattern
                if keyword.lower() in text.lower():
                    idx = text.lower().find(keyword.lower())
                    if idx >= 0:
                        start = max(0, idx - context_chars)
                        end = min(len(text), idx + len(keyword) + context_chars)
                        snippet = text[start:end].strip()
                        if snippet and len(snippet) > 10:
                            snippets.append(snippet)

        # 去重并限制数量
        unique_snippets = list(dict.fromkeys(snippets))[:5]
        return unique_snippets

    def match_text(self, text: str, min_score: float = 30.0) -> List[MatchResult]:
        """对文本执行所有规则匹配。

        Args:
            text: 待匹配的文本内容
            min_score: 最小匹配得分阈值（0-100），低于此值的结果将被过滤

        Returns:
            MatchResult 列表，按得分降序排序
        """
        self._last_match_results = []

        # 自动编译未编译的模式
        self.compile_patterns()

        for rule in self.rules:
            # 计算关键词匹配得分
            keyword_score, matched_keywords = self._calculate_keyword_match_score(rule, text)

            # 计算模式匹配得分
            pattern_score, matched_patterns = self._calculate_pattern_match_score(rule, text)

            # 计算总分（加权组合）
            total_score = min(keyword_score + pattern_score, 100.0)

            # 如果得分超过阈值，记录匹配结果
            if total_score >= min_score:
                # 提取证据上下文
                evidence_snippets = self._extract_evidence_snippets(rule, text)

                # 找到最相关的匹配文本
                matched_text = self._find_most_relevant_portion(rule, text)

                result = MatchResult(
                    rule_id=rule.rule_id,
                    rule_name=rule.name,
                    rule_type=rule.rule_type,
                    matched_keywords=matched_keywords,
                    matched_patterns=matched_patterns,
                    match_score=total_score,
                    matched_text=matched_text,
                    evidence_snippets=evidence_snippets,
                )

                self._last_match_results.append(result)
                rule.matched = True
                rule.match_score = max(rule.match_score, total_score)

        # 按匹配得分降序排序
        self._last_match_results.sort(key=lambda x: x.match_score, reverse=True)

        return self._last_match_results

    def _find_most_relevant_portion(self, rule: Rule, text: str) -> str:
        """找到文本中最相关的部分（包含最多匹配关键词的片段）。

        Args:
            rule: 规则对象
            text: 原始文本

        Returns:
            最相关文本片段
        """
        if len(text) <= 200:
            return text

        best_score = 0
        best_portion = text[:200]

        # 滑动窗口提取文本片段
        window_size = 200
        step = 50

        for i in range(0, len(text) - window_size, step):
            portion = text[i:i + window_size]
            portion_score = 0

            for keyword in rule.keywords:
                if keyword.lower() in portion.lower():
                    portion_score += 10

            if portion_score > best_score:
                best_score = portion_score
                best_portion = portion

        return best_portion

    def get_last_match_results(self) -> List[MatchResult]:
        """获取上次匹配的结果。

        Returns:
            MatchResult 列表
        """
        return self._last_match_results

    def clear_rules(self) -> None:
        """清除所有规则。"""
        self.rules = []
        self._compiled_patterns = {}

    def count_matched_rules(self) -> Dict[str, int]:
        """统计匹配的规则数量（按类型）。

        Returns:
            按规则类型统计的匹配数量
        """
        counts: Dict[str, int] = {}

        for rule in self.rules:
            if rule.matched:
                rule_type = rule.rule_type
                counts[rule_type] = counts.get(rule_type, 0) + 1

        return counts


def load_rules_from_directory(base_dir: str = ".") -> Dict[str, List[Rule]]:
    """从目录加载所有规则文件。

    Args:
        base_dir: 规则目录路径（当前未使用，规则路径为固定相对路径）

    Returns:
        按规则类型分组的规则字典
    """
    loader = RuleFileLoader("")

    # 定义规则文件路径（相对于项目根目录）
    rule_files = [
        'data/policy_rules/drg_rules.json',
        'data/policy_rules/material_rules.json',
        'data/policy_rules/fee_rules.json',
        'data/policy_rules/medical_rules.json',
    ]

    return loader.load_all_rules(rule_files)


# 全局单例
_default_matcher: Optional[RuleMatcher] = None
_default_rules: Dict[str, List[Rule]] = {}


def init_matcher(rules_dir: str = "") -> RuleMatcher:
    """初始化全局默认匹配器。

    Args:
        rules_dir: 规则文件目录

    Returns:
        RuleMatcher 全局单例
    """
    global _default_matcher, _default_rules

    if _default_matcher is None:
        _default_rules = load_rules_from_directory(rules_dir)
        all_rules = []

        for rules_list in _default_rules.values():
            all_rules.extend(rules_list)

        _default_matcher = RuleMatcher(all_rules)
        _default_matcher.compile_patterns()

    return _default_matcher


def get_matcher() -> RuleMatcher:
    """获取全局默认匹配器。

    Returns:
        RuleMatcher 单例
    """
    if _default_matcher is None:
        raise ValueError("匹配器未初始化，请先调用 init_matcher()")
    return _default_matcher


def match_deny_notice(text: str, rules_dir: str = "") -> List[MatchResult]:
    """便捷函数 - 对拒付通知文本进行匹配分析。

    Args:
        text: 拒付通知文本
        rules_dir: 规则文件目录

    Returns:
        MatchResult 列表
    """
    matcher = init_matcher(rules_dir)
    return matcher.match_text(text)
