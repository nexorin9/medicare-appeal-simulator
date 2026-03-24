#!/usr/bin/env python3
"""
医保申诉规则库验证脚本

用于验证医保申诉规则库JSON文件的格式和内容完整性
"""

import json
import os
import sys
from pathlib import Path
from typing import Any


# 规则文件定义
RULE_FILES = {
    "appeal_arguments": "data/policy_rules/appeal_arguments.json",
    "evidence_requirements": "data/policy_rules/evidence_requirements.json",
    "response_templates": "data/policy_rules/response_templates.json",
}


def validate_json_file(filepath: str) -> tuple[bool, list[str]]:
    """验证单个JSON文件"""
    errors = []
    warnings = []

    # 检查文件是否存在
    if not os.path.exists(filepath):
        errors.append(f"文件不存在: {filepath}")
        return False, errors, warnings

    # 读取并解析JSON
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        errors.append(f"JSON解析错误: {e}")
        return False, errors, warnings
    except Exception as e:
        errors.append(f"文件读取错误: {e}")
        return False, errors, warnings

    # 基本字段验证
    required_fields = ["id", "name", "description", "version"]
    for field in required_fields:
        if field not in data:
            errors.append(f"缺少必需字段: {field}")

    # 验证版本格式
    if "version" in data:
        version = data["version"]
        if not isinstance(version, str):
            errors.append("version 字段必须是字符串格式")
        elif not version.replace('.', '').isdigit():
            warnings.append("version 字段格式建议为 X.Y")

    return len(errors) == 0, errors, warnings


def validate_appeal_arguments(filepath: str) -> tuple[bool, list[str], list[str]]:
    """验证反驳论点库的特定结构"""
    errors = []
    warnings = []

    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # 验证 categories 字段
    if "categories" not in data:
        errors.append("appeal_arguments.json 缺少 categories 字段")
        return False, errors, warnings

    if not isinstance(data["categories"], list):
        errors.append("categories 字段必须是列表")
        return False, errors, warnings

    # 验证每个分类
    for i, category in enumerate(data["categories"]):
        cat_errors, cat_warnings = validate_category(category, i)
        errors.extend([f"[分类 {i+1}] {e}" for e in cat_errors])
        warnings.extend([f"[分类 {i+1}] {w}" for w in cat_warnings])

        # 验证每个论点
        if "arguments" in category:
            for j, argument in enumerate(category["arguments"]):
                arg_errors, arg_warnings = validate_appeal_argument(argument, j)
                errors.extend([f"[分类 {i+1} 论点 {j+1}] {e}" for e in arg_errors])
                warnings.extend([f"[分类 {i+1} 论点 {j+1}] {w}" for w in arg_warnings])

    return len(errors) == 0, errors, warnings


def validate_category(category: dict, index: int) -> tuple[list[str], list[str]]:
    """验证分类结构"""
    errors = []
    warnings = []
    required_fields = ["category_id", "name", "description", "arguments"]

    for field in required_fields:
        if field not in category:
            errors.append(f"缺少字段: {field}")

    # 验证 category_id 格式（仅警告）
    if "category_id" in category:
        cid = category["category_id"]
        if not isinstance(cid, str) or not cid.endswith("_rules"):
            warnings.append("category_id 格式建议为 xxx_rules")

    # 验证 arguments 长度
    if "arguments" in category:
        if not isinstance(category["arguments"], list):
            errors.append("arguments 必须是列表")
        elif len(category["arguments"]) == 0:
            warnings.append(f"分类 {category.get('name', index)} 的 arguments 为空")

    return errors, warnings


def validate_appeal_argument(argument: dict, index: int) -> tuple[list[str], list[str]]:
    """验证论点结构"""
    errors = []
    warnings = []
    required_fields = ["argument_id", "title", "description", "logic_template", "evidence_required"]

    for field in required_fields:
        if field not in argument:
            errors.append(f"缺少字段: {field}")

    # 验证 argument_id 格式（仅警告）
    if "argument_id" in argument:
        aid = argument["argument_id"]
        if not isinstance(aid, str) or not aid.startswith("CA-"):
            warnings.append("argument_id 格式建议为 CA-XXX")

    # 验证逻辑模板长度
    if "logic_template" in argument:
        if len(argument["logic_template"]) < 20:
            warnings.append("logic_template 内容过短")

    # 验证证据要求
    if "evidence_required" in argument:
        if not isinstance(argument["evidence_required"], list):
            errors.append("evidence_required 必须是列表")
        elif len(argument["evidence_required"]) == 0:
            errors.append("evidence_required 不能为空")

    return errors, warnings


def validate_evidence_requirements(filepath: str) -> tuple[bool, list[str], list[str]]:
    """验证证据要求库的特定结构"""
    errors = []
    warnings = []

    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # 验证 scenarios 字段
    if "scenarios" not in data:
        errors.append("evidence_requirements.json 缺少 scenarios 字段")
        return False, errors, warnings

    if not isinstance(data["scenarios"], list):
        errors.append("scenarios 字段必须是列表")
        return False, errors, warnings

    # 验证每个场景
    for i, scenario in enumerate(data["scenarios"]):
        scenario_errors, scenario_warnings = validate_evidence_scenario(scenario, i)
        errors.extend([f"[场景 {i+1}] {e}" for e in scenario_errors])
        warnings.extend([f"[场景 {i+1}] {w}" for w in scenario_warnings])

        # 验证每个证据项
        if "evidence_items" in scenario:
            for j, item in enumerate(scenario["evidence_items"]):
                item_errors, item_warnings = validate_evidence_item(item, j)
                errors.extend([f"[场景 {i+1} 证据项 {j+1}] {e}" for e in item_errors])
                warnings.extend([f"[场景 {i+1} 证据项 {j+1}] {w}" for w in item_warnings])

    return len(errors) == 0, errors, warnings


def validate_evidence_scenario(scenario: dict, index: int) -> tuple[list[str], list[str]]:
    """验证场景结构"""
    errors = []
    warnings = []
    required_fields = ["scenario_id", "name", "description", "evidence_items"]

    for field in required_fields:
        if field not in scenario:
            errors.append(f"缺少字段: {field}")

    # 验证 scenario_id 格式（仅警告）
    if "scenario_id" in scenario:
        sid = scenario["scenario_id"]
        if not isinstance(sid, str) or not sid.endswith("_dispute"):
            warnings.append("scenario_id 格式建议为 xxx_dispute")

    # 验证 evidence_items
    if "evidence_items" in scenario:
        if not isinstance(scenario["evidence_items"], list):
            errors.append("evidence_items 必须是列表")
        elif len(scenario["evidence_items"]) == 0:
            warnings.append(f"场景 {scenario.get('name', index)} 的 evidence_items 为空")

    return errors, warnings


def validate_evidence_item(item: dict, index: int) -> tuple[list[str], list[str]]:
    """验证证据项结构"""
    errors = []
    warnings = []
    required_fields = ["item_id", "name", "description", "required_fields"]

    for field in required_fields:
        if field not in item:
            errors.append(f"缺少字段: {field}")

    # 验证 item_id 格式（仅警告）
    if "item_id" in item:
        iid = item["item_id"]
        if not isinstance(iid, str) or not iid.startswith("CE-"):
            warnings.append("item_id 格式建议为 CE-XXX")

    # 验证 required_fields
    if "required_fields" in item:
        if not isinstance(item["required_fields"], list):
            errors.append("required_fields 必须是列表")
        elif len(item["required_fields"]) == 0:
            errors.append("required_fields 不能为空")

    return errors, warnings


def validate_response_templates(filepath: str) -> tuple[bool, list[str], list[str]]:
    """验证话术模板库的特定结构"""
    errors = []
    warnings = []

    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # 验证 interaction_types 字段
    if "interaction_types" not in data:
        errors.append("response_templates.json 缺少 interaction_types 字段")
        return False, errors, warnings

    if not isinstance(data["interaction_types"], list):
        errors.append("interaction_types 字段必须是列表")
        return False, errors, warnings

    # 验证每个交互类型
    for i, interaction in enumerate(data["interaction_types"]):
        interaction_errors, interaction_warnings = validate_interaction_type(interaction, i)
        errors.extend([f"[交互类型 {i+1}] {e}" for e in interaction_errors])
        warnings.extend([f"[交互类型 {i+1}] {w}" for w in interaction_warnings])

        # 验证每个模板
        if "templates" in interaction:
            for j, template in enumerate(interaction["templates"]):
                template_errors, template_warnings = validate_template(template, j)
                errors.extend([f"[交互类型 {i+1} 模板 {j+1}] {e}" for e in template_errors])
                warnings.extend([f"[交互类型 {i+1} 模板 {j+1}] {w}" for w in template_warnings])

    return len(errors) == 0, errors, warnings


def validate_interaction_type(interaction: dict, index: int) -> tuple[list[str], list[str]]:
    """验证交互类型结构"""
    errors = []
    warnings = []
    required_fields = ["type_id", "name", "description", "templates"]

    for field in required_fields:
        if field not in interaction:
            errors.append(f"缺少字段: {field}")

    # 验证 type_id 格式（仅警告）
    if "type_id" in interaction:
        tid = interaction["type_id"]
        if not isinstance(tid, str) or not tid.endswith("_dispute"):
            warnings.append("type_id 格式建议为 xxx_dispute")

    # 验证 templates
    if "templates" in interaction:
        if not isinstance(interaction["templates"], list):
            errors.append("templates 必须是列表")
        elif len(interaction["templates"]) == 0:
            warnings.append(f"交互类型 {interaction.get('name', index)} 的 templates 为空")

    return errors, warnings


def validate_template(template: dict, index: int) -> tuple[list[str], list[str]]:
    """验证模板结构"""
    errors = []
    warnings = []
    required_fields = ["template_id", "title", "script", "tone", "key_points"]

    for field in required_fields:
        if field not in template:
            errors.append(f"缺少字段: {field}")

    # 验证 template_id 格式（仅警告）
    if "template_id" in template:
        tid = template["template_id"]
        if not isinstance(tid, str) or not tid.startswith("IA-"):
            warnings.append("template_id 格式建议为 XXX-XXX")

    # 验证 script 长度
    if "script" in template:
        if len(template["script"]) < 50:
            warnings.append("script 内容过短")

    # 验证 key_points
    if "key_points" in template:
        if not isinstance(template["key_points"], list):
            errors.append("key_points 必须是列表")
        elif len(template["key_points"]) == 0:
            errors.append("key_points 不能为空")

    return errors, warnings


def main():
    """主函数"""
    project_root = Path(os.path.dirname(os.path.abspath(__file__))) / ".."
    base_path = project_root

    print("=" * 60)
    print("医保申诉规则库验证")
    print("=" * 60)
    print()

    total_files = 0
    total_passed = 0
    total_errors = 0
    total_warnings = 0

    for rule_name, relative_path in RULE_FILES.items():
        filepath = str(base_path / relative_path)
        total_files += 1

        print(f"[{total_files}] 验证: {rule_name}")
        print(f"     文件: {filepath}")

        # 基本JSON验证
        print("     - 基本格式验证: ", end="")
        valid, errors, warnings = validate_json_file(filepath)
        if valid:
            print("通过")
        else:
            print("失败")
            for error in errors:
                print(f"       错误: {error}")
            total_errors += len(errors)
            continue

        # 特定结构验证
        print(f"     - {rule_name} 结构验证:")
        if rule_name == "appeal_arguments":
            valid, errors, warnings = validate_appeal_arguments(filepath)
        elif rule_name == "evidence_requirements":
            valid, errors, warnings = validate_evidence_requirements(filepath)
        elif rule_name == "response_templates":
            valid, errors, warnings = validate_response_templates(filepath)

        total_errors += len(errors)
        total_warnings += len(warnings)

        if valid:
            print("       通过")
            if warnings:
                print(f"       警告: 共 {len(warnings)} 个建议")
                for warning in warnings[:3]:
                    print(f"       - {warning}")
                if len(warnings) > 3:
                    print(f"       ... 还有 {len(warnings) - 3} 个建议")
            total_passed += 1
        else:
            print(f"       失败 (共 {len(errors)} 个问题)")
            for error in errors[:5]:  # 最多显示5个错误
                print(f"       - {error}")
            if len(errors) > 5:
                print(f"       ... 还有 {len(errors) - 5} 个问题")

        print()

    # 总结
    print("=" * 60)
    print(f"验证完成: {total_passed}/{total_files} 通过")
    print(f"发现问题总数: {total_errors}")
    print(f"问题建议总数: {total_warnings}")
    print("=" * 60)

    return 0 if total_passed == total_files else 1


if __name__ == "__main__":
    sys.exit(main())
