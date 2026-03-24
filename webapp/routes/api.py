"""API 路由 - 医保申诉模拟器 REST API。

提供以下 API 端点：
- /api/v1/analyze: 分析拒付通知
- /api/v1/generate_strategy: 生成申诉策略
- /api/v1/start_debate: 开始辩论
- /api/v1/continue_debate: 继续辩论
- /api/v1/upload_history: 上传历史记录管理
"""

import logging
from flask import Blueprint, request, jsonify, current_app

from src.parser.parser_factory import get_parser_factory
from src.parser.web_parser_wrapper import get_web_parser_wrapper
from src.generator.strategy_builder import get_strategy_builder
from src.generator.debate_simulator import create_debate_simulator
from src.storage.case_store import get_case_store
from src.storage.upload_history import get_upload_store, UploadRecord

# 配置日志
logger = logging.getLogger(__name__)

# 创建 API 蓝本
bp = Blueprint('api', __name__)


@bp.route('/analyze', methods=['POST'])
def analyze():
    """分析拒付通知。

    请求体 (multipart/form-data):
        file: 拒付通知文件
        text: 或直接提供拒付通知文本

    返回:
        {
            "success": bool,
            "data": ClaimNotice 对象,
            "error": str (可选)
        }
    """
    try:
        # 尝试从文件解析
        file_filename = None
        file_size = 0
        if 'file' in request.files:
            file = request.files['file']
            if file and file.filename:
                # 获取文件扩展名
                ext = file.filename.split('.')[-1].lower()
                # 获取文件内容
                file_content = file.read().decode('utf-8', errors='ignore')
                file_filename = file.filename
                file_size = len(file_content)

                # 使用解析器工厂解析
                parser_factory = get_parser_factory()
                notice = parser_factory.parse_text(file_content, ext)
                notice.raw_text = file_content
        elif 'text' in request.form:
            # 直接解析文本
            text = request.form['text']
            parser_factory = get_parser_factory()
            notice = parser_factory.parse_text(text, 'text')
            file_filename = 'text_input.txt'
            file_size = len(text)
        else:
            return jsonify({
                'success': False,
                'error': '请提供文件或文本内容'
            }), 400

        # 转换为字典
        result_data = notice.to_dict()

        # 保存上传记录（匿名上传）
        try:
            upload_store = get_upload_store()
            record = UploadRecord()
            record.record_id = f"upload_{file_filename}_{file_size}"
            record.filename = file_filename or 'unknown'
            record.file_size = file_size
            record.file_type = file_filename.split('.')[-1] if file_filename and '.' in file_filename else 'text'
            record.patient_name = notice.patient_name or ''
            record.patient_id = notice.medical_record_id or ''
            record.hospital_name = notice.hospital_name or ''
            record.deny_reasons = notice.deny_reasons or []
            record.deny_amount = notice.deny_amount or 0.0
            record.analyze_result = result_data
            # _parse_time 会在 __post_init__ 中自动设置为当前时间
            upload_store.add_upload(record)
        except Exception as e:
            logger.warning(f"保存上传记录失败: {e}")
            # 不因保存上传记录失败而返回错误

        return jsonify({
            'success': True,
            'data': result_data
        })
    except Exception as e:
        logger.error(f"分析拒付通知失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/generate_strategy', methods=['POST'])
def generate_strategy():
    """生成申诉策略。

    请求体 (JSON):
        {
            "denial_notice": ClaimNotice 字典,
            "medical_evidence": str (可选),
            "use_llm": bool (默认 true),
            "use_history": bool (默认 true)
        }

    返回:
        {
            "success": bool,
            "data": AppealStrategy 对象,
            "error": str (可选)
        }
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                'success': False,
                'error': '请求体为空'
            }), 400

        # 获取拒付通知信息
        denial_notice_data = data.get('denial_notice')
        if not denial_notice_data:
            return jsonify({
                'success': False,
                'error': '缺少 denial_notice 字段'
            }), 400

        # 从.parser.parser_base 导入以创建 ClaimNotice 对象
        from src.parser.parser_base import ClaimNotice
        notice = ClaimNotice(
            hospital_name=denial_notice_data.get('hospital_name'),
            patient_name=denial_notice_data.get('patient_name'),
            medical_record_id=denial_notice_data.get('medical_record_id'),
            insurance_type=denial_notice_data.get('insurance_type'),
            deny_reasons=denial_notice_data.get('deny_reasons', []),
            deny_amount=denial_notice_data.get('deny_amount'),
            deny_codes=denial_notice_data.get('deny_codes', []),
            diagnosis_code=denial_notice_data.get('diagnosis_code'),
            procedure_code=denial_notice_data.get('procedure_code'),
            drg_group=denial_notice_data.get('drg_group'),
            actual_cost=denial_notice_data.get('actual_cost'),
            payment_standard=denial_notice_data.get('payment_standard'),
            overage_amount=denial_notice_data.get('overage_amount'),
            admission_date=denial_notice_data.get('admission_date'),
            discharge_date=denial_notice_data.get('discharge_date'),
            issue_date=denial_notice_data.get('issue_date'),
            department=denial_notice_data.get('department'),
            contact_person=denial_notice_data.get('contact_person'),
            contact_phone=denial_notice_data.get('contact_phone'),
            raw_text=denial_notice_data.get('raw_text', ''),
        )

        # 构建策略
        strategy_builder = get_strategy_builder()
        strategy = strategy_builder.build_strategy(
            denial_notice=notice,
            medical_evidence=data.get('medical_evidence'),
            use_llm=data.get('use_llm', True),
            use_history=data.get('use_history', True),
        )

        return jsonify({
            'success': True,
            'data': strategy.to_dict()
        })
    except Exception as e:
        logger.error(f"生成策略失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/start_debate', methods=['POST'])
def start_debate():
    """开始一场新的辩论。

    请求体 (JSON):
        {
            "denial_type": str,
            "denial_reason": str,
            "denial_amount": float (可选),
            "case_id": str (可选),
            "auditor_personality": str (可选, default: standard)
        }

    返回:
        {
            "success": bool,
            "data": {
                "record_id": str,
                "initial_message": str
            },
            "error": str (可选)
        }
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                'success': False,
                'error': '请求体为空'
            }), 400

        # 获取辩论参数
        denial_type = data.get('denial_type')
        denial_reason = data.get('denial_reason')

        if not denial_type or not denial_reason:
            return jsonify({
                'success': False,
                'error': '缺少 denial_type 或 denial_reason 字段'
            }), 400

        # 创建辩论模拟器
        personality = data.get('auditor_personality', 'standard')
        simulator = create_debate_simulator(auditor_personality=personality)

        # 开始辩论
        record_id = simulator.start_debate(
            denial_type=denial_type,
            denial_reason=denial_reason,
            denial_amount=data.get('denial_amount', 0.0),
            case_id=data.get('case_id', ''),
        )

        # 获取初始消息
        initial_message = simulator.next_turn()

        return jsonify({
            'success': True,
            'data': {
                'record_id': record_id,
                'initial_message': initial_message
            }
        })
    except Exception as e:
        logger.error(f"开始辩论失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/continue_debate', methods=['POST'])
def continue_debate():
    """继续辩论回合。

    请求体 (JSON):
        {
            "record_id": str,
            "user_response": str,
            "auditor_personality": str (可选)
        }

    返回:
        {
            "success": bool,
            "data": {
                "auditor_reply": str,
                "turn": int,
                "result": str (win/lose/continue)
            },
            "error": str (可选)
        }
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                'success': False,
                'error': '请求体为空'
            }), 400

        record_id = data.get('record_id')
        user_response = data.get('user_response', '')

        if not record_id:
            return jsonify({
                'success': False,
                'error': '缺少 record_id 字段'
            }), 400

        # 创建模拟器并加载记录
        personality = data.get('auditor_personality', 'standard')
        simulator = create_debate_simulator(auditor_personality=personality)

        # 简单实现：使用 record_id 恢复辩论状态
        # 实际应用中需要持久化辩论状态
        # 这里为了演示，我们只进行一轮辩论
        denial_type = data.get('denial_type', '材料不全')
        denial_reason = data.get('denial_reason', '病历记录不完整')

        # 如果是新的辩论，初始化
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

        return jsonify({
            'success': True,
            'data': {
                'auditor_reply': auditor_reply,
                'turn': simulator.current_round,
                'result': result_str,
                'avg_score': sum(simulator.round_scores) / len(simulator.round_scores) if simulator.round_scores else 0
            }
        })
    except Exception as e:
        logger.error(f"继续辩论失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/save_strategy', methods=['POST'])
def save_strategy():
    """保存策略到文件。

    请求体 (JSON):
        {
            "strategy": AppealStrategy 字典,
            "filename": str (可选)
        }

    返回:
        {
            "success": bool,
            "data": {
                "file_path": str
            },
            "error": str (可选)
        }
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                'success': False,
                'error': '请求体为空'
            }), 400

        strategy_data = data.get('strategy')
        if not strategy_data:
            return jsonify({
                'success': False,
                'error': '缺少 strategy 字段'
            }), 400

        # 保存策略
        output_dir = current_app.config.get('OUTPUT_FOLDER', 'data/output')
        from src.generator.strategy_builder import AppealStrategy

        # 从字典创建 AppealStrategy 对象
        strategy = AppealStrategy(
            strategy_id=strategy_data.get('strategy_id', ''),
            denial_notice_id=strategy_data.get('denial_notice_id', ''),
            denial_type=strategy_data.get('denial_type', ''),
            denial_reason=strategy_data.get('denial_reason', ''),
            denial_amount=strategy_data.get('deny_amount', 0.0),
            rule_match_results=[],
            llm_analysis=None,
            evidence_chain=strategy_data.get('evidence_chain', []),
            evidence_gap_analysis=strategy_data.get('evidence_gap_analysis', ''),
            strategy_points=strategy_data.get('strategy_points', []),
            argument_points=strategy_data.get('argument_points', []),
            procedure_steps=strategy_data.get('procedure_steps', []),
            similar_cases=[],
            success_probability=strategy_data.get('success_probability', 0.0),
            confidence_score=strategy_data.get('confidence_score', 0.0),
            risk_level=strategy_data.get('risk_level', '低'),
            generate_time=strategy_data.get('generate_time', ''),
            strategy_version=strategy_data.get('strategy_version', '1.0'),
        )

        # 保存到文件
        file_path = strategy.save_to_file(output_dir)

        return jsonify({
            'success': True,
            'data': {
                'file_path': file_path
            }
        })
    except Exception as e:
        logger.error(f"保存策略失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/get_cases', methods=['GET'])
def get_cases():
    """获取历史案例列表。

    查询参数:
        limit: 返回数量限制 (默认 100)
        offset: 偏移量 (默认 0)
        denial_type: 拒付类型筛选 (可选)
        appeal_result: 申诉结果筛选 (可选)

    返回:
        {
            "success": bool,
            "data": {
                "cases": list,
                "total": int
            },
            "error": str (可选)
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

        return jsonify({
            'success': True,
            'data': {
                'cases': [c.to_dict() for c in cases],
                'total': total
            }
        })
    except Exception as e:
        logger.error(f"获取案例失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/upload_history', methods=['GET'])
def get_upload_history():
    """获取上传历史记录列表。

    查询参数:
        limit: 返回数量限制 (默认 100)
        offset: 偏移量 (默认 0)
        patient_name: 患者姓名筛选 (可选)
        hospital_name: 医院名称筛选 (可选)
        start_date: 开始日期筛选 (可选, 格式: YYYY-MM-DD)
        end_date: 结束日期筛选 (可选, 格式: YYYY-MM-DD)

    返回:
        {
            "success": bool,
            "data": {
                "uploads": list,
                "total": int
            },
            "error": str (可选)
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

        return jsonify({
            'success': True,
            'data': {
                'uploads': [u.to_dict() for u in uploads],
                'total': total
            }
        })
    except Exception as e:
        logger.error(f"获取上传历史失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/upload_history/stats', methods=['GET'])
def get_upload_stats():
    """获取上传记录统计数据。

    返回:
        {
            "success": bool,
            "data": 统计信息字典,
            "error": str (可选)
        }
    """
    try:
        upload_store = get_upload_store()
        stats = upload_store.get_statistics()

        return jsonify({
            'success': True,
            'data': stats
        })
    except Exception as e:
        logger.error(f"获取上传统计失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/upload_history', methods=['POST'])
def add_upload_record():
    """添加新的上传记录。

    请求体 (JSON):
        {
            "filename": str,
            "file_size": int,
            "file_type": str,
            "patient_name": str,
            "patient_id": str,
            "hospital_name": str,
            "deny_reasons": list,
            "deny_amount": float,
            "analyze_result": dict
        }

    返回:
        {
            "success": bool,
            "data": {
                "record_id": str
            },
            "error": str (可选)
        }
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                'success': False,
                'error': '请求体为空'
            }), 400

        record = UploadRecord()
        record.record_id = f"upload_{data.get('filename', '')}_{data.get('file_size', 0)}"
        record.filename = data.get('filename', '')
        record.file_size = int(data.get('file_size', 0))
        record.file_type = data.get('file_type', '')
        record.patient_name = data.get('patient_name', '')
        record.patient_id = data.get('patient_id', '')
        record.hospital_name = data.get('hospital_name', '')
        record.deny_reasons = data.get('deny_reasons', [])
        record.deny_amount = float(data.get('deny_amount', 0))
        record.analyze_result = data.get('analyze_result', {})

        upload_store = get_upload_store()
        if upload_store.add_upload(record):
            return jsonify({
                'success': True,
                'data': {'record_id': record.record_id}
            })
        else:
            return jsonify({
                'success': False,
                'error': '保存上传记录失败'
            }), 500
    except Exception as e:
        logger.error(f"添加上传记录失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/upload_history/<record_id>', methods=['GET'])
def get_upload_record(record_id):
    """获取单个上传记录详情。

    Args:
        record_id: 记录 ID

    返回:
        {
            "success": bool,
            "data": UploadRecord 字典,
            "error": str (可选)
        }
    """
    try:
        upload_store = get_upload_store()
        record = upload_store.get_upload(record_id)

        if record:
            return jsonify({
                'success': True,
                'data': record.to_dict()
            })
        else:
            return jsonify({
                'success': False,
                'error': '记录不存在'
            }), 404
    except Exception as e:
        logger.error(f"获取上传记录失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
