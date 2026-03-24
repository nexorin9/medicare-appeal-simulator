# 环境变量说明 - 医保申诉模拟器

本文档详细说明医保申诉模拟器的所有环境变量配置项。

---

## 目录
- [LLM API 配置](#llm-api-配置)
- [数据库配置](#数据库配置)
- [Web 应用配置](#web-应用配置)
- [文件存储配置](#文件存储配置)
- [日志配置](#日志配置)
- [缓存配置](#缓存配置)
- [辩论模拟配置](#辩论模拟配置)
- [安全配置](#安全配置)
- [性能配置](#性能配置)

---

## LLM API 配置

### OpenAI 配置

| 变量名 | 默认值 | 必填 | 说明 |
|--------|--------|------|------|
| `OPENAI_API_KEY` | - | **是** | OpenAI API 密钥 |
| `OPENAI_API_BASE` | `https://api.openai.com/v1` | 否 | OpenAI API 基础 URL |
| `OPENAI_MODEL` | `gpt-4` | 否 | OpenAI 模型名称 |

**可用模型：**
- `gpt-4` - GPT-4（推荐用于复杂分析）
- `gpt-4-turbo` - GPT-4 Turbo（ faster）
- `gpt-3.5-turbo` - GPT-3.5 Turbo（经济型）
- `gpt-3.5-turbo-16k` - GPT-3.5 16K context（长文本）

**使用示例：**
```bash
# 基础配置
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx

# 使用阿里云通义千问（兼容 OpenAI API）
OPENAI_API_BASE=https://dashscope-intl.aliyuncs.com/api/v1/services/aigc/text-generation/generation
OPENAI_MODEL=qwen-plus
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx
```

### Anthropic (Claude) 配置

| 变量名 | 默认值 | 必填 | 说明 |
|--------|--------|------|------|
| `ANTHROPIC_API_KEY` | - | 是 | Anthropic API 密钥 |
| `ANTHROPIC_API_BASE` | `https://api.anthropic.com` | 否 | Anthropic API 基础 URL |
| `ANTHROPIC_VERSION` | `2023-06-01` | 否 | Anthropic API 版本 |
| `ANTHROPIC_MODEL` | `claude-3-opus-20240229` | 否 | Anthropic 模型名称 |

**可用模型：**
- `claude-3-opus-20240229` - Claude 3 Opus（最强大）
- `claude-3-sonnet-20240229` - Claude 3 Sonnet（平衡）
- `claude-2.1` - Claude 2.1（稳定）
- `claude-instant-1.2` - Claude Instant（经济型）

### Ollama 本地模型配置

| 变量名 | 默认值 | 必填 | 说明 |
|--------|--------|------|------|
| `OLLAMA_API_BASE` | `http://localhost:11434` | 否 | Ollama API 地址 |
| `OLLAMA_MODEL` | `llama3` | 否 | Ollama 模型名称 |
| `OLLAMA_TEMPERATURE` | `0.7` | 否 | 模型温度参数 |

**可用本地模型：**
- `llama3` - Llama 3（8B/70B）
- `mistral` - Mistral（7B）
- `codellama` - CodeLlama（代码生成）
- `yi` - Yi（多语言）

**使用本地模型：**
```bash
# 复制 .env.example 到 .env
cp .env.example .env

# 编辑 .env
OLLAMA_API_BASE=http://localhost:11434
OLLAMA_MODEL=llama3

# 或使用阿里云通义千问本地部署
OLLAMA_API_BASE=http://your-server:11434
OLLAMA_MODEL=qwen:7b-chat
```

---

## 数据库配置

### SQLite（开发环境）

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `DATABASE_URL` | `sqlite:///data/app.db` | SQLite 数据库路径 |

**特点：**
- 无需额外配置
- 适合开发和小规模使用
- 数据文件存储在 `data/app.db`

### PostgreSQL（生产环境）

| 变量名 | 默认值 | 必填 | 说明 |
|--------|--------|------|------|
| `DATABASE_URL` | - | **是** | PostgreSQL 连接字符串 |
| `DATABASE_POOL_SIZE` | `5` | 否 | 连接池大小 |
| `DATABASE_POOL_TIMEOUT` | `30` | 否 | 连接池超时（秒） |
| `DATABASE_ECHO` | `False` | 否 | 是否显示 SQL 语句 |

**连接字符串格式：**
```bash
# 基础格式
DATABASE_URL=postgresql://username:password@host:port/database

# 阿里云 RDS
DATABASE_URL=postgresql://username:password@rm-xxxxx.pgsql.rds.aliyuncs.com:5432/medicare

# 腾讯云 CDB
DATABASE_URL=postgresql://username:password@postgres-xxxx.tencentdb.com:5432/medicare

# AWS RDS
DATABASE_URL=postgresql://username:password@database-1.xxxxx.us-east-1.rds.amazonaws.com:5432/medicare

# 启用 SSL
DATABASE_URL=postgresql://username:password@host:5432/database?sslmode=require
```

### Redis（可选，用于缓存）

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `REDIS_URL` | - | Redis 连接字符串 |

**连接格式：**
```bash
# 本地 Redis
REDIS_URL=redis://localhost:6379/0

# 阿里云 Redis
REDIS_URL=redis://default:password@rds-xxxx.redis.rds.aliyuncs.com:6379/0

# 腾讯云 Redis
REDIS_URL=redis://default:password@crs-xxxx.tencentcloudcache.com:6379/0
```

---

## Web 应用配置

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `FLASK_APP` | `webapp.app` | Flask 应用模块 |
| `FLASK_ENV` | `development` | 运行环境（development/production） |
| `FLASK_DEBUG` | `False` | 是否启用调试模式 |
| `SECRET_KEY` | `dev-secret-key-change-in-production` | Flask 密钥（生产环境必须修改） |

**运行模式配置：**

```bash
# 开发模式（热重载）
FLASK_ENV=development
FLASK_DEBUG=True

# 生产模式
FLASK_ENV=production
FLASK_DEBUG=False
```

---

## 文件存储配置

| 变量名 | 默认值 | 必填 | 说明 |
|--------|--------|------|------|
| `UPLOAD_FOLDER` | `data/upload` | 否 | 上传文件存储目录 |
| `OUTPUT_FOLDER` | `data/output` | 否 | 输出文件存储目录 |
| `MAX_CONTENT_LENGTH` | `10485760` | 否 | 最大上传大小（字节，默认 10MB） |

**配置示例：**

```bash
# 默认配置（本地存储）
UPLOAD_FOLDER=/app/data/upload
OUTPUT_FOLDER=/app/data/output
MAX_CONTENT_LENGTH=10485760

# 阿里云 OSS（需要额外集成）
# 见 docs/cloud_deployment.md

# 腾讯云 COS（需要额外集成）
# 见 docs/cloud_deployment.md
```

**目录说明：**
- `data/upload/` - 用户上传的拒付通知文件
- `data/output/` - 生成的申诉策略、辩论记录等输出文件
- `data/mock_data/` - 示例数据（不应删除）
- `data/policy_rules/` - 医保规则文件（不应删除）

---

## 日志配置

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `LOG_LEVEL` | `INFO` | 日志级别（DEBUG/INFO/WARNING/ERROR/CRITICAL） |
| `LOG_FILE` | `logs/app.log` | 主日志文件路径 |
| `LOG_MAX_MB` | `10` | 单个日志文件最大大小（MB） |
| `LOG_BACKUP_COUNT` | `5` | 日志轮转保留文件数 |
| `LOGS_DIR` | `logs` | 日志目录 |

**日志级别说明：**
```
DEBUG    - 详细调试信息（开发使用）
INFO     - 一般信息（生产推荐）
WARNING  - 警告信息
ERROR    - 错误信息
CRITICAL - 严重错误
```

**日志文件：**
- `logs/app.log` - 主应用日志
- `logs/webapp.log` - Web 应用日志
- `logs/api.log` - API 日志
- `logs/llm_calls.log` - LLM 调用日志
- `logs/analyzer.log` - 分析器日志
- `logs/appeal_simulator.log` - 统一日志

**配置示例：**

```bash
# 开发模式（详细日志）
LOG_LEVEL=DEBUG
LOG_MAX_MB=10
LOG_BACKUP_COUNT=3

# 生产模式
LOG_LEVEL=INFO
LOG_MAX_MB=50
LOG_BACKUP_COUNT=10
```

---

## 缓存配置

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `CACHE_DIR` | `data/cache` | 缓存目录 |
| `CACHE_EXPIRY` | `3600` | 缓存过期时间（秒） |
| `ENABLE_CACHE` | `True` | 是否启用缓存 |

**缓存内容：**
- LLM API 调用结果
- 分析结果
- 历史案例检索结果
- 数据库查询结果

**配置示例：**

```bash
# 默认缓存配置
CACHE_DIR=/app/data/cache
CACHE_EXPIRY=3600
ENABLE_CACHE=True

# 禁用缓存（调试用）
ENABLE_CACHE=False

# 延长缓存时间（减少 API 调用）
CACHE_EXPIRY=86400
```

---

## 辩论模拟配置

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `DEBATE_SYSTEM_PROMPT` | `你是一个经验丰富的医保审核员，负责审查医保申诉。` | 系统提示词 |
| `DEBATE_TEMPERATURE` | `0.7` | LLM 温度参数 |
| `DEBATE_MAX_ROUNDS` | `5` | 最大对话轮数 |
| `DEBATE_MODEL` | `OPENAI_MODEL` | 辩论使用的模型 |

**辩论配置说明：**

- `DEBATE_TEMPERATURE` 越高，AI 越有创造性；越低，越确定性
- `DEBATE_MAX_ROUNDS` 决定一次辩论的轮次数量

**配置示例：**

```bash
# 标准辩论模式
DEBATE_TEMPERATURE=0.7
DEBATE_MAX_ROUNDS=5

# 控制性辩论（更确定性）
DEBATE_TEMPERATURE=0.3
DEBATE_MAX_ROUNDS=3

# 创造性辩论（更自由）
DEBATE_TEMPERATURE=0.9
DEBATE_MAX_ROUNDS=7
```

---

## 安全配置

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `SECRET_KEY` | `dev-secret-key-change-in-production` | Flask 密钥 |
| `SESSION_COOKIE_SECURE` | `True` | 是否启用安全 Cookie |
| `SESSION_COOKIE_HTTPONLY` | `True` | 是否启用 HTTP Only Cookie |
| `WTF_CSRF_ENABLED` | `True` | 是否启用 CSRF 保护 |
| `RATELIMIT_ENABLED` | `True` | 是否启用速率限制 |

**生成 SECRET_KEY：**

```bash
# Python 生成
python -c "import secrets; print(secrets.token_urlsafe(32))"

# 或使用openssl
openssl rand -base64 32
```

**安全配置示例：**

```bash
# 生产环境安全配置
SECRET_KEY=your-secure-random-key-here
SESSION_COOKIE_SECURE=True
SESSION_COOKIE_HTTPONLY=True
WTF_CSRF_ENABLED=True
RATELIMIT_ENABLED=True
```

---

## 性能配置

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `WORKERS` | `4` | Gunicorn 工作进程数 |
| `THREADS` | `2` | Gunicorn 线程数 |
| `TIMEOUT` | `120` | 请求超时时间（秒） |
| `PRELOAD_APP` | `False` | 是否预加载应用 |

**Gunicorn 配置：**

```bash
# 运行时参数
gunicorn \
    --bind 0.0.0.0:5000 \
    --workers ${WORKERS:-4} \
    --threads ${THREADS:-2} \
    --timeout ${TIMEOUT:-120} \
    webapp.app:app
```

**性能调优建议：**

```bash
# 小型部署（1-2核 CPU）
WORKERS=2
THREADS=1
TIMEOUT=60

# 中型部署（2-4核 CPU）
WORKERS=4
THREADS=2
TIMEOUT=120

# 大型部署（4核+ CPU）
WORKERS=8
THREADS=2
TIMEOUT=300
```

---

## 版本信息

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `VERSION` | 读取 `version.py` | 应用版本号 |
| `BUILD_TIMESTAMP` | 自动填充 | 构建时间戳 |

---

## 完整环境变量示例

### 开发环境 (.env.dev)

```bash
# 基本配置
FLASK_ENV=development
FLASK_DEBUG=True
LOG_LEVEL=DEBUG

# LLM API（使用本地 Ollama）
OLLAMA_API_BASE=http://localhost:11434
OLLAMA_MODEL=llama3

# 数据库（SQLite）
DATABASE_URL=sqlite:///data/app.db

# 文件存储
UPLOAD_FOLDER=data/upload
OUTPUT_FOLDER=data/output

# 缓存
CACHE_DIR=data/cache
CACHE_EXPIRY=60

# 辩论配置
DEBATE_TEMPERATURE=0.7
DEBATE_MAX_ROUNDS=5
```

### 生产环境 (.env.prod)

```bash
# 基本配置
FLASK_ENV=production
FLASK_DEBUG=False
LOG_LEVEL=INFO

# LLM API（使用 OpenAI）
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx
OPENAI_MODEL=gpt-4

# 数据库（PostgreSQL）
DATABASE_URL=postgresql://user:password@host:5432/medicare
DATABASE_POOL_SIZE=10
DATABASE_POOL_TIMEOUT=30

# 文件存储
UPLOAD_FOLDER=/app/data/upload
OUTPUT_FOLDER=/app/data/output
MAX_CONTENT_LENGTH=10485760

# 缓存
CACHE_DIR=/app/data/cache
CACHE_EXPIRY=3600
ENABLE_CACHE=True

# 安全配置
SECRET_KEY=your-secure-random-key-here
SESSION_COOKIE_SECURE=True
SESSION_COOKIE_HTTPONLY=True

# 辩论配置
DEBATE_TEMPERATURE=0.7
DEBATE_MAX_ROUNDS=5

# 性能配置
WORKERS=4
THREADS=2
TIMEOUT=120
```

---

## 环境变量设置方法

### Linux/Mac

```bash
# 临时设置（当前会话）
export OPENAI_API_KEY=sk-xxx

# 永久设置（添加到 ~/.bashrc 或 ~/.zshrc）
echo 'export OPENAI_API_KEY=sk-xxx' >> ~/.bashrc
source ~/.bashrc

# 使用环境变量文件
source .env
```

### Windows (PowerShell)

```powershell
# 临时设置（当前会话）
$env:OPENAI_API_KEY="sk-xxx"

# 永久设置（系统环境变量）
[Environment]::SetEnvironmentVariable("OPENAI_API_KEY", "sk-xxx", "User")
```

### Docker

```yaml
# docker-compose.yml
environment:
  - OPENAI_API_KEY=sk-xxx
  - DATABASE_URL=postgresql://...
```

---

## 故障排查

### 1. API Key 未设置

**错误信息：**
```
Missing required configuration: OPENAI_API_KEY
```

**解决方法：**
```bash
# 检查环境变量
echo $OPENAI_API_KEY

# 设置环境变量
export OPENAI_API_KEY=sk-xxx
```

### 2. 数据库连接失败

**错误信息：**
```
Could not connect to database
```

**解决方法：**
```bash
# 检查 DATABASE_URL
grep DATABASE_URL .env

# 测试数据库连接
python -c "import psycopg2; psycopg2.connect('your-connection-string')"
```

### 3. 权限问题

**错误信息：**
```
Permission denied: logs/app.log
```

**解决方法：**
```bash
# 创建并设置权限
mkdir -p logs data/upload data/output
chmod -R 755 logs data
```

---

## 安全最佳实践

1. **不要提交 .env 文件到 Git**
   ```bash
   # .gitignore 已包含 .env
   echo ".env" >> .gitignore
   ```

2. **使用环境变量文件而非硬编码**
   ```bash
   # 创建 .env.example（不含敏感信息）
   cp .env.example .env
   ```

3. **生产环境使用强 SECRET_KEY**
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

4. **限制环境变量访问**
   ```bash
   chmod 600 .env
   ```

5. **使用角色/权限分离**
   - 数据库用户仅授予必要权限
   - API Key 使用最小权限原则
