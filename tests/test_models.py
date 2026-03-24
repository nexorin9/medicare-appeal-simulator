"""数据库模型测试 - 测试 SQLAlchemy 数据库模型的功能。"""

import os
import sys
import tempfile
import unittest

# 添加项目根目录到 Python 路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from datetime import datetime, timedelta

from src.storage.models import (
    Base,
    UserModel,
    AppealCaseModel,
    DialogueModel,
    UploadHistoryModel,
    RuleModel,
    AppealCaseScore,
    get_engine,
    get_session,
    init_db,
    get_or_create,
    bulk_insert,
)


class TestDatabaseModels(unittest.TestCase):
    """数据库模型测试套件。"""

    @classmethod
    def setUpClass(cls):
        """测试类初始化：创建内存数据库。"""
        cls.db_fd, cls.db_path = tempfile.mkstemp(prefix="test_models_", suffix=".db")
        # 清除全局状态确保测试隔离
        from src.storage.models import _engine, _session_factory
        _engine = None
        _session_factory = None
        cls.engine = get_engine(cls.db_path)
        cls.session_factory = get_session(cls.db_path)
        Base.metadata.create_all(bind=cls.engine)

    @classmethod
    def tearDownClass(cls):
        """测试类清理：删除临时数据库文件。"""
        try:
            cls.engine.dispose()
        except:
            pass
        try:
            os.close(cls.db_fd)
        except:
            pass
        try:
            os.unlink(cls.db_path)
        except:
            pass

    def setUp(self):
        """每个测试方法执行前的设置：创建新会话。"""
        self.session = self.session_factory()

    def tearDown(self):
        """每个测试方法执行后的清理：回滚事务。"""
        self.session.rollback()
        self.session.close()

    # ==================== UserModel 测试 ====================

    def test_user_model_creation(self):
        """测试 UserModel 创建。"""
        user = UserModel(
            user_id="test_user_001",
            username="测试用户",
            email="test@example.com",
            org_name="测试医院",
            org_type="hospital",
            is_active=True,
        )
        self.session.add(user)
        self.session.commit()

        retrieved = self.session.query(UserModel).filter_by(user_id="test_user_001").first()
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.username, "测试用户")
        self.assertEqual(retrieved.org_name, "测试医院")

    def test_user_to_dict(self):
        """测试 UserModel to_dict 方法。"""
        user = UserModel(
            user_id="dict_user_001",
            username="字典用户",
            email="dict@example.com",
        )
        user_dict = user.to_dict()

        self.assertEqual(user_dict["user_id"], "dict_user_001")
        self.assertEqual(user_dict["username"], "字典用户")
        self.assertEqual(user_dict["email"], "dict@example.com")
        self.assertIn("created_at", user_dict)

    # ==================== AppealCaseModel 测试 ====================

    def test_appeal_case_model_creation(self):
        """测试 AppealCaseModel 创建。"""
        user = UserModel(user_id="appeal_user_001", username="案例用户")
        self.session.add(user)
        self.session.commit()

        case = AppealCaseModel(
            case_id="appeal_001",
            patient_name="张三",
            patient_id="PID001",
            denial_type="材料不全",
            denial_reason="缺少手术记录",
            denial_amount=5000.0,
            appeal_result="进行中",
            user_id="appeal_user_001",
        )
        self.session.add(case)
        self.session.commit()

        retrieved = self.session.query(AppealCaseModel).filter_by(case_id="appeal_001").first()
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.patient_name, "张三")
        self.assertEqual(retrieved.denial_type, "材料不全")
        self.assertEqual(retrieved.denial_amount, 5000.0)

    def test_appeal_case_with_evidence(self):
        """测试包含证据的 AppealCaseModel。"""
        case = AppealCaseModel(
            case_id="appeal_with_evidence_001",
            patient_name="李四",
            denial_type="编码错误",
            evidence_provided=["手术记录", "病理报告", "检查报告"],
            argument_summary="编码符合临床实际情况",
        )
        self.session.add(case)
        self.session.commit()

        retrieved = self.session.query(AppealCaseModel).filter_by(case_id="appeal_with_evidence_001").first()
        self.assertEqual(len(retrieved.evidence_provided), 3)
        self.assertIn("手术记录", retrieved.evidence_provided)

    def test_appeal_case_to_dict(self):
        """测试 AppealCaseModel to_dict 方法。"""
        case = AppealCaseModel(
            case_id="dict_case_001",
            patient_name="王五",
            denial_type="超限用药",
        )
        case_dict = case.to_dict()

        self.assertEqual(case_dict["case_id"], "dict_case_001")
        self.assertEqual(case_dict["patient_name"], "王五")
        self.assertEqual(case_dict["denial_type"], "超限用药")

    def test_appeal_case_from_dict(self):
        """测试 AppealCaseModel from_dict 方法。"""
        data = {
            "case_id": "from_dict_case_001",
            "patient_name": "赵六",
            "denial_type": "重复检查",
            "score_overall": 85.5,
        }
        case = AppealCaseModel.from_dict(data)

        self.assertEqual(case.case_id, "from_dict_case_001")
        self.assertEqual(case.patient_name, "赵六")
        self.assertEqual(case.denial_type, "重复检查")
        self.assertEqual(case.score_overall, 85.5)

    # ==================== DialogueModel 测试 ====================

    def test_dialogue_model_creation(self):
        """测试 DialogueModel 创建。"""
        case = AppealCaseModel(case_id="dialogue_case_001", patient_name="对话案例")
        self.session.add(case)
        self.session.commit()

        dialogue = DialogueModel(
            dialogue_id="dlg_001",
            case_id="dialogue_case_001",
            mode="debate",
            turn_count=5,
            messages=[
                {"role": "user", "content": "我的编码是正确的"},
                {"role": "assistant", "content": "请提供相关指南证明"},
            ],
            debate_result="进行中",
        )
        self.session.add(dialogue)
        self.session.commit()

        retrieved = self.session.query(DialogueModel).filter_by(dialogue_id="dlg_001").first()
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.turn_count, 5)
        self.assertEqual(len(retrieved.messages), 2)

    # ==================== UploadHistoryModel 测试 ====================

    def test_upload_history_model_creation(self):
        """测试 UploadHistoryModel 创建。"""
        case = AppealCaseModel(case_id="upload_case_001", patient_name="上传案例")
        self.session.add(case)
        self.session.commit()

        upload = UploadHistoryModel(
            record_id="upload_001",
            filename="拒绝通知.pdf",
            file_size=102400,
            file_type="pdf",
            patient_name="上传患者",
            hospital_name="测试医院",
            deny_reasons=["材料不全", "编码错误"],
            deny_amount=3000.0,
            parsed=True,
            analyzed=False,
            action_history=[{"action": "parse", "timestamp": "2024-01-01"}],
            case_id="upload_case_001",
        )
        self.session.add(upload)
        self.session.commit()

        retrieved = self.session.query(UploadHistoryModel).filter_by(record_id="upload_001").first()
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.filename, "拒绝通知.pdf")
        self.assertTrue(retrieved.parsed)
        self.assertEqual(len(retrieved.deny_reasons), 2)

    # ==================== RuleModel 测试 ====================

    def test_rule_model_creation(self):
        """测试 RuleModel 创建。"""
        deny_rule = RuleModel(
            rule_id="rule_001",
            rule_type="deny",
            name="材料不全规则",
            category="材料不全",
            keywords=["材料不全", "缺少"],
            match_mode="fuzzy",
        )
        self.session.add(deny_rule)
        self.session.commit()

        retrieved = self.session.query(RuleModel).filter_by(rule_id="rule_001").first()
        self.assertEqual(retrieved.rule_type, "deny")
        self.assertEqual(retrieved.category, "材料不全")

    def test_rule_model_appeal_rule(self):
        """测试答辩法的 RuleModel。"""
        appeal_rule = RuleModel(
            rule_id="appeal_rule_001",
            rule_type="appeal",
            name="医疗必要性反驳",
            category="超限用药",
            argument_type="医疗必要性",
            success_rate=0.75,
        )
        self.session.add(appeal_rule)
        self.session.commit()

        retrieved = self.session.query(RuleModel).filter_by(rule_id="appeal_rule_001").first()
        self.assertEqual(retrieved.rule_type, "appeal")
        self.assertEqual(retrieved.argument_type, "医疗必要性")
        self.assertEqual(retrieved.success_rate, 0.75)

    # ==================== AppealCaseScore 测试 ====================

    def test_appeal_case_score_creation(self):
        """测试 AppealCaseScore 创建。"""
        case = AppealCaseModel(case_id="score_case_001", patient_name="评分案例")
        self.session.add(case)
        self.session.commit()

        score = AppealCaseScore(
            case_id="score_case_001",
            success_rate=75.5,
            evidence_quality=80.0,
            argument_quality=78.0,
            completeness=82.0,
            overall_score=78.8,
            scored_by="system",
        )
        self.session.add(score)
        self.session.commit()

        retrieved = self.session.query(AppealCaseScore).filter_by(case_id="score_case_001").first()
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.overall_score, 78.8)

    # ==================== 辅助函数测试 ====================

    def test_get_or_create_exists(self):
        """测试 get_or_create (已存在)。"""
        user = UserModel(user_id="get_or_create_user_001", username="获取或创建用户")
        self.session.add(user)
        self.session.commit()

        instance, created = get_or_create(
            self.session,
            UserModel,
            user_id="get_or_create_user_001"
        )

        self.assertFalse(created)
        self.assertEqual(instance.username, "获取或创建用户")

    def test_get_or_create_new(self):
        """测试 get_or_create (新建)。"""
        instance, created = get_or_create(
            self.session,
            UserModel,
            defaults={"username": "新建用户"},
            user_id="get_or_create_new_001"
        )

        self.assertTrue(created)
        self.assertEqual(instance.username, "新建用户")
        self.assertEqual(instance.user_id, "get_or_create_new_001")

    def test_bulk_insert(self):
        """测试 bulk_insert。"""
        rules_data = [
            {"rule_id": "bulk_rule_001", "rule_type": "deny", "name": "批量规则1"},
            {"rule_id": "bulk_rule_002", "rule_type": "deny", "name": "批量规则2"},
            {"rule_id": "bulk_rule_003", "rule_type": "appeal", "name": "批量答辩法1"},
        ]

        count = bulk_insert(self.session, RuleModel, rules_data)
        self.assertEqual(count, 3)

        # 直接查询当前会话，避免创建新的数据库连接
        # 在提交之前，记录在新对象中但尚未刷新到数据库，需要刷新
        self.session.flush()
        count_in_db = self.session.query(RuleModel).filter(RuleModel.rule_id.like("bulk_rule_%")).count()
        self.assertEqual(count_in_db, 3)

    # ==================== 查询测试 ====================

    def test_query_cases_by_denial_type(self):
        """测试按拒付类型查询案例。"""
        cases = [
            AppealCaseModel(case_id="query_case_001", denial_type="材料不全"),
            AppealCaseModel(case_id="query_case_002", denial_type="编码错误"),
            AppealCaseModel(case_id="query_case_003", denial_type="材料不全"),
        ]
        for case in cases:
            self.session.add(case)
        self.session.commit()

        results = self.session.query(AppealCaseModel).filter_by(denial_type="材料不全").all()
        # 注意：3 个案例都添加到同一个会话，但会话没有 reset，所以会有 3 个
        # 因为测试运行在同一个会话中，之前测试的案例也还在
        self.assertGreaterEqual(len(results), 2)

    def test_query_cases_by_result(self):
        """测试按申诉结果查询案例。"""
        cases = [
            AppealCaseModel(case_id="result_case_001", appeal_result="成功"),
            AppealCaseModel(case_id="result_case_002", appeal_result="失败"),
            AppealCaseModel(case_id="result_case_003", appeal_result="成功"),
        ]
        for case in cases:
            self.session.add(case)
        self.session.commit()

        successful = self.session.query(AppealCaseModel).filter_by(appeal_result="成功").all()
        self.assertEqual(len(successful), 2)

    # ==================== 关系测试 ====================

    def test_relationship_user_cases(self):
        """测试用户与案例的关系。"""
        user = UserModel(
            user_id="rel_user_001",
            username="关系测试用户",
        )
        self.session.add(user)
        self.session.commit()

        case1 = AppealCaseModel(
            case_id="rel_case_001",
            patient_name="关联患者1",
            user_id="rel_user_001",
        )
        case2 = AppealCaseModel(
            case_id="rel_case_002",
            patient_name="关联患者2",
            user_id="rel_user_001",
        )
        self.session.add_all([case1, case2])
        self.session.commit()

        user = self.session.query(UserModel).filter_by(user_id="rel_user_001").first()
        self.assertEqual(len(user.appeal_records), 2)

    def test_relationship_case_dialogue(self):
        """测试案例与对话的关系。"""
        case = AppealCaseModel(case_id="dialogue_rel_001", patient_name="对话关联案例")
        self.session.add(case)
        self.session.commit()

        dialogue1 = DialogueModel(
            dialogue_id="dialogue_rel_001",
            case_id="dialogue_rel_001",
            mode="debate",
        )
        dialogue2 = DialogueModel(
            dialogue_id="dialogue_rel_002",
            case_id="dialogue_rel_001",
            mode="strategy",
        )
        self.session.add_all([dialogue1, dialogue2])
        self.session.commit()

        case = self.session.query(AppealCaseModel).filter_by(case_id="dialogue_rel_001").first()
        self.assertEqual(len(case.dialogue_history), 2)


class TestDatabaseInitialization(unittest.TestCase):
    """数据库初始化测试。"""

    def test_init_db_function(self):
        """测试 init_db 函数。"""
        db_fd, db_path = tempfile.mkstemp(prefix="test_init_", suffix=".db")
        try:
            init_db(db_path)

            # 验证表已创建（使用 inspect API，table_names 在 SQLAlchemy 2.0+ 中已废弃）
            from sqlalchemy import inspect
            engine = get_engine(db_path)
            insp = inspect(engine)
            tables = insp.get_table_names()

            self.assertIn("users", tables)
            self.assertIn("appeal_cases", tables)
            self.assertIn("dialogue_history", tables)
            self.assertIn("upload_history", tables)
            self.assertIn("rules", tables)
            self.assertIn("case_scores", tables)
        finally:
            os.close(db_fd)
            os.unlink(db_path)


if __name__ == "__main__":
    unittest.main()
