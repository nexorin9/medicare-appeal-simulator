"""数据库模型 - 使用 SQLAlchemy 定义持久化模型。

支持多用户、历史申诉记录、对话历史等核心数据结构。
"""

import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Text,
    DateTime,
    JSON,
    Boolean,
    ForeignKey,
    create_engine,
    Index,
)
from sqlalchemy.orm import sessionmaker, relationship, declarative_base

# SQLAlchemy 基类
Base = declarative_base()

# 全局引擎和会话
_engine = None
_session_factory = None


def get_engine(db_path: str = "data/cases.db") -> Any:
    """获取数据库引擎。

    Args:
        db_path: 数据库路径

    Returns:
        SQLAlchemy Engine 实例
    """
    global _engine
    if _engine is None:
        _engine = create_engine(f"sqlite:///{db_path}", echo=False)
    return _engine


def get_session(db_path: str = "data/cases.db") -> Any:
    """获取数据库会话类。

    Args:
        db_path: 数据库路径

    Returns:
        SQLAlchemy Session 类
    """
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(autocommit=False, autoflush=False, bind=get_engine(db_path))
    return _session_factory


def create_tables(db_path: str = "data/cases.db") -> None:
    """创建数据库表。

    Args:
        db_path: 数据库路径
    """
    engine = get_engine(db_path)
    Base.metadata.create_all(bind=engine)


def init_db(db_path: str = "data/cases.db") -> None:
    """初始化数据库，创建所有表。

    Args:
        db_path: 数据库路径
    """
    create_tables(db_path)
    print(f"数据库已初始化: {db_path}")


class UserModel(Base):
    """用户模型 - 支持多用户系统（可选）。

    用于区分不同机构或用户的申诉记录。
    """

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(String(32), unique=True, index=True, nullable=False)
    username = Column(String(64), nullable=False)
    email = Column(String(128), unique=True)
    org_name = Column(String(128))  # 机构名称
    org_type = Column(String(32))  # 机构类型：hospital, clinic, etc.
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 关系
    appeal_records = relationship("AppealCaseModel", back_populates="user", cascade="all, delete-orphan")

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "username": self.username,
            "email": self.email,
            "org_name": self.org_name,
            "org_type": self.org_type,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class AppealCaseModel(Base):
    """申诉案例模型 - 核心数据模型。

    存储所有历史申诉案例的完整信息。
    """

    __tablename__ = "appeal_cases"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    case_id = Column(String(64), unique=True, index=True, nullable=False)

    # 患者信息
    patient_name = Column(String(64))  # 脱敏
    patient_id = Column(String(64))  # 脱敏
    patient_gender = Column(String(8))  # 性别
    patient_age = Column(Integer)  # 年龄

    # 拒付信息
    denial_notice_id = Column(String(64))  # 拒付通知ID
    denial_type = Column(String(32))  # 拒付类型：材料不全、编码错误、超限用药等
    denial_reason = Column(Text)  # 拒付原因详细描述
    denial_amount = Column(Float, default=0.0)  # 拒付金额
    denial_date = Column(String(32))  # 拒付日期

    # 申诉信息
    appeal_result = Column(String(16), default="进行中")  # 申诉结果：成功/失败/进行中
    appeal_date = Column(String(32))  # 申诉日期
    appeal_steps = Column(JSON, default=[])  # 申诉步骤列表
    appeal_document_path = Column(String(256))  # 申诉文档路径

    # 证据和理由
    evidence_provided = Column(JSON, default=[])  # 提供的证据列表
    argument_summary = Column(Text)  # 申诉理由摘要

    # 处理信息
    reviewer = Column(String(64))  # 申诉处理人
    notes = Column(Text)  # 备注

    # 规则关联
    related_rules = Column(JSON, default=[])  # 相关拒付规则ID列表

    # 评分信息
    score_success_rate = Column(Float, default=0.0)  # 成功率预测
    score_evidence_quality = Column(Float, default=0.0)  # 证据质量
    score_argument_quality = Column(Float, default=0.0)  # 申诉理由质量
    score_completeness = Column(Float, default=0.0)  # 案例完整性
    score_overall = Column(Float, default=0.0)  # 综合评分

    # 元数据
    create_time = Column(DateTime, default=datetime.now)
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 外键
    user_id = Column(String(32), ForeignKey("users.user_id"), nullable=True)

    # 关系
    user = relationship("UserModel", back_populates="appeal_records")
    dialogue_history = relationship("DialogueModel", back_populates="appeal_case", cascade="all, delete-orphan")

    # 索引
    __table_args__ = (
        Index("idx_appeal_case_denial_type", "denial_type"),
        Index("idx_appeal_case_result", "appeal_result"),
        Index("idx_appeal_case_date", "appeal_date"),
        Index("idx_appeal_case_user", "user_id"),
    )

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "case_id": self.case_id,
            "patient_name": self.patient_name,
            "patient_id": self.patient_id,
            "patient_gender": self.patient_gender,
            "patient_age": self.patient_age,
            "denial_notice_id": self.denial_notice_id,
            "denial_type": self.denial_type,
            "denial_reason": self.denial_reason,
            "denial_amount": self.denial_amount,
            "denial_date": self.denial_date,
            "appeal_result": self.appeal_result,
            "appeal_date": self.appeal_date,
            "appeal_steps": self.appeal_steps or [],
            "appeal_document_path": self.appeal_document_path,
            "evidence_provided": self.evidence_provided or [],
            "argument_summary": self.argument_summary,
            "reviewer": self.reviewer,
            "notes": self.notes,
            "related_rules": self.related_rules or [],
            "score_success_rate": self.score_success_rate,
            "score_evidence_quality": self.score_evidence_quality,
            "score_argument_quality": self.score_argument_quality,
            "score_completeness": self.score_completeness,
            "score_overall": self.score_overall,
            "create_time": self.create_time.isoformat() if self.create_time else None,
            "update_time": self.update_time.isoformat() if self.update_time else None,
            "user_id": self.user_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AppealCaseModel":
        """从字典创建实例。"""
        case = cls()
        case.case_id = data.get("case_id", "")
        case.patient_name = data.get("patient_name", "")
        case.patient_id = data.get("patient_id", "")
        case.patient_gender = data.get("patient_gender", "")
        case.patient_age = data.get("patient_age")
        case.denial_notice_id = data.get("denial_notice_id", "")
        case.denial_type = data.get("denial_type", "")
        case.denial_reason = data.get("denial_reason", "")
        case.denial_amount = float(data.get("denial_amount", 0))
        case.denial_date = data.get("denial_date", "")
        case.appeal_result = data.get("appeal_result", "进行中")
        case.appeal_date = data.get("appeal_date", "")
        case.appeal_steps = data.get("appeal_steps", [])
        case.appeal_document_path = data.get("appeal_document_path", "")
        case.evidence_provided = data.get("evidence_provided", [])
        case.argument_summary = data.get("argument_summary", "")
        case.reviewer = data.get("reviewer", "")
        case.notes = data.get("notes", "")
        case.related_rules = data.get("related_rules", [])
        case.score_success_rate = float(data.get("score_success_rate", 0))
        case.score_evidence_quality = float(data.get("score_evidence_quality", 0))
        case.score_argument_quality = float(data.get("score_argument_quality", 0))
        case.score_completeness = float(data.get("score_completeness", 0))
        case.score_overall = float(data.get("score_overall", 0))
        case.user_id = data.get("user_id", "")
        return case


class DialogueModel(Base):
    """对话历史模型 - 存储辩论模拟和交互式对话记录。

    记录每次与 AI 辩论模拟的完整对话过程。
    """

    __tablename__ = "dialogue_history"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    dialogue_id = Column(String(64), unique=True, index=True, nullable=False)

    # 关联的申诉案例
    case_id = Column(String(64), ForeignKey("appeal_cases.case_id"), nullable=True)

    # 对话信息
    mode = Column(String(16), default="debate")  # 模式：debate, strategy, consult
    turn_count = Column(Integer, default=0)  # 对话轮数

    # 对话内容（JSON 格式存储）
    messages = Column(JSON, default=[])  # 对话消息列表

    # 辩论结果
    debate_result = Column(String(16), default="进行中")  # 辩论结果：胜利/失败/进行中
    win_reason = Column(Text)  # 胜利原因
    improvement_suggestions = Column(Text)  # 改进建议

    # 元数据
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 关系
    appeal_case = relationship("AppealCaseModel", back_populates="dialogue_history")

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "dialogue_id": self.dialogue_id,
            "case_id": self.case_id,
            "mode": self.mode,
            "turn_count": self.turn_count,
            "messages": self.messages or [],
            "debate_result": self.debate_result,
            "win_reason": self.win_reason,
            "improvement_suggestions": self.improvement_suggestions,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DialogueModel":
        """从字典创建实例。"""
        model = cls()
        model.dialogue_id = data.get("dialogue_id", "")
        model.case_id = data.get("case_id", "")
        model.mode = data.get("mode", "debate")
        model.turn_count = data.get("turn_count", 0)
        model.messages = data.get("messages", [])
        model.debate_result = data.get("debate_result", "进行中")
        model.win_reason = data.get("win_reason", "")
        model.improvement_suggestions = data.get("improvement_suggestions", "")
        return model


class UploadHistoryModel(Base):
    """上传历史模型 - 存储用户上传记录。

    记录每次文件上传和处理的历史。
    """

    __tablename__ = "upload_history"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    record_id = Column(String(64), unique=True, index=True, nullable=False)

    # 文件信息
    filename = Column(String(256))
    file_size = Column(Integer, default=0)
    file_type = Column(String(16))  # 文件类型：pdf, txt, csv, excel

    # 患者信息（从文件中提取）
    patient_name = Column(String(64))
    patient_id = Column(String(64))
    hospital_name = Column(String(128))

    # 拒付信息（解析结果）
    deny_reasons = Column(JSON, default=[])  # 拒付原因列表
    deny_amount = Column(Float, default=0.0)

    # 处理状态
    parsed = Column(Boolean, default=False)  # 是否已解析
    analyzed = Column(Boolean, default=False)  # 是否已分析
    parse_error = Column(Text)  # 解析错误信息

    # 操作历史
    action_history = Column(JSON, default=[])  # 操作记录：generate_strategy, start_debate, save_case

    # 关联的案例
    case_id = Column(String(64), ForeignKey("appeal_cases.case_id"), nullable=True)

    # 元数据
    parse_time = Column(DateTime)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "record_id": self.record_id,
            "filename": self.filename,
            "file_size": self.file_size,
            "file_type": self.file_type,
            "patient_name": self.patient_name,
            "patient_id": self.patient_id,
            "hospital_name": self.hospital_name,
            "deny_reasons": self.deny_reasons or [],
            "deny_amount": self.deny_amount,
            "parsed": self.parsed,
            "analyzed": self.analyzed,
            "parse_error": self.parse_error,
            "action_history": self.action_history or [],
            "case_id": self.case_id,
            "parse_time": self.parse_time.isoformat() if self.parse_time else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UploadHistoryModel":
        """从字典创建实例。"""
        model = cls()
        model.record_id = data.get("record_id", "")
        model.filename = data.get("filename", "")
        model.file_size = int(data.get("file_size", 0))
        model.file_type = data.get("file_type", "")
        model.patient_name = data.get("patient_name", "")
        model.patient_id = data.get("patient_id", "")
        model.hospital_name = data.get("hospital_name", "")
        model.deny_reasons = data.get("deny_reasons", [])
        model.deny_amount = float(data.get("deny_amount", 0))
        model.parsed = data.get("parsed", False)
        model.analyzed = data.get("analyzed", False)
        model.parse_error = data.get("parse_error", "")
        model.action_history = data.get("action_history", [])
        model.case_id = data.get("case_id", "")
        return model


class RuleModel(Base):
    """规则模型 - 存储医保拒付规则和辩法规则。

    包括拒付规则库和申诉辩法库。
    """

    __tablename__ = "rules"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    rule_id = Column(String(32), unique=True, index=True, nullable=False)

    # 规则类型
    rule_type = Column(String(32))  # deny（拒付规则）, appeal（辩法规则）

    # 规则信息
    name = Column(String(128))
    description = Column(Text)
    category = Column(String(64))  # 分类：材料不全、编码错误、超限用药等

    # 匹配信息
    keywords = Column(JSON, default=[])  # 关键词列表
    patterns = Column(JSON, default=[])  # 正则表达式模式
    match_mode = Column(String(16), default="exact")  # 匹配模式：exact, fuzzy, regex

    # 响应信息
    response_template = Column(Text)  # 响应模板
    related_clauses = Column(String(256))  # 引用条款

    # 辩法特定字段
    argument_type = Column(String(32))  # 辩法类型：编码正确性、医疗必要性、记录完整性
    evidence_requirements = Column(JSON, default=[])  # 证据要求
    success_rate = Column(Float, default=0.0)  # 该辩法的历史成功率

    # 元数据
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "rule_id": self.rule_id,
            "rule_type": self.rule_type,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "keywords": self.keywords or [],
            "patterns": self.patterns or [],
            "match_mode": self.match_mode,
            "response_template": self.response_template,
            "related_clauses": self.related_clauses,
            "argument_type": self.argument_type,
            "evidence_requirements": self.evidence_requirements or [],
            "success_rate": self.success_rate,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RuleModel":
        """从字典创建实例。"""
        model = cls()
        model.rule_id = data.get("rule_id", "")
        model.rule_type = data.get("rule_type", "")
        model.name = data.get("name", "")
        model.description = data.get("description", "")
        model.category = data.get("category", "")
        model.keywords = data.get("keywords", [])
        model.patterns = data.get("patterns", [])
        model.match_mode = data.get("match_mode", "exact")
        model.response_template = data.get("response_template", "")
        model.related_clauses = data.get("related_clauses", "")
        model.argument_type = data.get("argument_type", "")
        model.evidence_requirements = data.get("evidence_requirements", [])
        model.success_rate = float(data.get("success_rate", 0))
        model.is_active = data.get("is_active", True)
        return model


class AppealCaseScore(Base):
    """案例评分模型 - 独立的评分表。

    用于存储案例的详细评分数据。
    """

    __tablename__ = "case_scores"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    case_id = Column(String(64), unique=True, index=True, nullable=False)

    # 评分维度
    success_rate = Column(Float, default=0.0)  # 申诉成功率 (0-100)
    evidence_quality = Column(Float, default=0.0)  # 证据质量 (0-100)
    argument_quality = Column(Float, default=0.0)  # 申诉理由质量 (0-100)
    completeness = Column(Float, default=0.0)  # 案例完整性 (0-100)
    overall_score = Column(Float, default=0.0)  # 综合评分

    # 评分详情
    score_details = Column(JSON, default={})  # 详细评分项

    # 评分元数据
    scored_by = Column(String(32))  # 评分人/评分系统
    scored_at = Column(DateTime, default=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "case_id": self.case_id,
            "success_rate": self.success_rate,
            "evidence_quality": self.evidence_quality,
            "argument_quality": self.argument_quality,
            "completeness": self.completeness,
            "overall_score": self.overall_score,
            "score_details": self.score_details or {},
            "scored_by": self.scored_by,
            "scored_at": self.scored_at.isoformat() if self.scored_at else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AppealCaseScore":
        """从字典创建实例。"""
        score = cls()
        score.case_id = data.get("case_id", "")
        score.success_rate = float(data.get("success_rate", 0))
        score.evidence_quality = float(data.get("evidence_quality", 0))
        score.argument_quality = float(data.get("argument_quality", 0))
        score.completeness = float(data.get("completeness", 0))
        score.overall_score = float(data.get("overall_score", 0))
        score.score_details = data.get("score_details", {})
        score.scored_by = data.get("scored_by", "")
        return score


# 辅助函数


def get_or_create(session: Any, model: Any, defaults: Dict[str, Any] = None, **kwargs) -> tuple:
    """获取或创建记录。

    Args:
        session: SQLAlchemy Session
        model: 模型类
        defaults: 默认值字典
        kwargs: 查询条件

    Returns:
        (实例, 是否新建) 元组
    """
    instance = session.query(model).filter_by(**kwargs).first()
    if instance:
        return instance, False
    else:
        params = {**kwargs, **(defaults or {})}
        instance = model(**params)
        session.add(instance)
        return instance, True


def bulk_insert(session: Any, model: Any, records: List[Dict[str, Any]]) -> int:
    """批量插入记录。

    Args:
        session: SQLAlchemy Session
        model: 模型类
        records: 记录字典列表

    Returns:
        插入的记录数量
    """
    count = 0
    for record in records:
        instance = model.from_dict(record) if hasattr(model, "from_dict") else model(**record)
        session.add(instance)
        count += 1
    return count
