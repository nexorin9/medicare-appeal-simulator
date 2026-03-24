# 快速入门

本教程将帮助您在 5 分钟内上手医保申诉模拟器。

## 第一步：启动 Web 应用

```bash
# 确保虚拟环境已激活
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows

# 启动 Web 服务器
python -m webapp.app
```

访问 http://localhost:5000，您将看到主界面：

![Web 主界面](../webapp/static/images/screenshot.png)

## 第二步：上传拒付通知

1. 点击「上传拒付通知」按钮
2. 选择以下格式的文件：
   - PDF 格式的拒付通知
   - TXT 文本文件
   - Excel/CSV 表格数据

## 第三步：生成申诉策略

上传后，系统会自动：

1. 解析拒付通知内容
2. 匹配医保政策规则库
3. 使用 LLM 深度分析拒付原因
4. 生成完整的申诉策略

策略包含：
- **拒付分析**：详细的原因解读
- **证据链**：需要准备的证据清单
- **反驳论点**：针对拒付的有力反驳
- **申诉步骤**：具体的申诉操作指南

## 第四步：开始辩论模拟

1. 点击「开始辩论模拟」
2. LLM 将模拟医保审核员提问
3. 您尝试回答，系统会给出反驳和改进建议
4. 重复多轮练习，直到获得满意结果

## 常用命令

### 快速策略生成（CLI）

```bash
python bin/claim_appeal.py --input data/mock_data/deny_notice.pdf --mode strategy
```

### 对话模式（CLI）

```bash
python bin/claim_appeal.py --input data/mock_data/deny_notice.pdf --mode debate
```

### 查看帮助

```bash
python bin/claim_appeal.py --help
```

## 示例数据

项目包含示例拒付通知和电子病历数据：

```bash
# 拒付通知示例
data/mock_data/deny_notice.pdf
data/mock_data/deny_notice.txt

# 电子病历示例
data/mock_data/patient_records.pdf

# 已完成的申诉案例
data/mock_data/appeal_cases_sample.json
```

## 下一步

- **配置 LLM API**：查看 `docs/configuration.md`
- **自定义医保规则**：参考 `data/policy_rules/` 目录
- **API 集成**：参考 `docs/api.md`
- **完整安装**：参考 `docs/installation.md`

## 获取帮助

- 查看 FAQ：README.md 末尾
- 提交问题：GitHub Issues
- 技术支持：查看 logs/app.log
