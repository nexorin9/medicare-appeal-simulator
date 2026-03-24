"""统计页面单元测试 - 医保申诉模拟器。

测试统计页面的数据计算和展示功能。
"""

import json
import os
import sys
import unittest
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 确保在项目根目录运行
PROJECT_ROOT = Path(__file__).parent.parent
os.chdir(PROJECT_ROOT)


class TestStatisticsData(unittest.TestCase):
    """测试统计数据计算功能。"""

    def test_statistics_basic_structure(self):
        """测试统计信息基本结构。"""
        from src.storage.case_store import CaseStore

        store = CaseStore(data_dir="data/mock_data")
        stats = store.get_statistics()

        # 检查必需的字段
        self.assertIn("total", stats)
        self.assertIn("by_result", stats)
        self.assertIn("by_type", stats)
        self.assertIn("monthly", stats)
        self.assertIn("success_rate", stats)

        # 检查数据类型
        self.assertIsInstance(stats["total"], int)
        self.assertIsInstance(stats["by_result"], dict)
        self.assertIsInstance(stats["by_type"], dict)
        self.assertIsInstance(stats["monthly"], dict)
        self.assertIsInstance(stats["success_rate"], float)


class TestStatisticsPageRendering(unittest.TestCase):
    """测试统计页面 HTML 渲染。"""

    def setUp(self):
        """测试前准备。"""
        from flask import Flask
        from webapp.app import create_app

        # 创建测试应用
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def test_statistics_page_status(self):
        """测试统计页面返回状态码。"""
        response = self.client.get("/statistics")
        self.assertEqual(response.status_code, 200)

    def test_statistics_page_contains_title(self):
        """测试统计页面是否包含标题。"""
        response = self.client.get("/statistics")
        content = response.data.decode("utf-8")
        self.assertIn("统计信息", content)

    def test_statistics_page_contains_charts(self):
        """测试统计页面是否包含图表容器。"""
        response = self.client.get("/statistics")
        content = response.data.decode("utf-8")

        # 检查是否包含 ECharts 容器
        self.assertIn("echarts-container", content)
        self.assertIn("denialTypeChart", content)
        self.assertIn("appealResultChart", content)
        self.assertIn("monthlyTrendChart", content)
        self.assertIn("departmentChart", content)

    def test_statistics_page_contains_statistics_cards(self):
        """测试统计页面是否包含统计卡片。"""
        response = self.client.get("/statistics")
        content = response.data.decode("utf-8")

        # 检查是否包含统计卡片相关元素
        self.assertIn("stats-card", content)
        self.assertIn("历史案例总数", content)
        self.assertIn("平均申诉成功率", content)

    def test_statistics_page_contains_export_buttons(self):
        """测试统计页面是否包含导出按钮。"""
        response = self.client.get("/statistics")
        content = response.data.decode("utf-8")

        self.assertIn("导出为 CSV", content)
        self.assertIn("导出为 Excel", content)

    def test_statistics_page_contains_data_table(self):
        """测试统计页面是否包含数据表格。"""
        response = self.client.get("/statistics")
        content = response.data.decode("utf-8")

        self.assertIn("拒付类型", content)
        self.assertIn("申诉结果", content)

    def test_statistics_api_endpoint(self):
        """测试统计 API 端点。"""
        response = self.client.get("/api/get_statistics")
        self.assertEqual(response.status_code, 200)

        data = response.get_json()
        self.assertTrue(data.get("success"))
        self.assertIn("data", data)
        self.assertIn("total", data["data"])


class TestStatisticsDataExport(unittest.TestCase):
    """测试统计数据导出功能。"""

    def test_statistics_export_basic(self):
        """测试导出数据基本结构。"""
        from src.storage.case_store import CaseStore
        import json

        store = CaseStore(data_dir="data/mock_data")
        stats = store.get_statistics()

        # 验证数据可以转换为 JSON
        json_str = json.dumps(stats, ensure_ascii=False)
        self.assertIsInstance(json_str, str)

        # 验证 JSON 可以解析
        parsed = json.loads(json_str)
        self.assertIn("total", parsed)


def run_tests():
    """运行所有测试。"""
    unittest.main(verbosity=2)


if __name__ == "__main__":
    run_tests()
