# 维护指南

本文档为项目维护者提供日常维护和运维指南。

## 目录

- [日常维护](#日常维护)
- [备份策略](#备份策略)
- [监控与告警](#监控与告警)
- [问题排查](#问题排查)
- [升级流程](#升级流程)
- [备份维护](#备份维护)

---

## 日常维护

### 每日检查

```bash
# 1. 检查服务状态
curl -f http://localhost:5000/health || echo "Service down"

# 2. 查看日志是否有异常
tail -100 logs/appeal_simulator.log | grep -i error

# 3. 检查磁盘空间
df -h

# 4. 检查数据库大小
du -sh data/cases.db
```

### 每周检查

| 任务 | 说明 |
|------|------|
| 日志清理 | 删除 30 天前的日志 |
| 备份验证 | 验证备份完整性 |
| 性能监控 | 检查响应时间 |
| 清理缓存 | 删除临时文件 |

### 每月检查

| 任务 | 说明 |
|------|------|
| 全面备份 | 数据库 + 配置 |
| 安全扫描 | 漏洞扫描 |
| 性能审计 | 查询优化 |
| 文档更新 | 更新变更日志 |

---

## 备份策略

### 数据库备份

```bash
# 自动备份脚本：scripts/backup_db.sh
#!/bin/bash

BACKUP_DIR="data/backup"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/cases_${TIMESTAMP}.db"

# 创建备份
sqlite3 data/cases.db ".backup '$BACKUP_FILE'"

# 保留最近 30 天的备份
find $BACKUP_DIR -name "cases_*.db" -mtime +30 -delete
```

### 定时任务（crontab）

```bash
# 每天凌晨 2 点备份数据库
0 2 * * * /path/to/scripts/backup_db.sh

# 每周日凌晨 3 点备份完整数据
0 3 * * 0 /path/to/scripts/backup_full.sh
```

### 恢复备份

```bash
# 恢复数据库
sqlite3 data/cases.db < data/backup/cases_20240101.db

# 验证恢复
sqlite3 data/cases.db "SELECT COUNT(*) FROM appeal_cases"
```

---

## 监控与告警

### 关键指标监控

| 指标 | 告警阈值 | 说明 |
|------|----------|------|
| API 响应时间 | >5s | 可能性能问题 |
| 错误率 | >5% | 系统异常 |
| 数据库连接数 | >50 | 连接泄漏 |
| LLM 调用失败率 | >10% | API 问题 |

### 日志告警

```bash
# 检测错误 spikes
tail -1000 logs/appeal_simulator.log | \
    grep -i error | \
    wc -l | \
    xargs -I {} bash -c 'test {} -gt 10 && echo "High error rate detected"'

# LLM 调用失败告警
tail -100 logs/llm_calls.log | \
    grep -i "error" | \
    wc -l
```

### 健康检查端点

```python
# webapp/routes/api.py
@app.route('/health', methods=['GET'])
def health_check():
    """健康检查端点。"""
    try:
        # 检查数据库连接
        db_connected = check_database()

        # 检查 LLM 连接
        llm_connected = check_llm()

        if db_connected and llm_connected:
            return jsonify({
                'status': 'healthy',
                'checks': {
                    'database': 'ok',
                    'llm': 'ok'
                }
            }), 200

        return jsonify({
            'status': 'degraded',
            'checks': {
                'database': 'ok' if db_connected else 'down',
                'llm': 'ok' if llm_connected else 'down'
            }
        }), 503

    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 500
```

---

## 问题排查

### 常见问题

#### 1. 服务无法启动

**症状**：`Flask app failed to start`

**排查步骤**：
```bash
# 检查配置文件
cat .env | grep -v "^#"

# 检查依赖
pip list | grep -i flask
pip list | grep -i langchain

# 查看错误日志
tail -50 logs/appeal_simulator.log
```

**解决方案**：
- 检查 `.env` 配置
- 验证依赖版本
- 重置数据库（如必要）

#### 2. LLM 调用失败

**症状**：`LLMError: API call failed`

**排查步骤**：
```bash
# 检查 API Key
cat .env | grep API_KEY

# 测试 API 连接
python -c "from src.analyzer.llm_analyzer import LLMConnector; c = LLMConnector('openai', 'gpt-4'); print('OK')"

# 查看 LLM 日志
tail -50 logs/llm_calls.log
```

**解决方案**：
- 验证 API Key
- 检查 API 限制
- 尝试备用 API

#### 3. 数据库错误

**症状**：`SQLAlchemyError: table not found`

**排查步骤**：
```bash
# 检查数据库文件
ls -la data/cases.db

# 检查表结构
sqlite3 data/cases.db ".tables"

# 检查表是否存在
sqlite3 data/cases.db "SELECT name FROM sqlite_master WHERE type='table';"
```

**解决方案**：
```bash
# 初始化数据库
python scripts/init_db.py

# 或手动修复
sqlite3 data/cases.db < scripts/fix_schema.sql
```

#### 4. 文件解析失败

**症状**：`ParseError: Failed to parse file`

**排查步骤**：
```bash
# 检查文件格式
file data/upload/notice.pdf

# 检查文件内容
head -c 1000 data/upload/notice.pdf

# 检查解析器
python -c "from src.parser import parse_file; print(parse_file('data/upload/notice.pdf'))"
```

**解决方案**：
- 转换文件格式
- 检查文件完整性
- 更新解析器

### 日志分析

```bash
# 按日志级别统计
grep -c "\[ERROR\]" logs/appeal_simulator.log
grep -c "\[WARNING\]" logs/appeal_simulator.log

# 按模块统计
grep -o "\[analyzer\]\|\[webapp\]\|\[api\]" logs/appeal_simulator.log | sort | uniq -c

# 按小时统计
grep -o "[0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}T[0-9]\{2\}" logs/appeal_simulator.log | sort | uniq -c
```

---

## 升级流程

### 版本升级步骤

```bash
# 1. 备份当前数据
./scripts/backup_db.sh

# 2. 拉取新版本
git pull origin main

# 3. 安装依赖（如变更）
pip install -r requirements.txt

# 4. 运行数据库迁移（如必要）
python scripts/migrate.py

# 5. 重启服务
./scripts/restart.sh

# 6. 验证新版本
curl http://localhost:5000/version
./scripts/run_tests.sh
```

### 版本 Downgrade

```bash
# 停止服务
./scripts/stop.sh

# 恢复备份
cp data/backup/cases_20240101.db data/cases.db

# 回滚代码
git checkout v1.0.0

# 重启服务
./scripts/start.sh
```

### 数据库迁移

```python
# scripts/migrate.py
def migrate():
    """数据库迁移脚本。"""
    conn = sqlite3.connect('data/cases.db')
    cursor = conn.cursor()

    # 添加新字段
    cursor.execute("""
        ALTER TABLE appeal_cases ADD COLUMN new_field TEXT
    """)

    conn.commit()
    conn.close()
```

---

## 日常运维任务

### 清理任务

```bash
#!/bin/bash
# scripts/cleanup.sh

# 清理 7 天前的日志
find logs -name "*.log" -mtime +7 -delete

# 清理 30 天前的上传文件
find data/upload -type f -mtime +30 -delete

# 清理空目录
find data -type d -empty -delete

# 清理 pycache
find . -type d -name "__pycache__" -exec rm -rf {} +
find . -name "*.pyc" -delete
```

### 性能优化

```bash
# 重建数据库索引（SQLite）
sqlite3 data/cases.db "REINDEX; VACUUM;"

# 分析查询性能
sqlite3 data/cases.db "EXPLAIN QUERY PLAN SELECT * FROM appeal_cases;"
```

### 日志轮转配置

```python
# src/utils/logger.py
from logging.handlers import RotatingFileHandler

file_handler = RotatingFileHandler(
    'logs/appeal_simulator.log',
    maxBytes=10*1024*1024,  # 10MB
    backupCount=5
)
```

---

## 备份维护

### 备份验证

```bash
#!/bin/bash
# scripts/verify_backup.sh

BACKUP_FILE=$1

if [ ! -f "$BACKUP_FILE" ]; then
    echo "Backup file not found: $BACKUP_FILE"
    exit 1
fi

# 验证 SQLite 文件
if ! sqlite3 "$BACKUP_FILE" "PRAGMA integrity_check;" 2>/dev/null; then
    echo "Backup verification failed: $BACKUP_FILE"
    exit 1
fi

# 检查表数量
TABLE_COUNT=$(sqlite3 "$BACKUP_FILE" "SELECT COUNT(*) FROM sqlite_master WHERE type='table';")
echo "Backup verified: $TABLE_COUNT tables"

exit 0
```

### 备份加密（可选）

```bash
# 使用 gpg 加密备份
gpg --symmetric --cipher-algo AES256 data/backup/cases_latest.db
```

---

## 例行维护检查清单

### 每日

- [ ] 检查服务健康状态
- [ ] 查看错误日志
- [ ] 检查磁盘空间
- [ ] 验证备份完成

### 每周

- [ ] 清理旧日志
- [ ] 验证备份完整性
- [ ] 检查性能指标
- [ ] 审核安全日志

### 每月

- [ ] 全面备份
- [ ] 安全扫描
- [ ] 性能审计
- [ ] 文档更新
- [ ] 检查 API 用量

---

## 紧急响应

### 服务中断

1. **立即响应**
   ```bash
   # 检查服务状态
   systemctl status appeal-simulator

   # 查看错误日志
   journalctl -u appeal-simulator -n 100
   ```

2. **恢复步骤**
   - 检查依赖服务（数据库、LLM API）
   - 查看最近的变更
   - 如必要，回滚到上一版本

3. **事后分析**
   - 记录故障时间线
   - 分析根本原因
   - 更新监控告警

### 数据丢失

1. **立即响应**
   ```bash
   # 停止应用
   ./scripts/stop.sh

   # 查找最近的备份
   ls -lt data/backup/
   ```

2. **恢复数据**
   ```bash
   # 恢复数据库
   cp data/backup/cases_20240101.db data/cases.db

   # 验证数据
   python -c "from src.storage import get_case_store; s = get_case_store(); print(s.get_case_count())"
   ```

3. **验证恢复**
   - 检查数据完整性
   - 运行测试
   - 切换回生产服务

---

## 联系与支持

### 维护团队

| 角色 | 负责人 | 联系方式 |
|------|--------|----------|
| 主维护者 | - | - |
| 备用维护者 | - | - |

### 外部支持

- GitHub Issues
- 技术文档：`docs/`
- API 文档：`docs/api.md`

---

*本指南会根据运维经验持续更新。*
