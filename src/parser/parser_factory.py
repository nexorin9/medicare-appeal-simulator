"""解析器工厂类 - 根据文件类型选择合适的解析器。"""

from typing import Dict, Optional

from .parser_base import BaseParser, ClaimNotice
from .text_parser import TextParser
from .pdf_parser import PDFParser
from .csv_parser import CSVParser
from .excel_parser import ExcelParser


class ParserFactory:
    """解析器工厂 - 根据文件类型返回对应的解析器实例。"""

    _parsers: Dict[str, BaseParser] = {}

    def __init__(self):
        """初始化解析器工厂，注册所有可用的解析器。"""
        self._parsers = {
            'txt': TextParser(),
            'text': TextParser(),
            'plain': TextParser(),
            'pdf': PDFParser(),
            'csv': CSVParser(),
            'excel': ExcelParser(),
            'xlsx': ExcelParser(),
            'xls': ExcelParser(),
        }

    def get_parser(self, file_type: str) -> Optional[BaseParser]:
        """获取指定文件类型的解析器。

        Args:
            file_type: 文件类型（扩展名或MIME类型）

        Returns:
            对应的解析器实例，如果不支持则返回None
        """
        file_type_lower = file_type.lower().strip('.')
        return self._parsers.get(file_type_lower)

    def parse_file(self, file_path: str) -> ClaimNotice:
        """解析文件，自动检测文件类型并选择合适的解析器。

        Args:
            file_path: 文件路径

        Returns:
            ClaimNotice对象，包含解析后的所有信息

        Raises:
            ValueError: 如果文件类型不支持
        """
        # 获取文件扩展名
        ext = file_path.split('.')[-1] if '.' in file_path else ''

        parser = self.get_parser(ext)
        if parser is None:
            raise ValueError(f"不支持的文件类型: .{ext}")

        return parser.parse_file(file_path)

    def parse_text(self, content: str, file_type: str = 'text') -> ClaimNotice:
        """解析文本内容。

        Args:
            content: 文本内容
            file_type: 文件类型（用于选择解析器）

        Returns:
            ClaimNotice对象
        """
        parser = self.get_parser(file_type)
        if parser is None:
            # 如果没有合适的解析器，使用文本解析器作为降级
            parser = TextParser()

        return parser.parse(content)

    def supports(self, file_type: str) -> bool:
        """检查是否支持指定的文件类型。

        Args:
            file_type: 文件类型

        Returns:
            是否支持
        """
        return self.get_parser(file_type) is not None


# 全局单例
_parser_factory: Optional[ParserFactory] = None


def get_parser_factory() -> ParserFactory:
    """获取全局单例的解析器工厂。

    Returns:
        ParserFactory单例
    """
    global _parser_factory
    if _parser_factory is None:
        _parser_factory = ParserFactory()
    return _parser_factory


def parse_file(file_path: str) -> ClaimNotice:
    """便捷函数 - 解析文件。

    Args:
        file_path: 文件路径

    Returns:
        ClaimNotice对象
    """
    return get_parser_factory().parse_file(file_path)


def parse_text(content: str, file_type: str = 'text') -> ClaimNotice:
    """便捷函数 - 解析文本内容。

    Args:
        content: 文本内容
        file_type: 文件类型

    Returns:
        ClaimNotice对象
    """
    return get_parser_factory().parse_text(content, file_type)
