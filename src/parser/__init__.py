# parser module
"""医保拒付通知解析器模块。

支持多种文件格式：
- TXT / TEXT / PLAIN: 纯文本格式
- PDF: PDF文件格式
- CSV: CSV格式
- XLS / XLSX: Excel格式

使用示例：
    from src.parser.parser_factory import parse_file, parse_text

    # 解析文件
    notice = parse_file("拒付通知.pdf")

    # 解析文本
    notice = parse_text("医院名称：XX医院\\n患者姓名：张三\\n...", "text")
"""

from .parser_base import ClaimNotice, BaseParser
from .text_parser import TextParser
from .pdf_parser import PDFParser
from .csv_parser import CSVParser
from .excel_parser import ExcelParser
from .parser_factory import ParserFactory, get_parser_factory, parse_file, parse_text
from .web_parser_wrapper import (
    WebParserWrapper,
    get_web_parser_wrapper,
    parse_uploaded_file,
    validate_uploaded_file,
)

__all__ = [
    # Data models
    'ClaimNotice',
    # Parsers
    'BaseParser',
    'TextParser',
    'PDFParser',
    'CSVParser',
    'ExcelParser',
    # Factory
    'ParserFactory',
    'get_parser_factory',
    # Convenience functions
    'parse_file',
    'parse_text',
    # Web wrapper
    'WebParserWrapper',
    'get_web_parser_wrapper',
    'parse_uploaded_file',
    'validate_uploaded_file',
]
