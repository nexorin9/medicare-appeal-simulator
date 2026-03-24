"""API v1 路由 - 医保申诉模拟器 REST API v1 实现。

提供标准化的 API 端点和 Pydantic 数据验证：
- /api/v1/analyze: 分析拒付通知
- /api/v1/generate_strategy: 生成申诉策略
- /api/v1/start_debate: 开始辩论
- /api/v1/continue_debate: 继续辩论
- /api/v1/upload_history: 上传历史记录管理
- /api/v1/cases: 历史案例管理
"""

import logging
from datetime import datetime
from typing import Optional
from flask import Blueprint, request, jsonify
from pydantic import ValidationError

from src.parser.parser_factory import get_parser_factory
from src.generator.strategy_builder import get_strategy_builder
from src.generator.debate_simulator import create_debate_simulator
from src.storage.case_store import get_case_store
from src.storage.upload_history import get_upload_store, UploadRecord

from .models import (
    # 请求模型
    AnalyzeRequest,
    StrategyRequest,
    StartDebateRequest,
    ContinueDebateRequest,
    # 响应模型
    ApiResponse,
    ErrorResponse,
)

# 配置日志
logger = logging.getLogger(__name__)

# 创建 API v1 蓝本
bp = Blueprint('api_v1', __name__, url_prefix='/api/v1')


# ============================================================================
# 错误处理器
# ============================================================================

@bp.app_errorhandler(ValidationError)
def handle_validation_error(error: ValidationError) -> tuple:
    """处理 Pydantic 验证错误。

    Args:
        error: Pydantic ValidationError

    Returns:
        (response_dict, status_code)
    """
    logger.warning(f"请求验证失败: {error.errors()}")

    return jsonify(ErrorResponse(
        success=False,
        error="VALIDATION_ERROR",
        message="请求数据验证失败",
        details={
            "errors": error.errors(),
            "body": error.json()
        }
    ).model_dump()), 400


@bp.app_errorhandler(500)
def handle_internal_error(error: Exception) -> tuple:
    """处理内部服务器错误。

    Args:
        error: 异常对象

    Returns:
        (response_dict, status_code)
    """
    logger.error(f"服务器内部错误: {error}", exc_info=True)

    return jsonify(ErrorResponse(
        success=False,
        error="INTERNAL_ERROR",
        message="服务器内部错误，请稍后重试",
        details={
            "error_type": type(error).__name__,
            "message": str(error)
        }
    ).model_dump()), 500


# ============================================================================
# 辅助函数
# ============================================================================

def success_response(data: dict, message: Optional[str] = None) -> dict:
    """创建成功响应。

    Args:
        data: 响应数据
        message: 提示消息（可选）

    Returns:
        ApiResponse 字典
    """
    return ApiResponse(
        success=True,
        data=data,
        message=message
    ).model_dump()


def error_response(error_code: str, message: str, details: Optional[dict] = None) -> dict:
    """创建错误响应。

    Args:
        error_code: 错误代码
        message: 错误描述
        details: 错误详情（可选）

    Returns:
        ErrorResponse 字典
    """
    return ErrorResponse(
        success=False,
        error=error_code,
        message=message,
        details=details
    ).model_dump()


# ============================================================================
# 拒付分析 API
# ============================================================================

@bp.route('/analyze', methods=['POST'])
def analyze():
    """分析拒付通知。

    请求 (application/json):
        {
            "text": "拒付通知文本内容",
            "file_name": "optional.txt"
        }

    或 multipart/form-data:
        {
            "file": <file>,
            "text": "optional text"
        }

    响应:
        {
            "success": true,
            "data": { ...拒付通知数据... },
            "timestamp": "2026-03-24 12:00:00"
        }
    """
    try:
        # 尝试解析 JSON
        if request.is_json:
            body = request.get_json()
            try:
                req = AnalyzeRequest(**body)
            except ValidationError as e:
                return jsonify(error_response("VALIDATION_ERROR", "请求数据验证失败", {
                    "errors": e.errors()
                })), 400

            # 直接解析文本
            parser_factory = get_parser_factory()
            notice = parser_factory.parse_text(req.text, 'text')
            notice.raw_text = req.text

        elif 'file' in request.files:
            # 处理文件上传
            file = request.files['file']
            if file and file.filename:
                ext = file.filename.split('.')[-1].lower()
                file_content = file.read().decode('utf-8', errors='ignore')

                parser_factory = get_parser_factory()
                notice = parser_factory.parse_text(file_content, ext)
                notice.raw_text = file_content
            else:
                return jsonify(error_response("INVALID_FILE", "无效的文件")), 400
        else:
            return jsonify(error_response("MISSING_DATA", "请提供文件或文本内容")), 400

        # 转换为响应格式
        notice_data = notice.to_dict()

        # 保存上传记录
        try:
            upload_store = get_upload_store()
            record = UploadRecord()
            record.record_id = f"upload_{notice.medical_record_id or 'NONE'}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            record.filename = 'analyzed_notice.txt'
            record.file_size = len(notice.raw_text)
            record.file_type = 'text'
            record.patient_name = notice.patient_name or ''
            record.patient_id = notice.medical_record_id or ''
            record.hospital_name = notice.hospital_name or ''
            record.deny_reasons = notice.deny_reasons or []
            record.deny_amount = notice.deny_amount or 0.0
            record.analyze_result = notice_data
            upload_store.add_upload(record)
        except Exception as e:
            logger.warning(f"保存上传记录失败: {e}")

        return jsonify(success_response(notice_data))

    except Exception as e:
        logger.error(f"分析拒付通知失败: {e}", exc_info=True)
        return jsonify(error_response("ANALYSIS_ERROR", f"分析失败: {str(e)}")), 500


# ============================================================================
# 策略生成 API
# ============================================================================

@bp.route('/generate_strategy', methods=['POST'])
def generate_strategy():
    """生成申诉策略。

    请求:
        {
            "denial_notice": { ...拒付通知数据... },
            "medical_evidence": "电子病历文本（可选）",
            "use_llm": true,
            "use_history": true
        }

    响应:
        {
            "success": true,
            "data": { ...申诉策略数据... },
            "timestamp": "2026-03-24 12:00:00"
        }
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify(error_response("INVALID_REQUEST", "请求体为空")), 400

        try:
            req = StrategyRequest(**data)
        except ValidationError as e:
            return jsonify(error_response("VALIDATION_ERROR", "请求数据验证失败", {
                "errors": e.errors()
            })), 400

        # 从字典重建 ClaimNotice
        from src.parser.parser_base import ClaimNotice
        denial_data = req.denial_notice
        notice = ClaimNotice(
            hospital_name=denial_data.get('hospital_name'),
            patient_name=denial_data.get('patient_name'),
            medical_record_id=denial_data.get('medical_record_id'),
            insurance_type=denial_data.get('insurance_type'),
            deny_reasons=denial_data.get('deny_reasons', []),
            deny_amount=denial_data.get('deny_amount'),
            deny_codes=denial_data.get('deny_codes', []),
            diagnosis_code=denial_data.get('diagnosis_code'),
            procedure_code=denial_data.get('procedure_code'),
            drg_group=denial_data.get('drg_group'),
            actual_cost=denial_data.get('actual_cost'),
            payment_standard=denial_data.get('payment_standard'),
            overage_amount=denial_data.get('overage_amount'),
            admission_date=denial_data.get('admission_date'),
            discharge_date=denial_data.get('discharge_date'),
            issue_date=denial_data.get('issue_date'),
            department=denial_data.get('department'),
            contact_person=denial_data.get('contact_person'),
            contact_phone=denial_data.get('contact_phone'),
            raw_text=denial_data.get('raw_text', ''),
        )

        # 构建策略
        strategy_builder = get_strategy_builder()
        strategy = strategy_builder.build_strategy(
            denial_notice=notice,
            medical_evidence=req.medical_evidence,
            use_llm=req.use_llm,
            use_history=req.use_history,
        )

        return jsonify(success_response(strategy.to_dict()))

    except Exception as e:
        logger.error(f"生成策略失败: {e}", exc_info=True)
        return jsonify(error_response("STRATEGY_ERROR", f"策略生成失败: {str(e)}")), 500


# ============================================================================
# 辩论模拟 API
# ============================================================================

@bp.route('/start_debate', methods=['POST'])
def start_debate():
    """开始一场新的辩论。

    请求:
        {
            "denial_type": "材料不全",
            "denial_reason": "病历记录不完整",
            "denial_amount": 1000.0,
            "case_id": "case-123",
            "auditor_personality": "standard"
        }

    响应:
        {
            "success": true,
            "data": {
                "record_id": "DEB-20260324...",
                "initial_message": "..."
            },
            "timestamp": "..."
        }
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify(error_response("INVALID_REQUEST", "请求体为空")), 400

        try:
            req = StartDebateRequest(**data)
        except ValidationError as e:
            return jsonify(error_response("VALIDATION_ERROR", "请求数据验证失败", {
                "errors": e.errors()
            })), 400

        # 创建辩论模拟器
        personality = req.auditor_personality
        simulator = create_debate_simulator(auditor_personality=personality)

        # 开始辩论
        record_id = simulator.start_debate(
            denial_type=req.denial_type,
            denial_reason=req.denial_reason,
            denial_amount=req.denial_amount,
            case_id=req.case_id,
        )

        # 获取初始消息
        initial_message = simulator.next_turn()

        return jsonify(success_response({
            "record_id": record_id,
            "initial_message": initial_message
        }))

    except Exception as e:
        logger.error(f"开始辩论失败: {e}", exc_info=True)
        return jsonify(error_response("DEBATE_ERROR", f"辩论启动失败: {str(e)}")), 500


@bp.route('/continue_debate', methods=['POST'])
def continue_debate():
    """继续辩论回合。

    请求:
        {
            "record_id": "DEB-20260324...",
            "user_response": "患者的病历记录是完整的...",
            "auditor_personality": "standard"
        }

    响应:
        {
            "success": true,
            "data": {
                "auditor_reply": "...",
                "turn": 2,
                "result": "continue",
                "avg_score": 75.5
            },
            "timestamp": "..."
        }
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify(error_response("INVALID_REQUEST", "请求体为空")), 400

        # 简单验证
        record_id = data.get('record_id')
        user_response = data.get('user_response', '')

        if not record_id:
            return jsonify(error_response("MISSING_FIELD", "缺少 record_id 字段")), 400

        # 创建模拟器
        personality = data.get('auditor_personality', 'standard')
        denial_type = data.get('denial_type', '材料不全')
        denial_reason = data.get('denial_reason', '病历记录不完整')

        simulator = create_debate_simulator(auditor_personality=personality)

        # 重新开始辩论（使用 record_id 作为 case_id）
        simulator.start_debate(
            denial_type=denial_type,
            denial_reason=denial_reason,
            case_id=record_id
        )

        # 用户回应
        auditor_reply = simulator.next_turn(user_response)

        # 检查结果
        result = simulator.check_result()
        result_str = result.value if hasattr(result, 'value') else str(result)

        return jsonify(success_response({
            "auditor_reply": auditor_reply,
            "turn": simulator.current_round,
            "result": result_str,
            "avg_score": sum(simulator.round_scores) / len(simulator.round_scores) if simulator.round_scores else 0
        }))

    except Exception as e:
        logger.error(f"继续辩论失败: {e}", exc_info=True)
        return jsonify(error_response("DEBATE_ERROR", f"辩论处理失败: {str(e)}")), 500


# ============================================================================
# 上传历史 API
# ============================================================================

@bp.route('/upload_history', methods=['GET'])
def get_upload_history():
    """获取上传历史记录列表。

    查询参数:
        limit: 返回数量 (默认 100)
        offset: 偏移量 (默认 0)
        patient_name: 患者姓名筛选
        hospital_name: 医院名称筛选
        start_date: 开始日期 (YYYY-MM-DD)
        end_date: 结束日期 (YYYY-MM-DD)

    响应:
        {
            "success": true,
            "data": {
                "uploads": [...],
                "total": 10
            },
            "timestamp": "..."
        }
    """
    try:
        limit = int(request.args.get('limit', 100))
        offset = int(request.args.get('offset', 0))
        patient_name = request.args.get('patient_name')
        hospital_name = request.args.get('hospital_name')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')

        upload_store = get_upload_store()
        uploads = upload_store.list_uploads(
            limit=limit,
            offset=offset,
            patient_name=patient_name,
            hospital_name=hospital_name,
            start_date=start_date,
            end_date=end_date
        )

        total = upload_store.count_uploads(
            patient_name=patient_name,
            hospital_name=hospital_name,
            start_date=start_date,
            end_date=end_date
        )

        return jsonify(success_response({
            "uploads": [u.to_dict() for u in uploads],
            "total": total
        }))

    except Exception as e:
        logger.error(f"获取上传历史失败: {e}", exc_info=True)
        return jsonify(error_response("DB_ERROR", f"获取失败: {str(e)}")), 500


@bp.route('/upload_history/stats', methods=['GET'])
def get_upload_stats():
    """获取上传记录统计数据。

    响应:
        {
            "success": true,
            "data": { ...统计信息... },
            "timestamp": "..."
        }
    """
    try:
        upload_store = get_upload_store()
        stats = upload_store.get_statistics()

        return jsonify(success_response(stats))

    except Exception as e:
        logger.error(f"获取上传统计失败: {e}", exc_info=True)
        return jsonify(error_response("DB_ERROR", f"统计失败: {str(e)}")), 500


@bp.route('/upload_history/<record_id>', methods=['GET'])
def get_upload_record(record_id):
    """获取单个上传记录详情。

    路径参数:
        record_id: 记录 ID

    响应:
        {
            "success": true,
            "data": { ...记录详情... },
            "timestamp": "..."
        }
    """
    try:
        upload_store = get_upload_store()
        record = upload_store.get_upload(record_id)

        if record:
            return jsonify(success_response(record.to_dict()))
        else:
            return jsonify(error_response("NOT_FOUND", "记录不存在")), 404

    except Exception as e:
        logger.error(f"获取上传记录失败: {e}", exc_info=True)
        return jsonify(error_response("DB_ERROR", f"获取失败: {str(e)}")), 500


# ============================================================================
# 案例管理 API
# ============================================================================

@bp.route('/cases', methods=['GET'])
def get_cases():
    """获取历史案例列表。

    查询参数:
        limit: 返回数量 (默认 100)
        offset: 偏移量 (默认 0)
        denial_type: 拒付类型筛选
        appeal_result: 申诉结果筛选

    响应:
        {
            "success": true,
            "data": {
                "cases": [...],
                "total": 10
            },
            "timestamp": "..."
        }
    """
    try:
        limit = int(request.args.get('limit', 100))
        offset = int(request.args.get('offset', 0))
        denial_type = request.args.get('denial_type')
        appeal_result = request.args.get('appeal_result')

        case_store = get_case_store()
        cases = case_store.list_cases(
            limit=limit,
            offset=offset,
            denial_type=denial_type,
            appeal_result=appeal_result
        )

        total = case_store.count_cases(
            denial_type=denial_type,
            appeal_result=appeal_result
        )

        return jsonify(success_response({
            "cases": [c.to_dict() for c in cases],
            "total": total
        }))

    except Exception as e:
        logger.error(f"获取案例失败: {e}", exc_info=True)
        return jsonify(error_response("DB_ERROR", f"获取失败: {str(e)}")), 500


# ============================================================================
# 辩论记录 API
# ============================================================================

@bp.route('/debate_records', methods=['GET'])
def get_debate_records():
    """获取辩论记录列表。

    查询参数:
        limit: 返回数量 (默认 100)
        offset: 偏移量 (默认 0)
        result: 结果筛选 (win/lose/continue)
        case_id: 案件ID筛选

    响应:
        {
            "success": true,
            "data": {
                "records": [...],
                "total": 10
            },
            "timestamp": "..."
        }
    """
    try:
        from src.generator.debate_simulator import DebateStorage

        limit = int(request.args.get('limit', 100))
        offset = int(request.args.get('offset', 0))
        result_filter = request.args.get('result')
        case_id = request.args.get('case_id')

        storage = DebateStorage()
        records = storage.list_records(
            limit=limit,
            offset=offset,
            result_filter=result_filter
        )

        # 统计总数
        import sqlite3
        db_path = storage.db_path
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            query = "SELECT COUNT(*) FROM debate_records"
            if result_filter:
                query += " WHERE result = ?"
                cursor.execute(query, (result_filter,))
            else:
                cursor.execute(query)
            total = cursor.fetchone()[0]

        return jsonify(success_response({
            "records": [r.to_dict() for r in records],
            "total": total
        }))

    except Exception as e:
        logger.error(f"获取辩论记录失败: {e}", exc_info=True)
        return jsonify(error_response("DB_ERROR", f"获取失败: {str(e)}")), 500


@bp.route('/debate_records/<record_id>', methods=['GET'])
def get_debate_record(record_id):
    """获取单个辩论记录详情。

    路径参数:
        record_id: 记录 ID

    响应:
        {
            "success": true,
            "data": { ...记录详情... },
            "timestamp": "..."
        }
    """
    try:
        from src.generator.debate_simulator import DebateStorage

        storage = DebateStorage()
        record = storage.get_record(record_id)

        if record:
            return jsonify(success_response(record.to_dict()))
        else:
            return jsonify(error_response("NOT_FOUND", "记录不存在")), 404

    except Exception as e:
        logger.error(f"获取辩论记录失败: {e}", exc_info=True)
        return jsonify(error_response("DB_ERROR", f"获取失败: {str(e)}")), 500


# ============================================================================
# 统计数据 API
# ============================================================================

@bp.route('/statistics', methods=['GET'])
def get_statistics():
    """获取综合统计数据。

    查询参数:
        type: 统计类型 (upload/case/debate/all)

    响应:
        {
            "success": true,
            "data": {
                "upload_stats": {...},
                "case_stats": {...},
                "debate_stats": {...}
            },
            "timestamp": "..."
        }
    """
    try:
        stat_type = request.args.get('type', 'all')

        stats = {}

        if stat_type in ['upload', 'all']:
            try:
                upload_store = get_upload_store()
                stats['upload_stats'] = upload_store.get_statistics()
            except Exception as e:
                logger.warning(f"获取上传统计失败: {e}")
                stats['upload_stats'] = {"error": str(e)}

        if stat_type in ['case', 'all']:
            try:
                case_store = get_case_store()
                stats['case_stats'] = {
                    "total": case_store.count_cases(),
                    "by_type": {},  # 可以扩展
                    "by_result": {}  # 可以扩展
                }
            except Exception as e:
                logger.warning(f"获取案例统计失败: {e}")
                stats['case_stats'] = {"error": str(e)}

        if stat_type in ['debate', 'all']:
            try:
                from src.generator.debate_simulator import DebateStorage
                storage = DebateStorage()

                import sqlite3
                with sqlite3.connect(storage.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT COUNT(*), result FROM debate_records GROUP BY result")
                    result_counts = {row[1]: row[0] for row in cursor.fetchall()}

                    cursor.execute("SELECT AVG(final_score) FROM debate_records")
                    avg_score = cursor.fetchone()[0] or 0

                    stats['debate_stats'] = {
                        "total": result_counts.get("total", 0),
                        "results": result_counts,
                        "avg_score": round(avg_score, 2)
                    }
            except Exception as e:
                logger.warning(f"获取辩论统计失败: {e}")
                stats['debate_stats'] = {"error": str(e)}

        return jsonify(success_response(stats))

    except Exception as e:
        logger.error(f"获取统计失败: {e}", exc_info=True)
        return jsonify(error_response("DB_ERROR", f"统计失败: {str(e)}")), 500


# ============================================================================
# 健康检查 API
# ============================================================================

@bp.route('/health', methods=['GET'])
def health_check():
    """健康检查端点。

    响应:
        {
            "success": true,
            "data": {
                "status": "healthy",
                "version": "0.1.0"
            },
            "timestamp": "..."
        }
    """
    return jsonify(success_response({
        "status": "healthy",
        "version": "0.1.0"
    }))


# ============================================================================
# API 文档端点
# ============================================================================

@bp.route('/docs', methods=['GET'])
def api_docs():
    """API 文档端点。

    返回 API 使用说明和示例。
    """
    return jsonify(success_response({
        "name": "医保申诉模拟器 API v1",
        "version": "0.1.0",
        "description": "提供拒付分析、策略生成、辩论模拟等核心功能",
        "endpoints": {
            "analyze": {
                "method": "POST",
                "path": "/api/v1/analyze",
                "description": "分析拒付通知",
                "content_type": "application/json 或 multipart/form-data"
            },
            "generate_strategy": {
                "method": "POST",
                "path": "/api/v1/generate_strategy",
                "description": "生成申诉策略"
            },
            "start_debate": {
                "method": "POST",
                "path": "/api/v1/start_debate",
                "description": "开始辩论模拟"
            },
            "continue_debate": {
                "method": "POST",
                "path": "/api/v1/continue_debate",
                "description": "继续辩论回合"
            },
            "upload_history": {
                "method": "GET",
                "path": "/api/v1/upload_history",
                "description": "获取上传历史记录"
            },
            "cases": {
                "method": "GET",
                "path": "/api/v1/cases",
                "description": "获取历史案例列表"
            },
            "debate_records": {
                "method": "GET",
                "path": "/api/v1/debate_records",
                "description": "获取辩论记录列表"
            },
            "statistics": {
                "method": "GET",
                "path": "/api/v1/statistics",
                "description": "获取综合统计数据"
            },
            "health": {
                "method": "GET",
                "path": "/api/v1/health",
                "description": "健康检查"
            }
        },
        "error_codes": {
            "VALIDATION_ERROR": "请求数据验证失败",
            "INVALID_REQUEST": "无效的请求",
            "MISSING_FIELD": "缺少必要字段",
            "NOT_FOUND": "资源不存在",
            "ANALYSIS_ERROR": "分析失败",
            "STRATEGY_ERROR": "策略生成失败",
            "DEBATE_ERROR": "辩论处理失败",
            "DB_ERROR": "数据库操作失败",
            "INTERNAL_ERROR": "服务器内部错误"
        },
        "response_format": {
            "success": {
                "success": True,
                "data": { ... },
                "message": "可选提示消息",
                "timestamp": "2026-03-24 12:00:00"
            },
            "error": {
                "success": False,
                "error": "错误代码",
                "message": "错误描述",
                "details": { ... },
                "timestamp": "2026-03-24 12:00:00"
            }
        }
    }))
