# 配置说明

本文档介绍医保申诉模拟器的完整配置选项。

## 环境变量配置

### 1. LLM API 配置

医保申诉模拟器支持多种大语言模型，只需配置其中之一即可。

#### OpenAI

```env
# OpenAI API 配置
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_API_BASE=https://api.openai.com/v1
OPENAI_MODEL=gpt-4
```

可选模型：
- `gpt-4` - 最强能力
- `gpt-4-turbo` - 平衡性能与成本
- `gpt-3.5-turbo` - 性价比高

#### Anthropic (Claude)

```env
# Anthropic API 配置
ANTHROPIC_API_KEY=sk-ant-api-key-here
ANTHROPIC_MODEL=claude-3-opus-20240229
```

可选模型：
- `claude-3-opus-20240229` - 最强能力
- `claude-3-sonnet-20240229` - 平衡性能与成本
- `claude-2.1` - 稳定版本

#### Ollama (本地部署)

```env
# Ollama 本地 API 配置
OLLAMA_API_BASE=http://localhost:11434
OLLAMA_MODEL=llama3
```

 Local API 配置
OLLAMA_API_BASE=http://localhost:11434/v1
OLLAMA_MODEL=llama3:8b
```

#### Azure OpenAI

```env
# Azure OpenAI 配置
AZURE_OPENAI_API_KEY=your-azure-key
AZURE_OPENAI_API_BASE=https://your-resource.openai.azure.com
AZURE_OPENAI_API_VERSION=2023-05-15
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4
```

### 2. 数据库配置

```env
# SQLite (默认)
DATABASE_URL=sqlite:///data/app.db

# PostgreSQL (生产环境)
DATABASE_URL=postgresql://user:password@localhost:5432/medicareAppeal

# MySQL
DATABASE_URL=mysql://user:password@localhost:3306/medicareAppeal
```

### 3. Web 应用配置

```env
# Flask 配置
FLASK_APP=webapp.app
FLASK_ENV=development  # production
FLASK_DEBUG=0

# 密钥（生产环境请修改为随机字符串）
SECRET_KEY=your-secret-key-here

# CORS 配置
CORS_ORIGINS=http://localhost:3000,http://localhost:8080
```

### 4. LLM 调用配置

```env
# 重试配置
LLM_MAX_RETRIES=3
LLM_RETRY_DELAY=2

# 超时配置（秒）
LLM_TIMEOUT=30

# 温度参数（0-1，越高越创造性）
LLM_TEMPERATURE=0.3

# 最大 token 数
LLM_MAX_TOKENS=4096
```

### 5. 文件上传配置

```env
# 上传限制（字节）
MAX_CONTENT_LENGTH=52428800  # 50MB

# 允许的文件类型
ALLOWED_EXTENSIONS=pdf,csv,excel,txt
```

### 6. 日志配置

```env
# 日志级别：DEBUG, INFO, WARNING, ERROR
LOG_LEVEL=INFO

# 日志文件路径
LOG_FILE=logs/app.log

# 日志轮转大小（字节）
LOG_MAX_SIZE=10485760  # 10MB

# 日志轮转次数
LOG_BACKUP_COUNT=5
```

## 配置文件优先级

配置加载顺序（后加载的优先级更高）：

1. `.env.example` - 示例配置
2. `.env` - 用户自定义配置（推荐）
3. 环境变量 - 优先级最高

## 配置示例

### 开发环境 (.env.development)

```env
FLASK_ENV=development
FLASK_DEBUG=1
LOG_LEVEL=DEBUG
LLM_MAX_RETRIES=5
```

### 生产环境 (.env.production)

```env
FLASK_ENV=production
FLASK_DEBUG=0
LOG_LEVEL=WARNING
LLM_MAX_RETRIES=3
LLM_TIMEOUT=60
```

## 配置验证

```bash
# 验证配置文件
python -c "from src.utils.config import Config; print(Config.get_all())"

# 测试 LLM 连接
python scripts/test_llm_connection.py
```

##安全建议

1. **生产环境**务必修改 `SECRET_KEY`
2. 不要将 `.env` 文件提交到版本控制系统
3. 使用 `.env.example` 作为配置模板
4. 定期轮换 API Keys
5. 生产环境使用 PostgreSQL 等生产级数据库
