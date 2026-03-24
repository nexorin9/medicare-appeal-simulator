"""规则匹配引擎单元测试。"""

import json
import os
import sys
import unittest

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.analyzer.rule_matcher import (
    MatchResult,
    Rule,
    RuleFileLoader,
    RuleMatcher,
    load_rules_from_directory,
    init_matcher,
    match_deny_notice,
)

from src.analyzer.matcher_factory import (
    MatcherFactory,
    create_matcher,
)


class TestRuleMatcher(unittest.TestCase):
    """RuleMatcher 类单元测试。"""

    def setUp(self):
        """测试前置：初始化规则匹配器。"""
        self.matcher = RuleMatcher()
        self.test_text = """
        拒付通知
        医院名称：XX医院
        患者姓名：张三
        病历号：123456

        拒付原因：
        1. 入院记录不完整，缺少关键信息
        2. 手术记录缺失
        3. 费用超出DRG支付标准

        拒付金额：¥5,000
        """

    def test_empty_matcher_no_rules(self):
        """测试：空匹配器不匹配任何规则。"""
        results = self.matcher.match_text(self.test_text)
        self.assertEqual(len(results), 0)

    def test_match_with_keywords(self):
        """测试：基于关键词的匹配。"""
        rule = Rule(
            rule_id="TEST-001",
            name="测试规则",
            rule_type="test",
            keywords=["入院记录", "不完整", "缺失"],
            match_patterns=[],
            response_template="测试响应",
            reference_clauses=["测试条款"],
        )
        self.matcher.add_rule(rule)
        results = self.matcher.match_text(self.test_text)

        self.assertGreater(len(results), 0)
        self.assertEqual(results[0].rule_id, "TEST-001")
        self.assertIn("入院记录", results[0].matched_keywords)
        self.assertGreater(results[0].match_score, 0)

    def test_match_with_patterns(self):
        """测试：基于正则表达式的匹配。"""
        rule = Rule(
            rule_id="TEST-002",
            name="金额规则",
            rule_type="cost",
            keywords=[],
            match_patterns=[r"拒付金额[：:]\s*¥?([\d,\.]+)", "超出.*标准"],
            response_template="费用超标",
            reference_clauses=["条款1"],
        )
        self.matcher.add_rule(rule)
        results = self.matcher.match_text(self.test_text, min_score=20)

        self.assertGreater(len(results), 0)
        self.assertEqual(results[0].rule_id, "TEST-002")

    def test_match_score_calculation(self):
        """测试：匹配得分计算。"""
        rule = Rule(
            rule_id="TEST-003",
            name="多关键词规则",
            rule_type="test",
            keywords=["入院", "记录", "不完整"],
            match_patterns=[],
            response_template="响应",
            reference_clauses=["条款"],
        )
        self.matcher.add_rule(rule)

        # 短文本 - 匹配度低
        short_text = "记录不完整"
        # 降低阈值以允许短文本匹配
        results = self.matcher.match_text(short_text, min_score=10)
        self.assertGreater(len(results), 0)
        self.assertGreater(results[0].match_score, 0)

        # 长文本 - 匹配度高
        results = self.matcher.match_text(self.test_text)
        self.assertGreater(results[0].match_score, 0)

    def test_match_threshold_filtering(self):
        """测试：匹配阈值过滤。"""
        rule = Rule(
            rule_id="TEST-004",
            name="弱匹配规则",
            rule_type="test",
            keywords=["非常罕见的词"],
            match_patterns=[],
            response_template="响应",
            reference_clauses=["条款"],
        )
        self.matcher.add_rule(rule)

        # 高阈值应过滤掉低分结果
        results = self.matcher.match_text(self.test_text, min_score=90)
        self.assertEqual(len(results), 0)

    def test_match_result_to_dict(self):
        """测试：MatchResult 转换为字典。"""
        result = MatchResult(
            rule_id="TEST-005",
            rule_name="测试",
            rule_type="test",
            matched_keywords=["关键词"],
            matched_patterns=[],
            match_score=85.0,
            matched_text="测试文本",
        )
        result_dict = result.to_dict()

        self.assertEqual(result_dict["rule_id"], "TEST-005")
        self.assertEqual(result_dict["match_score"], 85.0)
        self.assertIsInstance(result_dict, dict)

    def test_rule_to_dict(self):
        """测试：Rule 对象转换为字典。"""
        rule = Rule(
            rule_id="TEST-006",
            name="测试规则",
            rule_type="test",
            keywords=["关键词"],
            match_patterns=["pattern"],
            response_template="响应",
            reference_clauses=["条款"],
        )
        rule_dict = rule.to_dict()

        self.assertEqual(rule_dict["rule_id"], "TEST-006")
        self.assertEqual(rule_dict["name"], "测试规则")


class TestRuleFileLoader(unittest.TestCase):
    """RuleFileLoader 类单元测试。"""

    def setUp(self):
        """测试前置：设置规则文件路径。"""
        # 项目根目录（medicare-appeal-simulator）
        project_root = os.path.dirname(__file__)  # tests/

        # 规则文件在 project_root/data/policy_rules 中
        self.loader = RuleFileLoader(os.path.join(project_root, '..', 'data', 'policy_rules'))

    def test_load_single_rule_file(self):
        """测试：加载单个规则文件。"""
        rules = self.loader.load_rule_file('material_rules.json')

        self.assertGreater(len(rules), 0)
        self.assertEqual(rules[0].rule_id, "MATER001")
        self.assertEqual(rules[0].name, "入院记录不完整")
        self.assertIsInstance(rules, list)

    def test_load_all_rules(self):
        """测试：加载所有规则文件。"""
        rule_files = [
            'material_rules.json',
            'fee_rules.json',
        ]
        all_rules = self.loader.load_all_rules(rule_files)

        self.assertGreater(len(all_rules), 0)

        # 检查按类型分组
        self.assertIn("admission_document", all_rules)
        self.assertIn("fee_standard", all_rules)

    def test_rule_attribute_extraction(self):
        """测试：规则属性正确提取。"""
        rules = self.loader.load_rule_file('material_rules.json')

        # 检查规则结构
        rule = rules[0]
        self.assertTrue(hasattr(rule, 'rule_id'))
        self.assertTrue(hasattr(rule, 'name'))
        self.assertTrue(hasattr(rule, 'keywords'))
        self.assertTrue(hasattr(rule, 'match_patterns'))
        self.assertTrue(hasattr(rule, 'response_template'))
        self.assertTrue(hasattr(rule, 'reference_clauses'))


class TestMatcherFactory(unittest.TestCase):
    """MatcherFactory 类单元测试。"""

    def setUp(self):
        """测试前置：创建工厂实例。"""
        self.test_dir = os.path.join(
            os.path.dirname(__file__),
            '..',
            '..',
            'data',
            'policy_rules'
        )
        self.factory = MatcherFactory(self.test_dir)

    def test_create_matcher_all_rules(self):
        """测试：创建匹配器（加载所有规则）。"""
        matcher = self.factory.create_matcher()

        self.assertIsInstance(matcher, RuleMatcher)
        self.assertGreater(len(matcher.rules), 0)

    def test_create_matcher_filtered_types(self):
        """测试：创建匹配器（按类型筛选）。"""
        matcher = self.factory.create_matcher(['cost', 'coding'])

        self.assertIsInstance(matcher, RuleMatcher)
        # 确保只包含指定类型的规则
        for rule in matcher.rules:
            self.assertIn(rule.rule_type, ['cost', 'coding'])

    def test_cached_matcher(self):
        """测试：获取缓存的匹配器。"""
        matcher1 = self.factory.get_cached_matcher(['test'])
        matcher2 = self.factory.get_cached_matcher(['test'])

        # 检查是否返回相同实例
        self.assertIs(matcher1, matcher2)

    def test_clear_cache(self):
        """测试：清除缓存。"""
        self.factory.get_cached_matcher()
        self.assertGreater(len(self.factory._cached_matchers), 0)

        self.factory.clear_cache()
        self.assertEqual(len(self.factory._cached_matchers), 0)


class TestIntegration(unittest.TestCase):
    """集成测试 - 测试完整的匹配流程。"""

    def setUp(self):
        """测试前置：初始化完整匹配器。"""
        self.matcher = init_matcher()

    def test_load_all_rules(self):
        """测试：加载所有规则文件。"""
        # 获取规则文件目录
        test_dir = os.path.join(
            os.path.dirname(__file__),
            '..',
            '..',
            'data',
            'policy_rules'
        )
        all_rules = load_rules_from_directory(test_dir)

        self.assertGreater(len(all_rules), 0)

        # 检查主要规则类型
        required_types = ['coding', 'cost', 'admission_document']
        for rule_type in required_types:
            self.assertIn(rule_type, all_rules)
            self.assertGreater(len(all_rules[rule_type]), 0)

    def test_match_real_deny_notice(self):
        """测试：匹配真实的拒付通知。"""
        # 使用示例拒付通知
        test_dir = os.path.join(
            os.path.dirname(__file__),
            '..',
            '..',
            'data',
            'mock_data'
        )
        test_file = os.path.join(test_dir, 'deny_notice_drug_sample.txt')

        if os.path.exists(test_file):
            with open(test_file, 'r', encoding='utf-8') as f:
                text = f.read()

            results = self.matcher.match_text(text)

            # 应该至少匹配到一些规则
            print(f"匹配到 {len(results)} 条规则")
            for r in results[:3]:
                print(f"  - {r.rule_id}: {r.rule_name} (得分: {r.match_score})")

    def test_match_with_match_deny_notice_function(self):
        """测试：使用便捷函数 match_deny_notice。"""
        test_dir = os.path.join(
            os.path.dirname(__file__),
            '..',
            '..',
            'data',
            'mock_data'
        )
        test_file = os.path.join(test_dir, 'deny_notice_material_sample.txt')

        if os.path.exists(test_file):
            with open(test_file, 'r', encoding='utf-8') as f:
                text = f.read()

            results = match_deny_notice(text)

            self.assertIsInstance(results, list)


if __name__ == '__main__':
    unittest.main(verbosity=2)
