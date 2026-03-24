"""主页面路由 - 医保申诉模拟器 Web 界面。

提供以下页面：
- 首页：项目介绍和导航
- 上传页面：文件上传入口
- 策略生成：查看和管理申诉策略
- 辩论模拟：交互式辩论练习
- 统计信息：数据可视化
"""

from flask import Blueprint, render_template, jsonify, current_app

from src.storage.case_store import get_case_store

# 创建路由蓝本
bp = Blueprint('main', __name__)


@bp.route('/')
def index() -> str:
    """首页 - 项目介绍和导航。

    Returns:
        渲染后的首页模板
    """
    return render_template(
        'index.html',
        version=current_app.config.get('VERSION', '0.1.0')
    )


@bp.route('/upload')
def upload_page() -> str:
    """上传页面 - 文件上传入口。

    Returns:
        渲染后的上传页面模板
    """
    return render_template('upload.html', version=current_app.config.get('VERSION', '0.1.0'))


@bp.route('/strategy')
def strategy_page() -> str:
    """策略生成页面 - 查看和管理申诉策略。

    Returns:
        渲染后的策略页面模板
    """
    return render_template('strategy.html', version=current_app.config.get('VERSION', '0.1.0'))


@bp.route('/debate')
def debate_page() -> str:
    """辩论模拟页面 - 交互式辩论练习。

    Returns:
        渲染后的辩论页面模板
    """
    return render_template('debate.html', version=current_app.config.get('VERSION', '0.1.0'))


@bp.route('/statistics')
def statistics_page() -> str:
    """统计信息页面 - 数据可视化。

    Returns:
        渲染后的统计页面模板
    """
    # 获取案例统计数据
    case_store = get_case_store()
    stats = case_store.get_statistics()

    return render_template(
        'statistics.html',
        stats=stats,
        version=current_app.config.get('VERSION', '0.1.0')
    )


@bp.route('/about')
def about() -> str:
    """关于页面 - 项目信息。

    Returns:
        渲染后的关于页面模板
    """
    return render_template(
        'about.html',
        version=current_app.config.get('VERSION', '0.1.0')
    )


@bp.route('/api/get_statistics', methods=['GET'])
def api_get_statistics() -> dict:
    """API: 获取案例统计数据。

    Returns:
        统计数据字典
    """
    try:
        case_store = get_case_store()
        stats = case_store.get_statistics()
        return jsonify({
            'success': True,
            'data': stats
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/api/get_debate_types', methods=['GET'])
def api_get_debate_types() -> dict:
    """API: 获取辩论类型列表。

    Returns:
        辩论类型列表
    """
    debate_types = [
        {'value': '材料不全', 'label': '材料不全'},
        {'value': '编码错误', 'label': '编码错误'},
        {'value': '超限用药', 'label': '超限用药'},
        {'value': '重复检查', 'label': '重复检查'},
        {'value': '非适应症', 'label': '非适应症'},
        {'value': 'DRG相关', 'label': 'DRG相关'},
    ]
    return jsonify({
        'success': True,
        'data': debate_types
    })
