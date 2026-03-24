"""API v1 数据模型 - Pydantic 模型用于请求验证和响应格式化。

提供以下模块的数据模型：
- 拒付分析请求/响应
- 策略生成请求/响应
- 辩论模拟请求/响应
- 通用错误响应
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


# ============================================================================
# 通用响应模型
# ============================================================================

class ApiResponse(BaseModel):
    """标准 API 响应格式。"""
    success: bool = Field(..., description="请求是否成功")
    data: Optional[Dict[str, Any]] = Field(None, description="响应数据")
    error: Optional[str] = Field(None, description="错误信息")
    message: Optional[str] = Field(None, description="提示消息")
    timestamp: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


class PaginatedResponse(BaseModel):
    """分页响应格式。"""
    success: bool = True
    data: Dict[str, Any] = Field(..., description="包含 items 和 total 的分页数据")
    error: Optional[str] = None
    message: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


class ErrorResponse(BaseModel):
    """错误响应格式。"""
    success: bool = False
    error: str = Field(..., description="错误代码")
    message: str = Field(..., description="错误描述")
    details: Optional[Dict[str, Any]] = Field(None, description="错误详情")
    timestamp: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


# ============================================================================
# 拒付分析相关模型
# ============================================================================

class AnalyzeRequest(BaseModel):
    """分析拒付通知请求。"""
    file: Optional[str] = Field(default=None, description="文件内容base64编码（可选）")
    text: Optional[str] = Field(default=None, description="拒付通知文本内容（可选）")
    file_name: Optional[str] = Field(default=None, description="文件名（用于类型检测）")

    @field_validator('text')
    @classmethod
    def check_either_file_or_text(cls, v: Optional[str], info) -> Optional[str]:
        file = info.data.get('file')
        # 如果 file 或 text 任一存在，则通过验证
        if file is None and v is None:
            raise ValueError('必须提供 file 或 text')
        return v


class DenialNoticeResponse(BaseModel):
    """拒付通知响应数据。"""
    hospital_name: Optional[str] = None
    patient_name: Optional[str] = None
    medical_record_id: Optional[str] = None
    insurance_type: Optional[str] = None
    deny_reasons: List[str] = Field(default_factory=list)
    deny_amount: Optional[float] = Field(default=None)
    deny_codes: List[str] = Field(default_factory=list)
    diagnosis_code: Optional[str] = None
    procedure_code: Optional[str] = None
    drg_group: Optional[str] = None
    actual_cost: Optional[float] = None
    payment_standard: Optional[float] = None
    overage_amount: Optional[float] = None
    admission_date: Optional[str] = None
    discharge_date: Optional[str] = None
    issue_date: Optional[str] = None
    department: Optional[str] = None
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    raw_text: str = Field(default="")


class AnalyzeResponse(BaseModel):
    """分析拒付通知完整响应。"""
    success: bool = True
    data: DenialNoticeResponse
    error: Optional[str] = None
    message: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


# ============================================================================
# 策略生成相关模型
# ============================================================================

class StrategyRequest(BaseModel):
    """生成申诉策略请求。"""
    denial_notice: Dict[str, Any] = Field(..., description="拒付通知数据")
    medical_evidence: Optional[str] = Field(None, description="电子病历文本")
    use_llm: bool = Field(default=True, description="是否使用LLM分析")
    use_history: bool = Field(default=True, description="是否参考历史案例")


class StrategyPoint(BaseModel):
    """策略要点。"""
    point_id: str
    point_type: str  # evidence, argument, procedure, warning
    title: str
    content: str
    relevance_score: float
    supporting_rules: List[str] = Field(default_factory=list)
    evidence_items: List[str] = Field(default_factory=list)


class EvidenceChainItem(BaseModel):
    """证据链项。"""
    item_id: str
    evidence_type: str
    content: str
    relevance: float
    source: str


class AppealStrategyResponse(BaseModel):
    """申诉策略响应数据。"""
    strategy_id: str
    denial_notice_id: str
    denial_type: str
    denial_reason: str
    denial_amount: float
    rule_match_results: List[Dict[str, Any]]
    llm_analysis: Optional[Dict[str, Any]]
    evidence_chain: List[Dict[str, Any]]
    evidence_gap_analysis: str
    strategy_points: List[StrategyPoint]
    argument_points: List[str]
    procedure_steps: List[str]
    similar_cases: List[Dict[str, Any]]
    success_probability: float
    confidence_score: float
    risk_level: str
    generate_time: str
    strategy_version: str


class StrategyResponse(BaseModel):
    """生成申诉策略完整响应。"""
    success: bool = True
    data: AppealStrategyResponse
    error: Optional[str] = None
    message: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


# ============================================================================
# 辩论模拟相关模型
# ============================================================================

class StartDebateRequest(BaseModel):
    """开始辩论请求。"""
    denial_type: str = Field(..., description="拒付类型")
    denial_reason: str = Field(..., description="拒付原因")
    denial_amount: Optional[float] = Field(default=0.0, description="拒付金额")
    case_id: Optional[str] = Field(default="", description="案件ID")
    auditor_personality: Optional[str] = Field(default="standard", description="审核员性格: standard/strict/lenient/expert")


class StartDebateResponse(BaseModel):
    """开始辩论响应。"""
    record_id: str
    initial_message: str


class ContinueDebateRequest(BaseModel):
    """继续辩论请求。"""
    record_id: str = Field(..., description="辩论记录ID")
    user_response: str = Field(..., description="用户回应")
    auditor_personality: Optional[str] = Field(default="standard", description="审核员性格")


class DebateTurnResult(BaseModel):
    """辩论回合结果。"""
    auditor_reply: str
    turn: int
    result: str  # win/lose/continue
    avg_score: float


class ContinueDebateResponse(BaseModel):
    """继续辩论响应。"""
    success: bool = True
    data: DebateTurnResult
    error: Optional[str] = None
    message: Optional[str] = None


# ============================================================================
# 历史记录相关模型
# ============================================================================

class UploadHistoryItem(BaseModel):
    """上传历史记录项。"""
    record_id: str
    filename: str
    file_size: int
    file_type: str
    patient_name: str
    patient_id: str
    hospital_name: str
    deny_reasons: List[str] = Field(default_factory=list)
    deny_amount: float = Field(default=0.0)
    analyze_result: Dict[str, Any] = Field(default_factory=dict)
    upload_time: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


class UploadHistoryListResponse(BaseModel):
    """上传历史记录列表响应。"""
    success: bool = True
    data: Dict[str, Any]
    error: Optional[str] = None


class CaseItem(BaseModel):
    """案例项。"""
    case_id: str
    denial_type: str
    denial_reason: str
    denial_amount: float
    appeal_result: str
    success_probability: float
    create_time: str


class CaseListResponse(BaseModel):
    """案例列表响应。"""
    success: bool = True
    data: Dict[str, Any]
    error: Optional[str] = None


# ============================================================================
# 辩论记录模型
# ============================================================================

class DebateMessage(BaseModel):
    """辩论消息。"""
    message_id: str
    role: str
    content: str
    timestamp: str
    turn_type: str = ""
    score: float = Field(default=0.0)


class DebateRecord(BaseModel):
    """辩论记录。"""
    record_id: str
    case_id: str
    denial_type: str
    denial_reason: str
    start_time: str
    end_time: Optional[str]
    rounds: List[Dict[str, Any]]
    final_score: float
    result: str
    auditor_personality: str
    appeal_document_path: str


# ============================================================================
# 统计模型
# ============================================================================

class UploadStats(BaseModel):
    """上传统计。"""
    total_uploads: int
    today_uploads: int
    avg_deny_amount: float
    top_denial_types: List[Dict[str, Any]]


class StatisticsResponse(BaseModel):
    """统计信息响应。"""
    success: bool = True
    data: Dict[str, Any]
    error: Optional[str] = None
