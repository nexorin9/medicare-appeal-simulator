"""历史申诉案例存储 - 存储和管理历史申诉案例。"""

import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import sqlite3


@dataclass
class AppealCase:
    """申诉案例数据模型。"""
    case_id: str = ""
    patient_name: str = ""  # 患者姓名（脱敏）
    patient_id: str = ""  # 患者ID（脱敏）
    denial_notice_id: str = ""  # 拒付通知ID
    denial_type: str = ""  # 拒付类型
    denial_reason: str = ""  # 拒付原因
    denial_amount: float = 0.0  # 拒付金额
    appeal_result: str = ""  # 申诉结果：成功/失败/进行中
    appeal_date: str = ""  # 申诉日期
    evidence_provided: List[str] = field(default_factory=list)  # 提供的证据
    argument_summary: str = ""  # 申诉理由摘要
    appeal_steps: List[str] = field(default_factory=list)  # 申诉步骤
    reviewer: str = ""  # 申诉处理人
    notes: str = ""  # 备注
    related_rules: List[str] = field(default_factory=list)  # 相关拒付规则
    appeal_document_path: str = ""  # 申诉文档路径
    create_time: str = ""  # 创建时间
    update_time: str = ""  # 更新时间

    def __post_init__(self):
        """初始化默认值。"""
        if not self.appeal_steps:
            self.appeal_steps = []
        if not self.related_rules:
            self.related_rules = []
        if not self.evidence_provided:
            self.evidence_provided = []
        if not self.create_time:
            self.create_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if not self.update_time:
            self.update_time = self.create_time

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "case_id": self.case_id,
            "patient_name": self.patient_name,
            "patient_id": self.patient_id,
            "denial_notice_id": self.denial_notice_id,
            "denial_type": self.denial_type,
            "denial_reason": self.denial_reason,
            "denial_amount": self.denial_amount,
            "appeal_result": self.appeal_result,
            "appeal_date": self.appeal_date,
            "evidence_provided": self.evidence_provided,
            "argument_summary": self.argument_summary,
            "appeal_steps": self.appeal_steps,
            "reviewer": self.reviewer,
            "notes": self.notes,
            "related_rules": self.related_rules,
            "appeal_document_path": self.appeal_document_path,
            "create_time": self.create_time,
            "update_time": self.update_time,
        }

    def to_json(self) -> str:
        """转换为 JSON 字符串。"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AppealCase":
        """从字典创建实例。"""
        case = cls()
        case.case_id = data.get("case_id", "")
        case.patient_name = data.get("patient_name", "")
        case.patient_id = data.get("patient_id", "")
        case.denial_notice_id = data.get("denial_notice_id", "")
        case.denial_type = data.get("denial_type", "")
        case.denial_reason = data.get("denial_reason", "")
        case.denial_amount = float(data.get("denial_amount", 0))
        case.appeal_result = data.get("appeal_result", "")
        case.appeal_date = data.get("appeal_date", "")
        case.evidence_provided = data.get("evidence_provided", [])
        case.argument_summary = data.get("argument_summary", "")
        case.appeal_steps = data.get("appeal_steps", [])
        case.reviewer = data.get("reviewer", "")
        case.notes = data.get("notes", "")
        case.related_rules = data.get("related_rules", [])
        case.appeal_document_path = data.get("appeal_document_path", "")
        case.create_time = data.get("create_time", "")
        case.update_time = data.get("update_time", "")
        return case

    @classmethod
    def from_json(cls, json_str: str) -> "AppealCase":
        """从 JSON 字符串创建实例。"""
        data = json.loads(json_str)
        return cls.from_dict(data)


@dataclass
class CaseScore:
    """案例评分数据模型。"""
    case_id: str = ""
    success_rate: float = 0.0  # 申诉成功率 (0-100)
    evidence_quality: float = 0.0  # 证据质量 (0-100)
    argument_quality: float = 0.0  # 申诉理由质量 (0-100)
    completeness: float = 0.0  # 案例完整性 (0-100)
    overall_score: float = 0.0  # 综合评分

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "case_id": self.case_id,
            "success_rate": self.success_rate,
            "evidence_quality": self.evidence_quality,
            "argument_quality": self.argument_quality,
            "completeness": self.completeness,
            "overall_score": self.overall_score,
        }


class CaseStore:
    """历史申诉案例存储类 - 支持 SQLite 和 JSON 两种存储 backend。"""

    def __init__(self, db_path: Optional[str] = None, data_dir: Optional[str] = None):
        """初始化案例存储。

        Args:
            db_path: SQLite 数据库路径（可选）
            data_dir: JSON 数据目录路径（可选）
        """
        self.db_path = db_path or "data/cases.db"
        self.data_dir = data_dir or "data/mock_data"
        self._dbconn = None
        self._use_sqlite = db_path is not None
        self._init_storage()

    def _init_storage(self) -> None:
        """初始化存储 backend（SQLite 或 JSON）。"""
        if self._use_sqlite:
            self._init_sqlite()
        else:
            self._init_json_backend()

    def _init_sqlite(self) -> None:
        """初始化 SQLite 数据库。"""
        self._dbconn = sqlite3.connect(self.db_path)
        self._dbconn.row_factory = sqlite3.Row
        cursor = self._dbconn.cursor()

        # 创建案例表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS appeal_cases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id TEXT UNIQUE NOT NULL,
                patient_name TEXT,
                patient_id TEXT,
                denial_notice_id TEXT,
                denial_type TEXT,
                denial_reason TEXT,
                denial_amount REAL,
                appeal_result TEXT,
                appeal_date TEXT,
                evidence_provided TEXT,
                argument_summary TEXT,
                appeal_steps TEXT,
                reviewer TEXT,
                notes TEXT,
                related_rules TEXT,
                appeal_document_path TEXT,
                create_time TEXT,
                update_time TEXT,
                score_success_rate REAL,
                score_evidence_quality REAL,
                score_argument_quality REAL,
                score_completeness REAL,
                score_overall REAL
            )
        """)

        # 创建索引
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_appeal_cases_denial_type
            ON appeal_cases(denial_type)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_appeal_cases_result
            ON appeal_cases(appeal_result)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_appeal_cases_date
            ON appeal_cases(appeal_date)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_appeal_cases_patient
            ON appeal_cases(patient_name)
        """)

        self._dbconn.commit()

    def _init_json_backend(self) -> None:
        """初始化 JSON 后端存储。"""
        # 确保数据目录存在
        data_path = Path(self.data_dir)
        data_path.mkdir(parents=True, exist_ok=True)

        # 初始化案例文件
        self._cases_file = data_path / "appeal_cases.json"
        if not self._cases_file.exists():
            self._cases_file.write_text(json.dumps({"cases": []}, ensure_ascii=False, indent=2))

    def _parse_json_cases(self) -> Dict[str, Any]:
        """从 JSON 文件解析案例数据。

        Returns:
            案例数据字典
        """
        with open(self._cases_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save_json_cases(self, data: Dict[str, Any]) -> None:
        """保存案例数据到 JSON 文件。

        Args:
            data: 案例数据字典
        """
        with open(self._cases_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def add_case(self, case: AppealCase, score: Optional[CaseScore] = None) -> bool:
        """添加新案例。

        Args:
            case: AppealCase 对象
            score: CaseScore 对象（可选）

        Returns:
            True 如果成功，False 如果失败
        """
        case.update_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if self._use_sqlite:
            return self._add_case_sqlite(case, score)
        else:
            return self._add_case_json(case, score)

    def _add_case_sqlite(self, case: AppealCase, score: Optional[CaseScore] = None) -> bool:
        """使用 SQLite 添加案例。

        Args:
            case: AppealCase 对象
            score: CaseScore 对象（可选）

        Returns:
            True 如果成功，False 如果失败
        """
        try:
            cursor = self._dbconn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO appeal_cases
                (case_id, patient_name, patient_id, denial_notice_id,
                 denial_type, denial_reason, denial_amount, appeal_result,
                 appeal_date, evidence_provided, argument_summary, appeal_steps,
                 reviewer, notes, related_rules, appeal_document_path,
                 create_time, update_time,
                 score_success_rate, score_evidence_quality, score_argument_quality,
                 score_completeness, score_overall)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                case.case_id,
                case.patient_name,
                case.patient_id,
                case.denial_notice_id,
                case.denial_type,
                case.denial_reason,
                case.denial_amount,
                case.appeal_result,
                case.appeal_date,
                json.dumps(case.evidence_provided, ensure_ascii=False),
                case.argument_summary,
                json.dumps(case.appeal_steps, ensure_ascii=False),
                case.reviewer,
                case.notes,
                json.dumps(case.related_rules, ensure_ascii=False),
                case.appeal_document_path,
                case.create_time,
                case.update_time,
                score.success_rate if score else None,
                score.evidence_quality if score else None,
                score.argument_quality if score else None,
                score.completeness if score else None,
                score.overall_score if score else None,
            ))
            self._dbconn.commit()
            return True
        except Exception as e:
            print(f"添加案例失败: {e}")
            return False

    def _add_case_json(self, case: AppealCase, score: Optional[CaseScore] = None) -> bool:
        """使用 JSON 添加案例。

        Args:
            case: AppealCase 对象
            score: CaseScore 对象（可选）

        Returns:
            True 如果成功，False 如果失败
        """
        try:
            data = self._parse_json_cases()
            data["cases"].append(case.to_dict())

            # 添加评分信息
            if score:
                case_id = case.case_id
                if "scores" not in data:
                    data["scores"] = {}
                data["scores"][case_id] = score.to_dict()

            self._save_json_cases(data)
            return True
        except Exception as e:
            print(f"添加案例失败: {e}")
            return False

    def get_case(self, case_id: str) -> Optional[AppealCase]:
        """根据 ID 获取案例。

        Args:
            case_id: 案例 ID

        Returns:
            AppealCase 对象，如果不存在则返回 None
        """
        if self._use_sqlite:
            return self._get_case_sqlite(case_id)
        else:
            return self._get_case_json(case_id)

    def _get_case_sqlite(self, case_id: str) -> Optional[AppealCase]:
        """使用 SQLite 获取案例。

        Args:
            case_id: 案例 ID

        Returns:
            AppealCase 对象，如果不存在则返回 None
        """
        cursor = self._dbconn.cursor()
        cursor.execute("SELECT * FROM appeal_cases WHERE case_id = ?", (case_id,))
        row = cursor.fetchone()

        if not row:
            return None

        case = AppealCase()
        case.case_id = row["case_id"]
        case.patient_name = row["patient_name"]
        case.patient_id = row["patient_id"]
        case.denial_notice_id = row["denial_notice_id"]
        case.denial_type = row["denial_type"]
        case.denial_reason = row["denial_reason"]
        case.denial_amount = row["denial_amount"]
        case.appeal_result = row["appeal_result"]
        case.appeal_date = row["appeal_date"]
        case.evidence_provided = json.loads(row["evidence_provided"]) if row["evidence_provided"] else []
        case.argument_summary = row["argument_summary"]
        case.appeal_steps = json.loads(row["appeal_steps"]) if row["appeal_steps"] else []
        case.reviewer = row["reviewer"]
        case.notes = row["notes"]
        case.related_rules = json.loads(row["related_rules"]) if row["related_rules"] else []
        case.appeal_document_path = row["appeal_document_path"]
        case.create_time = row["create_time"]
        case.update_time = row["update_time"]

        return case

    def _get_case_json(self, case_id: str) -> Optional[AppealCase]:
        """使用 JSON 获取案例。

        Args:
            case_id: 案例 ID

        Returns:
            AppealCase 对象，如果不存在则返回 None
        """
        data = self._parse_json_cases()
        for case_data in data.get("cases", []):
            if case_data.get("case_id") == case_id:
                return AppealCase.from_dict(case_data)
        return None

    def list_cases(
        self,
        limit: int = 100,
        offset: int = 0,
        denial_type: Optional[str] = None,
        appeal_result: Optional[str] = None
    ) -> List[AppealCase]:
        """列出案例。

        Args:
            limit: 返回数量限制
            offset: 偏移量
            denial_type: 拒付类型筛选（可选）
            appeal_result: 申诉结果筛选（可选）

        Returns:
            AppealCase 列表
        """
        if self._use_sqlite:
            return self._list_cases_sqlite(limit, offset, denial_type, appeal_result)
        else:
            return self._list_cases_json(limit, offset, denial_type, appeal_result)

    def _list_cases_sqlite(
        self,
        limit: int,
        offset: int,
        denial_type: Optional[str],
        appeal_result: Optional[str]
    ) -> List[AppealCase]:
        """使用 SQLite 列出案例。

        Returns:
            AppealCase 列表
        """
        cursor = self._dbconn.cursor()

        query = "SELECT * FROM appeal_cases"
        conditions = []
        params = []

        if denial_type:
            conditions.append("denial_type = ?")
            params.append(denial_type)
        if appeal_result:
            conditions.append("appeal_result = ?")
            params.append(appeal_result)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY update_time DESC LIMIT ? OFFSET ?"

        cursor.execute(query, params + [limit, offset])
        rows = cursor.fetchall()

        cases = []
        for row in rows:
            case = AppealCase()
            case.case_id = row["case_id"]
            case.patient_name = row["patient_name"]
            case.patient_id = row["patient_id"]
            case.denial_notice_id = row["denial_notice_id"]
            case.denial_type = row["denial_type"]
            case.denial_reason = row["denial_reason"]
            case.denial_amount = row["denial_amount"]
            case.appeal_result = row["appeal_result"]
            case.appeal_date = row["appeal_date"]
            case.evidence_provided = json.loads(row["evidence_provided"]) if row["evidence_provided"] else []
            case.argument_summary = row["argument_summary"]
            case.appeal_steps = json.loads(row["appeal_steps"]) if row["appeal_steps"] else []
            case.reviewer = row["reviewer"]
            case.notes = row["notes"]
            case.related_rules = json.loads(row["related_rules"]) if row["related_rules"] else []
            case.appeal_document_path = row["appeal_document_path"]
            case.create_time = row["create_time"]
            case.update_time = row["update_time"]
            cases.append(case)

        return cases

    def _list_cases_json(
        self,
        limit: int,
        offset: int,
        denial_type: Optional[str],
        appeal_result: Optional[str]
    ) -> List[AppealCase]:
        """使用 JSON 列出案例。

        Returns:
            AppealCase 列表
        """
        data = self._parse_json_cases()
        cases = []

        for case_data in data.get("cases", []):
            # 应用筛选
            if denial_type and case_data.get("denial_type") != denial_type:
                continue
            if appeal_result and case_data.get("appeal_result") != appeal_result:
                continue

            cases.append(AppealCase.from_dict(case_data))

        # 分页
        return cases[offset:offset + limit]

    def count_cases(self, denial_type: Optional[str] = None, appeal_result: Optional[str] = None) -> int:
        """统计案例数量。

        Args:
            denial_type: 拒付类型筛选（可选）
            appeal_result: 申诉结果筛选（可选）

        Returns:
            案例数量
        """
        if self._use_sqlite:
            return self._count_cases_sqlite(denial_type, appeal_result)
        else:
            return self._count_cases_json(denial_type, appeal_result)

    def _count_cases_sqlite(
        self,
        denial_type: Optional[str],
        appeal_result: Optional[str]
    ) -> int:
        """使用 SQLite 统计数量。"""
        cursor = self._dbconn.cursor()

        query = "SELECT COUNT(*) FROM appeal_cases"
        conditions = []
        params = []

        if denial_type:
            conditions.append("denial_type = ?")
            params.append(denial_type)
        if appeal_result:
            conditions.append("appeal_result = ?")
            params.append(appeal_result)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        cursor.execute(query, params)
        return cursor.fetchone()[0]

    def _count_cases_json(
        self,
        denial_type: Optional[str],
        appeal_result: Optional[str]
    ) -> int:
        """使用 JSON 统计数量。"""
        data = self._parse_json_cases()
        cases = data.get("cases", [])

        count = 0
        for case_data in cases:
            if denial_type and case_data.get("denial_type") != denial_type:
                continue
            if appeal_result and case_data.get("appeal_result") != appeal_result:
                continue
            count += 1

        return count

    def get_success_rate(self, denial_type: Optional[str] = None) -> float:
        """获取申诉成功率。

        Args:
            denial_type: 拒付类型筛选（可选）

        Returns:
            成功率 (0-100)
        """
        total = self.count_cases(denial_type=denial_type, appeal_result=None)
        if total == 0:
            return 0.0

        successful = self.count_cases(denial_type=denial_type, appeal_result="成功")
        return (successful / total) * 100

    def get_statistics(self) -> Dict[str, Any]:
        """获取案例统计信息。

        Returns:
            统计信息字典
        """
        if self._use_sqlite:
            return self._get_statistics_sqlite()
        else:
            return self._get_statistics_json()

    def _get_statistics_sqlite(self) -> Dict[str, Any]:
        """使用 SQLite 获取统计信息。"""
        cursor = self._dbconn.cursor()

        # 总数量
        cursor.execute("SELECT COUNT(*) FROM appeal_cases")
        total = cursor.fetchone()[0]

        # 按结果统计
        cursor.execute("""
            SELECT appeal_result, COUNT(*) as count
            FROM appeal_cases
            GROUP BY appeal_result
        """)
        result_stats = {row["appeal_result"]: row["count"] for row in cursor.fetchall()}

        # 按拒付类型统计
        cursor.execute("""
            SELECT denial_type, COUNT(*) as count
            FROM appeal_cases
            GROUP BY denial_type
            ORDER BY count DESC
        """)
        type_stats = {row["denial_type"]: row["count"] for row in cursor.fetchall()}

        # 按月份统计
        cursor.execute("""
            SELECT substr(appeal_date, 1, 7) as month, COUNT(*) as count
            FROM appeal_cases
            GROUP BY month
            ORDER BY month DESC
            LIMIT 12
        """)
        monthly_stats = {row["month"]: row["count"] for row in cursor.fetchall()}

        return {
            "total": total,
            "by_result": result_stats,
            "by_type": type_stats,
            "monthly": monthly_stats,
            "success_rate": self.get_success_rate(),
        }

    def _get_statistics_json(self) -> Dict[str, Any]:
        """使用 JSON 获取统计信息。"""
        data = self._parse_json_cases()
        cases = data.get("cases", [])

        total = len(cases)
        result_counts = {}
        type_counts = {}
        monthly_counts = {}

        for case in cases:
            # 按结果统计
            result = case.get("appeal_result", "未知")
            result_counts[result] = result_counts.get(result, 0) + 1

            # 按类型统计
            case_type = case.get("denial_type", "未知")
            type_counts[case_type] = type_counts.get(case_type, 0) + 1

            # 按月份统计
            date = case.get("appeal_date", "")
            if date:
                month = date[:7] if len(date) >= 7 else date
                monthly_counts[month] = monthly_counts.get(month, 0) + 1

        # 按月份排序
        sorted_monthly = dict(sorted(monthly_counts.items(), reverse=True)[:12])

        success_count = result_counts.get("成功", 0)
        success_rate = (success_count / total * 100) if total > 0 else 0.0

        return {
            "total": total,
            "by_result": result_counts,
            "by_type": type_counts,
            "monthly": sorted_monthly,
            "success_rate": success_rate,
        }

    def update_case(self, case_id: str, updates: Dict[str, Any]) -> bool:
        """更新案例。

        Args:
            case_id: 案例 ID
            updates: 更新字段字典

        Returns:
            True 如果成功，False 如果失败
        """
        if self._use_sqlite:
            return self._update_case_sqlite(case_id, updates)
        else:
            return self._update_case_json(case_id, updates)

    def _update_case_sqlite(self, case_id: str, updates: Dict[str, Any]) -> bool:
        """使用 SQLite 更新案例。"""
        try:
            cursor = self._dbconn.cursor()

            # 构建 UPDATE 语句
            Updates = []
            params = []

            # 处理列表类型字段
            list_fields = ["evidence_provided", "appeal_steps", "related_rules"]
            for field_name, value in updates.items():
                if field_name in list_fields and isinstance(value, list):
                    Updates.append(f"{field_name} = ?")
                    params.append(json.dumps(value, ensure_ascii=False))
                else:
                    Updates.append(f"{field_name} = ?")
                    params.append(value)

            if not Updates:
                return False

            updates_str = ", ".join(Updates)
            params.append(case_id)

            cursor.execute(f"UPDATE appeal_cases SET {updates_str} WHERE case_id = ?", params)
            self._dbconn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            print(f"更新案例失败: {e}")
            return False

    def _update_case_json(self, case_id: str, updates: Dict[str, Any]) -> bool:
        """使用 JSON 更新案例。"""
        try:
            data = self._parse_json_cases()

            for case_data in data.get("cases", []):
                if case_data.get("case_id") == case_id:
                    # 更新字段
                    for key, value in updates.items():
                        if key in case_data:
                            case_data[key] = value
                    case_data["update_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    self._save_json_cases(data)
                    return True

            return False
        except Exception as e:
            print(f"更新案例失败: {e}")
            return False

    def delete_case(self, case_id: str) -> bool:
        """删除案例。

        Args:
            case_id: 案例 ID

        Returns:
            True 如果成功，False 如果失败
        """
        if self._use_sqlite:
            return self._delete_case_sqlite(case_id)
        else:
            return self._delete_case_json(case_id)

    def _delete_case_sqlite(self, case_id: str) -> bool:
        """使用 SQLite 删除案例。"""
        try:
            cursor = self._dbconn.cursor()
            cursor.execute("DELETE FROM appeal_cases WHERE case_id = ?", (case_id,))
            self._dbconn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            print(f"删除案例失败: {e}")
            return False

    def _delete_case_json(self, case_id: str) -> bool:
        """使用 JSON 删除案例。"""
        try:
            data = self._parse_json_cases()
            original_len = len(data.get("cases", []))
            data["cases"] = [c for c in data.get("cases", []) if c.get("case_id") != case_id]
            self._save_json_cases(data)
            return len(data.get("cases", [])) < original_len
        except Exception as e:
            print(f"删除案例失败: {e}")
            return False

    def close(self) -> None:
        """关闭数据库连接。"""
        if self._use_sqlite and self._dbconn:
            self._dbconn.close()
            self._dbconn = None

    def __enter__(self):
        """上下文管理器入口。"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口。"""
        self.close()


# 全局默认实例
_default_store: Optional[CaseStore] = None


def get_case_store(db_path: Optional[str] = None, data_dir: Optional[str] = None) -> CaseStore:
    """获取全局默认案例存储实例。

    Args:
        db_path: SQLite 数据库路径（可选）
        data_dir: JSON 数据目录路径（可选）

    Returns:
        CaseStore 实例
    """
    global _default_store
    if _default_store is None:
        _default_store = CaseStore(db_path=db_path, data_dir=data_dir)
    return _default_store


def load_sample_cases(store: CaseStore, sample_file: str = "data/mock_data/appeal_cases_sample.json") -> int:
    """加载示例案例到存储。

    Args:
        store: CaseStore 实例
        sample_file: 示例文件路径

    Returns:
        加载的案例数量
    """
    count = 0

    # 检查文件是否存在
    if not os.path.exists(sample_file):
        print(f"示例文件不存在: {sample_file}")
        return 0

    with open(sample_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    for example in data.get("examples", []):
        case = AppealCase()
        case.case_id = example.get("case_id", "")
        case.denial_type = example.get("denial_type", "")
        case.denial_reason = example.get("denial_reason", "")
        case.appeal_result = example.get("appeal_result", "")
        case.evidence_provided = example.get("evidence_provided", [])
        case.argument_summary = example.get("argument_summary", "")

        if store.add_case(case):
            count += 1

    return count
