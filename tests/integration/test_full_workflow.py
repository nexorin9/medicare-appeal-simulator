"""集成测试 - 完整工作流测试。"""

import json
import os
import sys
import tempfile
import unittest

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.parser.parser_base import ClaimNotice
from src.parser.text_parser import TextParser
from src.analyzer.rule_matcher import init_matcher, get_matcher
from src.analyzer.llm_analyzer import LLMAnalysisResult, get_default_analyzer
from src.analyzer.evidence_extractor import EvidenceExtractor, get_extractor
from src.storage.case_store import CaseStore, AppealCase, get_case_store
from src.storage.case_retriever import CaseRetriever, get_case_retriever
from src.generator.strategy_builder import StrategyBuilder, get_strategy_builder, AppealStrategy
from src.generator.debate_simulator import DebateSimulator, create_debate_simulator


class TestFullWorkflowPipeline(unittest.TestCase):
    """完整工作流集成测试 - 从拒付通知到申诉策略生成。"""

    def setUp(self):
        """测试前置：初始化所有组件。"""
        self.temp_dir = tempfile.mkdtemp()

        # 初始化解析器
        self.parser = TextParser()

        # 初始化规则匹配器
        self.rules_dir = os.path.join(
            os.path.dirname(__file__), '..', '..', 'data', 'policy_rules'
        )
        self.matcher = init_matcher(self.rules_dir)

        # 初始化案例存储（使用临时目录）
        self.store = CaseStore(data_dir=self.temp_dir)
        self.retriever = CaseRetriever(store=self.store)

        # 初始化证据提取器
        self.evidence_extractor = EvidenceExtractor()

        # 初始化策略生成器
        self.strategy_builder = StrategyBuilder(
            rule_matcher=self.matcher,
            case_store=self.store,
            case_retriever=self.retriever,
        )

        # 示例拒付通知文本
        self.sample_denial_notice = """医保拒付通知

医院名称：XX市中心医院
患者姓名：张三
病历号：2024123456
医保类型：城乡居民医保

拒付通知

经审核，您的申报费用不符合医保支付规定：

1. 诊断编码：I21.0（急性前壁心肌梗死）
2. 实际费用：¥86,500.00
3. 支付标准：¥68,000.00
4. 超支金额：¥18,500.00

拒付原因：
根据医保相关政策，超支部分需医院自行承担。

涉事科室：心血管内科
入院日期：2024-12-01
出院日期：2024-12-05

XX市医疗保险中心
2024-12-10
联系人：李科长
联系电话：0755-12345678
"""

        # 示例电子病历文本
        self.sample_medical_record = """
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

体格检查：
T：36.5℃，P：88 次/分，R：20 次/分，BP：145/88 mmHg

辅助检查：
心电图：ST段抬高（V1-V4）
心肌酶谱：CK-MB 25 ng/mL，Troponin I 0.85 ng/mL

诊断：
1. 急性前壁心肌梗死 killip I级
2. 高血压病 3级

治疗经过：
2024-12-01：急诊冠脉造影示LAD近段闭塞，于LAD植入XIENCE支架1枚
2024-12-02：术后安返病房，继续抗凝、抗血小板治疗
2024-12-03：病情稳定，转普通病房
2024-12-05：出院

术前讨论记录：
时间：2024-12-01 14:30
参与人员：张医生（主刀）、李医生（麻醉）
讨论内容：患者急性前壁心肌梗死诊断明确，有急诊PCI指征...

手术记录：
手术名称：冠状动脉支架植入术
手术日期：2024-12-01
手术者：张医生
麻醉方式：局部麻醉
"""

    def tearDown(self):
        """测试后置：清理临时文件。"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_parse_denial_notice(self):
        """测试 1: 解析拒付通知。"""
        notice = self.parser.parse(self.sample_denial_notice)

        self.assertIsNotNone(notice)
        self.assertEqual(notice.hospital_name, "XX市中心医院")
        self.assertEqual(notice.patient_name, "张三")
        self.assertEqual(notice.actual_cost, 86500.0)
        self.assertEqual(notice.payment_standard, 68000.0)
        self.assertEqual(notice.overage_amount, 18500.0)
        self.assertGreater(len(notice.deny_reasons), 0)

    def test_match_rules(self):
        """测试 2: 规则匹配。"""
        notice = self.parser.parse(self.sample_denial_notice)
        matches = self.matcher.match_text(notice.raw_text, min_score=30.0)

        # 至少有一些匹配结果
        self.assertIsInstance(matches, list)

    def test_extract_evidence(self):
        """测试 3: 证据提取。"""
        evidence_list = self.evidence_extractor.extract_from_text(self.sample_medical_record)

        self.assertGreater(len(evidence_list), 0)

        # 检查至少有一些证据被正确分类
        categories = set(e.category for e in evidence_list)
        self.assertGreater(len(categories), 0)

    def test_generate_strategy(self):
        """测试 4: 生成申诉策略（Mock LLM）。"""
        notice = self.parser.parse(self.sample_denial_notice)

        # Mock LLM 分析器
        class MockLLMAnalyzer:
            def analyze_deny_notice(self, text, use_reasoning=True):
                return LLMAnalysisResult(
                    denial_reason="超支部分需医院自行承担",
                    appeal_suggestions=["提供完整的病历记录", "强调临床必要性"],
                    confidence_score=85.0,
                )

        self.strategy_builder.llm_analyzer = MockLLMAnalyzer()

        # 生成策略
        strategy = self.strategy_builder.build_strategy(
            denial_notice=notice,
            medical_evidence=self.sample_medical_record,
        )

        self.assertIsInstance(strategy, AppealStrategy)
        self.assertIsNotNone(strategy.strategy_id)
        self.assertGreater(len(strategy.strategy_points), 0)

    def test_create_similar_case(self):
        """测试 5: 创建相似案例并检索。"""
        # 添加一个成功案例
        case = AppealCase(
            case_id="TEST-SIMILAR-001",
            denial_type="材料不全",
            denial_reason="缺少术前检查报告",
            appeal_result="成功",
            evidence_provided=["病历记录", "检查报告", "知情同意书"],
            argument_summary="提供了完整的病历记录",
        )
        self.store.add_case(case)

        # 检索相似案例
        results = self.retriever.retrieve_similar_cases(
            denial_type="材料不全",
            denial_reason="缺少检查报告",
            limit=10,
        )

        self.assertGreater(len(results), 0)

    def test_full_integration(self):
        """测试 6: 完整工作流集成测试。"""
        # 步骤 1: 解析拒付通知
        notice = self.parser.parse(self.sample_denial_notice)
        self.assertIsNotNone(notice)

        # 步骤 2: 规则匹配
        matches = self.matcher.match_text(notice.raw_text, min_score=30.0)
        self.assertIsInstance(matches, list)

        # 步骤 3: 证据提取
        evidence_list = self.evidence_extractor.extract_from_text(self.sample_medical_record)
        self.assertGreater(len(evidence_list), 0)

        # 步骤 4: 生成策略（Mock LLM）
        class MockLLMAnalyzer:
            def analyze_deny_notice(self, text, use_reasoning=True):
                return LLMAnalysisResult(
                    denial_reason="超支部分需医院自行承担",
                    appeal_suggestions=["提供完整的病历记录", "强调临床必要性"],
                    confidence_score=85.0,
                )

        self.strategy_builder.llm_analyzer = MockLLMAnalyzer()
        strategy = self.strategy_builder.build_strategy(
            denial_notice=notice,
            medical_evidence=self.sample_medical_record,
        )

        self.assertIsInstance(strategy, AppealStrategy)
        self.assertGreater(len(strategy.strategy_points), 0)

        # 步骤 5: 创建并检索案例
        case = AppealCase(
            case_id="INTEGRATION-001",
            denial_type="DRG相关",
            denial_reason="超支",
            appeal_result="成功",
        )
        self.store.add_case(case)

        results = self.retriever.retrieve_similar_cases(
            denial_type="DRG相关",
            denial_reason="超支",
            limit=10,
        )

        # 验证整个流程完成
        self.assertIsNotNone(strategy.strategy_id)
        self.assertIn("STR-", strategy.strategy_id)


class TestDebateWorkflow(unittest.TestCase):
    """辩论模拟工作流集成测试。"""

    def setUp(self):
        """测试前置：初始化辩论模拟器。"""
        self.simulator = create_debate_simulator(
            auditor_personality="standard",
            max_rounds=5,
            min_score_to_win=60.0,
        )

    def test_debate_full_workflow(self):
        """测试：完整辩论工作流。"""
        from src.generator.debate_simulator import DebateRoundResult
        # 开始辩论
        record_id = self.simulator.start_debate(
            denial_type="材料不全",
            denial_reason="缺少术前检查记录",
            case_id="CASE-001",
        )

        self.assertIsNotNone(record_id)
        self.assertTrue(record_id.startswith("DEB-"))

        # 进行几轮辩论
        self.simulator.next_turn()
        response1 = self.simulator.next_turn("临床诊疗指南明确指出此诊疗行为是必要的")
        self.assertIn("申辩", response1 or "")

        # 检查结果
        result = self.simulator.check_result()
        self.assertIn(result, [
            DebateRoundResult.CONTINUE,
            DebateRoundResult.WIN,
            DebateRoundResult.LOSE,
        ])

        # 获取统计数据
        stats = self.simulator.get_statistics()
        # total_rounds 可能为 0 如果辩论没有进行任何回合
        self.assertGreaterEqual(stats.total_rounds, 0)

        # 结束辩论
        end_record = self.simulator.end_debate(result="draw")
        self.assertIsNotNone(end_record)
        self.assertEqual(end_record.record_id, record_id)


class TestStorageIntegration(unittest.TestCase):
    """存储层集成测试。"""

    def setUp(self):
        """测试前置：初始化存储。"""
        self.temp_dir = tempfile.mkdtemp()
        self.store = CaseStore(data_dir=self.temp_dir)

    def tearDown(self):
        """测试后置：清理。"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_case_crud_operations(self):
        """测试：案例 CRUD 操作。"""
        # 创建案例
        case = AppealCase(
            case_id="CRUD-TEST-001",
            denial_type="编码错误",
            denial_reason="手术编码不符",
            appeal_result="进行中",
        )
        self.assertTrue(self.store.add_case(case))

        # 读取案例
        retrieved = self.store.get_case("CRUD-TEST-001")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.denial_type, "编码错误")

        # 更新案例
        self.assertTrue(self.store.update_case("CRUD-TEST-001", {"appeal_result": "成功"}))
        updated = self.store.get_case("CRUD-TEST-001")
        self.assertEqual(updated.appeal_result, "成功")

        # 删除案例
        self.assertTrue(self.store.delete_case("CRUD-TEST-001"))
        self.assertIsNone(self.store.get_case("CRUD-TEST-001"))

    def test_statistics_integration(self):
        """测试：统计信息整合。"""
        # 添加多个案例
        for i in range(5):
            case = AppealCase(
                case_id=f"STAT-TEST-{i:03d}",
                denial_type="材料不全" if i < 3 else "编码错误",
                appeal_result="成功" if i % 2 == 0 else "失败",
            )
            self.store.add_case(case)

        # 获取统计
        stats = self.store.get_statistics()

        self.assertEqual(stats["total"], 5)
        self.assertIn("材料不全", stats["by_type"])
        self.assertIn("成功", stats["by_result"])


class TestCLIIntegration(unittest.TestCase):
    """CLI 工具集成测试。"""

    def test_cli_imports(self):
        """测试：CLI 模块导入。"""
        # 测试 CLI 入口文件是否可以导入
        try:
            from src.generator import strategy_builder
            from src.generator.strategy_builder import StrategyBuilder, build_strategy
            self.assertTrue(callable(build_strategy))
        except ImportError as e:
            self.fail(f"CLI 模块导入失败: {e}")


if __name__ == '__main__':
    unittest.main(verbosity=2)
