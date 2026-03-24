"""上传历史记录存储测试。"""

import json
import os
import shutil
import tempfile
import unittest

from src.parser.parser_base import ClaimNotice
from src.storage.upload_history import (
    UploadHistoryStore,
    UploadRecord,
    _default_upload_store,
    get_upload_store,
    save_upload_from_notice,
)

# 重置全局状态
_default_upload_store = None


class TestUploadRecord(unittest.TestCase):
    """UploadRecord 数据模型测试。"""

    def test_default_values(self):
        """测试默认值。"""
        record = UploadRecord()
        self.assertEqual(record.record_id, "")
        self.assertEqual(record.filename, "")
        self.assertEqual(record.file_size, 0)
        self.assertEqual(record.patient_name, "")
        self.assertEqual(record.deny_reasons, [])
        self.assertEqual(record.action_history, [])

    def test_to_dict(self):
        """测试转换为字典。"""
        record = UploadRecord()
        record.record_id = "test_001"
        record.filename = "test.txt"
        record.file_size = 1024
        record.patient_name = "张三"
        record.deny_reasons = ["材料不全", "编码错误"]

        data = record.to_dict()

        self.assertEqual(data["record_id"], "test_001")
        self.assertEqual(data["filename"], "test.txt")
        self.assertEqual(data["file_size"], 1024)
        self.assertEqual(data["patient_name"], "张三")
        self.assertEqual(len(data["deny_reasons"]), 2)

    def test_add_action(self):
        """测试添加操作记录。"""
        record = UploadRecord()
        record.add_action("generate_strategy", {"strategy_id": "s1"})
        record.add_action("start_debate", {"debate_type": "材料不全"})

        self.assertEqual(len(record.action_history), 2)
        self.assertEqual(record.action_history[0]["action"], "generate_strategy")
        self.assertEqual(record.action_history[1]["action"], "start_debate")

    def test_from_dict(self):
        """测试从字典创建实例。"""
        data = {
            "record_id": "test_002",
            "filename": "test.pdf",
            "file_size": 2048,
            "patient_name": "李四",
            "deny_reasons": ["超限用药"],
            "analyze_result": {"key": "value"},
            "action_history": [{"action": "generate_strategy", "timestamp": "2024-01-01"}],
        }

        record = UploadRecord.from_dict(data)

        self.assertEqual(record.record_id, "test_002")
        self.assertEqual(record.filename, "test.pdf")
        self.assertEqual(record.file_size, 2048)
        self.assertEqual(len(record.action_history), 1)


class TestUploadHistoryStore(unittest.TestCase):
    """UploadHistoryStore 存储类测试。"""

    def setUp(self):
        """设置测试环境。"""
        # 使用临时目录
        self.temp_dir = tempfile.mkdtemp()
        self.store = UploadHistoryStore(data_dir=self.temp_dir)

    def tearDown(self):
        """清理测试环境。"""
        # 清理临时文件
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_add_upload(self):
        """测试添加上传记录。"""
        record = UploadRecord()
        record.record_id = "upload_001"
        record.filename = "test.txt"
        record.file_size = 1024

        result = self.store.add_upload(record)
        self.assertTrue(result)

    def test_get_upload(self):
        """测试获取上传记录。"""
        record = UploadRecord()
        record.record_id = "upload_002"
        record.filename = "test.txt"
        record.patient_name = "张三"

        self.store.add_upload(record)

        retrieved = self.store.get_upload("upload_002")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.filename, "test.txt")
        self.assertEqual(retrieved.patient_name, "张三")

    def test_get_upload_not_found(self):
        """测试获取不存在的记录。"""
        result = self.store.get_upload("non_existent")
        self.assertIsNone(result)

    def test_list_uploads(self):
        """测试列出上传记录。"""
        for i in range(5):
            record = UploadRecord()
            record.record_id = f"upload_{i}"
            record.filename = f"test_{i}.txt"
            self.store.add_upload(record)

        uploads = self.store.list_uploads(limit=10)
        self.assertEqual(len(uploads), 5)

    def test_list_uploads_with_filter(self):
        """测试带筛选的列出。"""
        record1 = UploadRecord()
        record1.record_id = "upload_001"
        record1.filename = "test1.txt"
        record1.patient_name = "张三"
        self.store.add_upload(record1)

        record2 = UploadRecord()
        record2.record_id = "upload_002"
        record2.filename = "test2.txt"
        record2.patient_name = "李四"
        self.store.add_upload(record2)

        # 筛选张三的记录
        uploads = self.store.list_uploads(limit=10, patient_name="张三")
        self.assertEqual(len(uploads), 1)
        self.assertEqual(uploads[0].patient_name, "张三")

    def test_count_uploads(self):
        """测试统计上传记录数量。"""
        for i in range(3):
            record = UploadRecord()
            record.record_id = f"upload_{i}"
            self.store.add_upload(record)

        count = self.store.count_uploads()
        self.assertEqual(count, 3)

    def test_update_upload(self):
        """测试更新上传记录。"""
        record = UploadRecord()
        record.record_id = "upload_003"
        record.filename = "original.txt"
        self.store.add_upload(record)

        result = self.store.update_upload("upload_003", {"filename": "updated.txt"})
        self.assertTrue(result)

        retrieved = self.store.get_upload("upload_003")
        self.assertEqual(retrieved.filename, "updated.txt")

    def test_delete_upload(self):
        """测试删除上传记录。"""
        record = UploadRecord()
        record.record_id = "upload_004"
        record.filename = "to_delete.txt"
        self.store.add_upload(record)

        result = self.store.delete_upload("upload_004")
        self.assertTrue(result)

        retrieved = self.store.get_upload("upload_004")
        self.assertIsNone(retrieved)

    def test_get_statistics(self):
        """测试获取统计信息。"""
        # 添加不同医院的记录
        for hospital in ["医院A", "医院A", "医院B"]:
            record = UploadRecord()
            record.record_id = f"upload_{hospital}"
            record.hospital_name = hospital
            record.deny_reasons = ["材料不全"]
            self.store.add_upload(record)

        stats = self.store.get_statistics()

        self.assertIn("total", stats)
        self.assertIn("by_hospital", stats)
        self.assertIn("医院A", stats["by_hospital"])
        self.assertEqual(stats["by_hospital"]["医院A"], 2)


class TestSaveUploadFromNotice(unittest.TestCase):
    """save_upload_from_notice 函数测试。"""

    def setUp(self):
        """设置测试环境。"""
        self.temp_dir = tempfile.mkdtemp()
        # 使用独立的存储实例，避免全局单例冲突
        self.store = UploadHistoryStore(data_dir=self.temp_dir)

    def tearDown(self):
        """清理测试环境。"""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_save_upload_from_notice(self):
        """测试从 ClaimNotice 创建上传记录。"""
        notice = ClaimNotice()
        notice.hospital_name = "测试医院"
        notice.patient_name = "测试患者"
        notice.medical_record_id = "MR001"
        notice.deny_reasons = ["编码错误"]
        notice.deny_amount = 1000.0
        notice.raw_text = "测试拒付通知"

        # 使用独立存储实例
        temp_dir = tempfile.mkdtemp()
        store = UploadHistoryStore(data_dir=temp_dir)

        record = save_upload_from_notice(notice, "test.txt", 1024)
        shutil.rmtree(temp_dir, ignore_errors=True)

        self.assertIsNotNone(record.record_id)
        self.assertEqual(record.hospital_name, "测试医院")
        self.assertEqual(record.patient_name, "测试患者")
        self.assertEqual(record.deny_amount, 1000.0)
        self.assertIn("编码错误", record.deny_reasons)


class TestIntegration(unittest.TestCase):
    """集成测试。"""

    def setUp(self):
        """设置测试环境。"""
        self.temp_dir = tempfile.mkdtemp()
        # 使用独立的存储实例，避免全局单例冲突
        self.store = UploadHistoryStore(data_dir=self.temp_dir)

    def tearDown(self):
        """清理测试环境。"""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_full_workflow(self):
        """测试完整工作流：添加、查询、更新、删除。"""
        # 1. 添加记录
        record = UploadRecord()
        record.record_id = "full_workflow_test"
        record.filename = "workflow.txt"
        record.file_size = 512
        record.patient_name = "workflow"
        record.hospital_name = "Workflow医院"
        record.deny_reasons = ["材料不全", "超限用药"]

        self.assertTrue(self.store.add_upload(record))

        # 2. 查询记录
        retrieved = self.store.get_upload("full_workflow_test")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.patient_name, "workflow")

        # 3. 更新记录
        self.store.update_upload(
            "full_workflow_test",
            {"patient_name": "Workflow User", "action_history": [{"action": "generate_strategy"}]}
        )

        updated = self.store.get_upload("full_workflow_test")
        self.assertEqual(updated.patient_name, "Workflow User")
        self.assertEqual(len(updated.action_history), 1)

        # 4. 列出记录
        uploads = self.store.list_uploads(limit=10, patient_name="Workflow User")
        self.assertEqual(len(uploads), 1)

        # 5. 统计
        stats = self.store.get_statistics()
        self.assertEqual(stats["total"], 1)

        # 6. 删除记录
        self.assertTrue(self.store.delete_upload("full_workflow_test"))
        self.assertIsNone(self.store.get_upload("full_workflow_test"))


if __name__ == '__main__':
    unittest.main()
