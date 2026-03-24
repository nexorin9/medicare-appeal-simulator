# 云服务部署指南 - 医保申诉模拟器

本文档介绍在主流云平台部署医保申诉模拟器的详细步骤。

---

## 目录
- [阿里云部署](#阿里云部署)
- [腾讯云部署](#腾讯云部署)
- [AWS 部署](#aws-部署)
- [Google Cloud Platform](#google-cloud-platform)
- [Azure 部署](#azure-部署)
- [Serverless 部署](#serverless-部署)

---

## 阿里云部署

### 方案一：ECS 部署（推荐）

#### 1. 创建 ECS 实例

**实例配置：**
- 镜像：Ubuntu 20.04 64位
- 规格：2核4GB（s6-c1m2.large）或更高
- 系统盘：40GB SSD
- 带宽：5Mbps
- 安全组：
  - 入站：80 (HTTP), 443 (HTTPS), 5000 (App)

**SSH 登录：**
```bash
ssh -i your-key.pem ubuntu@your-server-ip
```

#### 2. 安装基础软件

```bash
# 更新系统
sudo apt update && sudo apt upgrade -y

# 安装 Python 和依赖
sudo apt install -y python3 python3-venv python3-pip nginx git

# 安装 Docker（可选）
sudo apt install -y docker.io
sudo systemctl enable docker
sudo systemctl start docker
```

#### 3. 部署应用

**方法 A：使用 Docker（推荐）**
```bash
# 创建项目目录
mkdir -p /opt/medicare-appeal-simulator
cd /opt/medicare-appeal-simulator

# 复制项目文件到服务器
# 可以通过阿里云 OSS、Git 或 FTP 上传

# 构建并运行 Docker 容器
sudo docker-compose up -d

# 查看日志
sudo docker-compose logs -f
```

**方法 B：直接部署**
```bash
# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件

# 使用 Gunicorn 启动
gunicorn --bind 127.0.0.1:5000 --workers 4 --daemon
```

#### 4. 配置 Nginx

```bash
sudo nano /etc/nginx/sites-available/medicare-simulator
```

**Nginx 配置（HTTP）：**
```nginx
server {
    listen 80;
    server_name your-domain.com www.your-domain.com;

    # 上传文件大小限制
    client_max_body_size 10M;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # WebSocket 支持（如需要）
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    location /api/ {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # 日志
    access_log /var/log/nginx/medicare-access.log;
    error_log /var/log/nginx/medicare-error.log;
}
```

**启用配置：**
```bash
sudo ln -s /etc/nginx/sites-available/medicare-simulator /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
sudo systemctl enable nginx
```

#### 5. 配置防火墙

```bash
# 开放 HTTP 和 HTTPS
sudo ufw allow 'Nginx Full'
sudo ufw allow OpenSSH
sudo ufw enable
```

#### 6. 获取 SSL 证书（推荐）

```bash
# 安装Certbot
sudo apt install -y certbot python3-certbot-nginx

# 获取证书
sudo certbot --nginx -d your-domain.com -d www.your-domain.com

# 自动续期
sudo certbot renew --dry-run
```

**Nginx 配置（HTTPS）：**
```nginx
server {
    listen 80;
    server_name your-domain.com www.your-domain.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com www.your-domain.com;

    # SSL 证书
    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;

    # SSL 配置
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;

    # ... 其他配置同上
}
```

---

### 方案二：容器服务 ACK 部署

#### 1. 推送镜像到 ACR

```bash
# 登录 ACR
docker login --username=your-registry@test.registry.cn-hangzhou.aliyuncs.com

# 打标签
docker build -t medicare-appeal-simulator:latest .
docker tag medicare-appeal-simulator:latest test.registry.cn-hangzhou.aliyuncs.com/medicare/medicare-appeal-simulator:latest

# 推送
docker push test.registry.cn-hangzhou.aliyuncs.com/medicare/medicare-appeal-simulator:latest
```

#### 2. 在 ACK 中创建应用

1. 进入容器服务 ACK 控制台
2. 创建集群或使用现有集群
3. 创建应用：
   - 应用名称：medicare-appeal-simulator
   - 镜像：test.registry.cn-hangzhou.aliyuncs.com/medicare/medicare-appeal-simulator:latest
   - 副本数：2
   - CPU：0.5 核，内存：1GB
   - 端口：5000
4. 配置环境变量
5. 配置持久化存储（可选）

#### 3. 配置负载均衡

- 创建 sls-ack-ingress-lb
- 配置域名映射
- 绑定 SSL 证书

---

### 方案三：ECS + FFMPEG 快速部署

使用阿里云市场镜像：
1. 选择「Docker 容器主机」镜像
2. 自动安装 Docker 和 Docker Compose
3. 直接部署 docker-compose.yml

---

## 腾讯云部署

### 方案一：CVM 部署

#### 1. 创建 CVM 实例

**实例配置：**
- 镜像：Ubuntu 20.04 LTS
- 规格：S3.SMALL1（1核2GB）或 S3.MEDIUM1（2核4GB）
- 系统盘：50GB SSD
- 公网带宽：按带宽计费，5Mbps
- 安全组：
  - 入站：80 (HTTP), 443 (HTTPS), 22 (SSH)

#### 2. 部署步骤

```bash
# SSH 登录
ssh ubuntu@your-cvm-ip

# 更新系统
sudo apt update && sudo apt upgrade -y

# 安装依赖
sudo apt install -y python3 python3-venv python3-pip nginx docker.io

# 部署应用
mkdir -p /opt/medicare-appeal-simulator
cd /opt/medicare-appeal-simulator

# 上传项目文件
# ...（通过 COS、Git 或 FTP）

# 使用 Docker Compose
sudo docker-compose up -d
```

#### 3. 配置解析

1. 在腾讯云 DNSPod 配置域名解析
2. 在 CVM 公网 IP 处绑定 EIP（如需要）

#### 4. 配置 SSL

```bash
# 安装 Certbot
sudo apt install -y certbot python3-certbot-nginx

# 获取证书
sudo certbot --nginx -d your-domain.com
```

---

### 方案二：Serverless Cloud Function 部署

#### 1. 使用 Serverless Framework

```bash
# 安装 Serverless Framework
npm install -g serverless

# 配置腾讯云密钥
serverless config --app your-app-id --org your-org --token your-token
```

#### 2. 配置 serverless.yml

```yaml
component: scf
name: medicare-appeal-simulator
stage: prod
org: your-org
app: medicare-simulator
region: ap-guangzhou

inputs:
  name: medicare-appeal-simulator
  namespace: medicare-ns
  runtime: Python3.9
  handler: index.handler
  memorySize: 512
  timeout: 30
  environment:
    variables:
      FLASK_ENV: production
      LOG_LEVEL: INFO
  triggers:
    - apigateway:
        parameters:
          serviceId: service-xxx
          environment: release
          endpoints:
            - path: /api/analyze
              method: POST
            - path: /api/generate
              method: POST
            - path: /api/debate
              method: POST
```

#### 3. 部署

```bash
serverless deploy
```

---

## AWS 部署

### 方案一：EC2 部署

#### 1. 启动 EC2 实例

**实例配置：**
- AMI: Amazon Linux 2
- 实例类型: t3.medium (2核4GB)
- 存储: 20GB gp2
- 安全组:
  - SSH: 22
  - HTTP: 80
  - HTTPS: 443
  - 自定义: 5000

#### 2. 部署步骤

```bash
# SSH 登录
ssh -i your-key.pem ec2-user@your-ec2-public-dns

# 更新系统
sudo yum update -y

# 安装 Docker
sudo amazon-linux-extras install docker
sudo systemctl start docker
sudo systemctl enable docker

# 添加用户到 docker 组
sudo usermod -aG docker ec2-user

# 部署应用
mkdir -p /opt/medicare-appeal-simulator
cd /opt/medicare-appeal-simulator

# 上传项目文件
# ...（通过 S3、Git 或 SCP）

# 使用 Docker Compose
sudo docker-compose up -d
```

#### 3. 配置 Elastic Load Balancer

1. 创建 Application Load Balancer
2. 配置监听器：HTTP 80 -> 5000
3. 配置 HTTPS（通过 ACM 获取证书）
4. 注册目标组：EC2 实例

---

### 方案二：ECS 部署

#### 1. 创建 ECS 集群

```bash
# 使用 AWS CLI
aws ecs create-cluster --cluster-name medicare-cluster
```

#### 2. 创建任务定义

```json
{
    "family": "medicare-appeal-simulator",
    "networkMode": "awsvpc",
    "containerDefinitions": [
        {
            "name": "medicare-app",
            "image": "your-account.dkr.ecr.region.amazonaws.com/medicare-appeal-simulator:latest",
            "cpu": 256,
            "memory": 512,
            "essential": true,
            "portMappings": [
                {
                    "containerPort": 5000,
                    "hostPort": 5000,
                    "protocol": "tcp"
                }
            ],
            "environment": [
                {"name": "FLASK_ENV", "value": "production"},
                {"name": "LOG_LEVEL", "value": "INFO"}
            ]
        }
    ],
    "requiresCompatibilities": ["FARGATE"],
    "cpu": "256",
    "memory": "512"
}
```

#### 3. 创建服务

```bash
aws ecs create-service \
    --cluster medicare-cluster \
    --service-name medicare-service \
    --task-definition medicare-appeal-simulator:1 \
    --desired-count 2 \
    --launch-type FARGATE \
    --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx,subnet-yyy],securityGroups=[sg-xxx],assignPublicIp=ENABLED}"
```

---

### 方案三：AWS Lambda + API Gateway（Serverless）

#### 1. 使用 Serverless Framework

```yaml
service: medicare-appeal-simulator
frameworkVersion: '3'

provider:
  name: aws
  runtime: python3.9
  region: ap-southeast-1
  memorySize: 512
  timeout: 30

functions:
  app:
    handler: handler.app
    events:
      - httpApi:
          path: /{proxy+}
          method: ANY
```

#### 2. Handler 示例

```python
import json
from webapp.app import create_app

app = create_app()

def handler(event, context):
    """AWS Lambda 处理器"""
    return {
        'statusCode': 200,
        'headers': {'Content-Type': 'application/json'},
        'body': json.dumps({'message': 'Medicare Appeal Simulator is running'})
    }
```

---

## Google Cloud Platform

###方案一：Compute Engine 部署

#### 1. 创建实例

```bash
gcloud compute instances create medicare-app \
    --zone=us-central1-a \
    --machine-type=e2-medium \
    --image-family=ubuntu-2004-lts \
    --image-project=ubuntu-os-cloud \
    --tags=http-server,https-server
```

#### 2. 部署

```bash
gcloud compute ssh medicare-app --zone=us-central1-a

# 安装 Docker
sudo apt install docker.io
sudo docker-compose up -d
```

---

## Azure 部署

### 方案一：Azure VM 部署

#### 1. 创建 VM

```bash
az vm create \
    --resource-group medicare-rg \
    --name medicare-vm \
    --image Ubuntu2004 \
    --size Standard_B2s \
    --admin-username azureuser \
    --generate-ssh-keys
```

#### 2. 部署

```bash
az vm open-port --resource-group medicare-rg --name medicare-vm --port 80,443

# SSH 并部署
ssh azureuser@your-vm-ip
```

---

## Serverless 部署

### 方案一：Vercel Serverless

适用于 Web 前端部分：

1. 连接 GitHub 仓库
2. 配置环境变量
3. 部署

### 方案二：Cloudflare Workers

适用于 API 网关层：

```javascript
// worker.js
export default {
    async fetch(request, env) {
        // 转发请求到后端
        const url = new URL(request.url);
        url.hostname = 'your-backend-domain.com';

        return fetch(new Request(url, request));
    }
};
```

---

## 云平台配置模板

### 阿里云环境变量模板

```bash
# 环境变量（/opt/medicare-appeal-simulator/.env）
FLASK_ENV=production
DATABASE_URL=postgresql://username:password@rm-xxxxx.pgsql.rds.aliyuncs.com:5432/medicare
OPENAI_API_KEY=sk-xxxxx
OPENAI_API_BASE=https://api.openai.com/v1
OPENAI_MODEL=gpt-4
UPLOAD_FOLDER=/app/data/upload
OUTPUT_FOLDER=/app/data/output
MAX_CONTENT_LENGTH=10485760
LOG_LEVEL=INFO
CACHE_DIR=/app/data/cache
CACHE_EXPIRY=3600
```

### 腾讯云环境变量模板

```bash
FLASK_ENV=production
DATABASE_URL=postgresql://username:password@postgres-xxxx.tencentdb.com:5432/medicare
OPENAI_API_KEY=sk-xxxxx
ANTHROPIC_API_KEY=sk-xxxxx
UPLOAD_FOLDER=/app/data/upload
LOG_LEVEL=INFO
```

---

## 监控与告警

### 阿里云监控
1. CloudMonitor 配置
2. 自定义监控项
3. 告警规则

### 腾讯云监控
1. 云监控配置
2. 自定义监控告警

### AWS CloudWatch
1. 创建自定义指标
2. 设置告警规则

---

## 成本优化建议

1. **使用抢占式实例**（阿里云抢占式、AWS Spot Instance）
2. **配置自动扩缩容**
3. **使用 CDN 缓存静态资源**
4. **选择合适的安全组规则**
5. **定期清理日志和临时文件**

---

## 故障排查

### 云平台常见问题

#### 1. 端口无法访问
- 检查安全组规则
- 检查防火墙设置
- 检查 Nginx 配置

#### 2. 应用无法启动
- 查看应用日志
- 检查环境变量
- 检查依赖是否完整

#### 3. 数据库连接失败
- 检查 RDS 白名单
- 检查网络配置
- 检查账号权限

---

## 备份与恢复

### 阿里云 OSS 备份
```bash
# 备份数据到 OSS
ossutil cp -r data/ oss://your-bucket/backup/
```

### 腾讯云 COS 备份
```bash
# 使用 coscmd
coscmd config -b your-bucket -r ap-guangzhou
coscmd upload -r data/ /backup/
```

---

## 最佳实践

1. **使用私有网络**（VPC）隔离服务
2. **启用高可用**（多可用区部署）
3. **配置自动备份**（数据库、配置文件）
4. **使用负载均衡**（SLB/ALB/GCLB）
5. **启用日志服务**（SLS/CLS/CloudWatch）
6. **配置监控告警**
7. **定期安全扫描**
