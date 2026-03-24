"""CSV格式解析器实现。"""

import csv
import re
from typing import Optional

import pandas as pd

from .parser_base import BaseParser, ClaimNotice


class CSVParser(BaseParser):
    """CSV格式解析器 - 解析CSV格式的医保拒付通知。"""

    def supports(self, file_type: str) -> bool:
        """检查是否支持指定的文件类型。"""
        return file_type.lower() in ('csv', 'text/csv')

    def parse_file(self, file_path: str) -> ClaimNotice:
        """解析CSV文件。

        Args:
            file_path: CSV文件的路径

        Returns:
            ClaimNotice对象，包含解析后的所有信息
        """
        df = pd.read_csv(file_path, encoding='utf-8')
        return self._parse_dataframe(df)

    def parse(self, content: str) -> ClaimNotice:
        """解析CSV内容字符串。

        Args:
            content: CSV格式的字符串内容

        Returns:
            ClaimNotice对象
        """
        from io import StringIO
        df = pd.read_csv(StringIO(content))
        return self._parse_dataframe(df)

    def _parse_dataframe(self, df: pd.DataFrame) -> ClaimNotice:
        """从DataFrame解析拒付通知。

        Args:
            df: 包含拒付通知数据的DataFrame

        Returns:
            ClaimNotice对象
        """
        notice = ClaimNotice()

        # 尝试标准列名映射
        column_mapping = {
            '医院名称': 'hospital_name',
            '医院名字': 'hospital_name',
            'hospital': 'hospital_name',
            'hospital_name': 'hospital_name',
            '患者姓名': 'patient_name',
            '病人姓名': 'patient_name',
            'name': 'patient_name',
            'patient_name': 'patient_name',
            '病历号': 'medical_record_id',
            '病历编号': 'medical_record_id',
            'mrn': 'medical_record_id',
            'medical_record_id': 'medical_record_id',
            '医保类型': 'insurance_type',
            '保险类型': 'insurance_type',
            'insurance_type': 'insurance_type',
            '拒付金额': 'deny_amount',
            '拒付费用': 'deny_amount',
            ' deny_amount': 'deny_amount',
            'deny_amount': 'deny_amount',
            '诊断编码': 'diagnosis_code',
            'icd_code': 'diagnosis_code',
            'diagnosis_code': 'diagnosis_code',
            '手术编码': 'procedure_code',
            '操作编码': 'procedure_code',
            'proc_code': 'procedure_code',
            'procedure_code': 'procedure_code',
            'DRG分组': 'drg_group',
            'BRG分组': 'drg_group',
            'drg_group': 'drg_group',
            '实际费用': 'actual_cost',
            'total_cost': 'actual_cost',
            'actual_cost': 'actual_cost',
            '支付标准': 'payment_standard',
            'payment_standard': 'payment_standard',
            '超支金额': 'overage_amount',
            'overage_amount': 'overage_amount',
            '入院日期': 'admission_date',
            '入院时间': 'admission_date',
            'admission_date': 'admission_date',
            '出院日期': 'discharge_date',
            '出院时间': 'discharge_date',
            'discharge_date': 'discharge_date',
            '科室': 'department',
            '病区': 'department',
            'department': 'department',
            '联系人': 'contact_person',
            'contact_person': 'contact_person',
            '联系电话': 'contact_phone',
            'phone': 'contact_phone',
            'contact_phone': 'contact_phone',
        }

        # 构建notice对象
        # 数值类型字段映射
        amount_fields = ['deny_amount', 'actual_cost', 'payment_standard', 'overage_amount']
        for csv_col, notice_attr in column_mapping.items():
            if csv_col in df.columns:
                value = df.iloc[0][csv_col] if len(df) > 0 else None
                if pd.notna(value):
                    # 数值字段转换为float
                    if notice_attr in amount_fields:
                        try:
                            setattr(notice, notice_attr, float(str(value).replace(',', '')))
                        except (ValueError, AttributeError):
                            setattr(notice, notice_attr, str(value).strip())
                    else:
                        setattr(notice, notice_attr, str(value).strip())

        # 尝试从raw_text字段解析
        if 'raw_text' in df.columns:
            raw_text = df.iloc[0]['raw_text'] if len(df) > 0 else ""
            if pd.notna(raw_text):
                notice.raw_text = str(raw_text)
                # 使用正则表达式补充解析
                self._parse_from_text(notice, str(raw_text))

        return notice

    def _parse_from_text(self, notice: ClaimNotice, text: str):
        """从文本中提取额外信息。

        Args:
            notice: ClaimNotice对象
            text: 原始文本
        """
        # 提取医院名称
        hospital_match = re.search(r'医院名称[：:]\s*(.+?)(?:\n|$)', text)
        if hospital_match and not notice.hospital_name:
            notice.hospital_name = hospital_match.group(1).strip()

        # 提取患者姓名
        name_match = re.search(r'患者姓名[：:]\s*(.+?)(?:\n|$)', text)
        if name_match and not notice.patient_name:
            notice.patient_name = name_match.group(1).strip()

        # 提取病历号
        record_match = re.search(r'病历号[：:]\s*(.+?)(?:\n|$)', text)
        if record_match and not notice.medical_record_id:
            notice.medical_record_id = record_match.group(1).strip()

        # 提取医保类型
        insurance_match = re.search(r'医保类型[：:]\s*(.+?)(?:\n|$)', text)
        if insurance_match and not notice.insurance_type:
            notice.insurance_type = insurance_match.group(1).strip()

        # 提取拒付金额
        amount_match = re.search(r'拒付金额[：:]\s*¥?([\d,\.]+)', text)
        if amount_match and not notice.deny_amount:
            try:
                notice.deny_amount = float(amount_match.group(1).replace(',', ''))
            except ValueError:
                pass

        # 提取诊断编码
        diag_code_match = re.search(r'(?:诊断|编码)[：:]\s*(I21\.[0-9]+|J44\.1|J96\.0|[A-Z]\d{2}\.\d+)', text)
        if diag_code_match and not notice.diagnosis_code:
            notice.diagnosis_code = diag_code_match.group(1)

        # 提取手术编码
        proc_code_match = re.search(r'手术编码[：:]\s*(\d{2}\.\d{2}\.\d+)', text)
        if proc_code_match and not notice.procedure_code:
            notice.procedure_code = proc_code_match.group(1)

        # 提取DRG/BRG分组
        drg_match = re.search(r'(?:BRG|DRG)[\s\-]*分组[：:]\s*(CC\d+-\d+|[A-Z]\d{3}-\d{3})', text)
        if drg_match and not notice.drg_group:
            notice.drg_group = drg_match.group(1)

        # 提取实际费用
        cost_match = re.search(r'实际费用[：:]\s*¥?([\d,\.]+)', text)
        if cost_match and not notice.actual_cost:
            try:
                notice.actual_cost = float(cost_match.group(1).replace(',', ''))
            except ValueError:
                pass

        # 提取支付标准
        payment_match = re.search(r'(?:BRG|支付)标准[：:]\s*¥?([\d,\.]+)', text)
        if payment_match and not notice.payment_standard:
            try:
                notice.payment_standard = float(payment_match.group(1).replace(',', ''))
            except ValueError:
                pass

        # 提取超支金额
        overage_match = re.search(r'(?:超支|差额)金额[：:]\s*¥?([\d,\.]+)', text)
        if overage_match and not notice.overage_amount:
            try:
                notice.overage_amount = float(overage_match.group(1).replace(',', ''))
            except ValueError:
                pass

        # 提取日期
        admission_match = re.search(r'入院日期[：:]\s*(\d{4}-\d{2}-\d{2})', text)
        if admission_match and not notice.admission_date:
            notice.admission_date = admission_match.group(1)

        discharge_match = re.search(r'出院日期[：:]\s*(\d{4}-\d{2}-\d{2})', text)
        if discharge_match and not notice.discharge_date:
            notice.discharge_date = discharge_match.group(1)

        # 提取联系人
        contact_match = re.search(r'联系人[：:]\s*(.+?)(?:\n|$)', text)
        if contact_match and not notice.contact_person:
            notice.contact_person = contact_match.group(1).strip()

        phone_match = re.search(r'联系电话[：:]\s*(\d{3,4}-\d{7,8})', text)
        if phone_match and not notice.contact_phone:
            notice.contact_phone = phone_match.group(1)
