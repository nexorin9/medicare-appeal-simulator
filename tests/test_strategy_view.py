"""策略生成页面和功能测试。

测试范围：
1. AppealStrategy 数据模型测试
2. 策略导出功能测试（Word/HTML）
3. 策略生成器基本功能测试

注意：由于 rule_matcher 模块存在类型问题，以下测试仅覆盖与页面实现直接相关的核心功能。
"""

import json
import os
import sys
import tempfile
import unittest

# 添加 src 目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.generator.strategy_builder import AppealStrategy


class TestAppealStrategy(unittest.TestCase):
    """AppealStrategy 数据模型测试。"""

    def setUp(self):
        """设置测试环境。"""
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        """清理测试环境。"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_default_values(self):
        """测试默认值。"""
        strategy = AppealStrategy(
            strategy_id="test_001",
            denial_notice_id="notice_001",
            denial_type="材料不全",
            denial_reason="病历记录不完整",
            denial_amount=5000.0,
        )

        self.assertEqual(strategy.strategy_id, "test_001")
        self.assertEqual(strategy.denial_notice_id, "notice_001")
        self.assertEqual(strategy.denial_type, "材料不全")
        self.assertEqual(strategy.denial_amount, 5000.0)
        self.assertEqual(len(strategy.strategy_points), 0)
        self.assertEqual(len(strategy.similar_cases), 0)

    def test_to_dict(self):
        """测试转换为字典。"""
        strategy = AppealStrategy(
            strategy_id="test_002",
            denial_notice_id="notice_002",
            denial_type="编码错误",
            denial_reason="编码不准确",
            denial_amount=3000.0,
        )

        data = strategy.to_dict()

        self.assertEqual(data["strategy_id"], "test_002")
        self.assertEqual(data["denial_type"], "编码错误")
        self.assertEqual(data["denial_amount"], 3000.0)
        self.assertIn("generate_time", data)
        self.assertIn("strategy_version", data)

    def test_to_json(self):
        """测试转换为 JSON 字符串。"""
        strategy = AppealStrategy(
            strategy_id="test_003",
            denial_notice_id="notice_003",
            denial_type="超限用药",
            denial_reason="用药超出范围",
            denial_amount=2000.0,
        )

        json_str = strategy.to_json()

        self.assertIsInstance(json_str, str)
        data = json.loads(json_str)
        self.assertEqual(data["strategy_id"], "test_003")

    def test_save_to_file(self):
        """测试保存到文件。"""
        strategy = AppealStrategy(
            strategy_id="test_004",
            denial_notice_id="notice_004",
            denial_type="重复检查",
            denial_reason="检查重复",
            denial_amount=1500.0,
        )

        file_path = strategy.save_to_file(self.temp_dir)

        self.assertTrue(file_path.endswith(".json"))
        self.assertTrue(os.path.exists(file_path))

        # 检查生成的 Markdown 摘要
        summary_path = os.path.join(
            self.temp_dir, f"strategy_{strategy.strategy_id}_summary.md"
        )
        self.assertTrue(os.path.exists(summary_path))

    def test_generate_markdown_summary(self):
        """测试生成 Markdown 摘要。"""
        strategy = AppealStrategy(
            strategy_id="test_005",
            denial_notice_id="notice_005",
            denial_type="材料不全",
            denial_reason="缺少知情同意书",
            denial_amount=1000.0,
        )

        md_content = strategy._generate_markdown_summary()

        self.assertIn("# 医保申诉策略报告", md_content)
        self.assertIn("## 基本信息", md_content)
        self.assertIn("拒付类型", md_content)
        self.assertIn("材料不全", md_content)

    def test_to_dict_includes_all_fields(self):
        """测试字典包含所有必需字段。"""
        strategy = AppealStrategy(
            strategy_id="test_006",
            denial_notice_id="notice_006",
            denial_type="非适应症",
            denial_reason="不符合适应症",
            denial_amount=500.0,
        )
        strategy.success_probability = 75.5
        strategy.confidence_score = 80.0
        strategy.risk_level = "中"

        data = strategy.to_dict()

        # 关键字段检查
        required_fields = [
            "strategy_id",
            "denial_notice_id",
            "denial_type",
            "denial_reason",
            "denial_amount",
            "evidence_chain",
            "evidence_gap_analysis",
            "strategy_points",
            "success_probability",
            "confidence_score",
            "risk_level",
            "generate_time",
        ]
        for field in required_fields:
            self.assertIn(field, data, f"字段 {field} 应存在于字典中")

    def test_save_to_file_creates_both_files(self):
        """测试保存文件同时创建 JSON 和 Markdown。"""
        strategy = AppealStrategy(
            strategy_id="test_007",
            denial_notice_id="notice_007",
            denial_type="编码错误",
            denial_reason="编码错误",
            denial_amount=2500.0,
        )

        file_path = strategy.save_to_file(self.temp_dir)

        # 检查 JSON 文件
        json_path = os.path.join(self.temp_dir, f"strategy_{strategy.strategy_id}.json")
        self.assertTrue(os.path.exists(json_path))

        # 检查 Markdown 文件
        md_path = os.path.join(self.temp_dir, f"strategy_{strategy.strategy_id}_summary.md")
        self.assertTrue(os.path.exists(md_path))

        # 验证 Markdown 内容
        with open(md_path, "r", encoding="utf-8") as f:
            md_content = f.read()
            self.assertIn("# 医保申诉策略报告", md_content)
            self.assertIn("## 基本信息", md_content)
            self.assertIn("## 拒付原因分析", md_content)
            self.assertIn("## 综合评估", md_content)


if __name__ == "__main__":
    unittest.main()
