"""医保拒付通知基础解析器接口。"""

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Any


@dataclass
class ClaimNotice:
    """医保拒付通知数据模型。"""
    # 基本信息
    hospital_name: Optional[str] = None
    patient_name: Optional[str] = None
    medical_record_id: Optional[str] = None
    insurance_type: Optional[str] = None

    # 拒付信息
    deny_reasons: List[str] = None
    deny_amount: Optional[float] = None
    deny_codes: List[str] = None

    def __post_init__(self):
        """初始化后处理，设置默认值。"""
        if self.deny_reasons is None:
            self.deny_reasons = []
        if self.deny_codes is None:
            self.deny_codes = []

    # 编码信息
    diagnosis_code: Optional[str] = None
    procedure_code: Optional[str] = None
    drg_group: Optional[str] = None

    # 费用信息
    actual_cost: Optional[float] = None
    payment_standard: Optional[float] = None
    overage_amount: Optional[float] = None

    # 时间信息
    admission_date: Optional[str] = None
    discharge_date: Optional[str] = None
    issue_date: Optional[str] = None

    # 科室信息
    department: Optional[str] = None

    # 联系信息
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None

    # 原文
    raw_text: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "hospital_name": self.hospital_name,
            "patient_name": self.patient_name,
            "medical_record_id": self.medical_record_id,
            "insurance_type": self.insurance_type,
            "deny_reasons": self.deny_reasons or [],
            "deny_amount": self.deny_amount,
            "deny_codes": self.deny_codes or [],
            "diagnosis_code": self.diagnosis_code,
            "procedure_code": self.procedure_code,
            "drg_group": self.drg_group,
            "actual_cost": self.actual_cost,
            "payment_standard": self.payment_standard,
            "overage_amount": self.overage_amount,
            "admission_date": self.admission_date,
            "discharge_date": self.discharge_date,
            "issue_date": self.issue_date,
            "department": self.department,
            "contact_person": self.contact_person,
            "contact_phone": self.contact_phone,
            "raw_text": self.raw_text,
        }


class BaseParser(ABC):
    """基础解析器接口。"""

    @abstractmethod
    def parse(self, content: str) -> ClaimNotice:
        """解析拒付通知内容。

        Args:
            content: 拒付通知的原始文本内容

        Returns:
            ClaimNotice对象
        """
        pass

    @abstractmethod
    def supports(self, file_type: str) -> bool:
        """检查是否支持指定的文件类型。

        Args:
            file_type: 文件类型标识（如 'text', 'pdf', 'csv', 'excel'）

        Returns:
            是否支持
        """
        pass

    def parse_file(self, file_path: str) -> ClaimNotice:
        """解析文件。

        Args:
            file_path: 文件路径

        Returns:
            ClaimNotice对象
        """
        content = Path(file_path).read_text(encoding='utf-8')
        return self.parse(content)


class TextParser(BaseParser):
    """文本格式解析器。"""

    def supports(self, file_type: str) -> bool:
        return file_type in ('txt', 'text', 'plain')

    def parse(self, content: str) -> ClaimNotice:
        """解析文本格式的拒付通知。"""
        notice = ClaimNotice(raw_text=content)

        # 提取医院名称
        hospital_match = re.search(r'医院名称[：:]\s*(.+?)(?:\n|$)', content)
        if hospital_match:
            notice.hospital_name = hospital_match.group(1).strip()

        # 提取患者信息
        name_match = re.search(r'患者姓名[：:]\s*(.+?)(?:\n|$)', content)
        if name_match:
            notice.patient_name = name_match.group(1).strip()

        record_match = re.search(r'病历号[：:]\s*(.+?)(?:\n|$)', content)
        if record_match:
            notice.medical_record_id = record_match.group(1).strip()

        insurance_match = re.search(r'医保类型[：:]\s*(.+?)(?:\n|$)', content)
        if insurance_match:
            notice.insurance_type = insurance_match.group(1).strip()

        # 提取拒付金额
        amount_match = re.search(r'拒付金额[：:]\s*¥?([\d,\.]+)', content)
        if amount_match:
            try:
                notice.deny_amount = float(amount_match.group(1).replace(',', ''))
            except ValueError:
                pass

        # 提取诊断编码
        diag_code_match = re.search(r'(?:诊断|编码)[：:]\s*(I21\.[0-9]+|J44\.1|J96\.0|[A-Z]\d{2}\.\d+)', content)
        if diag_code_match:
            notice.diagnosis_code = diag_code_match.group(1)

        # 提取手术编码
        proc_code_match = re.search(r'手术编码[：:]\s*(\d{2}\.\d{2}\.\d+)', content)
        if proc_code_match:
            notice.procedure_code = proc_code_match.group(1)

        # 提取DRG分组
        drg_match = re.search(r'(?:BRG|DRG)[\s\-]*分组[：:]\s*(CC\d+-\d+|[A-Z]\d{3}-\d{3})', content)
        if drg_match:
            notice.drg_group = drg_match.group(1)

        # 提取费用信息
        cost_match = re.search(r'实际费用[：:]\s*¥?([\d,\.]+)', content)
        if cost_match:
            try:
                notice.actual_cost = float(cost_match.group(1).replace(',', ''))
            except ValueError:
                pass

        payment_match = re.search(r'支付标准[：:]\s*¥?([\d,\.]+)', content)
        if payment_match:
            try:
                notice.payment_standard = float(payment_match.group(1).replace(',', ''))
            except ValueError:
                pass

        overage_match = re.search(r'(?:超支|差额)金额[：:]\s*¥?([\d,\.]+)', content)
        if overage_match:
            try:
                notice.overage_amount = float(overage_match.group(1).replace(',', ''))
            except ValueError:
                pass

        # 提取时间信息
        admission_match = re.search(r'入院日期[：:]\s*(\d{4}-\d{2}-\d{2})', content)
        if admission_match:
            notice.admission_date = admission_match.group(1)

        discharge_match = re.search(r'出院日期[：:]\s*(\d{4}-\d{2}-\d{2})', content)
        if discharge_match:
            notice.discharge_date = discharge_match.group(1)

        # 提取通知日期 - 查找所有日期，排除入院和出院日期
        all_dates = re.findall(r'(\d{4}-\d{2}-\d{2})', content)
        if all_dates:
            # 去除入院和出院日期，取最后一个作为通知日期
            filtered_dates = [d for d in all_dates if d != notice.admission_date and d != notice.discharge_date]
            if filtered_dates:
                notice.issue_date = filtered_dates[-1]
            elif len(all_dates) > 2:
                notice.issue_date = all_dates[-1]

        # 提取科室
        dept_match = re.search(r'涉事科室[：:]\s*(.+?)(?:\n|$)', content)
        if dept_match:
            notice.department = dept_match.group(1).strip()

        # 提取联系人信息
        contact_match = re.search(r'联系人[：:]\s*(.+?)(?:\n|$)', content)
        if contact_match:
            notice.contact_person = contact_match.group(1).strip()

        phone_match = re.search(r'联系电话[：:]\s*(\d{3,4}-\d{7,8})', content)
        if phone_match:
            notice.contact_phone = phone_match.group(1)

        # 提取拒付原因
        reason_match = re.search(r'拒付原因[：:]\s*(.+?)(?:\n\n|拒付依据|处理建议)', content, re.DOTALL)
        if reason_match:
            reason_text = reason_match.group(1).strip()
            # 分割多个原因
            reasons = [r.strip().strip('1234567890.、- ') for r in reason_text.split('\n') if r.strip()]
            if reasons:
                notice.deny_reasons = reasons

        # 如果没有单独的拒付原因字段，尝试从正文提取
        if not notice.deny_reasons:
            # 尝试从"拒付通知"后的段落提取原因
            deny_section = re.search(r'拒付通知.*?(?:医院自行承担|不予报销|重新申报)', content, re.DOTALL)
            if deny_section:
                section_text = deny_section.group(0)
                # 分割句子
                reasons = [r.strip() for r in re.split(r'[。！！]', section_text) if len(r.strip()) > 15]
                if len(reasons) >= 1:
                    notice.deny_reasons = [r.strip('1234567890.、- ') for r in reasons if len(r.strip()) > 10]
            else:
                # 尝试从问题明细中提取
                problem_section = re.search(r'问题明细[：:]*(.*?)(?:\n\n|拒付金额|根据)', content, re.DOTALL)
                if problem_section:
                    problem_text = problem_section.group(1).strip()
                    problems = [p.strip().strip('1234567890.、- ') for p in problem_text.split('\n') if p.strip()]
                    if problems:
                        notice.deny_reasons = problems[:3]  # 取前3个问题作为原因

        return notice
