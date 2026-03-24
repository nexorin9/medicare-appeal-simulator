# 安装指南

本指南介绍如何在不同环境下完整安装医保申诉模拟器。

## 系统要求

- **操作系统**：Windows 10/11, macOS 10.15+, Linux (Ubuntu 20.04+)
- **Python 版本**：3.8 或更高
- **内存**： recommend 4GB+ RAM
- **磁盘空间**： recommend 500MB 可用空间

## 快速安装

### 1. 克隆或下载项目

```bash
cd medicare-appeal-simulator
```

### 2. 创建并激活虚拟环境

```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate

# macOS/Linux:
source venv/bin/activate
```

### 3. 升级 pip

```bash
pip install --upgrade pip
```

### 4. 安装依赖

```bash
pip install -r requirements.txt
```

### 5. 配置环境变量

```bash
# 复制示例配置文件
cp .env.example .env

# 编辑 .env 文件，填写必要的配置
# 参考：docs/configuration.md
```

### 6. 初始化数据库（可选）

```bash
python src/storage/init_db.py
```

## 高级安装

### 使用 Docker（可选）

```bash
# 构建镜像
docker build -t medicare-appeal-simulator .

# 运行容器
docker run -p 5000:5000 --env-file .env medicare-appeal-simulator
```

### 本地开发模式

```bash
# 安装开发依赖
pip install -r requirements-dev.txt

# 运行测试
pytest tests/
```

## 常见问题

### Q: pip 安装失败

如果遇到 pip 安装失败，尝试：

```bash
# 使用国内镜像源
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### Q: PDF 解析出现问题

确保 pdfplumber 依赖已正确安装：

```bash
pip install --force-reinstall pdfplumber
```

### Q: 权限错误

避免使用 `sudo pip install`，推荐使用虚拟环境。

## 验证安装

安装完成后，运行以下命令验证：

```bash
# 检查 Python 版本
python --version

# 检查依赖
pip list | grep -E "(Flask|langchain|pdfplumber)"

# 运行快速演示
python scripts/quick_demo.py
```

## 卸载

```bash
# 删除虚拟环境
rm -rf venv

# 或在 Windows
rmdir /s /q venv
```
