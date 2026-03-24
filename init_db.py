#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""数据库初始化脚本 - 初始化医保申诉模拟器的数据库表结构。

使用方法：
    python init_db.py
    python init_db.py --db-path data/custom.db
    python init_db.py --reset
"""

import argparse
import os
import sys
from datetime import datetime

# 添加项目根目录到 Python 路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.storage.models import (
    Base,
    get_engine,
    get_session,
    init_db,
    AppealCaseModel,
    UserModel,
    DialogueModel,
    UploadHistoryModel,
    RuleModel,
    AppealCaseScore,
)


def init_default_data(session):
    """初始化默认数据。

    Args:
        session: SQLAlchemy Session
    """
    print("正在初始化默认数据...")

    # 先删除现有数据（如果存在）
    from src.storage.models import RuleModel, AppealCaseModel, DialogueModel, UploadHistoryModel, UserModel
    session.query(UserModel).delete()
    session.query(RuleModel).delete()
    session.query(AppealCaseModel).delete()
    session.query(DialogueModel).delete()
    session.query(UploadHistoryModel).delete()
    session.commit()

    # 示例用户
    user = UserModel(
        user_id="admin_001",
        username="系统管理员",
        email="admin@hospital.com",
        org_name="示例医院信息科",
        org_type="hospital",
        is_active=True,
    )
    session.add(user)

    # 示例拒付规则
    deny_rules = [
        {
            "rule_id": "deny_001",
            "rule_type": "deny",
            "name": "材料不全规则",
            "description": "申请材料不完整或缺失关键证明文件",
            "category": "材料不全",
            "keywords": ["材料不全", "缺少材料", "证明文件缺失"],
            "match_mode": "fuzzy",
        },
        {
            "rule_id": "deny_002",
            "rule_type": "deny",
            "name": "编码错误规则",
            "description": "诊断编码或操作编码与病历记录不符",
            "category": "编码错误",
            "keywords": ["编码错误", "编码不匹配", "ICD编码错误"],
            "match_mode": "fuzzy",
        },
        {
            "rule_id": "deny_003",
            "rule_type": "deny",
            "name": "超限用药规则",
            "description": "药品使用超出限定范围或适应症",
            "category": "超限用药",
            "keywords": ["超限用药", "超适应症", "药品超限"],
            "match_mode": "fuzzy",
        },
        {
            "rule_id": "deny_004",
            "rule_type": "deny",
            "name": "重复检查规则",
            "description": "重复进行相同或相似的检查项目",
            "category": "重复检查",
            "keywords": ["重复检查", "重复检验", "重复检测"],
            "match_mode": "fuzzy",
        },
        {
            "rule_id": "deny_005",
            "rule_type": "deny",
            "name": "非适应症规则",
            "description": "治疗项目不属于医保目录适应症范围",
            "category": "非适应症",
            "keywords": ["非适应症", "超适应症", "适应症不符"],
            "match_mode": "fuzzy",
        },
    ]

    for rule_data in deny_rules:
        rule = RuleModel.from_dict(rule_data)
        session.add(rule)

    # 示例辩法论点
    appeal_rules = [
        {
            "rule_id": "appeal_001",
            "rule_type": "appeal",
            "name": "编码正确性反驳",
            "description": "从编码准确性角度进行申诉",
            "category": "编码错误",
            "argument_type": "编码正确性",
            "keywords": ["编码", "ICD", "诊断", "操作"],
            "match_mode": "fuzzy",
            "evidence_requirements": ["病历记录", "检查报告", "手术记录"],
            "success_rate": 0.65,
        },
        {
            "rule_id": "appeal_002",
            "rule_type": "appeal",
            "name": "医疗必要性反驳",
            "description": "从医疗服务临床必要性角度申诉",
            "category": "超限用药",
            "argument_type": "医疗必要性",
            "keywords": ["必要", "必须", "临床需要", "病情需要"],
            "match_mode": "fuzzy",
            "evidence_requirements": ["病历记录", "诊疗指南", "专家共识"],
            "success_rate": 0.72,
        },
        {
            "rule_id": "appeal_003",
            "rule_type": "appeal",
            "name": "记录完整性反驳",
            "description": "从病历记录完整性角度申诉",
            "category": "材料不全",
            "argument_type": "记录完整性",
            "keywords": ["完整", "齐全", "记录", "病历"],
            "match_mode": "fuzzy",
            "evidence_requirements": ["完整病历", "护理记录", "医嘱记录"],
            "success_rate": 0.58,
        },
    ]

    for rule_data in appeal_rules:
        rule = RuleModel.from_dict(rule_data)
        session.add(rule)

    session.commit()
    print("默认数据初始化完成！")


def reset_database(session, db_path: str):
    """重置数据库（删除所有表后重建）。

    Args:
        session: SQLAlchemy Session
        db_path: 数据库路径
    """
    print(f"正在重置数据库: {db_path}")
    engine = get_engine(db_path)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    print("数据库表结构已重建")


def main():
    """主函数。"""
    parser = argparse.ArgumentParser(description="初始化医保申诉模拟器数据库")
    parser.add_argument(
        "--db-path",
        default="data/cases.db",
        help="数据库文件路径（默认：data/cases.db）"
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="重置数据库（删除所有表后重建）"
    )

    args = parser.parse_args()

    # 确保数据目录存在
    db_dir = os.path.dirname(args.db_path)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir)
        print(f"创建数据目录: {db_dir}")

    # 重置数据库（如果指定）
    if args.reset:
        session = get_session(args.db_path)()
        reset_database(session, args.db_path)
        session.close()

    # 初始化数据库
    print(f"初始化数据库: {args.db_path}")
    init_db(args.db_path)

    # 初始化默认数据
    session = get_session(args.db_path)()
    init_default_data(session)
    session.close()

    print(f"\n数据库初始化完成！")
    print(f"数据库文件: {os.path.abspath(args.db_path)}")


if __name__ == "__main__":
    main()
