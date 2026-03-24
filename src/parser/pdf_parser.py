"""PDF格式解析器实现。"""

import re
from typing import Optional

import pdfplumber

from .parser_base import BaseParser, ClaimNotice


class PDFParser(BaseParser):
    """PDF格式解析器 - 解析PDF格式的医保拒付通知。"""

    def supports(self, file_type: str) -> bool:
        """检查是否支持指定的文件类型。"""
        return file_type.lower() in ('pdf', 'pdf/ref')

    def parse_file(self, file_path: str) -> ClaimNotice:
        """解析PDF文件。

        Args:
            file_path: PDF文件的路径

        Returns:
            ClaimNotice对象，包含解析后的所有信息
        """
        # 读取PDF内容
        text_content = ""
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text_content += page.extract_text() + "\n"

        # 使用文本解析器处理
        text_parser = TextParser()
        return text_parser.parse(text_content)

    def parse(self, content: str) -> ClaimNotice:
        """解析PDF内容字符串。

        Args:
            content: 从PDF提取的文本内容

        Returns:
            ClaimNotice对象
        """
        text_parser = TextParser()
        return text_parser.parse(content)


class TextParser:
    """临时文本解析器类，用于PDF解析时的辅助处理。"""

    def supports(self, file_type: str) -> bool:
        return file_type.lower() in ('txt', 'text', 'plain')

    def parse(self, content: str) -> ClaimNotice:
        """解析文本格式的拒付通知。"""
        notice = ClaimNotice(raw_text=content)

        # 提取医院名称
        hospital_match = re.search(r'医院名称[：:]\s*(.+?)(?:\n|$)', content)
        if hospital_match:
            notice.hospital_name = hospital_match.group(1).strip()

        # 提取患者姓名
        name_match = re.search(r'患者姓名[：:]\s*(.+?)(?:\n|$)', content)
        if name_match:
            notice.patient_name = name_match.group(1).strip()

        # 提取病历号
        record_match = re.search(r'病历号[：:]\s*(.+?)(?:\n|$)', content)
        if record_match:
            notice.medical_record_id = record_match.group(1).strip()

        # 提取医保类型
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

        # 提取DRG/BRG分组
        drg_match = re.search(r'(?:BRG|DRG)[\s\-]*分组[：:]\s*(CC\d+-\d+|[A-Z]\d{3}-\d{3})', content)
        if drg_match:
            notice.drg_group = drg_match.group(1)

        # 提取实际费用
        cost_match = re.search(r'实际费用[：:]\s*¥?([\d,\.]+)', content)
        if cost_match:
            try:
                notice.actual_cost = float(cost_match.group(1).replace(',', ''))
            except ValueError:
                pass

        # 提取支付标准
        payment_match = re.search(r'(?:BRG|支付)标准[：:]\s*¥?([\d,\.]+)', content)
        if payment_match:
            try:
                notice.payment_standard = float(payment_match.group(1).replace(',', ''))
            except ValueError:
                pass

        # 提取超支金额
        overage_match = re.search(r'(?:超支|差额)金额[：:]\s*¥?([\d,\.]+)', content)
        if overage_match:
            try:
                notice.overage_amount = float(overage_match.group(1).replace(',', ''))
            except ValueError:
                pass

        # 提取入院日期
        admission_match = re.search(r'入院日期[：:]\s*(\d{4}-\d{2}-\d{2})', content)
        if admission_match:
            notice.admission_date = admission_match.group(1)

        # 提取出院日期
        discharge_match = re.search(r'出院日期[：:]\s*(\d{4}-\d{2}-\d{2})', content)
        if discharge_match:
            notice.discharge_date = discharge_match.group(1)

        # 提取通知日期
        date_matches = re.findall(r'(\d{4}-\d{2}-\d{2})', content)
        if date_matches:
            notice.issue_date = date_matches[-1]

        # 提取科室
        dept_match = re.search(r'(?:涉事|相关)科室[：:]\s*(.+?)(?:\n|$)', content)
        if dept_match:
            notice.department = dept_match.group(1).strip()

        # 提取联系人
        contact_match = re.search(r'联系人[：:]\s*(.+?)(?:\n|$)', content)
        if contact_match:
            notice.contact_person = contact_match.group(1).strip()

        # 提取联系电话
        phone_match = re.search(r'联系电话[：:]\s*(\d{3,4}-\d{7,8})', content)
        if phone_match:
            notice.contact_phone = phone_match.group(1)

        # 提取拒付原因
        reason_match = re.search(r'拒付原因[：:]\s*(.+?)(?:\n\n|拒付依据|处理建议|根据)', content, re.DOTALL)
        if reason_match:
            reason_text = reason_match.group(1).strip()
            reasons = [r.strip().strip('1234567890.、- ') for r in reason_text.split('\n') if r.strip()]
            if reasons:
                notice.deny_reasons = reasons

        # 从正文提取拒付原因
        if not notice.deny_reasons:
            deny_section = re.search(r'拒付通知.*?(?:医院自行承担|不予报销|重新申报)', content, re.DOTALL)
            if deny_section:
                section_text = deny_section.group(0)
                reasons = [r.strip() for r in section_text.split('。') if len(r.strip()) > 10]
                if len(reasons) >= 1:
                    notice.deny_reasons = [r.strip('1234567890.、- ') for r in reasons if len(r.strip()) > 5]

        return notice
