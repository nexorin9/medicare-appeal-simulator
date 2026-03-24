# 贡献指南

感谢您对医保申诉模拟器项目的关注！本文档为潜在贡献者提供项目贡献指南。

## 项目介绍

医保申诉模拟器是一个帮助医院应对医保拒付的 AI 辅助工具，主要功能包括：

- **拒付通知解析**：支持多种格式（文本、PDF、CSV、Excel）
- **拒付原因分析**：基于规则匹配 + LLM 语义分析
- **证据提取与匹配**：从电子病历中提取相关证据
- **申诉策略生成**：组合规则、LLM 和历史案例生成策略
- **辩论模拟器**：AI 模拟医保审核员进行申诉培训

## 快速开始

### 环境要求

- Python 3.9+
- pip 或 pipenv

### 开发环境设置

```bash
# 克隆项目
git clone https://github.com/your-username/medicare-appeal-simulator.git
cd medicare-appeal-simulator

# 安装依赖
pip install -r requirements.txt

# 开发模式安装（推荐）
pip install -e .

# 运行测试
python -m pytest tests/ -v
```

### 代码风格

- 使用 Python 代码规范（PEP 8）
- 函数和类添加 docstring
- 重要逻辑添加注释
- 新增功能必须包含测试

## 项目结构

```
medicare-appeal-simulator/
├── src/                  # 源代码
│   ├── analyzer/         # 分析引擎
│   ├── generator/        # 策略生成器
│   ├── parser/           # 文件解析器
│   ├── storage/          # 数据持久化
│   ├── utils/            # 工具函数
│   └── ...
├── webapp/               # Flask Web 应用
│   ├── routes/           # 路由定义
│   ├── templates/        # HTML 模板
│   └── static/           # 静态资源
├── tests/                # 测试文件
├── data/                 # 数据文件
│   ├── mock_data/        # 示例数据
│   ├── policy_rules/     # 规则库
│   └── ...
├── docs/                 # 文档
└── scripts/              # 脚本工具
```

## 贡献流程

### 1. Fork 项目

点击 GitHub 项目页面的 "Fork" 按钮。

### 2. 创建分支

```bash
git checkout -b feature/your-feature-name
# 或
git checkout -b fix/your-bug-fix
```

### 3. 开发与测试

- 编写代码
- 添加/修改测试
- 确保测试通过：`pytest tests/ -v`
- 运行 lint：`flake8 src/`（待配置）

### 4. 提交代码

```bash
git add .
git commit -m "描述您的更改"
# 例如：feat: 添加辩论模拟器交互式模式
# 例如：fix: 修复 PDF 解析器中文本编码问题
```

### 5. 推送并创建 PR

```bash
git push origin feature/your-feature-name
```

在 GitHub 上创建 Pull Request。

## PR 模板

```
## 描述
[简要描述 PR 的内容和目的]

## 相关问题
- 关联 Issue: #XXX

## 测试
- [ ] 单元测试已添加/更新
- [ ] 手动测试通过

## 变更类型
- [ ] 新功能
- [ ] Bug 修复
- [ ] 代码重构
- [ ] 文档更新
```

## 代码规范

### 命名约定

- **类名**：PascalCase（如 `LLMDenialAnalyzer`）
- **函数/变量**：snake_case（如 `analyze_deny_notice`）
- **常量**：UPPER_SNAKE_CASE（如 `MAX_RETRY_COUNT`）
- **私有成员**：前缀 `_`（如 `_cache`）

### 类型提示

```python
from typing import Optional, List, Dict

def analyze_text(text: str, max_length: Optional[int] = None) -> List[str]:
    """分析文本并返回结果列表。"""
    pass
```

### 错误处理

```python
try:
    result = operation()
except SpecificError as e:
    logger.error(f"操作失败: {e}")
    raise ApplicationError("用户友好的错误消息") from e
```

### 日志记录

```python
import logging

logger = logging.getLogger(__name__)

logger.debug("调试信息")
logger.info("信息")
logger.warning("警告")
logger.error("错误")
```

## 测试要求

### 单元测试

每个核心功能必须包含单元测试：

```python
def test_feature():
    result = my_function(input_data)
    assert result.expected == actual
```

### 测试覆盖率

目标覆盖率：**80%+**

运行测试覆盖率报告：

```bash
pytest tests/ --cov=src --cov-report=html
```

## 文档要求

- 新增模块必须包含 docstring
- API 变更必须更新相关文档
- 重要功能添加使用示例

## 版本管理

项目遵循语义化版本（Semantic Versioning）：

- `MAJOR.MINOR.PATCH`
- 主版本号：不兼容的 API 变更
- 次版本号：向下兼容的功能新增
- 修订号：向下兼容的问题修正

## 问题反馈

欢迎通过以下方式反馈问题：

- GitHub Issues
- 提交 Bug Report（包含复现步骤）
- 提出 Feature Request（包含详细描述）

## 联系方式

如有疑问，请联系项目维护者。

---

**感谢您的贡献！**
