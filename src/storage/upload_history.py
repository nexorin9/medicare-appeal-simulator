"""上传历史记录存储 - 存储和管理用户上传记录。"""

import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# 导入 ClaimNotice - 优先从 parser 模块，其次从 storage 模块
try:
    from ..parser.parser_base import ClaimNotice
except ImportError:
    from ..parser_base import ClaimNotice


@dataclass
class UploadRecord:
    """上传记录数据模型。"""
    record_id: str = ""
    filename: str = ""
    file_size: int = 0
    file_type: str = ""
    patient_name: str = ""
    patient_id: str = ""
    hospital_name: str = ""
    deny_reasons: List[str] = field(default_factory=list)
    deny_amount: float = 0.0
    _parse_time: str = ""
    analyze_result: Dict[str, Any] = field(default_factory=dict)
    action_history: List[Dict[str, Any]] = field(default_factory=list)

    def __post_init__(self):
        """初始化默认值。"""
        if not self.deny_reasons:
            self.deny_reasons = []
        if not self.action_history:
            self.action_history = []
        if not self._parse_time:
            self._parse_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "record_id": self.record_id,
            "filename": self.filename,
            "file_size": self.file_size,
            "file_type": self.file_type,
            "patient_name": self.patient_name,
            "patient_id": self.patient_id,
            "hospital_name": self.hospital_name,
            "deny_reasons": self.deny_reasons,
            "deny_amount": self.deny_amount,
            "_parse_time": self._parse_time,
            "analyze_result": self.analyze_result,
            "action_history": self.action_history,
        }

    def to_json(self) -> str:
        """转换为 JSON 字符串。"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UploadRecord":
        """从字典创建实例。"""
        record = cls()
        record.record_id = data.get("record_id", "")
        record.filename = data.get("filename", "")
        record.file_size = int(data.get("file_size", 0))
        record.file_type = data.get("file_type", "")
        record.patient_name = data.get("patient_name", "")
        record.patient_id = data.get("patient_id", "")
        record.hospital_name = data.get("hospital_name", "")
        record.deny_reasons = data.get("deny_reasons", [])
        record.deny_amount = float(data.get("deny_amount", 0))
        record._parse_time = data.get("_parse_time", "")
        record.analyze_result = data.get("analyze_result", {})
        record.action_history = data.get("action_history", [])
        return record

    def add_action(self, action: str, details: Dict[str, Any] = None):
        """添加操作记录。

        Args:
            action: 操作类型（generate_strategy, start_debate, save_case 等）
            details: 详细信息（可选）
        """
        self.action_history.append({
            "action": action,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "details": details or {},
        })


class UploadHistoryStore:
    """上传历史记录存储类 - 使用 JSON 存储上传记录。"""

    def __init__(self, data_dir: Optional[str] = None):
        """初始化上传历史存储。

        Args:
            data_dir: 数据目录路径（可选）
        """
        self.data_dir = data_dir or "data/upload_history"
        self._init_storage()

    def _init_storage(self) -> None:
        """初始化存储目录和文件。"""
        data_path = Path(self.data_dir)
        data_path.mkdir(parents=True, exist_ok=True)

        # 初始化上传记录文件
        self._upload_file = data_path / "uploads.json"
        if not self._upload_file.exists():
            self._upload_file.write_text(json.dumps({"uploads": []}, ensure_ascii=False, indent=2))

    def _parse_uploads(self) -> Dict[str, Any]:
        """从 JSON 文件解析上传记录。

        Returns:
            上传记录字典
        """
        # 确保文件存在
        if not self._upload_file.exists():
            self._upload_file.write_text(json.dumps({"uploads": []}, ensure_ascii=False, indent=2))
        with open(self._upload_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save_uploads(self, data: Dict[str, Any]) -> None:
        """保存上传记录到 JSON 文件。

        Args:
            data: 上传记录字典
        """
        # 确保父目录存在
        self._upload_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self._upload_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def add_upload(self, record: UploadRecord) -> bool:
        """添加新上传记录。

        Args:
            record: UploadRecord 对象

        Returns:
            True 如果成功，False 如果失败
        """
        record._parse_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        try:
            data = self._parse_uploads()
            data["uploads"].append(record.to_dict())
            self._save_uploads(data)
            return True
        except Exception as e:
            print(f"添加上传记录失败: {e}")
            return False

    def get_upload(self, record_id: str) -> Optional[UploadRecord]:
        """根据 ID 获取上传记录。

        Args:
            record_id: 记录 ID

        Returns:
            UploadRecord 对象，如果不存在则返回 None
        """
        data = self._parse_uploads()
        for upload_data in data.get("uploads", []):
            if upload_data.get("record_id") == record_id:
                return UploadRecord.from_dict(upload_data)
        return None

    def list_uploads(
        self,
        limit: int = 100,
        offset: int = 0,
        patient_name: Optional[str] = None,
        hospital_name: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> List[UploadRecord]:
        """列出上传记录。

        Args:
            limit: 返回数量限制
            offset: 偏移量
            patient_name: 患者姓名筛选（可选）
            hospital_name: 医院名称筛选（可选）
            start_date: 开始日期（可选，格式：YYYY-MM-DD）
            end_date: 结束日期（可选，格式：YYYY-MM-DD）

        Returns:
            UploadRecord 列表
        """
        data = self._parse_uploads()
        uploads = []

        for upload_data in data.get("uploads", []):
            # 应用筛选
            if patient_name and patient_name not in upload_data.get("patient_name", ""):
                continue
            if hospital_name and hospital_name not in upload_data.get("hospital_name", ""):
                continue
            if start_date:
                parse_time = upload_data.get("_parse_time", "")
                if parse_time < start_date:
                    continue
            if end_date:
                parse_time = upload_data.get("_parse_time", "")
                if parse_time > end_date:
                    continue

            uploads.append(UploadRecord.from_dict(upload_data))

        # 按时间倒序排序
        uploads.sort(key=lambda x: x._parse_time, reverse=True)

        # 分页
        return uploads[offset:offset + limit]

    def count_uploads(
        self,
        patient_name: Optional[str] = None,
        hospital_name: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> int:
        """统计上传记录数量。

        Args:
            patient_name: 患者姓名筛选（可选）
            hospital_name: 医院名称筛选（可选）
            start_date: 开始日期（可选）
            end_date: 结束日期（可选）

        Returns:
            上传记录数量
        """
        data = self._parse_uploads()
        uploads = data.get("uploads", [])

        count = 0
        for upload_data in uploads:
            if patient_name and patient_name not in upload_data.get("patient_name", ""):
                continue
            if hospital_name and hospital_name not in upload_data.get("hospital_name", ""):
                continue
            if start_date and upload_data.get("_parse_time", "") < start_date:
                continue
            if end_date and upload_data.get("_parse_time", "") > end_date:
                continue
            count += 1

        return count

    def update_upload(self, record_id: str, updates: Dict[str, Any]) -> bool:
        """更新上传记录。

        Args:
            record_id: 记录 ID
            updates: 更新字段字典

        Returns:
            True 如果成功，False 如果失败
        """
        try:
            data = self._parse_uploads()

            for upload_data in data.get("uploads", []):
                if upload_data.get("record_id") == record_id:
                    # 更新字段
                    for key, value in updates.items():
                        if key in upload_data:
                            upload_data[key] = value
                    upload_data["_parse_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    self._save_uploads(data)
                    return True

            return False
        except Exception as e:
            print(f"更新上传记录失败: {e}")
            return False

    def delete_upload(self, record_id: str) -> bool:
        """删除上传记录。

        Args:
            record_id: 记录 ID

        Returns:
            True 如果成功，False 如果失败
        """
        try:
            data = self._parse_uploads()
            original_len = len(data.get("uploads", []))
            data["uploads"] = [u for u in data.get("uploads", []) if u.get("record_id") != record_id]
            self._save_uploads(data)
            return len(data.get("uploads", [])) < original_len
        except Exception as e:
            print(f"删除上传记录失败: {e}")
            return False

    def get_statistics(self) -> Dict[str, Any]:
        """获取上传统计信息。

        Returns:
            统计信息字典
        """
        data = self._parse_uploads()
        uploads = data.get("uploads", [])

        total = len(uploads)

        # 按医院统计
        hospital_counts = {}
        for upload in uploads:
            hospital = upload.get("hospital_name", "未知")
            hospital_counts[hospital] = hospital_counts.get(hospital, 0) + 1

        # 按拒付类型统计（从 deny_reasons）
        denial_counts = {}
        for upload in uploads:
            for reason in upload.get("deny_reasons", []):
                # 尝试分类
                if "材料" in reason:
                    denial_type = "材料不全"
                elif "编码" in reason:
                    denial_type = "编码错误"
                elif "超限" in reason or "药品" in reason:
                    denial_type = "超限用药"
                elif "重复" in reason:
                    denial_type = "重复检查"
                elif "Drg" in reason or "BRG" in reason or "分组" in reason:
                    denial_type = "DRG相关"
                else:
                    denial_type = "其他"

                denial_counts[denial_type] = denial_counts.get(denial_type, 0) + 1

        # 按日期统计（最近30天）
        from datetime import timedelta
        today = datetime.now().date()
        daily_counts = {}
        for i in range(30):
            date = today - timedelta(days=i)
            date_str = date.strftime("%Y-%m-%d")
            daily_counts[date_str] = 0

        for upload in uploads:
            parse_time = upload.get("_parse_time", "")
            if parse_time:
                date_part = parse_time[:10]
                if date_part in daily_counts:
                    daily_counts[date_part] += 1

        # 按设备/浏览器统计（从 analyze_result）
        action_counts = {"generate_strategy": 0, "start_debate": 0, "save_case": 0}
        for upload in uploads:
            for action in upload.get("action_history", []):
                action_type = action.get("action", "")
                if action_type in action_counts:
                    action_counts[action_type] += 1

        return {
            "total": total,
            "by_hospital": dict(sorted(hospital_counts.items(), key=lambda x: x[1], reverse=True)[:10]),
            "by_denial_type": denial_counts,
            "daily": daily_counts,
            "actions": action_counts,
        }


# 全局默认实例
_default_upload_store: Optional[UploadHistoryStore] = None


def get_upload_store(data_dir: Optional[str] = None) -> UploadHistoryStore:
    """获取全局默认上传历史存储实例。

    Args:
        data_dir: 数据目录路径（可选）

    Returns:
        UploadHistoryStore 实例
    """
    global _default_upload_store
    if _default_upload_store is None:
        _default_upload_store = UploadHistoryStore(data_dir=data_dir)
    return _default_upload_store


def save_upload_from_notice(notice: ClaimNotice, filename: str, file_size: int) -> UploadRecord:
    """从 ClaimNotice 创建并保存上传记录。

    Args:
        notice: ClaimNotice 对象
        filename: 文件名
        file_size: 文件大小

    Returns:
        UploadRecord 对象
    """
    record = UploadRecord()
    record.record_id = f"upload_{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
    record.filename = filename
    record.file_size = file_size
    record.file_type = filename.split('.')[-1] if '.' in filename else 'unknown'
    record.patient_name = notice.patient_name or ""
    record.patient_id = notice.medical_record_id or ""
    record.hospital_name = notice.hospital_name or ""
    record.deny_reasons = notice.deny_reasons or []
    record.deny_amount = notice.deny_amount or 0.0
    record.analyze_result = notice.to_dict()

    store = get_upload_store()
    store.add_upload(record)

    return record
