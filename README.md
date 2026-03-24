# 医保申诉模拟器 - Medicare Appeal Simulator

医保拒付后，AI 模拟患者/医院 vs 医保的辩论过程，生成申诉策略，帮助医院提高申诉成功率。

## 项目介绍

在医院医保日常工作中，经常面临拒付通报处理的难题。医保拒付通知往往简洁含糊，医院需要耗费大量时间分析拒付原因、查找证据、撰写申诉材料。

**医保申诉模拟器**通过 AI 技术自动化这一流程：

- **智能解析**：自动从拒付通知中提取关键信息和拒付原因
- **规则匹配**：匹配医保政策规则库，识别可能的申诉切入点
- **证据提取**：从电子病历中自动提取相关证据记录
- **策略生成**：生成完整的申诉策略，包括反驳论点、证据链、申诉步骤
- **辩论模拟**：AI 模拟医保审核员进行交互式辩论培训

## 核心功能

| 功能 | 说明 |
|------|------|
| 拒付通知解析 | 支持文本、PDF、CSV、Excel 格式的拒付通知自动解析 |
| 规则匹配引擎 | 基于关键词和规则的拒付原因匹配，支持多级匹配和模糊匹配 |
| LLM 深度分析 | 使用大语言模型进行语义分析，生成医学解释 |
| 证据提取与匹配 | 从电子病历中自动提取相关证据，生成证据链报告 |
| 历史案例检索 | 构建历史申诉案例库，支持基于向量/关键词的检索 |
| 申诉策略生成 | 组合规则+LLM+历史案例生成优化后的申诉策略 |
| 辩论模拟训练 | AI 模拟医保审核员进行交互式辩论培训 |
| Web 应用界面 | 提供友好的 Web 界面用于文件上传和结果展示 |
| REST API | 提供标准 REST API 供其他系统集成 |

## 安装步骤

### 1. 克隆或解压项目

```bash
cd medicare-appeal-simulator
```

### 2. 创建虚拟环境（推荐）

```bash
# Python 3.8+
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate     # Windows
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量

复制 `.env.example` 到 `.env` 并填写必要的配置：

```bash
cp .env.example .env
# 编辑 .env 文件，填写 API Key 等配置
```

### 5. 初始化数据库（可选）

如果使用 SQLite 数据库持久化：

```bash
python src/storage/init_db.py
```

## 使用方法

### CLI 使用

#### 1. 生成申诉策略

```bash
python bin/claim_appeal.py --input data/mock_data/deny_notice.pdf --output results/strategy
```

#### 2. 启动辩论模拟

```bash
python bin/claim_appeal.py --mode debate --input data/mock_data/deny_notice.pdf
```

#### 3. 查看帮助

```bash
python bin/claim_appeal.py --help
```

### Web 应用

启动 Web 服务器：

```bash
python -m webapp.app
```

然后在浏览器中访问：http://localhost:5000

## 项目结构

```
medicare-appeal-simulator/
├── bin/                      # CLI 入口
│   └── claim_appeal.py
├── data/
│   ├── mock_data/           # 模拟数据
│   ├── policy_rules/        # 医保政策规则库
│   └── examples/            # 示例数据
├── docs/                     # 文档
│   ├── api.md              # API 文档
│   ├── installation.md     # 安装指南
│   └── quickstart.md       # 快速入门
├── scripts/                  # 辅助脚本
│   ├── demo.sh             # 演示脚本
│   └── run_tests.sh        # 测试脚本
├── src/                      # 源代码
│   ├── analyzer/           # 分析引擎
│   │   ├── rule_matcher.py
│   │   ├── llm_analyzer.py
│   │   └── evidence_extractor.py
│   ├── generator/          # 策略生成器
│   │   ├── strategy_builder.py
│   │   └── debate_simulator.py
│   ├── parser/             # 文件解析器
│   │   ├── text_parser.py
│   │   └── pdf_parser.py
│   ├── storage/            # 数据存储
│   │   ├── case_store.py
│   │   └── models.py
│   └── utils/              # 工具函数
│       └── logger.py
├── tests/                    # 测试代码
│   ├── integration/        # 集成测试
│   └── test_*.py          # 单元测试
├── webapp/                   # Web 应用
│   ├── routes/             # 路由
│   ├── templates/          # 模板
│   └── api/                # API 路由
├── requirements.txt
├── .env.example
└── README.md
```

## 配置说明

### API Key 配置

在 `.env` 中配置以下至少一种 LLM API：

```env
# OpenAI
OPENAI_API_KEY=sk-your-key
OPENAI_API_BASE=https://api.openai.com/v1
OPENAI_MODEL=gpt-4

# Anthropic
ANTHROPIC_API_KEY=sk-your-key
ANTHROPIC_MODEL=claude-3-opus-20240229

# Ollama (本地)
OLLAMA_API_BASE=http://localhost:11434
OLLAMA_MODEL=llama3
```

### 数据库配置

```env
DATABASE_URL=sqlite:///data/app.db
```

## 常见问题

### 基础使用

#### Q: 如何添加自定义的医保规则？

A: 在 `data/policy_rules/` 目录下创建 JSON 文件，参考现有规则格式。

#### Q: 支持哪些拒付通知格式？

A: 支持 PDF、TXT、CSV、Excel 格式。推荐使用 PDF 原件。

#### Q: LLM 调用失败怎么办？

A: 程序会自动重试 3 次，仍失败则使用规则匹配降级方案。

### 配置问题

#### Q: 如何配置本地 LLM（Ollama）？

A: 安装 Ollama 后，在 `.env` 中配置：
```
OLLAMA_API_BASE=http://localhost:11434/v1
OLLAMA_MODEL=llama3:8b
```

#### Q: 可以不使用 LLM 吗？

A: 可以。系统会自动降级到纯规则匹配模式，功能不受影响但深度分析能力受限。

#### Q: 如何配置 WebSocket 代理？

A: 在 `.env` 中添加：
```
HTTP_PROXY=http://localhost:7890
HTTPS_PROXY=https://localhost:7890
```

### 性能问题

#### Q: 为什么解析 PDF 很慢？

A: PDF 解析需要提取和OCR处理，属于正常现象。建议：
- 使用原生电子版 PDF（非扫描件）
- 文件大小控制在 10MB 以内
- 首次运行会预热，后续会更快

#### Q: 如何提高 LLM 响应速度？

A: 建议：
- 选择更小的模型（如 gpt-3.5-turbo）
- 减少上下文长度
- 使用本地 Ollama（避免网络延迟）

### 技术问题

#### Q: 如何更改 Web 应用端口？

A: 在 `.env` 中添加：
```
FLASK_PORT=8080
```

#### Q: 数据存储在哪里？

A:
- SQLite 数据库：`data/app.db`
- 上传记录：数据库表 `upload_history`
- 辩论记录：数据库表 `debate_sessions`

#### Q: 如何备份数据？

A: 直接复制 `data/` 目录下的数据库文件和 `data/policy_rules/` 规则文件。

### 开发问题

#### Q: 如何运行测试？

A:
```bash
# 运行所有测试
pytest tests/

# 运行特定测试文件
pytest tests/test_parser.py
```

#### Q: 如何提交代码贡献？

A:
1. Fork 项目
2. 创建特性分支
3. 编写代码和测试
4. 提交 Pull Request

---

## 更多文档

- **详细安装指南**：`docs/installation.md`
- **配置说明**：`docs/configuration.md`
- **快速入门**：`docs/quickstart.md`
- **API 文档**：`docs/api.md`
- **示例数据**：`docs/examples/`

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
