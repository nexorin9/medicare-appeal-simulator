# 医保申诉模拟器 API v1 文档

## 基础信息

- **版本**: v1
- **基地址**: `/api/v1`
- **内容类型**: `application/json`
- **字符编码**: UTF-8

## 认证说明

本 API 采用无状态设计，所有请求均无需认证。生产环境可根据需要添加 API Key 认证。

## 通用响应格式

### 成功响应

```json
{
  "success": true,
  "data": { ... },
  "message": "可选提示消息",
  "timestamp": "2026-03-24 12:00:00"
}
```

### 错误响应

```json
{
  "success": false,
  "error": "错误代码",
  "message": "错误描述",
  "details": { ... },
  "timestamp": "2026-03-24 12:00:00"
}
```

## 错误代码说明

| 错误代码 | 说明 |
|---------|------|
| VALIDATION_ERROR | 请求数据验证失败 |
| INVALID_REQUEST | 无效的请求 |
| MISSING_FIELD | 缺少必要字段 |
| NOT_FOUND | 资源不存在 |
| ANALYSIS_ERROR | 分析失败 |
| STRATEGY_ERROR | 策略生成失败 |
| DEBATE_ERROR | 辩论处理失败 |
| DB_ERROR | 数据库操作失败 |
| INTERNAL_ERROR | 服务器内部错误 |

---

## API 端点

### 1. 健康检查

**端点**: `GET /api/v1/health`

健康检查端点，用于验证服务是否正常运行。

**响应示例**:

```json
{
  "success": true,
  "data": {
    "status": "healthy",
    "version": "0.1.0"
  },
  "timestamp": "2026-03-24 12:00:00"
}
```

---

### 2. API 文档

**端点**: `GET /api/v1/docs`

返回完整的 API 文档说明。

---

### 3. 分析拒付通知

**端点**: `POST /api/v1/analyze`

分析医保拒付通知，提取关键信息。

**请求方式**: `application/json` 或 `multipart/form-data`

**请求参数** (JSON):

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| text | string | 是 | 拒付通知文本内容 |
| file_name | string | 否 | 文件名（用于类型检测） |

**请求示例**:

```json
{
  "text": "医院名称：测试医院\n患者姓名：张三\n病历号：MR001\n拒付金额：¥1,000.00\n拒付原因：材料不全，病历记录不完整"
}
```

**响应字段**:

| 字段 | 类型 | 说明 |
|------|------|------|
| hospital_name | string | 医院名称 |
| patient_name | string | 患者姓名 |
| medical_record_id | string | 病历号 |
| deny_reasons | array | 拒付原因列表 |
| deny_amount | number | 拒付金额 |
| deny_codes | array | 拒付编码列表 |
| diagnosis_code | string | 诊断编码 |
| procedure_code | string | 手术编码 |
| drg_group | string | DRG 分组 |
| admission_date | string | 入院日期 |
| discharge_date | string | 出院日期 |
| issue_date | string | 通知日期 |
| raw_text | string | 原始文本 |

---

### 4. 生成申诉策略

**端点**: `POST /api/v1/generate_strategy`

基于拒付通知生成申诉策略建议。

**请求参数**:

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| denial_notice | object | 是 | 拒付通知数据 |
| medical_evidence | string | 否 | 电子病历文本 |
| use_llm | boolean | 否 | 是否使用 LLM 分析，默认 true |
| use_history | boolean | 否 | 是否参考历史案例，默认 true |

**请求示例**:

```json
{
  "denial_notice": {
    "hospital_name": "测试医院",
    "patient_name": "张三",
    "medical_record_id": "MR001",
    "deny_reasons": ["材料不全"],
    "deny_amount": 1000.0,
    "raw_text": "拒付通知..."
  },
  "medical_evidence": "患者的电子病历内容...",
  "use_llm": true,
  "use_history": true
}
```

**响应字段**:

| 字段 | 类型 | 说明 |
|------|------|------|
| strategy_id | string | 策略ID |
| denial_notice_id | string | 拒付通知ID |
| denial_type | string | 拒付类型 |
| denial_reason | string | 拒付原因 |
| rule_match_results | array | 规则匹配结果 |
| llm_analysis | object | LLM 分析结果 |
| evidence_chain | array | 证据链 |
| evidence_gap_analysis | string | 证据Gap分析 |
| strategy_points | array | 策略要点 |
| argument_points | array | 论证要点 |
| procedure_steps | array | 程序步骤 |
| similar_cases | array | 相似案例 |
| success_probability | number | 申诉成功率预测 (0-100) |
| confidence_score | number | 策略置信度 (0-100) |
| risk_level | string | 风险等级：低/中/高 |
| generate_time | string | 生成时间 |
| strategy_version | string | 策略版本 |

---

### 5. 开始辩论模拟

**端点**: `POST /api/v1/start_debate`

开始一场新的辩论模拟。

**请求参数**:

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| denial_type | string | 是 | 拒付类型 |
| denial_reason | string | 是 | 拒付原因 |
| denial_amount | number | 否 | 拒付金额，默认 0 |
| case_id | string | 否 | 案件ID |
| auditor_personality | string | 否 | 审核员性格：standard/strict/lenient/expert |

**审核员性格类型**:

| 类型 | 说明 |
|-----|------|
| standard | 标准型 - 遵循既有政策 |
| strict | 严格型 - 注重细节，对证据要求极高 |
| lenient | 宽松型 - 更注重临床实际 |
| expert | 专家型 - 医学和医保政策专家 |

**请求示例**:

```json
{
  "denial_type": "材料不全",
  "denial_reason": "病历记录不完整",
  "denial_amount": 1000.0,
  "case_id": "case-001",
  "auditor_personality": "standard"
}
```

**响应字段**:

| 字段 | 类型 | 说明 |
|------|------|------|
| record_id | string | 辩论记录ID |
| initial_message | string | 初始消息 |

---

### 6. 继续辩论回合

**端点**: `POST /api/v1/continue_debate`

继续辩论回合。

**请求参数**:

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| record_id | string | 是 | 辩论记录ID |
| user_response | string | 是 | 用户回应 |
| auditor_personality | string | 否 | 审核员性格 |

**请求示例**:

```json
{
  "record_id": "DEB-20260324...",
  "user_response": "患者的病历记录是完整的...",
  "denial_type": "材料不全",
  "denial_reason": "病历记录缺失"
}
```

**响应字段**:

| 字段 | 类型 | 说明 |
|------|------|------|
| auditor_reply | string | 审核员回复 |
| turn | integer | 当前回合数 |
| result | string | 结果：win/lose/continue |
| avg_score | number | 平均评分 |

---

### 7. 获取上传历史

**端点**: `GET /api/v1/upload_history`

获取上传历史记录列表。

**查询参数**:

| 参数 | 类型 | 说明 |
|-----|------|------|
| limit | integer | 返回数量，默认 100 |
| offset | integer | 偏移量，默认 0 |
| patient_name | string | 患者姓名筛选 |
| hospital_name | string | 医院名称筛选 |
| start_date | string | 开始日期 (YYYY-MM-DD) |
| end_date | string | 结束日期 (YYYY-MM-DD) |

**响应字段**:

| 字段 | 类型 | 说明 |
|------|------|------|
| uploads | array | 上传记录列表 |
| total | integer | 总记录数 |

---

### 8. 获取上传记录详情

**端点**: `GET /api/v1/upload_history/<record_id>`

获取单个上传记录详情。

**路径参数**:

| 参数 | 类型 | 说明 |
|-----|------|------|
| record_id | string | 记录ID |

---

### 9. 获取上传统计

**端点**: `GET /api/v1/upload_history/stats`

获取上传记录的统计数据。

**响应字段**:

| 字段 | 类型 | 说明 |
|------|------|------|
| total_uploads | integer | 总上传数 |
| today_uploads | integer | 今日上传数 |
| avg_deny_amount | number | 平均拒付金额 |
| top_denial_types | array | 高频拒付类型 |

---

### 10. 获取历史案例

**端点**: `GET /api/v1/cases`

获取历史申诉案例列表。

**查询参数**:

| 参数 | 类型 | 说明 |
|-----|------|------|
| limit | integer | 返回数量，默认 100 |
| offset | integer | 偏移量，默认 0 |
| denial_type | string | 拒付类型筛选 |
| appeal_result | string | 申诉结果筛选 |

**响应字段**:

| 字段 | 类型 | 说明 |
|------|------|------|
| cases | array | 案例列表 |
| total | integer | 总案例数 |

---

### 11. 获取辩论记录列表

**端点**: `GET /api/v1/debate_records`

获取辩论记录列表。

**查询参数**:

| 参数 | 类型 | 说明 |
|-----|------|------|
| limit | integer | 返回数量，默认 100 |
| offset | integer | 偏移量，默认 0 |
| result | string | 结果筛选 (win/lose/continue) |

---

### 12. 获取辩论记录详情

**端点**: `GET /api/v1/debate_records/<record_id>`

获取单个辩论记录详情。

**路径参数**:

| 参数 | 类型 | 说明 |
|-----|------|------|
| record_id | string | 记录ID |

---

### 13. 获取综合统计

**端点**: `GET /api/v1/statistics`

获取综合统计数据。

**查询参数**:

| 参数 | 类型 | 说明 |
|-----|------|------|
| type | string | 统计类型：upload/case/debate/all |

**响应字段**:

| 字段 | 类型 | 说明 |
|------|------|------|
| upload_stats | object | 上传统计 |
| case_stats | object | 案例统计 |
| debate_stats | object | 辩论统计 |

---

## 数据模型

### DenialNotice (拒付通知)

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| hospital_name | string | 否 | 医院名称 |
| patient_name | string | 否 | 患者姓名 |
| medical_record_id | string | 否 | 病历号 |
| insurance_type | string | 否 | 医保类型 |
| deny_reasons | array | 否 | 拒付原因列表 |
| deny_amount | number | 否 | 拒付金额 |
| deny_codes | array | 否 | 拒付编码列表 |
| diagnosis_code | string | 否 | 诊断编码 |
| procedure_code | string | 否 | 手术编码 |
| drg_group | string | 否 | DRG 分组 |
| admission_date | string | 否 | 入院日期 |
| discharge_date | string | 否 | 出院日期 |
| issue_date | string | 否 | 通知日期 |
| raw_text | string | 是 | 原始文本 |

### AppealStrategy (申诉策略)

| 字段 | 类型 | 说明 |
|------|------|------|
| strategy_id | string | 策略ID |
| denial_notice_id | string | 拒付通知ID |
| denial_type | string | 拒付类型 |
| denial_reason | string | 拒付原因 |
| rule_match_results | array | 规则匹配结果 |
| llm_analysis | object | LLM 分析结果 |
| evidence_chain | array | 证据链 |
| evidence_gap_analysis | string | 证据Gap分析 |
| strategy_points | array | 策略要点 |
| argument_points | array | 论证要点 |
| procedure_steps | array | 程序步骤 |
| similar_cases | array | 相似案例 |
| success_probability | number | 申诉成功率 (0-100) |
| confidence_score | number | 策略置信度 (0-100) |
| risk_level | string | 风险等级 |

---

## 使用示例

### Python 示例

```python
import requests

BASE_URL = "http://localhost:5000/api/v1"

# 1. 健康检查
response = requests.get(f"{BASE_URL}/health")
print(response.json())

# 2. 分析拒付通知
response = requests.post(
    f"{BASE_URL}/analyze",
    json={
        "text": "医院名称：测试医院\n患者姓名：张三\n拒付金额：¥1,000.00\n拒付原因：材料不全"
    }
)
print(response.json())

# 3. 生成策略
response = requests.post(
    f"{BASE_URL}/generate_strategy",
    json={
        "denial_notice": response.json()["data"],
        "use_llm": False,
        "use_history": False
    }
)
print(response.json())

# 4. 开始辩论
response = requests.post(
    f"{BASE_URL}/start_debate",
    json={
        "denial_type": "材料不全",
        "denial_reason": "病历记录不完整"
    }
)
print(response.json())
```

### cURL 示例

```bash
# 分析拒付通知
curl -X POST http://localhost:5000/api/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "text": "医院名称：测试医院\n患者姓名：张三\n拒付原因：材料不全"
  }'

# 生成策略
curl -X POST http://localhost:5000/api/v1/generate_strategy \
  -H "Content-Type: application/json" \
  -d '{
    "denial_notice": {
      "hospital_name": "测试医院",
      "patient_name": "张三",
      "deny_reasons": ["材料不全"],
      "deny_amount": 1000.0,
      "raw_text": "拒付通知..."
    },
    "use_llm": false,
    "use_history": false
  }'

# 开始辩论
curl -X POST http://localhost:5000/api/v1/start_debate \
  -H "Content-Type: application/json" \
  -d '{
    "denial_type": "材料不全",
    "denial_reason": "病历记录不完整"
  }'
```

---

## 版本历史

### v1 (2026-03-24)

- 初始版本
- 提供拒付分析、策略生成、辩论模拟等核心功能
- 支持上传历史和案例管理
- 提供综合统计数据

---

## 维护信息

- **API 维护者**: ChaosForge Team
- **文档版本**: 1.0
- **最后更新**: 2026-03-24
