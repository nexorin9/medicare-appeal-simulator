# 开发者指南

本文档为开发者提供项目架构、开发流程和技术细节的完整说明。

## 目录

- [项目概述](#项目概述)
- [快速开始](#快速开始)
- [项目架构](#项目架构)
- [核心模块说明](#核心模块说明)
- [数据库设计](#数据库设计)
- [API 参考](#api-参考)
- [部署说明](#部署说明)

---

## 项目概述

医保申诉模拟器是一个基于 Python 的 Web 应用，用于帮助医院应对医保拒付。系统通过 AI 技术分析拒付通知，生成申诉策略，并提供辩论模拟功能帮助医院工作人员提升申诉成功率。

### 核心特性

| 特性 | 说明 |
|------|------|
| 拒付通知解析 | 支持文本、PDF、CSV、Excel 格式 |
| 规则匹配引擎 | 基于关键词和正则表达式的匹配 |
| LLM 分析 | 支持 OpenAI/Anthropic/Ollama 的深度语义分析 |
| 证据提取 | 从电子病历中提取相关证据 |
| 申诉策略生成 | 结合规则、LLM 和历史案例 |
| 辩论模拟 | AI 模拟医保审核员进行培训 |

---

## 快速开始

### 环境要求

```bash
# Python 3.9+
python --version

# pip 包管理器
pip --version
```

### 本地开发环境

```bash
# 克隆项目
cd medicare-appeal-simulator

# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate     # Windows

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 填写必要的 API Key

# 运行 Web 服务器
python -m webapp.app

# 运行测试
pytest tests/ -v
```

---

## 项目架构

### 系统架构图

```
┌─────────────────────────────────────────────────────────┐
│                      Web Application                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │
│  │   Main Routes│  │  API Routes  │  │ Admin Routes │   │
│  └──────────────┘  └──────────────┘  └──────────────┘   │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                      Business Layer                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │
│  │   Parser     │  │  Analyzer    │  │ Generator    │   │
│  └──────────────┘  └──────────────┘  └──────────────┘   │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                       Data Layer                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │
│  │  Storage     │  │   Models     │  │   Cache      │   │
│  └──────────────┘  └──────────────┘  └──────────────┘   │
└─────────────────────────────────────────────────────────┘
```

### 目录结构

```
medicare-appeal-simulator/
├── src/                          # 核心业务逻辑
│   ├── analyzer/                 # 分析引擎模块
│   │   ├── __init__.py
│   │   ├── rule_matcher.py       # 规则匹配引擎
│   │   ├── llm_analyzer.py       # LLM 分析器
│   │   ├── evidence_extractor.py # 证据提取器
│   │   └── matcher_factory.py    # 匹配器工厂
│   ├── generator/                # 策略生成模块
│   │   ├── __init__.py
│   │   ├── strategy_builder.py   # 策略生成器
│   │   └── debate_simulator.py   # 辩论模拟器
│   ├── parser/                   # 文件解析模块
│   │   ├── __init__.py
│   │   ├── parser_base.py        # 解析器基类
│   │   ├── text_parser.py        # 文本解析器
│   │   ├── pdf_parser.py         # PDF 解析器
│   │   ├── csv_parser.py         # CSV 解析器
│   │   ├── excel_parser.py       # Excel 解析器
│   │   └── web_parser_wrapper.py # Web 封装层
│   ├── storage/                  # 数据存储模块
│   │   ├── __init__.py
│   │   ├── case_store.py         # 案例存储
│   │   ├── case_retriever.py     # 案例检索
│   │   ├── upload_history.py     # 上传历史
│   │   └── models.py             # SQLAlchemy 模型
│   └── utils/                    # 工具模块
│       ├── logger.py             # 日志系统
│       └── errors.py             # 错误处理
│
├── webapp/                       # Web 应用
│   ├── __init__.py
│   ├── app.py                    # Flask 应用入口
│   ├── routes/                   # 路由模块
│   │   ├── __init__.py
│   │   ├── main.py               # 主页面路由
│   │   ├── api.py                # API 路由
│   │   └── admin.py              # 管理端路由
│   ├── templates/                # HTML 模板
│   │   ├── index.html
│   │   ├── upload.html
│   │   ├── strategy.html
│   │   ├── debate.html
│   │   ├── statistics.html
│   │   └── admin/
│   └── static/                   # 静态资源
│       ├── css/
│       ├── js/
│       └── images/
│
├── tests/                        # 测试文件
│   ├── __init__.py
│   ├── test_parser.py
│   ├── test_matcher.py
│   └── ...
│
├── data/                         # 数据文件
│   ├── mock_data/                # 示例数据
│   ├── policy_rules/             # 规则库
│   └── ...
│
└── docs/                         # 文档
```

---

## 核心模块说明

### 1. Parser（解析器）

文件位置：`src/parser/`

主要功能：解析不同格式的医保拒付通知文件。

#### 核心类

**BaseParser**（基类）
- `parse_file(path)`: 解析文件
- `parse_text(text)`: 解析文本
- `extract_claim_info()`: 提取索赔信息

**TextParser**
- 处理纯文本格式
- 支持中文编码检测

**PDFParser**
- 使用 pdfplumber 解析 PDF
- 提取表格和文本内容

**CSV/ExcelParser**
- 使用 pandas 处理表格数据
- 自动识别列名映射

#### 使用示例

```python
from src.parser import parse_file, ParserFactory

# 方法 1：使用工厂
parser = ParserFactory.get_parser("data/notice.pdf")
result = parser.parse_file()

# 方法 2：直接解析
result = parse_file("data/notice.txt")
print(result.deny_reasons)
print(result.patient_info)
```

### 2. Analyzer（分析器）

文件位置：`src/analyzer/`

主要功能：分析拒付原因并生成分析结果。

#### 核心类

**RuleMatcher**
- `match_text(text, min_score)`: 匹配规则
- `add_rule(rule)`: 添加规则
- `load_rules_from_directory(path)`: 批量加载规则

**LLMDenialAnalyzer**
- `analyze_deny_notice(text)`: 分析拒付通知
- `analyze_with_evidence(text, evidence)`: 结合证据分析

**EvidenceExtractor**
- `extract_by_category(category)`: 按类别提取
- `extract_by_time_range(start, end)`: 按时间范围提取

#### 使用示例

```python
from src.analyzer import init_matcher, get_default_analyzer

# 规则匹配
matcher = init_matcher("data/policy_rules")
matches = matcher.match_text("拒付通知文本", min_score=50.0)

# LLM 分析
analyzer = get_default_analyzer()
result = analyzer.analyze_deny_notice("拒付通知文本")
print(result.denial_type)
print(result.appeal_suggestions)
```

### 3. Generator（生成器）

文件位置：`src/generator/`

主要功能：生成申诉策略和辩论模拟。

#### 核心类

**StrategyBuilder**
- `build_strategy(notice, evidence)`: 构建申诉策略
- 返回包含规则匹配、LLM 分析、历史案例的结果

**DebateSimulator**
- `start_debate(type, reason)`: 开始辩论
- `next_turn(user_response)`: 下一个回合
- `check_result()`: 检查结果

#### 使用示例

```python
from src.generator import get_strategy_builder, create_debate_simulator

# 生成策略
builder = get_strategy_builder()
strategy = builder.build_strategy(denial_notice, medical_evidence)
print(strategy.success_probability)
print(strategy.strategy_points)

# 辩论模拟
simulator = create_debate_simulator()
simulator.start_debate("材料不全", "缺少术前检查记录")
response = simulator.next_turn("我们已经提供了...")
print(response)
```

### 4. Storage（存储）

文件位置：`src/storage/`

主要功能：数据持久化和检索。

#### 核心类

**CaseStore**
- `save_case(case)`: 保存案例
- `get_case(case_id)`: 获取案例
- `search_cases(filters)`: 搜索案例

**CaseRetriever**
- `retrieve_similar_cases(...)`: 检索相似案例
- `get_top_cases(limit)`: 获取_top_案例

**UploadHistory**
- `create_record(record)`: 创建上传记录
- `get_records(...)`: 获取记录列表

#### 使用示例

```python
from src.storage import get_case_store, get_case_retriever

# 案例存储
store = get_case_store()
case = AppealCase(...)
store.save_case(case)

# 案例检索
retriever = get_case_retriever(store)
results = retriever.retrieve_similar_cases(
    denial_type="材料不全",
    limit=5
)
```

---

## 数据库设计

### 模型关系图

```
User (可选)
  ├── AppealCase (一对多)
  │     ├── EvidenceItem (一对多)
  │     ├── DialogueHistory (一对多)
  │     └── UploadHistory (一对一)
  │
  └── Rule (一对多)
```

### 主要表结构

#### users (用户表)
| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 主键 |
| user_id | String(32) | 用户 ID |
| username | String(64) | 用户名 |
| email | String(128) | 邮箱 |
| org_name | String(128) | 机构名称 |

#### appeal_cases (申诉案例表)
| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 主键 |
| case_id | String(64) | 案例 ID |
| denial_type | String(32) | 拒付类型 |
| denial_reason | Text | 拒付原因 |
| denial_amount | Float | 拒付金额 |
| appeal_result | String(16) | 申诉结果 |

#### dialogue_history (对话历史表)
| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 主键 |
| dialogue_id | String(64) | 对话 ID |
| mode | String(16) | 模式 |
| messages | JSON | 对话消息 |

#### rules (规则表)
| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 主键 |
| rule_id | String(32) | 规则 ID |
| rule_type | String(32) | 规则类型 |
| name | String(128) | 规则名称 |
| keywords | JSON | 关键词列表 |

### 数据库初始化

```python
from src.storage.models import init_db

# 初始化数据库
init_db("data/cases.db")
```

---

## API 参考

### REST API v1

#### 解析 API

```http
POST /api/v1/parse
Content-Type: multipart/form-data

文件字段: file
返回: 解析结果 JSON
```

#### 分析 API

```http
POST /api/v1/analyze
Content-Type: application/json

{
  "text": "拒付通知文本",
  "use_llm": true
}
返回: 分析结果 JSON
```

#### 生成策略 API

```http
POST /api/v1/generate_strategy
Content-Type: application/json

{
  "denial_notice": {...},
  "medical_evidence": "病历文本",
  "use_llm": true
}
返回: 策略 JSON
```

#### 开始辩论 API

```http
POST /api/v1/debate/start
Content-Type: application/json

{
  "denial_type": "材料不全",
  "denial_reason": "缺少..."
}
返回: { "record_id": "..." }
```

#### 继续辩论 API

```http
POST /api/v1/debate/continue
Content-Type: application/json

{
  "record_id": "...",
  "user_response": "..."
}
返回: { "auditor_reply": "...", "result": "..." }
```

---

## 部署说明

### 本地部署

```bash
# 生产模式运行
gunicorn -w 4 -b 0.0.0.0:5000 webapp.app:app
```

### Docker 部署

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5000
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "webapp.app:app"]
```

### 环境变量

| 变量 | 说明 | 示例 |
|------|------|------|
| LLM_API_TYPE | LLM 类型 | openai, anthropic, ollama |
| OPENAI_API_KEY | OpenAI Key | sk-... |
| ANTHROPIC_API_KEY | Anthropic Key | sk-ant-... |
| SECRET_KEY | Web 密钥 | random-string |

---

## 常见问题

### 如何添加新的拒付规则？

1. 在 `data/policy_rules/` 创建 JSON 文件
2. 遵循规则 schema（见示例文件）
3. 重启应用或重新加载规则

### 如何配置 LLM？

编辑 `.env` 文件：

```env
LLM_API_TYPE=openai
OPENAI_API_KEY=your-key
OPENAI_API_BASE=https://api.openai.com/v1
LLM_MODEL=gpt-4
```

### 如何添加自定义解析器？

1. 继承 `BaseParser`
2. 实现 `parse_file()` 和 `parse_text()`
3. 在 `ParserFactory` 添加类型映射

---

## 技术栈

| 组件 | 技术 |
|------|------|
| 后端 | Python 3.9+ |
| Web 框架 | Flask |
| 数据库 | SQLite (可选 SQLAlchemy) |
| LLM | LangChain (OpenAI/Anthropic) |
| PDF 处理 | pdfplumber |
| 数据处理 | pandas |
| 前端 | Bootstrap 5, Chart.js |
| 测试 | pytest |

---

## 更新日志

### v0.1.0 (当前)
- 基础功能实现
- Web UI 开发
- 初版 API

---

*本指南会根据项目发展持续更新。*
