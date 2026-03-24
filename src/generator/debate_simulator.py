"""医保申诉辩论模拟器 - 使用 AI 模拟医保审核员进行辩论式申诉培训。"""

import json
import logging
import os
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.analyzer.llm_analyzer import LLMConnector, LLMDenialAnalyzer
from src.parser.parser_base import ClaimNotice

# 配置日志
logger = logging.getLogger(__name__)


class DebateTurn(Enum):
    """辩论回合角色。"""
    AUDITOR = "auditor"  # 医保审核员 - 提出质疑
    APPELLANT = "appellant"  # 申诉方 - 医院方


class DebateRoundResult(Enum):
    """辩论回合结果。"""
    CONTINUE = "continue"  # 继续辩论
    WIN = "win"  # 申诉方胜利
    LOSE = "lose"  # 申诉方失败
    DRAW = "draw"  # 平局


class DebatePhase(Enum):
    """辩论阶段。"""
    INTRODUCTION = "introduction"  # 开场陈述
    QUESTIONING = "questioning"  # 质疑阶段
    RESPONSE = "response"  # 申辩阶段
    CLOSING = "closing"  # 结束陈述


# ============================================================================
# 数据模型
# ============================================================================

@dataclass
class DebateMessage:
    """辩论消息记录。"""
    message_id: str
    role: str  # 'auditor' or 'appellant'
    content: str
    timestamp: str
    turn_type: str = ""  # e.g., "initial_question", "rebuttal", "clarity_question"
    score: float = 0.0  # 该消息的说服力分数 (0-100)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "message_id": self.message_id,
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp,
            "turn_type": self.turn_type,
            "score": self.score,
        }


@dataclass
class DebateTurnRecord:
    """辩论回合记录。"""
    round_id: int
    turn_role: str
    message: str
    auditor_questions: List[str] = field(default_factory=list)
    appellant_responses: List[str] = field(default_factory=list)
    round_score: float = 0.0
    evaluator_notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "round_id": self.round_id,
            "turn_role": self.turn_role,
            "message": self.message,
            "auditor_questions": self.auditor_questions,
            "appellant_responses": self.appellant_responses,
            "round_score": self.round_score,
            "evaluator_notes": self.evaluator_notes,
        }


@dataclass
class DebateRecord:
    """完整辩论记录。"""
    record_id: str
    case_id: str  # 关联的申诉案件ID
    denial_type: str  # 拒付类型
    denial_reason: str  # 拒付原因
    start_time: str
    end_time: Optional[str] = None
    rounds: List[DebateTurnRecord] = field(default_factory=list)
    final_score: float = 0.0
    result: str = "in_progress"  # win, lose, draw, in_progress
    auditor_personality: str = "standard"  # auditor personality type
    appeal_document_path: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "record_id": self.record_id,
            "case_id": self.case_id,
            "denial_type": self.denial_type,
            "denial_reason": self.denial_reason,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "rounds": [r.to_dict() for r in self.rounds],
            "final_score": self.final_score,
            "result": self.result,
            "auditor_personality": self.auditor_personality,
            "appeal_document_path": self.appeal_document_path,
        }

    def to_json(self) -> str:
        """转换为 JSON 字符串。"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)


@dataclass
class DebateStatistics:
    """辩论统计信息。"""
    total_rounds: int = 0
    total_messages: int = 0
    avg_round_score: float = 0.0
    auditor_questions_count: int = 0
    successful_rebuttals: int = 0
    areas_improved: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "total_rounds": self.total_rounds,
            "total_messages": self.total_messages,
            "avg_round_score": self.avg_round_score,
            "auditor_questions_count": self.auditor_questions_count,
            "successful_rebuttals": self.successful_rebuttals,
            "areas_improved": self.areas_improved,
        }


# ============================================================================
# 审核员角色设定
# ============================================================================

class AuditorRole:
    """医保审核员角色设定和提问模式。"""

    # 审核员性格类型
    PERSONALITY_TYPES = {
        "strict": {
            "name": "严格型审核员",
            "description": "注重细节，对证据要求极高，经常质疑临床必要性",
            "questioning_style": "追问式、质疑式",
            "common_questions": [
                "您能否提供明确的临床指南支持这个诊疗行为？",
                "这个手术的必要性是否有ambiguous之处？",
                "为什么没有在病历中详细记录手术指征？",
                "这个费用是否符合医保支付标准？",
            ],
            "counter_patterns": [
                "如果...为什么没有...",
                "根据...是否有...",
                "能否证明...",
            ],
        },
        "standard": {
            "name": "标准型审核员",
            "description": "遵循既有政策，要求基本证据完整",
            "questioning_style": "按部就班、依据政策",
            "common_questions": [
                "这个编码是否符合《医保编码规范》？",
                "病历记录是否完整？",
                "是否有相关的知情同意书？",
                "费用明细是否清晰？",
            ],
            "counter_patterns": [
                "政策规定...",
                "需要提供...",
                "按照规范...",
            ],
        },
        "lenient": {
            "name": "宽松型审核员",
            "description": "更注重临床实际，对小瑕疵较宽容",
            "questioning_style": "提示式、指导式",
            "common_questions": [
                "这次是否是特殊情况？",
                "下次如何避免类似问题？",
                "能否补充说明一下当时的情况？",
                "这个情况在临床中常见吗？",
            ],
            "counter_patterns": [
                "如果...",
                "考虑到...",
                "建议补充...",
            ],
        },
        "expert": {
            "name": "专家型审核员",
            "description": "医学和医保政策专家，提问深入专业",
            "questioning_style": "深入专业、多角度",
            "common_questions": [
                "从循证医学角度，这个方案是否最优？",
                "DRG分组依据是否充分？",
                "建议如何平衡医疗质量和医保支付？",
                "这个案例是否具有代表性？",
            ],
            "counter_patterns": [
                "根据循证医学...",
                "参照国际标准...",
                "考虑到费用效益...",
            ],
        },
    }

    # 拒付类型对应的常见质疑点
    DENIAL_TYPE_QUESTIONS = {
        "材料不全": [
            "请问您提到的病历记录完整，但具体缺少了哪些关键材料？",
            "根据医保要求，术前检查记录是必须的，请问为何缺失？",
            "知情同意书是否在手术前签署？能否提供原件？",
        ],
        "编码错误": [
            "您选择的编码与患者实际病情是否完全匹配？",
            "能否详细说明编码选择的依据？",
            "是否有病理报告或手术记录支持该编码？",
        ],
        "超限用药": [
            "该药品的使用是否在医保目录适应症范围内？",
            "是否有药品说明书和适应症证明？",
            "是否存在更经济的替代方案？",
        ],
        "重复检查": [
            "重复检查是否有明确的医疗必要性？",
            "前后检查结果是否有显著变化？",
            "是否向患者充分解释了重复检查的必要性？",
        ],
        "非适应症": [
            "该诊疗项目是否符合医保适应症规定？",
            "是否有相关的临床指南支持？",
            "是否获得了患者的知情同意？",
        ],
        "DRG相关": [
            "DRG分组是否考虑了并发症/合并症？",
            "CCI评分是否准确？能否提供评分表？",
            "该病例是否符合高权重DRG组的入选标准？",
        ],
    }

    @classmethod
    def get_personality(cls, personality_type: str) -> Dict[str, Any]:
        """获取角色设定。

        Args:
            personality_type: 角色类型

        Returns:
            角色设定字典
        """
        return cls.PERSONALITY_TYPES.get(personality_type, cls.PERSONALITY_TYPES["standard"])

    @classmethod
    def get_denial_questions(cls, denial_type: str) -> List[str]:
        """根据拒付类型获取常见质疑。

        Args:
            denial_type: 拒付类型

        Returns:
            质疑问题列表
        """
        return cls.DENIAL_TYPE_QUESTIONS.get(denial_type, cls.DENIAL_TYPE_QUESTIONS["材料不全"])

    @classmethod
    def generate_auditor_message(
        cls,
        denial_type: str,
        denial_reason: str,
        previous_rounds: List[DebateTurnRecord],
        personality: str = "standard",
    ) -> str:
        """生成审核员的消息（质疑或回复）。

        Args:
            denial_type: 拒付类型
            denial_reason: 拒付原因
            previous_rounds: 之前的辩论回合
            personality: 审核员性格

        Returns:
            审核员消息文本
        """
        personality_config = cls.get_personality(personality)
        denial_questions = cls.get_denial_questions(denial_type)

        # 构建上下文
        context_parts = [
            f"拒付类型：{denial_type}",
            f"拒付原因：{denial_reason}",
        ]

        if previous_rounds:
            latest_round = previous_rounds[-1]
            context_parts.append(f"医院方上次回答：{latest_round.message[:200]}...")

        # 生成审核员消息
        if not previous_rounds:
            # 第一轮：开场质疑
            question = denial_questions[0] if denial_questions else "请说明拒付的详细原因。"
        else:
            # 后续轮次：追问或新问题
            if len(previous_rounds) % 2 == 0:
                # 追问上次回答
                question = f"关于您刚才的回答，能否进一步说明：{denial_questions[0] if denial_questions else '具体问题依据'}"
            else:
                # 新问题
                idx = len(previous_rounds) % len(denial_questions)
                question = denial_questions[idx] if denial_questions else "请补充相关材料。"

        return f"{question} {personality_config.get('questioning_style', '')}"


# ============================================================================
# 辩论模拟器主类
# ============================================================================

class DebateSimulator:
    """辩论模拟器 - AI 模拟医保审核员进行辩论式申诉培训。"""

    def __init__(
        self,
       llm_analyzer: Optional[LLMDenialAnalyzer] = None,
        auditor_personality: str = "standard",
        max_rounds: int = 10,
        min_score_to_win: float = 60.0,
    ):
        """初始化辩论模拟器。

        Args:
            llm_analyzer: LLM 分析器实例（可选）
            auditor_personality: 审核员性格类型
            max_rounds: 最大辩论回合数
            min_score_to_win: 胜利所需最低评分
        """
        self.llm_analyzer = llm_analyzer
        self.auditor_personality = auditor_personality
        self.max_rounds = max_rounds
        self.min_score_to_win = min_score_to_win

        # 辩论状态
        self.current_round = 0
        self.current_turn: Optional[DebateTurn] = None
        self.debate_record: Optional[DebateRecord] = None
        self.conversation_history: List[DebateMessage] = []
        self.round_scores: List[float] = []

        # 统计信息
        self.statistics = DebateStatistics()

    # --------------------------------------------------------------------------
    # 辩论控制
    # --------------------------------------------------------------------------

    def start_debate(
        self,
        denial_type: str,
        denial_reason: str,
        denial_amount: float = 0.0,
        case_id: str = "",
        appeal_document: str = "",
    ) -> str:
        """开始一场新的辩论。

        Args:
            denial_type: 拒付类型
            denial_reason: 拒付原因
            denial_amount: 拒付金额
            case_id: 关联案件ID
            appeal_document: 申诉文档路径

        Returns:
            辩论记录ID
        """
        # 创建辩论记录
        record_id = f"DEB-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:8]}"

        self.debate_record = DebateRecord(
            record_id=record_id,
            case_id=case_id or f"CASE-{datetime.now().strftime('%Y%m%d')}",
            denial_type=denial_type,
            denial_reason=denial_reason,
            start_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            appeal_document_path=appeal_document,
            auditor_personality=self.auditor_personality,
        )

        self.current_round = 0
        self.current_turn = DebateTurn.AUDITOR
        self.conversation_history = []
        self.round_scores = []

        # 生成开场陈述
        auditor_message = self._generate_auditor_intro(denial_type, denial_reason)

        # 添加到记录
        self._add_message("auditor", auditor_message, "introduction")
        self._add_round_record("auditor", auditor_message)

        return record_id

    def end_debate(self, result: str = "in_progress") -> DebateRecord:
        """结束辩论并返回记录。

        Args:
            result: 辩论结果

        Returns:
            辩论记录对象
        """
        if self.debate_record:
            self.debate_record.end_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.debate_record.result = result

            # 计算最终评分
            if self.round_scores:
                self.debate_record.final_score = sum(self.round_scores) / len(self.round_scores)
            else:
                self.debate_record.final_score = 0.0

        return self.debate_record

    # --------------------------------------------------------------------------
    # 辩论回合处理
    # --------------------------------------------------------------------------

    def next_turn(self, user_response: str = "") -> str:
        """进行下一个回合。

        Args:
            user_response: 用户(申诉方)的回应

        Returns:
            审核员的回复
        """
        if not self.debate_record:
            raise ValueError("辩论未开始，请先调用 start_debate()")

        # 检查是否达到最大回合数
        if self.current_round >= self.max_rounds:
            return self._generate_end_message("max_rounds_reached")

        self.current_round += 1
        # 偶数回合审核员提问，奇数回合用户回应
        self.current_turn = DebateTurn.AUDITOR if self.current_round % 2 == 1 else DebateTurn.APPELLANT

        if self.current_turn == DebateTurn.AUDITOR:
            # 审核员回合：生成质疑
            return self._generate_auditor_response(user_response)
        else:
            # 用户回合：返回提示
            return "请提供您的申辩回应。"

    def _generate_auditor_intro(self, denial_type: str, denial_reason: str) -> str:
        """生成审核员开场陈述。

        Args:
            denial_type: 拒付类型
            denial_reason: 拒付原因

        Returns:
            开场陈述文本
        """
        introduction = (
            f"您好，我是本次申诉案件的医保审核员。关于患者在{self.debate_record.case_id}的申诉案件，"
            f"拒付类型为【{denial_type}】，拒付原因为：{denial_reason}。\n\n"
            "根据医保相关政策和诊疗规范，我院对本次申诉的初步意见如下："
        )
        return introduction

    def _generate_auditor_response(self, user_response: str) -> str:
        """生成审核员对用户回应的回复。

        Args:
            user_response: 用户回应

        Returns:
            审核员回复文本
        """
        # 如果没有用户回应（第一轮），使用默认质疑
        if not user_response.strip():
            questions = AuditorRole.get_denial_questions(self.debate_record.denial_type)
            return questions[0] if questions else "请说明您的申诉理由。"

        # 分析用户回应的质量
        response_score = self._evaluate_user_response(user_response)

        # 生成审核员回复
        personality = AuditorRole.get_personality(self.auditor_personality)
        questions = AuditorRole.get_denial_questions(self.debate_record.denial_type)

        if response_score >= 70:
            # 用户回应较好：给予肯定并追问
            reply = (
                f"您刚才的说明有一定道理，但仍有几点需要进一步澄清：\n"
                f"1. {questions[0] if questions else '能否提供相关证据？'}\n"
                f"2. {questions[1] if len(questions) > 1 else '相关材料是否完整？'}"
            )
        elif response_score >= 40:
            # 用户回应一般：指出不足并追问
            reply = (
                f"您的申辩理由尚不充分，需要补充以下内容：\n"
                f"1. {questions[0] if questions else '明确的政策依据'}\n"
                f"2. {questions[1] if len(questions) > 1 else '完整的病历记录'}\n"
                f"3. {questions[2] if len(questions) > 2 else '相关费用明细'}"
            )
        else:
            # 用户回应较差：指出问题并警告
            reply = (
                f"您的本次申辩未能有效回应拒付事项。根据现有信息：\n"
                f"- 拒付类型：{self.debate_record.denial_type}\n"
                f"- 拒付原因：{self.debate_record.denial_reason}\n\n"
                f"请提供更有针对性的申辩材料，或补充以下内容：\n"
                f"1. {questions[0] if questions else '相关证据材料'}\n"
                f"2. {questions[1] if len(questions) > 1 else '政策依据'}\n"
                f"3. {questions[2] if len(questions) > 2 else '临床必要性证明'}"
            )

        # 保存响应评分
        self.round_scores.append(response_score)
        self.statistics.total_rounds = self.current_round
        self.statistics.avg_round_score = sum(self.round_scores) / len(self.round_scores)

        # 添加到轮次记录
        self._add_round_record("auditor", reply, round_score=response_score)

        return reply

    def _evaluate_user_response(self, response: str) -> float:
        """评估用户回应的质量。

        Args:
            response: 用户回应文本

        Returns:
            评分 (0-100)
        """
        score = 50.0  # 基础分

        # 评估回应长度
        if len(response) < 20:
            score -= 20
        elif len(response) < 50:
            score -= 10
        elif len(response) > 500:
            score += 10

        # 评估回应内容质量
        if any(keyword in response for keyword in ["依据", "政策", "指南", "规范", "规定"]):
            score += 15

        if any(keyword in response for keyword in ["证明", "证据", "材料", "记录"]):
            score += 10

        if any(keyword in response for keyword in ["由于", "因为", "原因是", "鉴于"]):
            score += 5

        # 检查是否有正面关键词
        positive_keywords = ["符合", "规范", "必要", "合理", "标准"]
        positive_count = sum(1 for kw in positive_keywords if kw in response)
        score += positive_count * 5

        # 检查是否有负面关键词
        negative_keywords = ["不知道", "不清楚", "可能", "大概", "或许"]
        negative_count = sum(1 for kw in negative_keywords if kw in response)
        score -= negative_count * 10

        # 限制在 0-100 之间
        return max(0.0, min(100.0, score))

    def _add_message(self, role: str, content: str, turn_type: str = "") -> None:
        """添加消息到历史记录。

        Args:
            role: 角色
            content: 消息内容
            turn_type: 回合类型
        """
        message = DebateMessage(
            message_id=f"MSG-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}",
            role=role,
            content=content,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            turn_type=turn_type,
        )
        self.conversation_history.append(message)
        self.statistics.total_messages += 1

    def _add_round_record(
        self,
        turn_role: str,
        message: str,
        round_score: float = 0.0,
        evaluator_notes: str = "",
    ) -> None:
        """添加回合记录。

        Args:
            turn_role: 回合角色
            message: 消息内容
            round_score: 回合评分
            evaluator_notes: 评价备注
        """
        record = DebateTurnRecord(
            round_id=self.current_round,
            turn_role=turn_role,
            message=message,
            round_score=round_score,
            evaluator_notes=evaluator_notes,
        )

        if self.debate_record:
            self.debate_record.rounds.append(record)

    # --------------------------------------------------------------------------
    # 结果判定
    # --------------------------------------------------------------------------

    def check_result(self) -> DebateRoundResult:
        """检查辩论结果。

        Returns:
            结果枚举
        """
        if not self.debate_record or not self.round_scores:
            return DebateRoundResult.CONTINUE

        avg_score = sum(self.round_scores) / len(self.round_scores)
        self.statistics.avg_round_score = avg_score

        # 判定结果
        if avg_score >= self.min_score_to_win:
            return DebateRoundResult.WIN
        elif avg_score < 30:
            return DebateRoundResult.LOSE
        else:
            return DebateRoundResult.CONTINUE

    def _generate_end_message(self, reason: str) -> str:
        """生成结束消息。

        Args:
            reason: 结束原因

        Returns:
            结束消息文本
        """
        if reason == "max_rounds_reached":
            return (
                "辩论回合已达到最大限制。综合评估您的表现，建议：\n"
                "1. 补充更多政策和临床依据\n"
                "2. 针对拒付事项逐条回应\n"
                "3. 提供更完整的证据材料"
            )
        return "辩论结束。"

    # --------------------------------------------------------------------------
    # 统计与报告
    # --------------------------------------------------------------------------

    def get_statistics(self) -> DebateStatistics:
        """获取辩论统计信息。

        Returns:
            统计信息对象
        """
        # 更新统计信息
        if self.round_scores:
            self.statistics.avg_round_score = sum(self.round_scores) / len(self.round_scores)
            successful_rebuttals = sum(1 for s in self.round_scores if s >= 60)
            self.statistics.successful_rebuttals = successful_rebuttals

            # 识别需要改进的领域
            if successful_rebuttals < len(self.round_scores) / 2:
                self.statistics.areas_improved = [
                    "政策依据充分性",
                    "临床必要性说明",
                    "证据材料完整性",
                ]

        return self.statistics

    # --------------------------------------------------------------------------
    # 保存与加载
    # --------------------------------------------------------------------------

    def save_record(self, save_dir: str = "data/output") -> str:
        """保存辩论记录到文件。

        Args:
            save_dir: 保存目录

        Returns:
            保存的文件路径
        """
        if not self.debate_record:
            raise ValueError("没有可保存的辩论记录")

        # 确保目录存在
        save_path = Path(save_dir)
        save_path.mkdir(parents=True, exist_ok=True)

        # 保存到文件
        file_path = save_path / f"{self.debate_record.record_id}.json"
        file_path.write_text(self.debate_record.to_json(), encoding="utf-8")

        logger.info(f"辩论记录已保存: {file_path}")
        return str(file_path)

    @classmethod
    def load_record(cls, file_path: str) -> DebateRecord:
        """从文件加载辩论记录。

        Args:
            file_path: 文件路径

        Returns:
            DebateRecord 对象
        """
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return DebateRecord(
            record_id=data.get("record_id", ""),
            case_id=data.get("case_id", ""),
            denial_type=data.get("denial_type", ""),
            denial_reason=data.get("denial_reason", ""),
            start_time=data.get("start_time", ""),
            end_time=data.get("end_time"),
            rounds=[],
            final_score=data.get("final_score", 0.0),
            result=data.get("result", ""),
            auditor_personality=data.get("auditor_personality", ""),
            appeal_document_path=data.get("appeal_document_path", ""),
        )


# ============================================================================
# 便捷函数
# ============================================================================

def create_debate_simulator(
    auditor_personality: str = "standard",
    max_rounds: int = 10,
    min_score_to_win: float = 60.0,
) -> DebateSimulator:
    """创建辩论模拟器实例。

    Args:
        auditor_personality: 审核员性格类型
        max_rounds: 最大回合数
        min_score_to_win: 胜利所需最低评分

    Returns:
        DebateSimulator 实例
    """
    return DebateSimulator(
        auditor_personality=auditor_personality,
        max_rounds=max_rounds,
        min_score_to_win=min_score_to_win,
    )


# ============================================================================
# 持久化类 - 支持 SQLite 存储辩论记录
# ============================================================================

class DebateStorage:
    """辩论记录存储类 - 支持 SQLite 存储。"""

    def __init__(self, db_path: str = "data/output/debate_records.db"):
        """初始化存储。

        Args:
            db_path: 数据库路径
        """
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        """初始化数据库表。"""
        import sqlite3

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS debate_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    record_id TEXT UNIQUE NOT NULL,
                    case_id TEXT,
                    denial_type TEXT,
                    denial_reason TEXT,
                    start_time TEXT,
                    end_time TEXT,
                    final_score REAL,
                    result TEXT,
                    auditor_personality TEXT,
                    appeal_document_path TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()

    def save_record(self, record: DebateRecord) -> bool:
        """保存辩论记录。

        Args:
            record: DebateRecord 对象

        Returns:
            True 如果成功，False 如果失败
        """
        import sqlite3

        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO debate_records
                    (record_id, case_id, denial_type, denial_reason,
                     start_time, end_time, final_score, result,
                     auditor_personality, appeal_document_path)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    record.record_id,
                    record.case_id,
                    record.denial_type,
                    record.denial_reason,
                    record.start_time,
                    record.end_time,
                    record.final_score,
                    record.result,
                    record.auditor_personality,
                    record.appeal_document_path,
                ))
                conn.commit()
                return True
        except Exception as e:
            logger.error(f"保存辩论记录失败: {e}")
            return False

    def get_record(self, record_id: str) -> Optional[DebateRecord]:
        """根据 ID 获取辩论记录。

        Args:
            record_id: 记录 ID

        Returns:
            DebateRecord 对象，如果不存在则返回 None
        """
        import sqlite3

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM debate_records WHERE record_id = ?", (record_id,))
            row = cursor.fetchone()

            if not row:
                return None

            return DebateRecord(
                record_id=row["record_id"],
                case_id=row["case_id"],
                denial_type=row["denial_type"],
                denial_reason=row["denial_reason"],
                start_time=row["start_time"],
                end_time=row["end_time"],
                rounds=[],
                final_score=row["final_score"] or 0.0,
                result=row["result"],
                auditor_personality=row["auditor_personality"],
                appeal_document_path=row["appeal_document_path"],
            )

    def list_records(
        self,
        limit: int = 100,
        offset: int = 0,
        result_filter: Optional[str] = None,
    ) -> List[DebateRecord]:
        """列出辩论记录。

        Args:
            limit: 返回数量限制
            offset: 偏移量
            result_filter: 结果筛选

        Returns:
            DebateRecord 列表
        """
        import sqlite3

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            query = "SELECT * FROM debate_records"
            conditions = []
            params = []

            if result_filter:
                conditions.append("result = ?")
                params.append(result_filter)

            if conditions:
                query += " WHERE " + " AND ".join(conditions)

            query += " ORDER BY start_time DESC LIMIT ? OFFSET ?"

            cursor.execute(query, params + [limit, offset])
            rows = cursor.fetchall()

            records = []
            for row in rows:
                records.append(DebateRecord(
                    record_id=row["record_id"],
                    case_id=row["case_id"],
                    denial_type=row["denial_type"],
                    denial_reason=row["denial_reason"],
                    start_time=row["start_time"],
                    end_time=row["end_time"],
                    rounds=[],
                    final_score=row["final_score"] or 0.0,
                    result=row["result"],
                    auditor_personality=row["auditor_personality"],
                    appeal_document_path=row["appeal_document_path"],
                ))

            return records


# 全局默认实例
_default_debate_simulator: Optional[DebateSimulator] = None


def get_debate_simulator() -> DebateSimulator:
    """获取全局默认辩论模拟器。

    Returns:
        DebateSimulator 实例
    """
    global _default_debate_simulator
    if _default_debate_simulator is None:
        _default_debate_simulator = create_debate_simulator()
    return _default_debate_simulator


# ============================================================================
# CLI 支持
# ============================================================================

def run_interactive_debate(
    denial_type: str,
    denial_reason: str,
    auditor_personality: str = "standard",
) -> None:
    """运行交互式辩论模式。

    Args:
        denial_type: 拒付类型
        denial_reason: 拒付原因
        auditor_personality: 审核员性格
    """
    import sys

    simulator = create_debate_simulator(auditor_personality=auditor_personality)
    simulator.start_debate(
        denial_type=denial_type,
        denial_reason=denial_reason,
    )

    print("=" * 60)
    print("医保申诉辩论模拟器")
    print("=" * 60)
    print(f"\n拒付类型: {denial_type}")
    print(f"拒付原因: {denial_reason}")
    print(f"审核员性格: {auditor_personality}")
    print("\n提示：输入 'help' 查看帮助，输入 'quit' 退出\n")

    while True:
        try:
            # 审核员回合
            response = simulator.next_turn()
            print(f"\n[审核员] {response}")

            # 检查结果
            result = simulator.check_result()
            if result == DebateRoundResult.WIN:
                print("\n" + "=" * 50)
                print("✓ 辩论胜利！您的申诉理由充分有效。")
                print("=" * 50)
                break
            elif result == DebateRoundResult.LOSE:
                print("\n" + "=" * 50)
                print("✗ 辩论失败。您的申诉理由不够充分。")
                print("=" * 50)
                break

            # 用户回合
            user_input = input("\n[您的回应] ").strip()
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("退出辩论。")
                break
            elif user_input.lower() == 'help':
                print("\n帮助信息：")
                print("  - 输入你的申诉回应")
                print("  - 输入 'quit' 或 'exit' 退出")
                print("  - 输入 'score' 查看当前分数")
                print("  - 输入 'stats' 查看统计数据")
                continue

            if user_input.lower() == 'score':
                if simulator.round_scores:
                    avg = sum(simulator.round_scores) / len(simulator.round_scores)
                    print(f"\n当前平均评分: {avg:.1f}")
                continue

            if user_input.lower() == 'stats':
                stats = simulator.get_statistics()
                print(f"\n统计数据：")
                print(f"  - 回合数: {stats.total_rounds}")
                print(f"  - 平均评分: {stats.avg_round_score:.1f}")
                print(f"  - 成功反驳: {stats.successful_rebuttals}")
                continue

            simulator.next_turn(user_input)

        except KeyboardInterrupt:
            print("\n\n辩论被中断。")
            break
        except Exception as e:
            print(f"\n错误: {e}")
            continue

    # 保存记录
    simulator.end_debate()
    record = simulator.debate_record
    if record:
        simulator.save_record()
        print(f"\n辩论记录已保存: {record.record_id}")
