"""Web 解析器封装层 - 为 Web 应用提供文件解析封装。

提供以下功能：
- 文件类型检测
- 文件大小限制检查
- 解析器路由
- 错误处理和用户友好提示
"""

import logging
import mimetypes
import os
import re
from io import BytesIO
from typing import Optional, Tuple

from .parser_factory import get_parser_factory

# 配置日志
logger = logging.getLogger(__name__)

# 支持的文件类型配置
SUPPORTED_MIME_TYPES = {
    'text/plain': ['.txt', '.text', '.log'],
    'text/csv': ['.csv'],
    'application/vnd.ms-excel': ['.xls'],
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
    'application/pdf': ['.pdf'],
}

MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB 最大文件大小


class WebParserWrapper:
    """Web 解析器封装类。

    为 Web 应用提供安全的文件解析服务，包括：
    - 文件类型验证
    - 文件大小检查
    - 解析器自动选择
    - 错误处理
    """

    def __init__(self, max_file_size: int = MAX_FILE_SIZE):
        """初始化 Web 解析器封装。

        Args:
            max_file_size: 最大文件大小（字节）
        """
        self.max_file_size = max_file_size
        self.parser_factory = get_parser_factory()

    def detect_file_type(self, file_path: str, file_content: bytes = None) -> Tuple[Optional[str], Optional[str]]:
        """检测文件类型。

        Args:
            file_path: 文件路径
            file_content: 文件内容（字节流，可选）

        Returns:
            Tuple[.mime_type, extension]
        """
        # 使用 mimetypes 检测
        mime_type, _ = mimetypes.guess_type(file_path)

        if mime_type and mime_type in SUPPORTED_MIME_TYPES:
            return mime_type, mime_type.split('/')[-1]

        # 如果 mimetypes 无法识别，尝试从扩展名判断
        ext = os.path.splitext(file_path)[1].lower()
        if ext:
            for mime, extensions in SUPPORTED_MIME_TYPES.items():
                if ext in extensions:
                    return mime, ext[1:]

        # 如果都无法识别，返回 None
        return None, ext if ext else None

    def check_file_size(self, file_size: int) -> bool:
        """检查文件大小。

        Args:
            file_size: 文件大小（字节）

        Returns:
            True 如果文件大小在允许范围内
        """
        return file_size <= self.max_file_size

    def validate_file(self, filename: str, file_content: bytes) -> Tuple[bool, Optional[str]]:
        """验证文件。

        Args:
            filename: 文件名
            file_content: 文件内容（字节流）

        Returns:
            Tuple[is_valid, error_message]
        """
        # 检查文件大小
        if len(file_content) > self.max_file_size:
            return False, f"文件大小超过限制（最大 {self.max_file_size // (1024 * 1024)}MB）"

        # 检查文件扩展名
        mime_type, ext = self.detect_file_type(filename, file_content)

        if mime_type is None:
            return False, "不支持的文件类型，请上传 .txt、.pdf、.csv、.xls 或 .xlsx 文件"

        # 对于 PDF 文件，检查是否有实际的 PDF 头
        if ext == 'pdf':
            if not file_content.startswith(b'%PDF-'):
                return False, "文件不是有效的 PDF 格式"

        # 对于 Excel 文件，检查文件头
        if ext in ['xls', 'xlsx']:
            if not (file_content.startswith(b'\xD0\xCF\x11\xE0') or  # XLS
                    file_content.startswith(b'PK')):  # XLSX
                return False, "文件不是有效的 Excel 格式"

        return True, None

    def parse_file_content(self, content: bytes, filename: str) -> Tuple[bool, dict]:
        """解析文件内容。

        Args:
            content: 文件内容（字节流）
            filename: 文件名

        Returns:
            Tuple[success, result]
            - success: 是否成功
            - result: 解析结果或错误信息
        """
        try:
            # 解码为文本
            try:
                text_content = content.decode('utf-8')
            except UnicodeDecodeError:
                # 尝试其他编码
                try:
                    text_content = content.decode('gbk')
                except UnicodeDecodeError:
                    return False, {"error": "无法解码文件内容，请确保文件编码为 UTF-8 或 GBK"}

            # 获取文件扩展名
            ext = os.path.splitext(filename)[1].lower().lstrip('.')

            # 使用解析器工厂解析
            parser = self.parser_factory.get_parser(ext)

            if parser is None:
                # 如果没有专门的解析器，使用文本解析器
                parser = self.parser_factory.get_parser('text')

            notice = parser.parse(text_content)

            return True, {
                "success": True,
                "data": notice.to_dict(),
                "filename": filename,
                "parsed_by": parser.__class__.__name__
            }

        except Exception as e:
            logger.error(f"解析文件失败: {e}", exc_info=True)
            return False, {"error": f"解析失败: {str(e)}"}

    def parse_file_object(self, file_path: str) -> Tuple[bool, dict]:
        """解析文件对象。

        Args:
            file_path: 文件路径

        Returns:
            Tuple[success, result]
        """
        try:
            # 读取文件内容
            with open(file_path, 'rb') as f:
                content = f.read()

            filename = os.path.basename(file_path)

            return self.parse_file_content(content, filename)

        except Exception as e:
            logger.error(f"读取文件失败: {e}", exc_info=True)
            return False, {"error": f"读取文件失败: {str(e)}"}

    def get_supported_extensions(self) -> list:
        """获取支持的文件扩展名列表。

        Returns:
            扩展名列表（不含点）
        """
        extensions = []
        for mime, exts in SUPPORTED_MIME_TYPES.items():
            extensions.extend(exts)
        return [e.lstrip('.') for e in extensions]

    def get_supported_formats(self) -> str:
        """获取支持的文件格式描述。

        Returns:
            格式描述字符串
        """
        extensions = self.get_supported_extensions()
        return ", ".join(f".{ext}" for ext in sorted(extensions))


# 全局单例
_web_parser_wrapper: Optional[WebParserWrapper] = None


def get_web_parser_wrapper() -> WebParserWrapper:
    """获取全局单例的 Web 解析器封装。

    Returns:
        WebParserWrapper 实例
    """
    global _web_parser_wrapper
    if _web_parser_wrapper is None:
        _web_parser_wrapper = WebParserWrapper()
    return _web_parser_wrapper


def parse_uploaded_file(file_content: bytes, filename: str) -> Tuple[bool, dict]:
    """便捷函数 - 解析上传的文件。

    Args:
        file_content: 文件内容（字节流）
        filename: 文件名

    Returns:
        Tuple[success, result]
    """
    wrapper = get_web_parser_wrapper()
    return wrapper.parse_file_content(file_content, filename)


def validate_uploaded_file(filename: str, file_content: bytes) -> Tuple[bool, Optional[str]]:
    """便捷函数 - 验证上传的文件。

    Args:
        filename: 文件名
        file_content: 文件内容（字节流）

    Returns:
        Tuple[is_valid, error_message]
    """
    wrapper = get_web_parser_wrapper()
    return wrapper.validate_file(filename, file_content)
