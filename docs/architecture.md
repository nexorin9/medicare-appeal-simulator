# 技术架构

本文档描述医保申诉模拟器的技术架构和设计决策。

## 架构 overview

```
+--------------------------------------------------+
|                Presentation Layer                |
|  +-------------+  +-------------+  +----------+  |
|  |  Web UI     |  |   CLI       |  |  API     |  |
|  | (Flask)     |  | (Click)     |  | (REST)   |  |
|  +-------------+  +-------------+  +----------+  |
+--------------------------------------------------+
|                Business Logic Layer              |
|  +-------------+  +-------------+  +----------+  |
|  |  Parser     |  |  Analyzer   |  |Generator |  |
|  |  Module     |  |  Module     |  | Module   |  |
|  +-------------+  +-------------+  +----------+  |
+--------------------------------------------------+
|                Data Layer                        |
|  +-------------+  +-------------+  +----------+  |
|  |  Storage    |  |   Model     |  |  Cache   |  |
|  |  Module     |  |  (DB)       |  | Module   |  |
|  +-------------+  +-------------+  +----------+  |
+--------------------------------------------------+
|                External Services                 |
|  +-------------+  +-------------+  +----------+  |
|  |  LLM API    |  |  File API   |  |  DB      |  |
|  +-------------+  +-------------+  +----------+  |
+--------------------------------------------------+
```

---

## 核心模块架构

### 1. Parser 模块架构

```
+-------------------+
|   ParserFactory   |
|  (解析器工厂)     |
+-------------------+
         |
    +----+----+
    |         |
    v         v
+-------+  +---------+
|Text   |  |PDF      |
|Parser |  |Parser   |
+-------+  +---------+
    |         |
    +----+----+
         |
         v
    +---------+
    |Base     |
    |Parser   |
    |(Interface)
    +---------+
```

**职责分离**：
- `BaseParser`：定义解析接口
- `TextParser/PDFParser/CSVParser/ExcelParser`：具体实现
- `ParserFactory`：根据文件类型选择解析器

### 2. Analyzer 模块架构

```
+-------------------+
|   AnalyzerPool    |
+-------------------+
         |
    +----+----+
    |    |    |
    v    v    v
+-------+ +-------+ +------------+
|Rule   | |LLM    | |Evidence    |
|Matcher| |Analyzer| |Extractor   |
+-------+ +-------+ +------------+
```

**设计原则**：
- 规则匹配：快速、可解释
- LLM 分析：深度、智能
- 证据提取：桥接拒付与病历

### 3. Generator 模块架构

```
+-----------------------+
|   StrategyBuilder     |
|  (策略生成器)         |
+-----------------------+
    |       |       |
    |       |       +--> HistoricalCases
    |       +--> LLMAnalysis
    +--> RuleMatches
         |
         v
+-------------------+
|   AppealStrategy  |
|  (申诉策略)       |
+-------------------+
```

**生成策略**：
1. 规则匹配收集团队共识
2. LLM 分析提供深度理解
3. 历史案例提供成功参考

### 4. Storage 模块架构

```
+-------------------+
|   StorageManager  |
+-------------------+
    |       |       |
    |       |       +--> UploadHistory
    |       +--> CaseRetriever
    +--> CaseStore
         |
         v
+-------------------+
|   Database        |
|  (SQLAlchemy)     |
+-------------------+
```

---

## 数据流设计

### 拒付通知处理流程

```
1. 文件上传
   ↓
2. ParserFactory.get_parser()
   ↓
3. Parser.parse_file()
   ↓
4. ClaimNotice 对象创建
   ↓
5. RuleMatcher.match_text()
   ↓
6. LLMAnalyzer.analyze_deny_notice()
   ↓
7. StrategyBuilder.build_strategy()
   ↓
8. AppealStrategy 返回
   ↓
9. response.json()
```

### 辩论模拟流程

```
1. start_debate()
   ↓
2. 创建辩论记录 -> DebateRecord
   ↓
3. 生成开场质疑 -> auditor_message
   ↓
4. 循环: next_turn(user_response)
   ├─ 审核员回合: _generate_auditor_response()
   │  └─ _evaluate_user_response()
   └─ 用户回合: 等待输入
   ↓
5. check_result()
   ↓
6. end_debate() -> 保存记录
```

---

## 关键类设计

### ClaimNotice（拒付通知）

```python
@dataclass
class ClaimNotice:
    """理赔/拒付通知数据模型。"""
    medical_record_id: str          # 病历号
    patient_name: str               # 患者姓名
    patient_id: str                 # 患者 ID
    deny_reasons: List[str]         # 拒付原因列表
    deny_amount: float              # 拒付金额
    deny_date: str                  # 拒付日期
    raw_text: str                   # 原始文本
    parsed_at: str                  # 解析时间
```

**设计理由**：
- 作为 parser 模块的输出标准
- 作为 analyzer 模块的输入标准
- 简单、可序列化（支持 JSON）

### AppealStrategy（申诉策略）

```python
@dataclass
class AppealStrategy:
    strategy_id: str
    denial_type: str
    denial_reason: str
    denial_amount: float

    # 分析结果
    rule_match_results: List[MatchResult]
    llm_analysis: Optional[LLMAnalysisResult]

    # 证据链
    evidence_chain: List[Dict]
    evidence_gap_analysis: str

    # 策略要点
    strategy_points: List[StrategyPoint]

    # 综合评估
    success_probability: float
    confidence_score: float
    risk_level: str
```

**设计理由**：
- 包含完整的策略信息
- 支持多种输出格式（JSON/Markdown）
- 带有置信度和风险评估

### MatchResult（匹配结果）

```python
@dataclass
class MatchResult:
    rule_id: str
    rule_name: str
    match_score: float              # 匹配度 (0-100)
    matched_keywords: List[str]
    evidence_snippets: List[str]
```

---

## LLM 集成设计

### LLMConnector（LLM 连接器）

```python
class LLMConnector:
    """统一管理不同 LLM 提供商的 API 调用。"""

    def __init__(self, api_type: str, model: str):
        self.api_type = api_type  # openai/anthropic/ollama
        self.model = model
        self.llm = self._init_llm()
```

**支持的提供商**：
- OpenAI (GPT-4, GPT-3.5)
- Anthropic (Claude)
- Ollama (本地模型)

### Prompt 设计原则

```python
# 基础 Prompt 结构
PROMPT_TEMPLATE = """
你是一个专业的 {role}。

任务要求：
1. {requirement_1}
2. {requirement_2}

输出格式：
{output_format}

输入：
{input}
"""
```

**设计原则**：
- 明确角色定义
- 清晰的指令
- 严格的输出格式

---

## 错误处理架构

### 错误类型层次

```
Exception
  └─ AppealSimulatorError
      ├─ LLMError
      ├─ ParseError
      ├─ MatchError
      ├─ StorageError
      └─ ValidationError
```

### 错误处理策略

| 错误类型 | 处理方式 | 用户可见 |
|----------|----------|----------|
| LLMError | 重试/降级 | 是 |
| ParseError | 提示重试 | 是 |
| ValidationError | 输入验证 | 是 |
| StorageError | 重试/记录 | 否 |

### 重试机制

```python
def call_llm_with_retry(
    messages: List[Dict],
    max_retries: int = 3,
    delay: float = 1.0
) -> str:
    """调用 LLM 带重试机制。"""
    for attempt in range(max_retries):
        try:
            return self.llm.call(messages)
        except LLMError as e:
            if attempt == max_retries - 1:
                raise
            time.sleep(delay * (2 ** attempt))  # 指数退避
```

---

## 缓存策略

### 缓存层级

```
+------------------+
|  LLM Call Cache  |  # LLM 调用结果缓存
+------------------+
+------------------+
| Evidence Cache   |  # 证据提取结果缓存
+------------------+
+------------------+
| Case Retrieval   |  # 案例检索缓存
+------------------+
```

### 缓存键设计

```python
def generate_cache_key(prefix: str, params: Dict) -> str:
    """生成缓存键。"""
    sorted_params = tuple(sorted(params.items()))
    hash_value = hash_params(sorted_params)
    return f"{prefix}:{hash_value}"
```

---

## 数据库设计

### 核心表关系

```
┌──────────────┐
│   users      │  (可选) 多用户支持
└──────┬───────┘
       │ 1:N
       ▼
┌──────────────┐
│ appeal_cases │  (核心) 申诉案例
└──────┬───────┘
       │ 1:N
       ▼
┌──────────────┐
│ dialogue_hist│  对话历史
└──────┬───────┘

┌──────────────┐
│   rules      │  规则库
└──────────────┘
```

### 数据库迁移

```python
# 使用 Alembic 进行数据库迁移
# migrations/
#   ├── versions/
#   │   ├── add_users_table.py
#   │   └── add_appeal_cases_table.py
#   └── env.py
```

---

## API 设计

### REST API v1

#### 资源定义

| 资源 | URL | 方法 | 说明 |
|------|-----|------|------|
| parse | /api/v1/parse | POST | 解析拒付通知 |
| analyze | /api/v1/analyze | POST | 分析拒付原因 |
| strategy | /api/v1/strategy | POST | 生成申诉策略 |
| debate | /api/v1/debate | POST | 辩论模拟 |

#### 响应格式

```json
{
  "success": true,
  "data": {...},
  "timestamp": "2024-01-01T00:00:00Z"
}
```

#### 错误响应

```json
{
  "success": false,
  "error_code": "PARSE_ERROR",
  "message": "文件解析失败",
  "details": {...}
}
```

---

## 配置管理

### 配置层级

```
1. 环境变量 (最高优先级)
   ↓
2. .env 文件
   ↓
3. 默认配置
```

### 配置示例

```python
class Config:
    """应用配置类。"""

    # LLM 配置
    LLM_API_TYPE: str = os.getenv("LLM_API_TYPE", "openai")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4")

    # Web 配置
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret")
    MAX_CONTENT_LENGTH: int = 16 * 1024 * 1024

    # 存储配置
    DATABASE_PATH: str = os.getenv("DATABASE_PATH", "data/cases.db")
```

---

## 日志架构

### 日志层级

```
root
  ├─ webapp      # Web 应用日志
  ├─ api         # API 日志
  ├─ analyzer    # 分析器日志
  ├─ llm_call    # LLM 调用日志
  └─ unittest    # 单元测试日志
```

### 日志格式

```
[2024-01-01 10:00:00] [INFO] [webapp] [app.py:45] Request received
```

---

## 测试架构

```
tests/
  ├─ __init__.py
  ├─ test_parser/     # 解析器测试
  ├─ test_analyzer/   # 分析器测试
  ├─ test_generator/  # 生成器测试
  ├─ test_storage/    # 存储测试
  ├─ test_api/        # API 测试
  └─ integration/     # 集成测试
```

### 测试策略

| 层级 | 范围 | 工具 | 目标 |
|------|------|------|------|
| Unit | 单个函数 | pytest | 快速验证 |
| Integration | 模块交互 | pytest + mock | 端到端 |
| E2E | 完整流程 | selenium | 用户视角 |

---

## 部署架构

### 本地部署

```
+------------------+
|   Python App     |
|   (Flask)        |
+--------+---------+
         |
    +----+----+
    |         |
    v         v
+-------+  +---------+
|SQLite |  |  File   |
|DB     |  |Storage  |
+-------+  +---------+
```

### 生产部署（推荐）

```
+------------------+
|   Nginx          |  # 反向代理
+--------+---------+
         |
    +----+----+
    |         |
    v         v
+-------+  +---------+
| Gunicorn| |  Redis  |
| (Werkzeug)|  |Cache  |
+-------+  +---------+
         |
    +----+----+
    |         |
    v         v
+-------+  +---------+
|PostgreSQL| | FileStorage |
|  (主库)   | |  ( MinIO ) |
+-------+  +---------+
```

---

## 性能优化

### 优化策略

| 优化项 | 方法 | 预期提升 |
|--------|------|----------|
| LLM 缓存 | 缓存重复调用 | 50-80% |
| 数据库索引 | 添加常用查询索引 | 60-90% |
| 并发处理 | async/await | 2-4x |
| 文件处理 | 流式处理 | 减少内存 |

### 监控指标

```python
# 性能监控
METRICS = {
    'request_count': 0,
    'request_latency': 0.0,
    'llm_calls': 0,
    'llm_latency': 0.0,
    'error_count': 0,
}
```

---

## 安全设计

### 安全措施

| 类型 | 措施 |
|------|------|
| 输入验证 | 类型检查、长度限制、SQL 注入防护 |
| 身份认证 | Session / Token |
| 数据加密 | 敏感字段加密存储 |
| 日志脱敏 | 隐私信息脱敏 |

### 安全检查清单

- [ ] 所有用户输入验证
- [ ] 数据库查询参数化
- [ ] 密钥使用环境变量
- [ ] 日志不包含敏感信息
- [ ] API 速率限制

---

## 版本管理

### API 版本

```
/v1/ - 当前稳定版本
/v2/ - 下一版本（开发中）
```

### 版本策略

- v1.0: 基础功能
- v1.1: 辩论模拟
- v1.2: 多用户支持
- v2.0: 架构重构

---

*本文档会根据架构演进持续更新。*
