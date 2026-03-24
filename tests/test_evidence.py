"""证据提取与匹配模块单元测试。"""

import json
import os
import sys
import unittest

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.analyzer.evidence_extractor import (
    EvidenceExtractor,
    EvidenceItem,
    EvidenceChain,
    EvidenceChainBuilder,
    extract_evidence_from_text,
    get_extractor,
)

from src.analyzer.evidence_matcher import (
    EvidenceMatcher,
    EvidenceMatchResult,
    EvidenceChainMatcher,
    match_evidence_to_rules,
    build_evidence_chain_for_rule,
)

from src.analyzer.rule_matcher import Rule, RuleMatcher, load_rules_from_directory


class TestEvidenceExtractor(unittest.TestCase):
    """EvidenceExtractor 类单元测试。"""

    def setUp(self):
        """测试前置：创建提取器实例。"""
        self.extractor = EvidenceExtractor()

        # 示例电子病历文本
        self.sample_medical_text = """
        患者基本信息：
        - 姓名：张三
        - 性别：男
        - 年龄：65岁
        - 病历号：2024123456
        - 入院日期：2024-12-01
        - 出院日期：2024-12-05

        入院记录：
        主诉：胸痛 3 小时
        现病史：患者 3 小时前无明显诱因下出现胸骨后闷痛，伴出汗...
        既往史：高血压病史 5 年，2 型糖尿病病史 3 年...

        体格检查：
        T：36.5℃，P：88 次/分，R：20 次/分，BP：145/88 mmHg

        辅助检查：
        心电图：ST段抬高（V1-V4）
        心肌酶谱：CK-MB 25 ng/mL，Troponin I 0.85 ng/mL

        诊断：
        1. 急性前壁心肌梗死 killip I级
        2. 高血压病 3级
        3. 2型糖尿病

        治疗经过：
        2024-12-01：急诊冠脉造影示LAD近段闭塞，于LAD植入XIENCE支架1枚
        2024-12-02：术后安返病房，继续抗凝、抗血小板治疗
        2024-12-03：病情稳定，转普通病房
        2024-12-05：出院

        术前讨论记录：
        时间：2024-12-01 14:30
        参与人员：张医生（主刀）、李医生（麻醉）、王医生（术前评估）
        讨论内容：患者急性前壁心肌梗死诊断明确，有急诊PCI指征...

        手术记录：
        手术名称：冠状动脉支架植入术
        手术日期：2024-12-01
        手术者：张医生
        麻醉方式：局部麻醉
        """

    def test_extract_evidence_basic(self):
        """测试：基本证据提取功能。"""
        evidence_list = self.extractor.extract_from_text(self.sample_medical_text)

        self.assertGreater(len(evidence_list), 0)
        self.assertIsInstance(evidence_list[0], EvidenceItem)

    def test_extract_evidence_category_classification(self):
        """测试：证据分类功能。"""
        evidence_list = self.extractor.extract_from_text(self.sample_medical_text)

        # 检查至少有一些证据被正确分类
        categories = set(e.category for e in evidence_list)

        # 应该包含常见的证据类型
        expected_categories = {"diagnosis", "treatment", "document", "check"}
        self.assertTrue(bool(categories & expected_categories))

    def test_extract_evidence_timestamp(self):
        """测试：时间戳提取功能。"""
        evidence_list = self.extractor.extract_from_text(self.sample_medical_text)

        # 检查是否有证据包含时间戳
        has_timestamp = any(e.timestamp for e in evidence_list)

        # 至少有一些证据应该包含时间
        self.assertTrue(has_timestamp, "至少有一些证据应该包含时间戳")

    def test_extract_evidence_doctor_extraction(self):
        """测试：医生姓名提取功能。"""
        # 使用包含"张医生"的文本
        text_with_doctor = """
        手术记录：
        手术名称：冠脉支架植入术
        手术日期：2024-12-01
        手术者：张医生
        麻醉方式：局部麻醉
        """
        evidence_list = self.extractor.extract_from_text(text_with_doctor)

        # 检查是否有证据包含医生信息
        has_doctor = any(e.doctor for e in evidence_list)

        self.assertTrue(has_doctor, "应该能从文本中提取医生姓名")

    def test_extract_evidence_context_window(self):
        """测试：上下文窗口提取。"""
        text = "重要的手术记录如下：手术名称：冠脉支架植入术。术后患者安返病房。"
        evidence_list = self.extractor.extract_from_text(text)

        self.assertGreater(len(evidence_list), 0)

    def test_get_evidence_by_category(self):
        """测试：按类别获取证据。"""
        self.extractor.extract_from_text(self.sample_medical_text)

        document_evidence = self.extractor.get_evidence_by_category("document")
        diagnosis_evidence = self.extractor.get_evidence_by_category("diagnosis")

        # 检查至少有一个类别有证据
        self.assertTrue(len(document_evidence) > 0 or len(diagnosis_evidence) > 0)

    def test_clear_extraction_results(self):
        """测试：清空提取结果。"""
        self.extractor.extract_from_text(self.sample_medical_text)

        self.assertGreater(len(self.extractor.get_all_evidence()), 0)

        self.extractor.clear()

        self.assertEqual(len(self.extractor.get_all_evidence()), 0)


class TestEvidenceChainBuilder(unittest.TestCase):
    """EvidenceChainBuilder 类单元测试。"""

    def setUp(self):
        """测试前置：创建构建器实例。"""
        self.builder = EvidenceChainBuilder()

    def test_build_chain_with_evidence(self):
        """测试：使用证据构建证据链。"""
        evidence_items = [
            EvidenceItem(
                evidence_id="EVD-001",
                category="document",
                title="手术记录",
                content="手术名称：冠脉支架植入术...",
                timestamp="2024-12-01",
                relevance_score=85.0,
            ),
            EvidenceItem(
                evidence_id="EVD-002",
                category="diagnosis",
                title="诊断记录",
                content="诊断：急性心肌梗死...",
                timestamp="2024-12-01",
                relevance_score=90.0,
            ),
        ]

        chain = self.builder.build_chain(
            rule_id="MED-002",
            rule_name="治疗记录不完整",
            evidence_items=evidence_items,
        )

        self.assertEqual(chain.denial_rule_id, "MED-002")
        self.assertEqual(len(chain.evidence_items), 2)
        self.assertGreater(chain.strength_score, 0)

    def test_build_chain_empty_evidence(self):
        """测试：使用空证据构建证据链。"""
        chain = self.builder.build_chain(
            rule_id="MED-001",
            rule_name="非适应症治疗",
            evidence_items=[],
        )

        self.assertEqual(chain.strength_score, 0.0)
        self.assertIn("未找到相关证据", chain.gap_analysis)

    def test_build_chain_strength_calculation(self):
        """测试：证据链强度计算。"""
        # 创建多个高相关性证据
        evidence_items = [
            EvidenceItem(
                evidence_id=f"EVD-{i:03d}",
                category="document",
                title=f"证据{i}",
                content=f"内容{i}...",
                relevance_score=90.0,
            )
            for i in range(5)
        ]

        chain = self.builder.build_chain(
            rule_id="MED-003",
            rule_name="医疗行为无记录",
            evidence_items=evidence_items,
        )

        # 证据越多，强度应该越高
        self.assertGreater(chain.strength_score, 70.0)

    def test_get_chain_by_rule(self):
        """测试：根据规则ID获取证据链。"""
        self.builder.build_chain("RULE-001", "规则1", [])
        self.builder.build_chain("RULE-002", "规则2", [])

        chain = self.builder.get_chain_by_rule("RULE-001")

        self.assertIsNotNone(chain)
        self.assertEqual(chain.denial_rule_id, "RULE-001")

    def test_get_chain_by_rule_not_found(self):
        """测试：规则不存在时返回 None。"""
        self.builder.build_chain("RULE-001", "规则1", [])

        chain = self.builder.get_chain_by_rule("RULE-003")

        self.assertIsNone(chain)

    def test_clear_chain_history(self):
        """测试：清空证据链历史。"""
        self.builder.build_chain("RULE-001", "规则1", [])

        self.assertGreater(len(self.builder.get_all_chains()), 0)

        self.builder.clear()

        self.assertEqual(len(self.builder.get_all_chains()), 0)


class TestEvidenceMatcher(unittest.TestCase):
    """EvidenceMatcher 类单元测试。"""

    def setUp(self):
        """测试前置：创建匹配器实例。"""
        self.matcher = EvidenceMatcher()

        # 创建示例证据
        self.evidence_list = [
            EvidenceItem(
                evidence_id="EVD-001",
                category="document",
                title="手术记录",
                content="手术名称：冠脉支架植入术，手术日期：2024-12-01。",
                timestamp="2024-12-01",
                relevance_score=85.0,
            ),
            EvidenceItem(
                evidence_id="EVD-002",
                category="diagnosis",
                title="诊断记录",
                content="诊断：急性心肌梗死，诊断明确。",
                timestamp="2024-12-01",
                relevance_score=90.0,
            ),
        ]

        # 创建示例规则
        self.rules = [
            Rule(
                rule_id="MED-002",
                name="治疗记录不完整",
                rule_type="treatment_document",
                keywords=["治疗记录", "手术记录", "手术"],
                match_patterns=[],
                response_template="治疗记录不完整",
                reference_clauses=["规范第X条"],
            ),
            Rule(
                rule_id="MED-001",
                name="非适应症治疗",
                rule_type="medical_necessity",
                keywords=["非适应症", "超适应症"],
                match_patterns=[],
                response_template="非适应症治疗",
                reference_clauses=["规范第Y条"],
            ),
        ]

    def test_match_single_evidence_to_rule(self):
        """测试：单个证据与规则匹配。"""
        evidence = self.evidence_list[0]  # 包含"手术记录"

        result = self.matcher.match_evidence_to_rule(
            evidence=evidence,
            rule_id="MED-002",
            rule_name="治疗记录不完整",
            keywords=["治疗记录", "手术记录", "手术"],
            match_patterns=[],
        )

        self.assertGreater(result.match_score, 0)
        self.assertIn("MED-002", result.rule_id)

    def test_match_multiple_evidence_to_rules(self):
        """测试：多个证据与多个规则匹配。"""
        results = self.matcher.match_all_evidence(self.evidence_list, self.rules)

        # 至少有一些匹配结果
        self.assertGreater(len(results), 0)

    def test_match_with_high_score(self):
        """测试：高相关性证据匹配得分较高。"""
        evidence = EvidenceItem(
            evidence_id="EVD-HIGH",
            category="document",
            title="手术记录",
            content="手术记录完整，手术名称：冠脉支架植入术...",
            relevance_score=95.0,
        )

        result = self.matcher.match_evidence_to_rule(
            evidence=evidence,
            rule_id="MED-002",
            rule_name="治疗记录不完整",
            keywords=["手术记录", "记录完整"],
            match_patterns=[],
        )

        # 高相关性证据应有较高分数
        self.assertGreaterEqual(result.match_score, 50.0)

    def test_match_with_no_match(self):
        """测试：不相关证据匹配得分较低。"""
        evidence = EvidenceItem(
            evidence_id="EVD-NONE",
            category="general",
            title="其他",
            content="这是 unrelated 内容...",
            relevance_score=50.0,
        )

        result = self.matcher.match_evidence_to_rule(
            evidence=evidence,
            rule_id="MED-001",
            rule_name="非适应症治疗",
            keywords=["非适应症", "手术"],
            match_patterns=[],
        )

        # 不相关证据得分应该低于阈值
        self.assertLess(result.match_score, 40.0)

    def test_get_last_match_results(self):
        """测试：获取最后匹配结果。"""
        self.matcher.match_all_evidence(self.evidence_list, self.rules)

        results = self.matcher.get_last_match_results()

        self.assertIsInstance(results, list)
        self.assertTrue(all(isinstance(r, EvidenceMatchResult) for r in results))

    def test_clear_match_results(self):
        """测试：清空匹配结果。"""
        self.matcher.match_all_evidence(self.evidence_list, self.rules)

        self.assertGreater(len(self.matcher.get_last_match_results()), 0)

        self.matcher.clear_results()

        self.assertEqual(len(self.matcher.get_last_match_results()), 0)


class TestEvidenceChainMatcher(unittest.TestCase):
    """EvidenceChainMatcher 类单元测试。"""

    def setUp(self):
        """测试前置：创建匹配器实例。"""
        self.matcher = EvidenceChainMatcher()

    def test_build_and_match(self):
        """测试：构建并匹配证据链。"""
        evidence_list = [
            EvidenceItem(
                evidence_id="EVD-001",
                category="document",
                title="手术记录",
                content="手术记录完整...",
                relevance_score=85.0,
            ),
        ]

        chain = self.matcher.build_and_match(
            rule_id="MED-002",
            rule_name="治疗记录不完整",
            required_evidence_types=["document"],
            evidence_list=evidence_list,
        )

        self.assertEqual(chain.denial_rule_id, "MED-002")
        self.assertGreater(len(chain.evidence_items), 0)

    def test_match_history_recording(self):
        """测试：匹配历史记录。"""
        evidence_list = [
            EvidenceItem(
                evidence_id="EVD-001",
                category="document",
                title="手术记录",
                content="手术记录...",
                relevance_score=85.0,
            ),
        ]

        self.matcher.build_and_match(
            rule_id="MED-001",
            rule_name="测试规则",
            required_evidence_types=["document"],
            evidence_list=evidence_list,
        )

        history = self.matcher.get_match_history()

        self.assertGreater(len(history), 0)
        self.assertEqual(history[0]["rule_id"], "MED-001")


class TestIntegration(unittest.TestCase):
    """集成测试 - 测试完整的工作流程。"""

    def setUp(self):
        """测试前置：初始化完整流程组件。"""
        self.extractor = EvidenceExtractor()
        self.matcher = EvidenceMatcher()

        # 加载真实规则
        self.rules = load_rules_from_directory()
        # 展平规则列表
        self.all_rules = []
        for rules_list in self.rules.values():
            self.all_rules.extend(rules_list)

    def test_full_evidence_extraction_and_matching(self):
        """测试：完整证据提取和匹配流程。"""
        # 读取示例电子病历
        project_root = os.path.dirname(__file__)
        medical_record_path = os.path.join(
            project_root, '..', 'medicare-appeal-simulator',
            'data', 'mock_data', 'medical_record_sample.txt'
        )

        if os.path.exists(medical_record_path):
            with open(medical_record_path, 'r', encoding='utf-8') as f:
                medical_text = f.read()

            # 提取证据
            evidence_list = self.extractor.extract_from_text(medical_text)

            self.assertGreater(len(evidence_list), 0)

            # 匹配规则
            results = self.matcher.match_all_evidence(evidence_list, self.all_rules)

            # 检查有匹配结果
            self.assertIsInstance(results, list)


class TestEvidenceItem(unittest.TestCase):
    """EvidenceItem 类单元测试。"""

    def test_evidence_item_creation(self):
        """测试：EvidenceItem 创建。"""
        evidence = EvidenceItem(
            evidence_id="EVD-001",
            category="document",
            title="手术记录",
            content="手术记录内容...",
            timestamp="2024-12-01",
            department="心外科",
            doctor="张医生",
            relevance_score=85.0,
        )

        self.assertEqual(evidence.evidence_id, "EVD-001")
        self.assertEqual(evidence.category, "document")
        self.assertEqual(evidence.title, "手术记录")
        self.assertEqual(evidence.department, "心外科")
        self.assertEqual(evidence.doctor, "张医生")
        self.assertEqual(evidence.relevance_score, 85.0)

    def test_evidence_item_to_dict(self):
        """测试：EvidenceItem 转字典。"""
        evidence = EvidenceItem(
            evidence_id="EVD-001",
            category="document",
            title="手术记录",
            content="内容...",
        )

        evidence_dict = evidence.to_dict()

        self.assertIsInstance(evidence_dict, dict)
        self.assertEqual(evidence_dict["evidence_id"], "EVD-001")
        self.assertEqual(evidence_dict["category"], "document")


class TestEvidenceExtractorWithRealData(unittest.TestCase):
    """使用真实数据的测试。"""

    def test_extract_from_real_medical_record(self):
        """测试：从真实电子病历示例提取证据。"""
        project_root = os.path.dirname(__file__)

        medical_record_path = os.path.join(
            project_root, '..', 'medicare-appeal-simulator',
            'data', 'mock_data', 'medical_record_sample.txt'
        )

        if os.path.exists(medical_record_path):
            extractor = EvidenceExtractor()

            with open(medical_record_path, 'r', encoding='utf-8') as f:
                medical_text = f.read()

            evidence_list = extractor.extract_from_text(medical_text)

            # 应该提取到多个证据
            self.assertGreater(len(evidence_list), 0)

            # 检查证据多样性
            categories = set(e.category for e in evidence_list)
            self.assertGreater(len(categories), 0)

    def test_evidence_extraction_with_rule_based(self):
        """测试：基于规则的证据提取。"""
        project_root = os.path.dirname(__file__)

        medical_record_path = os.path.join(
            project_root, '..', 'medicare-appeal-simulator',
            'data', 'mock_data', 'medical_record_sample.txt'
        )

        if os.path.exists(medical_record_path):
            extractor = EvidenceExtractor()

            with open(medical_record_path, 'r', encoding='utf-8') as f:
                medical_text = f.read()

            # 加载规则
            rules = load_rules_from_directory()
            all_rules = []
            for rules_list in rules.values():
                all_rules.extend(rules_list)

            # 使用规则定向提取
            evidence_list = extractor.extract_from_text(medical_text, rules=all_rules)

            self.assertGreater(len(evidence_list), 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
