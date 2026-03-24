# 部署指南 - 医保申诉模拟器

本文档介绍医保申诉模拟器的部署方法，包括本地开发环境、生产服务器和云服务部署。

## 目录
- [快速部署](#快速部署)
- [本地开发部署](#本地开发部署)
- [生产环境部署](#生产环境部署)
- [Docker 部署](#docker-部署)
- [云服务部署](#云服务部署)
- [常见问题](#常见问题)

---

## 快速部署

### Windows 系统
```powershell
# 克隆或复制项目到本地
cd C:\path\to\medicare-appeal-simulator

# 创建虚拟环境
python -m venv venv
.\venv\Scripts\Activate.ps1

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
copy .env.example .env
# 编辑 .env 文件，填写 API Key

# 启动 Web 服务
python -m webapp.app

# 访问 http://localhost:5000
```

### Linux/Mac 系统
```bash
# 克隆或复制项目到本地
cd /path/to/medicare-appeal-simulator

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填写 API Key

# 启动 Web 服务
python -m webapp.app

# 访问 http://localhost:5000
```

---

## 本地开发部署

### 环境要求
- Python 3.9 - 3.11
- pip 21.0 或更高
- 1GB 可用内存
- 100MB 可用磁盘空间

### 详细步骤

#### 1. 创建项目结构
```bash
medicare-appeal-simulator/
├── src/              # 源代码
├── webapp/           # Web 应用
├── data/             # 数据文件
│   ├── mock_data/    # 示例数据
│   └── policy_rules/ # 规则文件
├── docs/             # 文档
├── tests/            # 测试文件
├── logs/             # 日志（自动创建）
├── dotenv            # 环境变量文件
├── requirements.txt  # 依赖列表
└── .env.example      # 环境变量示例
```

#### 2. 创建虚拟环境
```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

#### 3. 安装依赖
```bash
pip install -r requirements.txt
```

#### 4. 配置环境变量
```bash
cp .env.example .env
# 编辑 .env 文件
```

关键配置项说明：
- `OPENAI_API_KEY`: OpenAI API 密钥（推荐）
- `ANTHROPIC_API_KEY`: Anthropic API 密钥（Claude）
- `DATABASE_URL`: 数据库连接字符串
- `FLASK_ENV`: 运行环境（development/production）

#### 5. 运行应用
```bash
# 开发模式（带热重载）
python -m webapp.app

# 指定主机和端口
python -m webapp.app --host 0.0.0.0 --port 8080
```

#### 6. 验证部署
打开浏览器访问 `http://localhost:5000`，如果看到首页则部署成功。

### 本地开发提示
- 使用 `FLASK_ENV=development` 启用调试模式
- 日志文件位于 `logs/` 目录
- 上传文件临时存储在 `data/upload/`
- 输出文件保存在 `data/output/`

---

## 生产环境部署

### 环境要求
- Python 3.9 - 3.11
- 4GB+ 内存
- 10GB+ 可用磁盘空间
- 稳定的网络连接

### 部署方式

#### 方式一：直接部署（单机版）
```bash
# 创建生产环境目录
mkdir -p /opt/medicare-appeal-simulator
cd /opt/medicare-appeal-simulator

# 复制项目文件
cp -r /path/to/source/* ./

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt --no-cache-dir

# 配置环境变量
cp .env.example .env
# 编辑 .env，设置 FLASK_ENV=production

# 创建必要的目录
mkdir -p logs data/upload data/output

# 使用 Gunicorn 启动
gunicorn --bind 0.0.0.0:5000 --workers 4 --threads 2 webapp.app:app
```

#### 方式二：systemd 服务部署
```bash
# 创建 systemd 服务文件
sudo nano /etc/systemd/system/medicare-simulator.service
```

服务文件内容：
```ini
[Unit]
Description=Medicare Appeal Simulator
After=network.target

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=/opt/medicare-appeal-simulator
ExecStart=/opt/medicare-appeal-simulator/venv/bin/python -m webapp.app
EnvironmentFile=/opt/medicare-appeal-simulator/.env
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

启用并启动服务：
```bash
sudo systemctl enable medicare-simulator
sudo systemctl start medicare-simulator
sudo systemctl status medicare-simulator
```

#### 方式三： Supervisor 部署
```bash
# 安装 Supervisor
sudo apt-get install supervisor

# 创建配置文件
sudo nano /etc/supervisor/conf.d/medicare-simulator.conf
```

配置文件内容：
```ini
[program:medicare-simulator]
command=/opt/medicare-appeal-simulator/venv/bin/python -m webapp.app
directory=/opt/medicare-appeal-simulator
user=www-data
autostart=true
autorestart=true
stdout_logfile=/opt/medicare-appeal-simulator/logs/supervisor.log
stderr_logfile=/opt/medicare-appeal-simulator/logs/supervisor_error.log
environment=FLASK_ENV="production"
```

---

## Docker 部署

### Dockerfile
项目根目录包含 `Dockerfile`：
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目文件
COPY . .

# 创建数据目录
RUN mkdir -p /app/logs /app/data/upload /app/data/output

# 暴露端口
EXPOSE 5000

# 设置环境变量
ENV FLASK_ENV=production
ENV PYTHONUNBUFFERED=1

# 启动命令
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "webapp.app:app"]
```

### docker-compose.yml
项目根目录包含 `docker-compose.yml`：
```yaml
version: '3.8'

services:
  app:
    build: .
    ports:
      - "5000:5000"
    volumes:
      - ./logs:/app/logs
      - ./data/upload:/app/data/upload
      - ./data/output:/app/data/output
    environment:
      - FLASK_ENV=production
      - DATABASE_URL=sqlite:///data/app.db
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:5000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
```

### Docker 使用指南

#### 构建镜像
```bash
# 构建镜像
docker build -t medicare-appeal-simulator:latest .

# 构建并标记版本
docker build -t medicare-appeal-simulator:v1.0.0 .
```

#### 运行容器
```bash
# 简单运行
docker run -p 5000:5000 --name medicare-sim medicare-appeal-simulator:latest

# 使用 docker-compose 运行
docker-compose up -d

# 附带 volume 挂载
docker run -p 5000:5000 \
  -v ./logs:/app/logs \
  -v ./data:/app/data \
  --name medicare-sim \
  medicare-appeal-simulator:latest
```

#### 管理容器
```bash
# 查看运行状态
docker ps

# 查看日志
docker logs -f medicare-sim

# 停止容器
docker stop medicare-sim

# 启动容器
docker start medicare-sim

# 重启容器
docker restart medicare-sim

# 删除容器
docker rm medicare-sim
```

---

## 云服务部署

### 阿里云部署

#### 方式一：ECS 部署
1. **创建 ECS 实例**
   - 镜像：Ubuntu 20.04 或 CentOS 7
   - 规格：至少 2核4GB
   - 安全组：开放 5000 端口

2. **部署应用**
```bash
# SSH 登录 ECS
ssh -i your-key.pem ubuntu@your-server-ip

# 更新系统
sudo apt update && sudo apt upgrade -y

# 安装 Python 和依赖
sudo apt install -y python3 python3-venv python3-pip nginx

# 创建项目目录
mkdir -p /opt/medicare-appeal-simulator
cd /opt/medicare-appeal-simulator

# 部署代码（通过阿里云 OSS 或 Git）
# ...代码部署过程...

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env

# 使用 Gunicorn 启动
gunicorn --bind 127.0.0.1:5000 --workers 4 webapp.app:app &
```

3. **配置 Nginx 反向代理**
```bash
sudo nano /etc/nginx/sites-available/medicare-simulator
```

Nginx 配置：
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

启用配置：
```bash
sudo ln -s /etc/nginx/sites-available/medicare-simulator /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

4. **配置阿里云数据库（可选）**
```bash
# 使用阿里云 RDS PostgreSQL
DATABASE_URL=postgresql://username:password@rds-endpoint:5432/medicare_db
```

#### 方式二：容器服务 ACK 部署
1. 将镜像推送到阿里云容器镜像服务（ACR）
2. 在容器服务 ACK 中创建应用
3. 配置服务暴露和负载均衡

---

### 腾讯云部署

#### 方式一：CVM 部署
1. **创建 CVM 实例**
   - 镜像：Ubuntu 20.04
   - 规格：S3-small 或更高
   - 安全组：开放 5000 端口

2. **部署步骤**（同阿里云 ECS）

#### 方式二：Serverless Framework 部署
使用腾讯云 Serverless（SCF + API Gateway）：
```yaml
# serverless.yml
component: scf
name: medicare-appeal-simulator
stage: prod
 org: your-org
 app: medicare-simulator
 region: ap-guangzhou

 inputs:
   name: medicare-appeal-simulator
   runtime: Python3.9
   handler: index.handler
   memorySize: 512
   timeout: 30
   events:
     - apigateway:
         parameters:
           restApiName: medicare-api
           environment: release
```

---

### AWS 部署

#### 方式一：EC2 部署
1. 启动 EC2 实例（Amazon Linux 2）
2. 安装 Python 和依赖
3. 部署应用
4. 配置 Security Group

#### 方式二：ECS/Fargate 部署
1. 推送镜像到 ECR
2. 创建 ECS 集群
3. 创建任务定义
4. 创建服务

#### 方式三：App Runner 部署
1. 推送镜像到 ECR
2. 在 App Runner 中创建服务
3. 配置自动扩展

---

## 环境变量详细说明

### LLM API 配置
| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| OPENAI_API_KEY | - | OpenAI API 密钥（必需） |
| OPENAI_API_BASE | https://api.openai.com/v1 | OpenAI API 基础 URL |
| OPENAI_MODEL | gpt-4 | OpenAI 模型名称 |
| ANTHROPIC_API_KEY | - | Anthropic API 密钥（可选） |
| ANTHROPIC_MODEL | claude-3-opus-20240229 | Anthropic 模型名称 |
| OLLAMA_API_BASE | http://localhost:11434 | Ollama API 地址 |
| OLLAMA_MODEL | llama3 | Ollama 模型名称 |

### 数据库配置
| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| DATABASE_URL | sqlite:///data/app.db | 数据库连接字符串 |
| DATABASE_POOL_SIZE | 5 | 数据库连接池大小 |
| DATABASE_POOL_TIMEOUT | 30 | 连接池超时秒数 |

### Web 应用配置
| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| FLASK_APP | webapp.app | Flask 应用模块 |
| FLASK_ENV | development | 运行环境 |
| FLASK_DEBUG | False | 是否启用调试 |
| SECRET_KEY | dev-secret-... | Flask 密钥（生产环境必须修改） |
| SESSION_COOKIE_SECURE | True | 是否启用安全 Cookie |

### 文件存储配置
| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| UPLOAD_FOLDER | data/upload | 上传文件存储目录 |
| OUTPUT_FOLDER | data/output | 输出文件存储目录 |
| MAX_CONTENT_LENGTH | 10485760 | 最大上传大小（字节） |

### 日志配置
| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| LOG_LEVEL | INFO | 日志级别 |
| LOG_FILE | logs/app.log | 日志文件路径 |
| LOG_MAX_MB | 10 | 单个日志文件最大大小 |
| LOG_BACKUP_COUNT | 5 | 日志轮转保留文件数 |

### 缓存配置
| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| CACHE_DIR | data/cache | 缓存目录 |
| CACHE_EXPIRY | 3600 | 缓存过期时间（秒） |

### 辩论模拟配置
| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| DEBATE_SYSTEM_PROMPT | 你是一个经验丰富的医保审核员 | 系统提示词 |
| DEBATE_TEMPERATURE | 0.7 | LLM 温度参数 |
| DEBATE_MAX_ROUNDS | 5 | 最大对话轮数 |

---

## 监控与维护

### 查看日志
```bash
# Web 应用日志
tail -f logs/webapp.log

# API 日志
tail -f logs/api.log

# LLM 调用日志
tail -f logs/llm_calls.log

# 通用日志
tail -f logs/appeal_simulator.log
```

### 数据库备份
```bash
# SQLite 备份
cp data/app.db data/app.db.backup.$(date +%Y%m%d)

# PostgreSQL 备份
pg_dump medicare_db > backup.sql
```

### 性能优化
1. 启用 Redis 缓存
2. 使用 Gunicorn 而非 Flask 内置服务器
3. 配置静态文件服务
4. 启用 HTTPS

### 安全建议
1. 使用环境变量存储敏感信息
2. 启用 HTTPS
3. 配置 CORS 策略
4. 定期更新依赖
5. 启用日志审计

---

## 故障排查

### 常见问题

#### 1. 端口被占用
```bash
# 查看端口占用
lsof -i :5000
# 或
netstat -tunlp | grep 5000

# 更换端口
flask run --port 5001
```

#### 2. 数据库连接失败
```bash
# 检查数据库配置
grep DATABASE_URL .env

# SQLite 检查文件权限
ls -la data/
```

#### 3. LLM API 调用失败
```bash
# 检查 API Key
grep API_KEY .env

# 检查日志
tail logs/llm_calls.log
```

#### 4. 内存不足
```bash
# 查看内存使用
free -h

# 减少 Gunicorn workers
gunicorn --workers 2 ...
```

---

## 更新与升级

```bash
# 停止应用（如果有）
# 备份数据
cp -r data data.backup.$(date +%Y%m%d)

# 拉取新版本
# 或复制新版本文件

# 升级依赖
pip install -r requirements.txt --upgrade

# 迁移数据库（如有必要）
python scripts/migrate.py

# 重启应用
```

---

## 技术支持

如有问题，请检查：
1. 官方文档：docs/
2. GitHub Issues
3. 社区论坛
