#!/usr/bin/env bash
#
# 清理脚本 - 医保申诉模拟器发布准备 (Linux/Mac)
#
# 删除所有运行时数据、缓存、构建产物，确保项目可直接发布到 GitHub
#

set -e

# 项目根目录
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "========================================"
echo "清理脚本 - 医保申诉模拟器"
echo "========================================"
echo "项目根目录: $PROJECT_ROOT"
echo ""

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 记录清理前的文件数量
echo -e "${YELLOW}[步骤 1/7] 清理 __pycache__ 目录${NC}"
find "$PROJECT_ROOT" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
echo -e "${GREEN}  完成${NC}"

echo ""
echo -e "${YELLOW}[步骤 2/7] 删除 .pyc 和 .pyo 文件${NC}"
find "$PROJECT_ROOT" -type f \( -name "*.pyc" -o -name "*.pyo" \) -delete 2>/dev/null || true
echo -e "${GREEN}  完成${NC}"

echo ""
echo -e "${YELLOW}[步骤 3/7] 删除 .pytest_cache 目录${NC}"
rm -rf "$PROJECT_ROOT/.pytest_cache" 2>/dev/null || true
echo -e "${GREEN}  完成${NC}"

echo ""
echo -e "${YELLOW}[步骤 4/7] 删除 .mypy_cache 目录${NC}"
rm -rf "$PROJECT_ROOT/.mypy_cache" 2>/dev/null || true
echo -e "${GREEN}  完成${NC}"

echo ""
echo -e "${YELLOW}[步骤 5/7] 删除 logs 目录${NC}"
rm -rf "$PROJECT_ROOT/logs" 2>/dev/null || true
echo -e "${GREEN}  完成${NC}"

echo ""
echo -e "${YELLOW}[步骤 6/7] 删除临时文件夹${NC}"
rm -rf "$PROJECT_ROOT/data/temp_uploads" 2>/dev/null || true
rm -rf "$PROJECT_ROOT/data/cache" 2>/dev/null || true
echo -e "${GREEN}  完成${NC}"

echo ""
echo -e "${YELLOW}[步骤 7/7] 删除 .env 文件（如果存在）${NC}"
rm -f "$PROJECT_ROOT/.env" 2>/dev/null || true
echo -e "${GREEN}  完成${NC}"

echo ""
echo "========================================"
echo "清理完成！"
echo "========================================"
echo ""
echo "已删除:"
echo "  - 所有 __pycache__ 目录"
echo "  - 所有 .pyc 和 .pyo 文件"
echo "  - .pytest_cache 目录"
echo "  - .mypy_cache 目录"
echo "  - logs 目录"
echo "  - data/temp_uploads 目录"
echo "  - data/cache 目录"
echo "  - .env 文件（如果存在）"
echo ""
echo "保留的文件和目录:"
echo "  - src/ - 源代码"
echo "  - webapp/ - Web 应用"
echo "  - tests/ - 测试文件"
echo "  - docs/ - 文档"
echo "  - data/ - 示例数据和规则文件"
echo "  - scripts/ - 脚本文件"
echo "  - README.md - 项目说明"
echo "  - requirements.txt - 依赖列表"
echo ""

# 验证清理后的结构
echo "验证清理后的项目结构..."
python3 "$PROJECT_ROOT/scripts/validate_structure.py"
