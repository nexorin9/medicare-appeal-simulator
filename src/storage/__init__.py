# storage module

"""存储模块 - 包含历史申诉案例存储、上传历史记录、数据库模型和检索等功能。"""

from .case_store import (
    AppealCase,
    CaseScore,
    CaseStore,
    get_case_store,
    load_sample_cases,
)

from .case_retriever import (
    CaseRetriever,
    CaseAnalyzer,
    RetrievalResult,
    get_case_retriever,
    retrieve_similar_cases,
)

from .upload_history import (
    UploadRecord,
    UploadHistoryStore,
    get_upload_store,
    save_upload_from_notice,
)

# 数据库模型 (SQLAlchemy)
from .models import (
    # 基类
    Base,
    # 用户模型
    UserModel,
    # 核心模型
    AppealCaseModel,
    # 对话历史模型
    DialogueModel,
    # 上传历史模型
    UploadHistoryModel,
    # 规则模型
    RuleModel,
    # 评分模型
    AppealCaseScore,
    # 辅助函数
    get_engine,
    get_session,
    init_db,
    get_or_create,
    bulk_insert,
)

__all__ = [
    # case_store
    "AppealCase",
    "CaseScore",
    "CaseStore",
    "get_case_store",
    "load_sample_cases",
    # case_retriever
    "CaseRetriever",
    "CaseAnalyzer",
    "RetrievalResult",
    "get_case_retriever",
    "retrieve_similar_cases",
    # upload_history
    "UploadRecord",
    "UploadHistoryStore",
    "get_upload_store",
    "save_upload_from_notice",
    # models (SQLAlchemy)
    "Base",
    "UserModel",
    "AppealCaseModel",
    "DialogueModel",
    "UploadHistoryModel",
    "RuleModel",
    "AppealCaseScore",
    "get_engine",
    "get_session",
    "init_db",
    "get_or_create",
    "bulk_insert",
]
