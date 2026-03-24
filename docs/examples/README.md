# 医保申诉模拟器 - 示例数据

本目录包含示例数据，帮助您快速了解和测试系统功能。

## 拒付通知示例

### 1. PDF 格式

**文件**: `deny_notice.pdf`

包含内容：
- 患者信息（脱敏）
- 拒付项目列表
- 拒付原因编码
- 医保条款引用

### 2. 文本格式

**文件**: `deny_notice.txt`

纯文本拒付通知，用于测试文本解析：

```
患者姓名：张三
住院号：HOSP2024001
拒付日期：2024-03-15

拒付项目：
1. CT检查（项目编码：CT003）
   原因：重复检查（同一疾病周期内多次检查）

2. 特殊抗生素（药品编码：AB045）
   原因：超限用药（超出医保支付范围）

总拒付金额：¥2,850.00
```

### 3. Excel 格式

**文件**: `deny_notice.xlsx`

包含多个拒付记录的工作表：
- 工作表1：患者基本信息
- 工作表2：拒付明细

## 电子病历示例

### 1. 病历文本

**文件**: `patient_records.txt`

模拟的电子病历数据（脱敏）：

```
入院日期：2024-03-01
患者姓名：张三
性别：男
年龄：65岁

主诉：胸痛3天，加重1天

现病史：患者3天前出现胸痛，位于心前区...
```

### 2. 结构化病历

**文件**: `patient_records.json`

JSON 格式的结构化病历，便于程序解析：

```json
{
  "patient_id": "PAT001",
  "visit_id": "VISIT001",
  "admission_date": "2024-03-01",
  "diagnoses": [
    {
      "code": "I20.0",
      "name": "稳定型心绞痛",
      "type": "primary"
    }
  ],
  "procedures": [
    {
      "date": "2024-03-02",
      "code": "CT003",
      "name": "心脏CT检查",
      "department": "心内科"
    }
  ],
  "medications": [
    {
      "name": "抗生素ceftriaxone",
      "dose": "2g",
      "frequency": "每日一次"
    }
  ]
}
```

## 历史申诉案例

**文件**: `appeal_cases.json`

包含多个真实场景的历史申诉案例：

```json
{
  "cases": [
    {
      "case_id": "APPEAL001",
      "deny_reason": "材料不全",
      "claim_amount": 15000,
      "appeal_result": "success",
      "success_factors": [
        "提供了完整的术前检查记录",
        "引用了相关诊疗规范"
      ],
      "appeal_letter": "..."
    }
  ]
}
```

## 医保政策规则示例

**文件**: `policy_rules_sample.json`

展示医保拒付规则的格式：

```json
{
  "rule_id": "RULE-DRG-001",
  "name": "DRG分组不符",
  "type": "drg",
  "keywords": ["DRG分组", "入组错误", "分组错误"],
  "matching_pattern": "regex",
  "response_template": "经核查，本次住院DRG分组为{group}， advise 医院核对入组标准。",
  "reference_clause": "医保发〔2023〕15号 第三条"
}
```

## 使用示例

### 1. 测试解析器

```bash
python -m src.parser.pdf_parser data/examples/deny_notice.pdf
```

### 2. 测试规则匹配

```bash
python scripts/test_rules.py --input data/examples/patient_records.json
```

### 3. 运行完整演示

```bash
python scripts/quick_demo.py --input data/examples/deny_notice.txt
```

## 自定义示例数据

您可以添加自己的示例数据：

1. 将文件放入 `data/examples/` 目录
2. 确保文件格式正确（PDF/TXT/JSON/CSV/Excel）
3. 文件命名建议：`描述_类型.扩展名`，如 `心血管疾病_pdf`
