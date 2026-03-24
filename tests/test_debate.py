"""辩论模拟器单元测试。"""

import json
import os
import sys
import unittest
from unittest.mock import patch, MagicMock

# 添加项目目录到 Python 路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.generator.debate_simulator import (
    DebateSimulator,
    DebateMessage,
    DebateTurn,
    DebateRoundResult,
    DebatePhase,
    DebateRecord,
    DebateTurnRecord,
    DebateStatistics,
    DebateStorage,
    AuditorRole,
    create_debate_simulator,
    get_debate_simulator,
    run_interactive_debate,
)


class TestAuditorRole(unittest.TestCase):
    """测试 AuditorRole 类。"""

    def test_get_personality_standard(self):
        """测试获取标准型审核员设定。"""
        personality = AuditorRole.get_personality("standard")
        self.assertEqual(personality["name"], "标准型审核员")
        self.assertIn("questioning_style", personality)

    def test_get_personality_strict(self):
        """测试获取严格型审核员设定。"""
        personality = AuditorRole.get_personality("strict")
        self.assertEqual(personality["name"], "严格型审核员")
        self.assertIn("common_questions", personality)

    def test_get_personality_unknown(self):
        """测试未知角色类型返回默认值。"""
        personality = AuditorRole.get_personality("unknown_type")
        self.assertEqual(personality["name"], "标准型审核员")

    def test_get_denial_questions_material(self):
        """测试获取材料不全的质疑问题。"""
        questions = AuditorRole.get_denial_questions("材料不全")
        self.assertGreater(len(questions), 0)
        self.assertIn("病历记录", questions[0])

    def test_get_denial_questions_coding(self):
        """测试获取编码错误的质疑问题。"""
        questions = AuditorRole.get_denial_questions("编码错误")
        self.assertGreater(len(questions), 0)
        self.assertIn("编码", questions[0])

    def test_generate_auditor_message_first_round(self):
        """测试生成第一轮审核员消息（质疑部分）。"""
        message = AuditorRole.generate_auditor_message(
            denial_type="材料不全",
            denial_reason="缺少术前检查记录",
            previous_rounds=[],
        )
        # 验证包含提问关键词
        self.assertIn("请问", message)
        self.assertIn("病历记录", message)

    def test_generate_auditor_message_follow_round(self):
        """测试生成后续轮次审核员消息。"""
        previous_rounds = [
            DebateTurnRecord(
                round_id=1,
                turn_role="auditor",
                message="Initial question",
                round_score=50.0,
            )
        ]

        message = AuditorRole.generate_auditor_message(
            denial_type="材料不全",
            denial_reason="缺少术前检查记录",
            previous_rounds=previous_rounds,
        )
        # 验证包含提问关键词
        self.assertIn("请问", message)
        self.assertIn("术前检查", message)


class TestDebateMessage(unittest.TestCase):
    """测试 DebateMessage 类。"""

    def test_init_default(self):
        """测试默认初始化。"""
        msg = DebateMessage(
            message_id="MSG-001",
            role="auditor",
            content="测试消息",
            timestamp="2024-01-01 12:00:00",
        )
        self.assertEqual(msg.message_id, "MSG-001")
        self.assertEqual(msg.role, "auditor")
        self.assertEqual(msg.content, "测试消息")
        self.assertEqual(msg.timestamp, "2024-01-01 12:00:00")
        self.assertEqual(msg.turn_type, "")
        self.assertEqual(msg.score, 0.0)

    def test_to_dict(self):
        """测试转换为字典。"""
        msg = DebateMessage(
            message_id="MSG-001",
            role="appellant",
            content="测试回应",
            timestamp="2024-01-01 12:00:00",
            turn_type="response",
            score=85.0,
        )
        msg_dict = msg.to_dict()

        self.assertEqual(msg_dict["message_id"], "MSG-001")
        self.assertEqual(msg_dict["role"], "appellant")
        self.assertEqual(msg_dict["turn_type"], "response")
        self.assertEqual(msg_dict["score"], 85.0)


class TestDebateTurnRecord(unittest.TestCase):
    """测试 DebateTurnRecord 类。"""

    def test_to_dict(self):
        """测试转换为字典。"""
        record = DebateTurnRecord(
            round_id=1,
            turn_role="auditor",
            message="测试问题",
            auditor_questions=["问题1"],
            appellant_responses=["回应1"],
            round_score=75.0,
            evaluator_notes="备注",
        )
        record_dict = record.to_dict()

        self.assertEqual(record_dict["round_id"], 1)
        self.assertEqual(record_dict["turn_role"], "auditor")
        self.assertEqual(record_dict["round_score"], 75.0)
        self.assertEqual(record_dict["evaluator_notes"], "备注")


class TestDebateRecord(unittest.TestCase):
    """测试 DebateRecord 类。"""

    def test_to_dict(self):
        """测试转换为字典。"""
        record = DebateRecord(
            record_id="DEB-001",
            case_id="CASE-001",
            denial_type="材料不全",
            denial_reason="缺少记录",
            start_time="2024-01-01 12:00:00",
            final_score=80.0,
            result="win",
            auditor_personality="standard",
        )

        record_dict = record.to_dict()

        self.assertEqual(record_dict["record_id"], "DEB-001")
        self.assertEqual(record_dict["case_id"], "CASE-001")
        self.assertEqual(record_dict["result"], "win")
        self.assertEqual(record_dict["final_score"], 80.0)

    def test_to_json(self):
        """测试转换为 JSON 字符串。"""
        record = DebateRecord(
            record_id="DEB-001",
            case_id="CASE-001",
            denial_type="材料不全",
            denial_reason="缺少记录",
            start_time="2024-01-01 12:00:00",
        )

        json_str = record.to_json()
        self.assertIsInstance(json_str, str)

        # 验证 JSON 可解析
        data = json.loads(json_str)
        self.assertEqual(data["record_id"], "DEB-001")


class TestDebateStatistics(unittest.TestCase):
    """测试 DebateStatistics 类。"""

    def test_to_dict(self):
        """测试转换为字典。"""
        stats = DebateStatistics(
            total_rounds=10,
            total_messages=50,
            avg_round_score=75.5,
            auditor_questions_count=20,
            successful_rebuttals=15,
            areas_improved=["政策依据"],
        )

        stats_dict = stats.to_dict()

        self.assertEqual(stats_dict["total_rounds"], 10)
        self.assertEqual(stats_dict["avg_round_score"], 75.5)
        self.assertIn("政策依据", stats_dict["areas_improved"])


class TestDebateSimulator(unittest.TestCase):
    """测试 DebateSimulator 类。"""

    def setUp(self):
        """测试前置：初始化辩论模拟器。"""
        self.simulator = create_debate_simulator(
            auditor_personality="standard",
            max_rounds=5,
            min_score_to_win=60.0,
        )

    def test_start_debate(self):
        """测试开始辩论。"""
        record_id = self.simulator.start_debate(
            denial_type="材料不全",
            denial_reason="缺少术前检查记录",
            case_id="CASE-001",
        )

        self.assertIsNotNone(record_id)
        self.assertTrue(record_id.startswith("DEB-"))
        self.assertEqual(self.simulator.current_round, 0)
        self.assertEqual(self.simulator.debate_record.denial_type, "材料不全")

    def test_start_debate_without_case_id(self):
        """测试开始辩论但未提供 case_id。"""
        record_id = self.simulator.start_debate(
            denial_type="编码错误",
            denial_reason="编码与病情不匹配",
        )

        self.assertIsNotNone(record_id)
        self.assertIn("CASE-", self.simulator.debate_record.case_id)

    def test_next_turn_auditor_round(self):
        """测试审核员回合。"""
        self.simulator.start_debate(
            denial_type="材料不全",
            denial_reason="缺少术前检查记录",
        )

        response = self.simulator.next_turn()

        # 审核员应回答质疑问题
        self.assertIn("请问", response)
        self.assertEqual(self.simulator.current_round, 1)
        self.assertEqual(len(self.simulator.conversation_history), 1)

    def test_next_turn_with_user_response(self):
        """测试带用户回应的回合。"""
        self.simulator.start_debate(
            denial_type="编码错误",
            denial_reason="编码不准确",
        )

        # 第一轮：审核员
        self.simulator.next_turn()

        # 第二轮：用户回应后，返回提示
        response = self.simulator.next_turn("编码是按照手术记录准确选择的")
        # 应该返回提示让用户进行回应
        self.assertIn("申辩", response)
        self.assertEqual(self.simulator.current_round, 2)

    def test_next_turn_max_rounds(self):
        """测试达到最大回合数。"""
        simulator = create_debate_simulator(max_rounds=2)

        simulator.start_debate(
            denial_type="材料不全",
            denial_reason="缺少记录",
        )

        # 进行两轮
        simulator.next_turn()
        simulator.next_turn("回应1")

        # 第三次调用应返回结束消息
        response = simulator.next_turn("回应2")
        # 验证包含最大回合的关键词
        self.assertIn("最大", response)
        self.assertIn("回合", response)

    def test_check_result_low_score(self):
        """测试低分情况的结果判定。"""
        self.simulator.start_debate(
            denial_type="材料不全",
            denial_reason="缺少记录",
        )

        # 模拟低分回应
        for _ in range(3):
            self.simulator.next_turn("不知道")
            self.simulator.next_turn("不清楚")

        result = self.simulator.check_result()
        self.assertEqual(result, DebateRoundResult.LOSE)

    def test_check_result_high_score(self):
        """测试高分情况的结果判定。"""
        self.simulator.start_debate(
            denial_type="编码错误",
            denial_reason="编码不准确",
        )

        # 模拟高分回应
        for _ in range(5):
            self.simulator.next_turn(
                "编码是按照手术记录准确选择的，符合医保规范，有完整的病历支持"
            )

        result = self.simulator.check_result()
        self.assertIn(result, [DebateRoundResult.WIN, DebateRoundResult.CONTINUE])

    def test_end_debate(self):
        """测试结束辩论。"""
        self.simulator.start_debate(
            denial_type="材料不全",
            denial_reason="缺少记录",
        )

        self.simulator.next_turn()
        self.simulator.next_turn("回应")
        self.simulator.next_turn()

        result = self.simulator.end_debate(result="draw")

        self.assertIsNotNone(result)
        self.assertEqual(result.record_id, self.simulator.debate_record.record_id)
        self.assertEqual(result.result, "draw")
        self.assertIsNotNone(result.end_time)

    def test_get_statistics(self):
        """测试获取统计信息。"""
        self.simulator.start_debate(
            denial_type="材料不全",
            denial_reason="缺少记录",
        )

        # 进行几轮辩论 - 使用一轮审核员一轮用户回应
        self.simulator.next_turn()
        # 用户回应
        self.simulator.next_turn("临床诊疗指南明确指出此诊疗行为是必要的，有充分的指征支持。")
        # 审核员回应
        self.simulator.next_turn()

        stats = self.simulator.get_statistics()

        self.assertGreater(stats.total_messages, 0)

    def test_evaluate_user_response_empty(self):
        """测试评估空回应。"""
        score = self.simulator._evaluate_user_response("")
        self.assertLess(score, 50.0)

    def test_evaluate_user_response_low_quality(self):
        """测试评估低质量回应。"""
        score = self.simulator._evaluate_user_response("不知道")
        self.assertLess(score, 50.0)

    def test_evaluate_user_response_high_quality(self):
        """测试评估高质量回应。"""
        response = (
            "根据《医保诊疗规范》第X条，本案例的编码选择符合规定。"
            "手术记录显示患者有明确的手术指征，ICD-10编码I21.1用于急性心肌梗死是准确的。"
            "病历记录完整，包括手术记录、麻醉记录和术后病程记录。"
        )
        score = self.simulator._evaluate_user_response(response)
        self.assertGreaterEqual(score, 60.0)

    def test_save_record(self):
        """测试保存辩论记录。"""
        self.simulator.start_debate(
            denial_type="材料不全",
            denial_reason="缺少记录",
            case_id="CASE-001",
        )

        self.simulator.next_turn()
        self.simulator.next_turn("回应")
        self.simulator.end_debate(result="draw")

        # 使用临时目录
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = self.simulator.save_record(save_dir=tmpdir)

            self.assertTrue(os.path.exists(file_path))
            self.assertTrue(file_path.endswith(".json"))

            # 验证文件内容
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            self.assertEqual(data["case_id"], "CASE-001")
            self.assertEqual(data["result"], "draw")

    def test_add_message(self):
        """测试添加消息。"""
        self.simulator.start_debate(
            denial_type="材料不全",
            denial_reason="缺少记录",
        )

        self.simulator._add_message("auditor", "测试消息", "introduction")

        # 注意：start_debate 已经添加了一条开场消息，所以现在应该是2条
        self.assertEqual(len(self.simulator.conversation_history), 2)
        self.assertEqual(self.simulator.conversation_history[-1].content, "测试消息")

    def test_evaluate_user_response_with_keywords(self):
        """测试回应中包含关键词的评分加成。"""
        response = "根据临床诊疗指南，这个诊疗行为是必要的。患者有明确的指征。"
        score = self.simulator._evaluate_user_response(response)
        # 评分至少为 60（基础分 50 + 指南关键词 15 - 长度略低于 500 得分）
        self.assertGreaterEqual(score, 60.0)

    def test_evaluate_user_response_negative_keywords(self):
        """测试回应中包含负面关键词的扣分。"""
        response = "我不太清楚，可能是医生的问题，大概记录缺失了。"
        score = self.simulator._evaluate_user_response(response)
        self.assertLess(score, 50.0)


class TestDebateStorage(unittest.TestCase):
    """测试 DebateStorage 类。"""

    def setUp(self):
        """测试前置：初始化存储。"""
        import tempfile
        self.tmpdir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmpdir, "test_debate.db")
        self.storage = DebateStorage(db_path=self.db_path)

    def tearDown(self):
        """测试后置：清理。"""
        import shutil
        if os.path.exists(self.tmpdir):
            shutil.rmtree(self.tmpdir)

    def test_save_record(self):
        """测试保存记录。"""
        record = DebateRecord(
            record_id="DEB-001",
            case_id="CASE-001",
            denial_type="材料不全",
            denial_reason="缺少记录",
            start_time="2024-01-01 12:00:00",
            final_score=80.0,
            result="win",
        )

        result = self.storage.save_record(record)
        self.assertTrue(result)

    def test_get_record(self):
        """测试获取记录。"""
        record = DebateRecord(
            record_id="DEB-002",
            case_id="CASE-002",
            denial_type="编码错误",
            denial_reason="编码不准确",
            start_time="2024-01-01 12:00:00",
            final_score=75.0,
            result="lose",
            auditor_personality="strict",
        )

        self.storage.save_record(record)

        retrieved = self.storage.get_record("DEB-002")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.record_id, "DEB-002")
        self.assertEqual(retrieved.denial_type, "编码错误")
        self.assertEqual(retrieved.result, "lose")

    def test_get_record_not_found(self):
        """测试获取不存在的记录。"""
        result = self.storage.get_record("NONEXISTENT")
        self.assertIsNone(result)

    def test_list_records(self):
        """测试列出记录。"""
        for i in range(3):
            record = DebateRecord(
                record_id=f"DEB-{i+1}",
                case_id=f"CASE-{i+1}",
                denial_type="材料不全",
                denial_reason="缺少记录",
                start_time=f"2024-01-0{i+1} 12:00:00",
                result="draw",
            )
            self.storage.save_record(record)

        records = self.storage.list_records(limit=10)
        self.assertEqual(len(records), 3)

    def test_list_records_with_filter(self):
        """测试带筛选的列出记录。"""
        for i in range(5):
            record = DebateRecord(
                record_id=f"DEB-{i+1}",
                case_id=f"CASE-{i+1}",
                denial_type="材料不全",
                denial_reason="缺少记录",
                start_time=f"2024-01-0{i+1} 12:00:00",
                result="draw" if i % 2 == 0 else "win",
            )
            self.storage.save_record(record)

        # 只获取 draw 类型
        records = self.storage.list_records(limit=10, result_filter="draw")
        self.assertEqual(len(records), 3)  # DEB-1, DEB-3, DEB-5


class TestUtilityFunctions(unittest.TestCase):
    """测试工具函数。"""

    def test_create_debate_simulator(self):
        """测试创建辩论模拟器。"""
        simulator = create_debate_simulator(
            auditor_personality="strict",
            max_rounds=15,
            min_score_to_win=70.0,
        )

        self.assertEqual(simulator.auditor_personality, "strict")
        self.assertEqual(simulator.max_rounds, 15)
        self.assertEqual(simulator.min_score_to_win, 70.0)

    @patch("src.generator.debate_simulator.create_debate_simulator")
    def test_get_debate_simulator_singleton(self, mock_create):
        """测试获取默认辩论模拟器（单例模式）。"""
        # 第一次调用
        from src.generator.debate_simulator import _default_debate_simulator
        old_value = _default_debate_simulator

        try:
            # 清除默认实例
            import src.generator.debate_simulator as ds
            ds._default_debate_simulator = None

            result = get_debate_simulator()
            self.assertIsNotNone(result)
            self.assertTrue(mock_create.called)

            # 第二次调用应返回相同实例
            mock_create.reset_mock()
            result2 = get_debate_simulator()
            self.assertEqual(result, result2)
            self.assertFalse(mock_create.called)

        finally:
            # 恢复
            ds._default_debate_simulator = old_value


if __name__ == '__main__':
    unittest.main(verbosity=2)
