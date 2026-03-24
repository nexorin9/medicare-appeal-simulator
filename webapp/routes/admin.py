"""管理员路由 - 医保规则管理界面。

提供以下功能：
- 规则列表查看
- 规则增删改查
- 规则导入/导出（JSON/YAML）
- 规则版本对比
"""

import os
import json
import yaml
import hashlib
import shutil
from datetime import datetime
from flask import Blueprint, render_template, jsonify, request, current_app, send_file
from werkzeug.utils import secure_filename

from src.generator.strategy_builder import StrategyBuilder

# 创建路由蓝本
bp = Blueprint('admin', __name__, url_prefix='/admin')

# 规则文件目录配置
RULES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         '..', 'data', 'policy_rules')


def get_rules_dir():
    """获取规则文件目录路径。"""
    return os.path.join(current_app.config.get('BASE_DIR', ''), 'data', 'policy_rules')


def load_rule_file(filename):
    """加载规则文件。

    Args:
        filename: 规则文件名

    Returns:
        规则数据字典
    """
    filepath = os.path.join(get_rules_dir(), filename)
    if not os.path.exists(filepath):
        return None

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            # 尝试解析为 JSON
            try:
                return json.loads(content)
            except json.JSONDecodeError:
                # 如果 JSON 解析失败，尝试 YAML
                return yaml.safe_load(content)
    except Exception as e:
        return {'error': str(e)}


def save_rule_file(filename, data):
    """保存规则文件。

    Args:
        filename: 规则文件名
        data: 规则数据字典

    Returns:
        (success, message)
    """
    filepath = os.path.join(get_rules_dir(), filename)
    try:
        # 确保目录存在
        os.makedirs(os.path.dirname(filepath), exist_ok=True)

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

        return True, '保存成功'
    except Exception as e:
        return False, f'保存失败: {str(e)}'


def delete_rule_file(filename):
    """删除规则文件。

    Args:
        filename: 规则文件名

    Returns:
        (success, message)
    """
    filepath = os.path.join(get_rules_dir(), filename)
    if not os.path.exists(filepath):
        return False, '文件不存在'

    try:
        os.remove(filepath)
        return True, '删除成功'
    except Exception as e:
        return False, f'删除失败: {str(e)}'


def get_all_rules():
    """获取所有规则文件列表。

    Returns:
        规则文件列表
    """
    rules_dir = get_rules_dir()
    if not os.path.exists(rules_dir):
        return []

    rules = []
    for filename in os.listdir(rules_dir):
        if filename.endswith('.json'):
            filepath = os.path.join(rules_dir, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    rules.append({
                        'filename': filename,
                        'id': data.get('id', filename.replace('.json', '')),
                        'name': data.get('name', '未知规则'),
                        'description': data.get('description', ''),
                        'version': data.get('version', '1.0'),
                        'rule_count': len(data.get('rules', [])),
                        'categories': len(data.get('categories', [])),
                        'updated': datetime.fromtimestamp(
                            os.path.getmtime(filepath)
                        ).strftime('%Y-%m-%d %H:%M:%S'),
                        'file_size': os.path.getsize(filepath)
                    })
            except Exception as e:
                rules.append({
                    'filename': filename,
                    'id': filename.replace('.json', ''),
                    'name': '解析失败',
                    'error': str(e)
                })

    return rules


def generate_file_hash(filepath):
    """生成文件哈希值用于版本对比。

    Args:
        filepath: 文件路径

    Returns:
        MD5 哈希字符串
    """
    with open(filepath, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()


def get_file_history(filename, limit=10):
    """获取规则文件的历史版本（简单实现：每次保存生成备份）。

    Args:
        filename: 规则文件名
        limit: 最大返回历史版本数

    Returns:
        历史版本列表
    """
    history_dir = os.path.join(get_rules_dir(), '.history')
    if not os.path.exists(history_dir):
        return []

    history = []
    for backup_file in sorted(os.listdir(history_dir), reverse=True)[:limit]:
        if backup_file.startswith(filename + '.'):
            filepath = os.path.join(history_dir, backup_file)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    history.append({
                        'version': backup_file.replace(filename + '.', ''),
                        'filename': backup_file,
                        'name': data.get('name', '未知规则'),
                        'version_num': data.get('version', '1.0'),
                        'rule_count': len(data.get('rules', [])),
                        'updated': datetime.fromtimestamp(
                            os.path.getmtime(filepath)
                        ).strftime('%Y-%m-%d %H:%M:%S'),
                        'hash': generate_file_hash(filepath)
                    })
            except Exception:
                pass

    return history


@bp.route('/rules')
def rules_page():
    """规则管理页面。

    Returns:
        渲染后的规则管理页面
    """
    rules = get_all_rules()
    return render_template('admin/rules.html', rules=rules)


@bp.route('/api/rules', methods=['GET'])
def api_get_rules():
    """API: 获取所有规则列表。

    Returns:
        规则列表
    """
    try:
        rules = get_all_rules()
        return jsonify({
            'success': True,
            'data': rules
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/api/rules/<filename>', methods=['GET'])
def api_get_rule(filename):
    """API: 获取单个规则文件内容。

    Args:
        filename: 规则文件名

    Returns:
        规则数据
    """
    try:
        data = load_rule_file(filename)
        if data is None:
            return jsonify({
                'success': False,
                'error': '文件不存在'
            }), 404

        if 'error' in data:
            return jsonify({
                'success': False,
                'error': data['error']
            }), 500

        return jsonify({
            'success': True,
            'data': data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/api/rules/<filename>', methods=['POST'])
def api_save_rule(filename):
    """API: 保存规则文件。

    Args:
        filename: 规则文件名

    Returns:
        保存结果
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'error': '无效的请求数据'
            }), 400

        # 更新版本号（简单自增）
        current_data = load_rule_file(filename) or {}
        current_version = current_data.get('version', '1.0')
        major, minor = 1, 0
        try:
            parts = current_version.split('.')
            major = int(parts[0]) if parts else 1
            minor = int(parts[1]) if len(parts) > 1 else 0
        except ValueError:
            pass

        # 简单的版本自增：minor 自增
        data['version'] = f"{major}.{minor + 1}"

        success, message = save_rule_file(filename, data)
        if success:
            return jsonify({
                'success': True,
                'message': message,
                'data': data
            })
        else:
            return jsonify({
                'success': False,
                'error': message
            }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/api/rules/<filename>', methods=['DELETE'])
def api_delete_rule(filename):
    """API: 删除规则文件。

    Args:
        filename: 规则文件名

    Returns:
        删除结果
    """
    try:
        success, message = delete_rule_file(filename)
        if success:
            return jsonify({
                'success': True,
                'message': message
            })
        else:
            return jsonify({
                'success': False,
                'error': message
            }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/api/rules/<filename>/history', methods=['GET'])
def api_get_rule_history(filename):
    """API: 获取规则文件历史版本。

    Args:
        filename: 规则文件名

    Returns:
        历史版本列表
    """
    try:
        history = get_file_history(filename)
        return jsonify({
            'success': True,
            'data': history
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/api/rules/<filename>/backup', methods=['POST'])
def api_backup_rule(filename):
    """API: 手动备份规则文件。

    Args:
        filename: 规则文件名

    Returns:
        备份结果
    """
    try:
        rules_dir = get_rules_dir()
        history_dir = os.path.join(rules_dir, '.history')
        os.makedirs(history_dir, exist_ok=True)

        src_path = os.path.join(rules_dir, filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_filename = f"{filename}.{timestamp}"
        dst_path = os.path.join(history_dir, backup_filename)

        shutil.copy2(src_path, dst_path)

        return jsonify({
            'success': True,
            'message': '备份成功',
            'data': {
                'filename': backup_filename,
                'timestamp': timestamp
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/api/rules/import', methods=['POST'])
def api_import_rule():
    """API: 导入规则文件（JSON/YAML）。

    Returns:
        导入结果
    """
    if 'file' not in request.files:
        return jsonify({
            'success': False,
            'error': '未找到文件'
        }), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({
            'success': False,
            'error': '文件名为空'
        }), 400

    try:
        # 安全处理文件名
        filename = secure_filename(file.filename)
        if not filename.endswith(('.json', '.yaml', '.yml')):
            return jsonify({
                'success': False,
                'error': '仅支持 JSON 或 YAML 格式'
            }), 400

        # 读取文件内容
        content = file.read().decode('utf-8')

        # 解析内容
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            try:
                data = yaml.safe_load(content)
            except yaml.YAMLError as e:
                return jsonify({
                    'success': False,
                    'error': f'文件解析失败: {str(e)}'
                }), 400

        # 验证数据结构
        if 'rules' not in data and 'categories' not in data:
            return jsonify({
                'success': False,
                'error': '无效的规则文件格式'
            }), 400

        # 保存文件
        success, message = save_rule_file(filename, data)
        if success:
            return jsonify({
                'success': True,
                'message': '导入成功',
                'data': {
                    'filename': filename,
                    'rules_count': len(data.get('rules', [])),
                    'categories_count': len(data.get('categories', []))
                }
            })
        else:
            return jsonify({
                'success': False,
                'error': message
            }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/api/rules/export/<filename>', methods=['GET'])
def api_export_rule(filename):
    """API: 导出规则文件。

    Args:
        filename: 规则文件名

    Returns:
        规则文件下载
    """
    try:
        filepath = os.path.join(get_rules_dir(), filename)
        if not os.path.exists(filepath):
            return jsonify({
                'success': False,
                'error': '文件不存在'
            }), 404

        response = send_file(
            filepath,
            mimetype='application/json',
            as_attachment=True,
            download_name=filename
        )
        response.headers['X-Suggested-Filename'] = filename
        return response
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/api/rules/compare/<filename>', methods=['POST'])
def api_compare_versions(filename):
    """API: 对比两个版本的规则差异。

    Args:
        filename: 规则文件名

    Returns:
        差异对比结果
    """
    try:
        data = request.get_json()
        if not data or 'version1' not in data or 'version2' not in data:
            return jsonify({
                'success': False,
                'error': '缺少版本标识'
            }), 400

        version1 = data['version1']
        version2 = data['version2']

        # 加载两个版本
        rules_dir = get_rules_dir()

        # 版本1：可能来自历史目录
        filepath1 = os.path.join(rules_dir, version1)
        if not os.path.exists(filepath1):
            history_dir = os.path.join(rules_dir, '.history')
            filepath1 = os.path.join(history_dir, version1)

        if not os.path.exists(filepath1):
            return jsonify({
                'success': False,
                'error': f'版本1不存在: {version1}'
            }), 404

        # 版本2
        filepath2 = os.path.join(rules_dir, version2)
        if not os.path.exists(filepath2):
            history_dir = os.path.join(rules_dir, '.history')
            filepath2 = os.path.join(history_dir, version2)

        if not os.path.exists(filepath2):
            return jsonify({
                'success': False,
                'error': f'版本2不存在: {version2}'
            }), 404

        # 读取并对比
        with open(filepath1, 'r', encoding='utf-8') as f:
            data1 = json.load(f)
        with open(filepath2, 'r', encoding='utf-8') as f:
            data2 = json.load(f)

        # 简单的差异对比
        def count_items(obj):
            return {
                'rules_count': len(obj.get('rules', [])),
                'categories_count': len(obj.get('categories', []))
            }

        diff = {
            'file1': {
                'name': version1,
                'hash': generate_file_hash(filepath1),
                'stats': count_items(data1)
            },
            'file2': {
                'name': version2,
                'hash': generate_file_hash(filepath2),
                'stats': count_items(data2)
            },
            'changes': {
                'rules_added': 0,
                'rules_removed': 0,
                'rules_modified': 0,
                'meta_changed': False
            }
        }

        # 对比规则
        rules1 = {r.get('rule_id', r.get('argument_id')): r for r in data1.get('rules', [])}
        rules2 = {r.get('rule_id', r.get('argument_id')): r for r in data2.get('rules', [])}

        all_ids = set(rules1.keys()) | set(rules2.keys())

        for rule_id in all_ids:
            in_old = rule_id in rules1
            in_new = rule_id in rules2

            if in_new and not in_old:
                diff['changes']['rules_added'] += 1
            elif in_old and not in_new:
                diff['changes']['rules_removed'] += 1
            elif rules1[rule_id] != rules2[rule_id]:
                diff['changes']['rules_modified'] += 1

        # 对比元数据
        meta_fields = ['name', 'description', 'version', 'updated']
        for field in meta_fields:
            if data1.get(field) != data2.get(field):
                diff['changes']['meta_changed'] = True
                break

        return jsonify({
            'success': True,
            'data': diff
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/api/validate-rules', methods=['POST'])
def api_validate_rules():
    """API: 验证规则文件格式和内容。

    Returns:
        验证结果
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'error': '无效的请求数据'
            }), 400

        errors = []
        warnings = []

        # 验证基本结构
        if 'name' not in data:
            errors.append('缺少 "name" 字段')

        if 'rules' in data:
            for i, rule in enumerate(data['rules']):
                if 'rule_id' not in rule:
                    errors.append(f'规则[{i}]: 缺少 "rule_id"')
                if 'name' not in rule:
                    errors.append(f'规则[{i}]: 缺少 "name"')
                if 'keywords' not in rule:
                    warnings.append(f'规则[{i}]: 建议添加 "keywords"')

        if 'categories' in data:
            for i, category in enumerate(data['categories']):
                if 'category_id' not in category:
                    errors.append(f'分类[{i}]: 缺少 "category_id"')
                if 'name' not in category:
                    errors.append(f'分类[{i}]: 缺少 "name"')
                if 'arguments' in category:
                    for j, arg in enumerate(category['arguments']):
                        if 'argument_id' not in arg:
                            errors.append(f'分类[{i}] 论点[{j}]: 缺少 "argument_id"')

        if errors:
            return jsonify({
                'success': False,
                'errors': errors,
                'warnings': warnings
            })

        return jsonify({
            'success': True,
            'message': '规则验证通过',
            'warnings': warnings
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
