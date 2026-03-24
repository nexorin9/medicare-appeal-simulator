"""匹配器工厂 - 创建和管理规则匹配器实例。"""

from typing import Dict, List, Optional

from .rule_matcher import Rule, RuleMatcher, load_rules_from_directory


class MatcherFactory:
    """匹配器工厂 - 根据规则文件创建匹配器实例。"""

    def __init__(self, rules_dir: str = ""):
        """初始化匹配器工厂。

        Args:
            rules_dir: 规则文件基础目录
        """
        self.rules_dir = rules_dir
        self._cached_matchers: Dict[str, RuleMatcher] = {}

    def create_matcher(self, rule_types: Optional[List[str]] = None) -> RuleMatcher:
        """创建一个新的规则匹配器。

        Args:
            rule_types: 规则类型列表，如果为 None 则加载所有类型

        Returns:
            RuleMatcher 实例
        """
        # 加载所有规则（不使用 rules_dir，使用固定路径）
        all_rules = load_rules_from_directory()

        # 如果指定了规则类型，进行筛选
        if rule_types is not None:
            filtered_rules = []
            for rule_type in rule_types:
                filtered_rules.extend(all_rules.get(rule_type, []))
        else:
            filtered_rules = []
            for rules_list in all_rules.values():
                filtered_rules.extend(rules_list)

        # 创建匹配器
        matcher = RuleMatcher(filtered_rules)
        matcher.compile_patterns()

        return matcher

    def create_custom_matcher(self, rules: List[Rule]) -> RuleMatcher:
        """基于自定义规则列表创建匹配器。

        Args:
            rules: Rule 对象列表

        Returns:
            RuleMatcher 实例
        """
        matcher = RuleMatcher(rules)
        matcher.compile_patterns()
        return matcher

    def get_cached_matcher(self, rule_types: Optional[List[str]] = None) -> RuleMatcher:
        """获取缓存的匹配器（如果不存在则创建）。

        Args:
            rule_types: 规则类型列表

        Returns:
            RuleMatcher 实例（带缓存）
        """
        cache_key = ','.join(sorted(rule_types)) if rule_types else 'all'

        if cache_key not in self._cached_matchers:
            self._cached_matchers[cache_key] = self.create_matcher(rule_types)

        return self._cached_matchers[cache_key]

    def clear_cache(self) -> None:
        """清除所有缓存的匹配器。"""
        self._cached_matchers = {}

    def get_available_rule_types(self) -> List[str]:
        """获取可用的规则类型列表。

        Returns:
            规则类型名称列表
        """
        all_rules = load_rules_from_directory()
        return list(all_rules.keys())


# 全局单例
_matcher_factory: Optional[MatcherFactory] = None


def get_matcher_factory(rules_dir: str = "") -> MatcherFactory:
    """获取全局单例的匹配器工厂。

    Args:
        rules_dir: 规则文件目录

    Returns:
        MatcherFactory 单例
    """
    global _matcher_factory

    if _matcher_factory is None:
        _matcher_factory = MatcherFactory(rules_dir)

    return _matcher_factory


def create_matcher(rule_types: Optional[List[str]] = None, rules_dir: str = "") -> RuleMatcher:
    """便捷函数 - 创建规则匹配器。

    Args:
        rule_types: 规则类型列表
        rules_dir: 规则文件目录

    Returns:
        RuleMatcher 实例
    """
    return get_matcher_factory(rules_dir).create_matcher(rule_types)


def create_cached_matcher(rule_types: Optional[List[str]] = None, rules_dir: str = "") -> RuleMatcher:
    """便捷函数 - 创建或获取缓存的匹配器。

    Args:
        rule_types: 规则类型列表
        rules_dir: 规则文件目录

    Returns:
        RuleMatcher 实例（带缓存）
    """
    return get_matcher_factory(rules_dir).get_cached_matcher(rule_types)
