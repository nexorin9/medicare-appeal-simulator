"""测试历史申诉案例存储模块。"""

import json
import os
import tempfile
import unittest

from src.storage.case_store import (
    AppealCase,
    CaseScore,
    CaseStore,
    load_sample_cases,
)
from src.storage.case_retriever import (
    CaseAnalyzer,
    CaseRetriever,
    RetrievalResult,
)


class TestAppealCase(unittest.TestCase):
    """测试 AppealCase 类。"""

    def test_case_to_dict(self):
        """测试案例转字典。"""
        case = AppealCase(
            case_id="CASE-001",
            patient_name="张三",
            denial_type="材料不全",
            denial_reason="缺少术前检查报告",
            denial_amount=1000.0,
            appeal_result="成功",
            argument_summary="提供了完整的病历记录",
        )

        result = case.to_dict()
        self.assertEqual(result["case_id"], "CASE-001")
        self.assertEqual(result["patient_name"], "张三")
        self.assertEqual(result["denial_type"], "材料不全")
        self.assertEqual(result["denial_amount"], 1000.0)

    def test_case_from_dict(self):
        """测试从字典创建案例。"""
        data = {
            "case_id": "CASE-002",
            "patient_name": "李四",
            "denial_type": "编码错误",
            "denial_reason": "手术编码不符",
            "appeal_result": "成功",
        }

        case = AppealCase.from_dict(data)
        self.assertEqual(case.case_id, "CASE-002")
        self.assertEqual(case.patient_name, "李四")
        self.assertEqual(case.denial_type, "编码错误")

    def test_case_default_values(self):
        """测试案例默认值。"""
        case = AppealCase(case_id="CASE-003")

        self.assertEqual(case.evidence_provided, [])
        self.assertEqual(case.appeal_steps, [])
        self.assertEqual(case.related_rules, [])
        self.assertGreater(len(case.create_time), 0)


class TestCaseStore(unittest.TestCase):
    """测试 CaseStore 类。"""

    def setUp(self):
        """前置设置。"""
        # 使用临时目录
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test_cases.db")
        self.data_dir = self.temp_dir

    def tearDown(self):
        """清理。"""
        # 删除临时文件
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_store_json_initialization(self):
        """测试 JSON 存储初始化。"""
        store = CaseStore(data_dir=self.data_dir)
        self.assertTrue(os.path.exists(os.path.join(self.data_dir, "appeal_cases.json")))

    def test_store_sqlite_initialization(self):
        """测试 SQLite 存储初始化。"""
        store = CaseStore(db_path=self.db_path)
        self.assertIsNotNone(store._dbconn)

    def test_add_and_get_case(self):
        """测试添加和获取案例。"""
        store = CaseStore(db_path=self.db_path)

        case = AppealCase(
            case_id="CASE-001",
            patient_name="张三",
            denial_type="材料不全",
            appeal_result="成功",
        )

        store.add_case(case)
        retrieved = store.get_case("CASE-001")

        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.case_id, "CASE-001")
        self.assertEqual(retrieved.patient_name, "张三")
        self.assertEqual(retrieved.denial_type, "材料不全")

    def test_list_cases(self):
        """测试列出案例。"""
        store = CaseStore(db_path=self.db_path)

        # 添加多个案例
        for i in range(5):
            case = AppealCase(
                case_id=f"CASE-{i:03d}",
                patient_name=f"患者{i}",
                denial_type="材料不全" if i < 3 else "编码错误",
                appeal_result="成功" if i % 2 == 0 else "失败",
            )
            store.add_case(case)

        # 测试列出所有
        all_cases = store.list_cases(limit=100)
        self.assertEqual(len(all_cases), 5)

        # 测试筛选
        type_cases = store.list_cases(limit=100, denial_type="材料不全")
        self.assertEqual(len(type_cases), 3)

        result_cases = store.list_cases(limit=100, appeal_result="成功")
        self.assertEqual(len(result_cases), 3)

    def test_count_cases(self):
        """测试统计案例数量。"""
        store = CaseStore(db_path=self.db_path)

        for i in range(5):
            case = AppealCase(
                case_id=f"CASE-{i:03d}",
                denial_type="材料不全" if i < 3 else "编码错误",
                appeal_result="成功" if i % 2 == 0 else "失败",
            )
            store.add_case(case)

        total = store.count_cases()
        self.assertEqual(total, 5)

        type_count = store.count_cases(denial_type="材料不全")
        self.assertEqual(type_count, 3)

    def test_update_case(self):
        """测试更新案例。"""
        store = CaseStore(db_path=self.db_path)

        case = AppealCase(
            case_id="CASE-001",
            patient_name="张三",
            denial_type="材料不全",
            appeal_result="进行中",
        )
        store.add_case(case)

        # 更新案例
        store.update_case("CASE-001", {"appeal_result": "成功"})

        retrieved = store.get_case("CASE-001")
        self.assertEqual(retrieved.appeal_result, "成功")

    def test_delete_case(self):
        """测试删除案例。"""
        store = CaseStore(db_path=self.db_path)

        case = AppealCase(case_id="CASE-001", denial_type="材料不全")
        store.add_case(case)

        # 删除案例
        result = store.delete_case("CASE-001")
        self.assertTrue(result)

        # 验证删除
        retrieved = store.get_case("CASE-001")
        self.assertIsNone(retrieved)

    def test_get_success_rate(self):
        """测试获取申诉成功率。"""
        store = CaseStore(db_path=self.db_path)

        # 添加3个成功，2个失败
        for i in range(5):
            case = AppealCase(
                case_id=f"CASE-{i:03d}",
                appeal_result="成功" if i < 3 else "失败",
            )
            store.add_case(case)

        rate = store.get_success_rate()
        self.assertAlmostEqual(rate, 60.0)

    def test_get_statistics(self):
        """测试获取统计信息。"""
        store = CaseStore(db_path=self.db_path)

        # 添加不同类型和结果的案例
        test_cases = [
            {"id": "CASE-001", "type": "材料不全", "result": "成功"},
            {"id": "CASE-002", "type": "材料不全", "result": "成功"},
            {"id": "CASE-003", "type": "编码错误", "result": "失败"},
            {"id": "CASE-004", "type": "编码错误", "result": "失败"},
            {"id": "CASE-005", "type": "编码错误", "result": "进行中"},
        ]

        for tc in test_cases:
            case = AppealCase(
                case_id=tc["id"],
                denial_type=tc["type"],
                appeal_result=tc["result"],
            )
            store.add_case(case)

        stats = store.get_statistics()
        self.assertEqual(stats["total"], 5)
        self.assertIn("成功", stats["by_result"])
        self.assertIn("材料不全", stats["by_type"])


class TestRetrievalResult(unittest.TestCase):
    """测试 RetrievalResult 类。"""

    def test_result_to_dict(self):
        """测试检索结果转字典。"""
        case = AppealCase(case_id="CASE-001", denial_type="材料不全")
        result = RetrievalResult(
            case=case,
            relevance_score=85.5,
            match_reasons=["类型匹配", "成功案例"],
            keyword_matches=["材料", "不全"],
        )

        dict_result = result.to_dict()
        self.assertEqual(dict_result["relevance_score"], 85.5)
        self.assertEqual(dict_result["match_reasons"], ["类型匹配", "成功案例"])
        self.assertEqual(dict_result["keyword_matches"], ["材料", "不全"])


class TestCaseRetriever(unittest.TestCase):
    """测试 CaseRetriever 类。"""

    def setUp(self):
        """前置设置。"""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test_retriever.db")

    def tearDown(self):
        """清理。"""
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_retrieve_by_denial_type(self):
        """测试按拒付类型检索。"""
        store = CaseStore(db_path=self.db_path)
        retriever = CaseRetriever(store=store)

        # 添加案例
        for i in range(3):
            case = AppealCase(
                case_id=f"CASE-MATERIAL-{i:03d}",
                denial_type="材料不全",
                appeal_result="成功",
            )
            store.add_case(case)

        for i in range(2):
            case = AppealCase(
                case_id=f"CODE-ERROR-{i:03d}",
                denial_type="编码错误",
                appeal_result="失败",
            )
            store.add_case(case)

        # 检索材料不全案例
        results = retriever.retrieve_by_denial_type("材料不全", limit=10)
        self.assertGreater(len(results), 0)
        self.assertTrue(all(r.case.denial_type == "材料不全" for r in results))

    def test_retrieve_by_keywords(self):
        """测试按关键词检索。"""
        store = CaseStore(db_path=self.db_path)
        retriever = CaseRetriever(store=store)

        # 添加案例
        case = AppealCase(
            case_id="CASE-001",
            denial_reason="缺少术前检查报告和病历记录",
            argument_summary="提供完整的病历和检查记录",
            evidence_provided=["病历记录", "检查报告", "知情同意书"],
        )
        store.add_case(case)

        # 按关键词检索
        results = retriever.retrieve_by_keywords(["病历", "检查"], limit=10)
        self.assertGreater(len(results), 0)

    def test_retrieve_similar_cases(self):
        """测试综合检索相似案例。"""
        store = CaseStore(db_path=self.db_path)
        retriever = CaseRetriever(store=store)

        # 添加案例
        case = AppealCase(
            case_id="CASE-001",
            denial_type="材料不全",
            denial_reason="缺少术前检查报告",
            appeal_result="成功",
        )
        store.add_case(case)

        # 检索相似案例
        results = retriever.retrieve_similar_cases(
            denial_type="材料不全",
            denial_reason="缺少检查报告",
            limit=10,
        )
        self.assertGreater(len(results), 0)


class TestCaseAnalyzer(unittest.TestCase):
    """测试 CaseAnalyzer 类。"""

    def setUp(self):
        """前置设置。"""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test_analyzer.db")

    def tearDown(self):
        """清理。"""
        import gc
        gc.collect()  # 强制垃圾回收以释放数据库连接
        if os.path.exists(self.db_path):
            try:
                os.remove(self.db_path)
            except PermissionError:
                pass  # 忽略文件占用错误

    def test_analyze_suitability(self):
        """测试适用性分析。"""
        store = CaseStore(db_path=self.db_path)

        case = AppealCase(
            case_id="CASE-001",
            denial_type="材料不全",
            denial_reason="缺少术前检查报告",
            appeal_result="成功",
            argument_summary="提供完整病历记录以证明医疗行为规范性",
            evidence_provided=["病历记录", "检查报告", "知情同意书"],
            appeal_steps=["补充检查报告", "提交申诉", "沟通协调"],
        )
        store.add_case(case)

        analyzer = CaseAnalyzer(case)
        analysis = analyzer.analyze_suitability("材料不全", "缺少检查报告")

        self.assertGreater(analysis["suitability_score"], 0)
        # 检查适用性等级在有效范围内
        self.assertIn(analysis["suitability_level"], ["高度适用", "中度适用", "低度适用", "不适用"])
        self.assertGreater(analysis["confidence"], 0)

    def test_extract_success_factors(self):
        """测试提取成功因素。"""
        store = CaseStore(db_path=self.db_path)

        case = AppealCase(
            case_id="CASE-001",
            denial_type="材料不全",
            appeal_result="成功",
            evidence_provided=["病历记录", "检查报告", "知情同意书", "手术记录"],
            argument_summary="根据医保目录规定，术前检查是必要组成部分",
            appeal_steps=["补充材料", "提交申诉", "沟通协调"],
        )
        store.add_case(case)

        analyzer = CaseAnalyzer(case)
        factors = analyzer.extract_success_factors()

        self.assertGreater(len(factors["evidence_factors"]), 0)
        self.assertGreater(len(factors["argument_factors"]), 0)

    def test_get_appeal_strategy(self):
        """测试获取申诉策略。"""
        store = CaseStore(db_path=self.db_path)

        case = AppealCase(
            case_id="CASE-001",
            denial_type="材料不全",
            denial_amount=15000,  # 超过1万会有风险提示
            appeal_result="失败",
            evidence_provided=["病历记录"],
            argument_summary="提供完整病历",
        )
        store.add_case(case)

        analyzer = CaseAnalyzer(case)
        strategy = analyzer.get_appeal_strategy()

        # 检查风险提示和策略结构
        self.assertGreater(len(strategy["risk_warning"]), 0)
        self.assertIn("evidence_collection", strategy)
        self.assertIn("argument_points", strategy)


class TestLoadSampleCases(unittest.TestCase):
    """测试加载示例案例。"""

    def setUp(self):
        """前置设置。"""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test_samples.db")

    def tearDown(self):
        """清理。"""
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_load_sample_cases(self):
        """测试加载示例案例。"""
        store = CaseStore(db_path=self.db_path)

        # 使用示例文件
        sample_file = "data/mock_data/appeal_cases_sample.json"
        if os.path.exists(sample_file):
            count = load_sample_cases(store, sample_file)
            self.assertGreater(count, 0)


if __name__ == "__main__":
    unittest.main()
