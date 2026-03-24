"""测试医保拒付通知解析器模块。"""

import os
import sys
import tempfile
import pytest

# 添加src目录到路径
test_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(test_dir)
src_dir = os.path.join(project_dir, 'src')
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from parser.parser_base import ClaimNotice, BaseParser
from parser.text_parser import TextParser
from parser.pdf_parser import PDFParser
from parser.csv_parser import CSVParser
from parser.excel_parser import ExcelParser
from parser.parser_factory import ParserFactory, parse_file, parse_text


class TestClaimNotice:
    """测试ClaimNotice数据模型。"""

    def test_default_values(self):
        """测试默认值。"""
        notice = ClaimNotice()
        assert notice.hospital_name is None
        assert notice.patient_name is None
        assert notice.deny_reasons == []
        assert notice.raw_text == ""

    def test_to_dict(self):
        """测试转换为字典。"""
        notice = ClaimNotice(
            hospital_name="测试医院",
            patient_name="张三",
            deny_amount=1000.0
        )
        result = notice.to_dict()
        assert result["hospital_name"] == "测试医院"
        assert result["patient_name"] == "张三"
        assert result["deny_amount"] == 1000.0


class TestTextParser:
    """测试文本解析器。"""

    @pytest.fixture
    def parser(self):
        return TextParser()

    def test_supports_txt_extension(self, parser):
        """测试支持.txt扩展名。"""
        assert parser.supports('txt') is True

    def test_supports_text_type(self, parser):
        """测试支持text类型。"""
        assert parser.supports('text') is True

    def test_parse_basic_notice(self, parser):
        """测试解析基本拒付通知。"""
        content = """医保拒付通知

医院名称：XX市中心医院
患者姓名：张三
病历号：2024123456
医保类型：城乡居民医保

拒付通知

经审核，您的申报费用不符合 DRG 医保支付规定：

1. 诊断编码：I21.0（急性前壁心肌梗死）
2. 实际费用：¥86,500.00
3. BRG 支付标准：¥68,000.00
4. 超支金额：¥18,500.00

拒付原因：
根据《DRG 医保支付管理办法》，超支部分医院自行承担。

涉事科室：心血管内科
入院日期：2024-12-01
出院日期：2024-12-05

XX市医疗保险中心
2024-12-10
联系人：李科长
联系电话：0755-12345678
"""
        notice = parser.parse(content)

        assert notice.hospital_name == "XX市中心医院"
        assert notice.patient_name == "张三"
        assert notice.medical_record_id == "2024123456"
        assert notice.insurance_type == "城乡居民医保"
        assert notice.diagnosis_code == "I21.0"
        assert notice.actual_cost == 86500.0
        assert notice.payment_standard == 68000.0
        assert notice.overage_amount == 18500.0
        assert notice.admission_date == "2024-12-01"
        assert notice.discharge_date == "2024-12-05"
        assert notice.department == "心血管内科"
        assert notice.contact_person == "李科长"
        assert notice.contact_phone == "0755-12345678"
        assert len(notice.deny_reasons) > 0
        assert notice.issue_date == "2024-12-10"

    def test_parse_material_deny_notice(self, parser):
        """测试解析材料不全拒付通知。"""
        content = """医保拒付通知示例（材料不全）

医院名称：XX市第一人民医院
患者姓名：李四
病历号：2024789012
医保类型：城镇职工医保

问题明细：
1. 缺少胰岛素泵置入术的术前讨论记录
2. 缺少胰岛素泵调试记录
3. 缺少患者知情同意书原件

拒付金额：¥38,200.00

XX区医疗保险管理局
2024-12-08
联系人：王主任
联系电话：0755-87654321
"""
        notice = parser.parse(content)

        assert notice.hospital_name == "XX市第一人民医院"
        assert notice.patient_name == "李四"
        assert notice.deny_amount == 38200.0
        assert notice.department is None  # 没有科室信息
        assert notice.contact_person == "王主任"
        assert len(notice.deny_reasons) > 0


class TestCSVParser:
    """测试CSV解析器。"""

    @pytest.fixture
    def parser(self):
        return CSVParser()

    def test_supports_csv_extension(self, parser):
        """测试支持.csv扩展名。"""
        assert parser.supports('csv') is True

    def test_parse_csv_content(self, parser):
        """测试解析CSV内容。"""
        content = """医院名称,患者姓名,病历号,医保类型,拒付金额,诊断编码,入院日期,出院日期
测试医院,张三,2024001,城乡居民医保,5000.00,I21.0,2024-01-01,2024-01-05
"""
        notice = parser.parse(content)

        assert notice.hospital_name == "测试医院"
        assert notice.patient_name == "张三"
        assert notice.medical_record_id == "2024001"
        assert notice.insurance_type == "城乡居民医保"
        assert notice.deny_amount == 5000.0
        assert notice.diagnosis_code == "I21.0"


class TestParserFactory:
    """测试解析器工厂。"""

    @pytest.fixture
    def factory(self):
        return ParserFactory()

    def test_get_text_parser(self, factory):
        """测试获取文本解析器。"""
        parser = factory.get_parser('txt')
        assert isinstance(parser, TextParser)

    def test_get_pdf_parser(self, factory):
        """测试获取PDF解析器。"""
        parser = factory.get_parser('pdf')
        assert isinstance(parser, PDFParser)

    def test_get_csv_parser(self, factory):
        """测试获取CSV解析器。"""
        parser = factory.get_parser('csv')
        assert isinstance(parser, CSVParser)

    def test_get_excel_parser(self, factory):
        """测试获取Excel解析器。"""
        parser = factory.get_parser('xlsx')
        assert isinstance(parser, ExcelParser)

    def test_unsupported_type(self, factory):
        """测试不支持的文件类型。"""
        parser = factory.get_parser('xyz')
        assert parser is None

    def test_supports_method(self, factory):
        """测试supports方法。"""
        assert factory.supports('txt') is True
        assert factory.supports('pdf') is True
        assert factory.supports('csv') is True
        assert factory.supports('xyz') is False


class TestConvenienceFunctions:
    """测试便捷函数。"""

    def test_parse_text_function(self):
        """测试parse_text便捷函数。"""
        content = """医院名称：测试医院
患者姓名：张三
拒付金额：¥5000.00
"""
        notice = parse_text(content)
        assert notice.hospital_name == "测试医院"
        assert notice.patient_name == "张三"
        assert notice.deny_amount == 5000.0
