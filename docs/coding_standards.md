# 代码规范

本文档定义医保申诉模拟器项目的代码规范和最佳实践。

## 文件编码

- 所有 Python 文件使用 **UTF-8** 编码
- 禁止使用中文注释作为代码逻辑的一部分

## 命名规范

### 通用规则

| 类型 | 命名方式 | 示例 |
|------|----------|------|
| 类名 | PascalCase | `LLMDenialAnalyzer`, `DebateSimulator` |
| 函数/变量 | snake_case | `analyze_deny_notice`, `user_id` |
| 常量 | UPPER_SNAKE_CASE | `MAX_RETRY_COUNT`, `DEFAULT_API_TYPE` |
| 私有成员 | `_prefix` | `_cache`, `_logger` |
| 模块名 | snake_case | `rule_matcher.py`, `llm_analyzer.py` |

### 类名规范

```python
# 正确
class LLMDenialAnalyzer:
    """LLM 拒付原因分析器。"""
    pass

class RuleMatcher:
    """规则匹配引擎。"""
    pass

# 错误
class llm_denial_analyzer:  # 不符合 PascalCase
    pass

class LLMdenialAnalyzer:    # 不符合 PascalCase
    pass
```

### 变量命名

```python
# 正确
user_id = "123"
denial_type = "材料不全"
max_retry_count = 3
rule_matches = []

# 错误
UserID = "123"              # 不符合 snake_case
denial-type = "材料不全"    # 不允许连字符
r = []                      # 不易读的缩写
```

### 函数命名

```python
# 动词开头，描述行为
def parse_file(path: str) -> ParseResult:
    """解析文件并返回解析结果。"""
    pass

def analyze_deny_notice(text: str) -> AnalysisResult:
    """分析拒付通知并返回分析结果。"""
    pass

def get_default_analyzer() -> LLMDenialAnalyzer:
    """获取默认配置的分析器。"""
    pass

def build_strategy(notice: ClaimNotice) -> AppealStrategy:
    """构建申诉策略。"""
    pass
```

---

## 文档字符串（Docstring）

### 类文档字符串

```python
class LLMDenialAnalyzer:
    """LLM 拒付原因分析器 - 使用大语言模型对医保拒付通知进行深度语义分析。

    该分析器结合 LLM 能力，提供以下功能：
    - 拒付原因提取
    - 医学专业解释
    - 申诉建议生成
    """

    def __init__(self, api_type: str = "openai", model: str = "gpt-4"):
        """初始化分析器。

        Args:
            api_type: API 类型，支持 'openai', 'anthropic', 'ollama'
            model: 模型名称
        """
        pass
```

### 函数文档字符串

```python
def analyze_deny_notice(
    deny_text: str,
    use_reasoning: bool = True
) -> LLMAnalysisResult:
    """分析拒付通知。

    使用 LLM 对拒付通知进行深度语义分析，提取关键信息并生成分析
    报告，包括拒付类型、原因、申诉建议等。

    Args:
        deny_text: 拒付通知文本
        use_reasoning: 是否使用深度推理模式

    Returns:
        LLMAnalysisResult 分析结果对象

    Raises:
        LLMError: LLM 调用失败时抛出

    Examples:
        >>> analyzer = LLMDenialAnalyzer()
        >>> result = analyzer.analyze_deny_notice("拒付通知文本")
        >>> print(result.denial_type)
    """
    pass
```

### 文档字符串格式

使用 **Google 风格**的文档字符串：

```python
def function_name(arg1: str, arg2: int) -> ResultType:
    """简短描述（单行）。

    详细描述（多行，如需要）。

    Args:
        arg1: 参数1的说明
        arg2: 参数2的说明

    Returns:
        返回值的说明

    Raises:
        ExceptionType: 异常说明
    """
    pass
```

---

## 类型提示

### 必需类型提示

```python
from typing import Optional, List, Dict, Any

# 函数参数类型
def parse_file(path: str) -> ParseResult:
    pass

# 可选参数
def analyze_text(
    text: str,
    max_length: Optional[int] = None
) -> List[str]:
    pass

# 复杂类型
def get_results() -> List[Dict[str, Any]]:
    pass
```

### 数据类（Dataclass）

```python
from dataclasses import dataclass
from typing import List, Optional

@dataclass
class AppealStrategy:
    """申诉策略数据模型。"""
    strategy_id: str
    denial_type: str
    denial_reason: str
    denial_amount: float = 0.0
    strategy_points: List[str] = None

    def __post_init__(self):
        if self.strategy_points is None:
            self.strategy_points = []
```

---

## 错误处理

### 自定义异常

```python
class AppealSimulatorError(Exception):
    """医保申诉模拟器基础异常类。"""

    def __init__(self, message: str, error_code: str = "UNKNOWN"):
        """初始化异常。

        Args:
            message: 错误消息
            error_code: 错误代码
        """
        super().__init__(message)
        self.error_code = error_code

    def to_dict(self) -> dict:
        """转换为字典。

        Returns:
            错误信息字典
        """
        return {
            'error': True,
            'error_code': self.error_code,
            'message': str(self),
        }


class LLMError(AppealSimulatorError):
    """LLM 调用异常。"""
    pass


class ParseError(AppealSimulatorError):
    """文件解析异常。"""
    pass
```

### 异常处理模式

```python
# 正确的异常处理
try:
    result = operation()
except SpecificError as e:
    logger.error(f"操作失败: {e}")
    # 记录日志后重新抛出
    raise
except Exception as e:
    logger.error(f"未预期的错误: {e}")
    raise ApplicationError("系统繁忙，请稍后重试") from e

# 错误的异常处理
try:
    result = operation()
except Exception:  # 捕获所有异常
    pass  # 静默失败
```

### 错误响应

```python
# API 错误响应
@app.errorhandler(AppealSimulatorError)
def handle_app_error(error: AppealSimulatorError):
    return jsonify(error.to_dict()), 400


@app.errorhandler(Exception)
def handle_exception(error):
    logger.error(f"Unhandled error: {error}")
    return jsonify({
        'error': True,
        'error_code': 'INTERNAL_ERROR',
        'message': '系统错误，请稍后重试',
    }), 500
```

---

## 日志记录

### 日志级别

| 级别 | 用途 | 示例 |
|------|------|------|
| DEBUG | 详细调试信息 | 变量值、流程控制 |
| INFO | 一般信息 | 启动完成、请求处理 |
| WARNING | 警告信息 | 降级处理、性能问题 |
| ERROR | 错误信息 | 操作失败、异常 |
| CRITICAL | 严重错误 | 系统崩溃、数据丢失 |

### 日志使用规范

```python
import logging

logger = logging.getLogger(__name__)

def process_file(path: str):
    """处理文件。"""
    logger.debug(f"开始处理文件: {path}")

    try:
        result = parse_file(path)
        logger.info(f"成功处理文件: {path}, 结果: {result}")
    except FileNotFoundError as e:
        logger.error(f"文件未找到: {path}, 错误: {e}")
        raise
    except Exception as e:
        logger.critical(f"处理文件时发生严重错误: {path}, 错误: {e}")
        raise
```

### 上下文日志

```python
from src.utils.logger import LoggingContext

def handle_request(request):
    """处理请求，设置日志上下文。"""
    with LoggingContext(
        request_id=request.headers.get('X-Request-ID'),
        user_id=request.user.id
    ):
        logger.info("开始处理请求")
        # ... 处理逻辑
        logger.info("请求处理完成")
```

---

## 测试规范

### 测试文件命名

```
test_<module>.py          # 测试模块
test_<class>_<method>.py  # 测试类的特定方法
```

### 测试用例结构

```python
import pytest
from src.analyzer.rule_matcher import RuleMatcher

class TestRuleMatcher:
    """规则匹配器测试类。"""

    def setup_method(self):
        """每个测试方法前执行。"""
        self.matcher = RuleMatcher()

    def teardown_method(self):
        """每个测试方法后执行。"""
        self.matcher.clear_rules()

    def test_match_exact(self):
        """测试精确匹配。"""
        self.matcher.add_rule("材料不全", ["缺少", "缺项"])
        result = self.matcher.match_text("病历缺少术前检查")
        assert result[0].rule_name == "材料不全"

    def test_match_fuzzy(self):
        """测试模糊匹配。"""
        self.matcher.add_rule("编码错误", ["编码", "分类"], match_mode="fuzzy")
        result = self.matcher.match_text("ICD-9 编码有误")
        assert len(result) > 0
```

### 测试覆盖率要求

- **核心模块**：80%+
- **测试用例**：每个 public method 至少 1 个测试

### Mock 使用

```python
from unittest.mock import Mock, patch

def test_llm_call():
    """测试 LLM 调用。"""
    with patch('src.analyzer.llm_analyzer.ChatOpenAI') as mock_llm:
        mock_instance = Mock()
        mock_instance.return_value = Mock(content='{"result": "test"}')
        mock_llm.return_value = mock_instance

        analyzer = LLMDenialAnalyzer()
        result = analyzer.analyze_deny_notice("测试文本")

        assert result is not None
        mock_llm.assert_called_once()
```

---

## 代码质量检查

### Lint 规范（待配置 flake8）

```bash
# 检查代码规范
flake8 src/ --max-line-length=120

# 检查类型错误
mypy src/ --ignore-missing-imports
```

### 常见 Lint 规则

```ini
[flake8]
max-line-length = 120
ignore = E203, W503
exclude = .git,__pycache__,venv,build,dist
```

---

## Git 提交规范

### Commit Message 格式

```
<type>: <description>

[可选] body
[可选] footer
```

### Type 类型

| 类型 | 说明 |
|------|------|
| feat | 新功能 |
| fix | Bug 修复 |
| docs | 文档更新 |
| style | 代码格式（不影响功能）|
| refactor | 代码重构 |
| test | 测试相关 |
| chore | 构建过程或辅助工具变动 |

### 示例

```
feat: 添加辩论模拟器交互式模式

实现 CLI 的交互式辩论模式，支持多轮对话和实时评分。

fix: 修复 PDF 解析器中文本编码问题

当 PDF 包含中文字符时，解析结果出现乱码。

docs: 更新开发者指南

添加数据库设计章节和 API 参考文档。

refactor: 重构 LLM 分析器

分离 LLM 连接器和分析逻辑，提高可测试性。
```

---

## 性能考虑

### 常见性能问题

```python
# 问题：循环中重复调用 expensive_operation
for item in items:
    result = expensive_operation(item)  # 每次都计算

# 优化：缓存结果
cache = {}
for item in items:
    key = str(item)
    if key not in cache:
        cache[key] = expensive_operation(item)
    result = cache[key]
```

### 数据库查询优化

```python
# 问题：N+1 查询
cases = session.query(AppealCase).all()
for case in cases:
    user = session.query(User).get(case.user_id)  # 每次都查询

# 优化：使用 joins
cases = session.query(AppealCase)\
    .join(User, AppealCase.user_id == User.user_id)\
    .all()
```

---

## Security 考虑

### 敏感信息处理

```python
# 正确：使用环境变量
api_key = os.environ.get('OPENAI_API_KEY')

# 错误：硬编码
api_key = "sk-xxx"  # 绝对禁止
```

### 输入验证

```python
def process_text(text: str):
    """处理用户输入文本。"""
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    if len(text) > 10000:
        raise ValueError("text too long")

    # 处理逻辑
    pass
```

---

## 最佳实践清单

### 开发前

- [ ] 阅读项目架构文档
- [ ] 设置开发环境
- [ ] 运行测试确保通过

### 开发中

- [ ] 遵循命名规范
- [ ] 添加类型提示
- [ ] 编写文档字符串
- [ ] 添加日志记录
- [ ] 处理异常

### 提交前

- [ ] 代码审查
- [ ] 运行测试
- [ ] 运行 lint
- [ ] 更新文档

---

*本规范将持续更新，以保持代码质量和团队协作效率。*
