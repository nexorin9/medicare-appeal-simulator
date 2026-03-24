# 更新日志 - CHANGELOG.md

本文件记录医保申诉模拟器项目的所有重要变更。

## [1.0.0] - 2026-03-24

### 首个正式版本

 inaugural release) - 初始版本发布

#### 新增功能
- **医保拒付通知解析模块**
  - 支持多种格式：文本 (.txt)、PDF (.pdf)、CSV (.csv)、Excel (.xlsx)
  - 自动提取医院、患者、拒付金额、拒付原因等关键信息

- **规则匹配引擎**
  - 支持多级关键词匹配（精确、模糊、正则）
  - 定义了 DRG/DIP、材料、费用、医疗行为等规则库

- **LLM 拒付原因分析器**
  - 支持 OpenAI、Anthropic、Ollama 等多种 LLM API
  - 自动提取拒付原因并生成医学解释
  - 包含错误处理和重试机制

- **证据提取与匹配模块**
  - 从电子病历中提取相关证据记录
  - 支持多维度提取（时间轴、科室、医生、项目）
  - 生成证据链报告

- **申诉策略生成器**
  - 基于规则+LLM 组合生成策略
  - 融合历史案例进行优化
  - CLI 工具支持文件和文本输入

- **辩论模拟器**
  - AI 模拟医保审核员进行辩论式申诉培训
  - 多轮对话管理
  - 支持不同性格的审核员模拟

- **Web 应用**
  - Flask 基础框架
  - 上传页面与文件处理
  - 策略生成结果展示
  - 交互式辩论模拟页面
  - 静态数据视图与统计页面
  - 医保规则管理界面

- **API 接口**
  - /api/analyze - 分析拒付通知
  - /api/generate_strategy - 生成申诉策略
  - /api/start_debate - 开始辩论
  - /api/continue_debate - 继续辩论

- **数据存储**
  - SQLite 数据库模型
  - 历史申诉记录
  - 对话历史

- **CLI 工具增强**
  - 使用 click 库实现友好交互
  - 向导式交互流程
  - 进度条显示
  - 版本管理

#### 技术特性
- 使用 SQLAlchemy 数据库 ORM
- 使用 Pydantic 进行数据验证
- 支持缓存机制（diskcache）
- 完整的错误处理和日志系统
- Docker 支持（Dockerfile & docker-compose.yml）

#### 文档
- README.md - 项目介绍和快速入门
- docs/installation.md - 详细安装指南
- docs/configuration.md - 配置说明
- docs/quickstart.md - 快速入门教程
- docs/examples/ - 示例数据和用法
- docs/api.md - API 文档
- docs/deployment.md - 部署指南
- docs/env_vars.md - 环境变量说明
- CONTRIBUTING.md - 贡献指南
- docs/developer_guide.md - 开发者指南

#### 测试
- 完整的单元测试套件
- 集成测试
- 性能测试

---

## [Unreleased] - 待办功能

### 计划中的功能
- [ ] 支持更多文件格式（如 HTML、Word 文档）
- [ ] 实现自动更新检查功能
- [ ] 添加插件系统
- [ ] 支持更多 LLM 提供商
- [ ] 实现实时协作功能

### 已知问题
- 无

---

## 维护指南

### 版本号规则
- **主版本号**：不兼容的 API 变更
- **次版本号**：向下兼容的功能性新增
- **修订号**：向下兼容的问题修正

### 发布流程
1. 更新 `version.py` 中的版本号
2. 更新 `CHANGELOG.md` 记录变更
3. 创建 Git tag：`vX.Y.Z`
4. 推送代码和标签
