"""API v1 包 - 医保申诉模拟器 REST API v1。

提供标准化的 API 端点和 Pydantic 数据验证。

模块:
    models: Pydantic 数据模型
    routes: API 路由实现
    validators: 数据验证器（可选）

使用:
    from webapp.api.v1 import routes
    app.register_blueprint(routes.bp, url_prefix='/api/v1')
"""

from webapp.api.v1.models import (
    # 通用响应
    ApiResponse,
    ErrorResponse,
    PaginatedResponse,
    # 拒付分析
    AnalyzeRequest,
    AnalyzeResponse,
    DenialNoticeResponse,
    # 策略生成
    StrategyRequest,
    StrategyResponse,
    AppealStrategyResponse,
    StrategyPoint,
    # 辩论模拟
    StartDebateRequest,
    StartDebateResponse,
    ContinueDebateRequest,
    ContinueDebateResponse,
    DebateTurnResult,
    # 历史记录
    UploadHistoryItem,
    UploadHistoryListResponse,
    CaseItem,
    CaseListResponse,
    # 辩论记录
    DebateMessage,
    DebateRecord,
    # 统计
    UploadStats,
    StatisticsResponse,
)

from webapp.api.v1.routes import bp as api_v1_bp

__all__ = [
    # 通用响应
    'ApiResponse',
    'ErrorResponse',
    'PaginatedResponse',
    # 拒付分析
    'AnalyzeRequest',
    'AnalyzeResponse',
    'DenialNoticeResponse',
    # 策略生成
    'StrategyRequest',
    'StrategyResponse',
    'AppealStrategyResponse',
    'StrategyPoint',
    # 辩论模拟
    'StartDebateRequest',
    'StartDebateResponse',
    'ContinueDebateRequest',
    'ContinueDebateResponse',
    'DebateTurnResult',
    # 历史记录
    'UploadHistoryItem',
    'UploadHistoryListResponse',
    'CaseItem',
    'CaseListResponse',
    # 辩论记录
    'DebateMessage',
    'DebateRecord',
    # 统计
    'UploadStats',
    'StatisticsResponse',
    # 蓝本
    'api_v1_bp',
]
