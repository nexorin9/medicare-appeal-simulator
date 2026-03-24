#!/bin/bash
# ========================================
# 医保申诉模拟器 - 测试运行脚本 (Linux/Mac)
# ========================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$SCRIPT_DIR/.."

# 检查 Python 是否可用
if ! command -v python3 &> /dev/null; then
    echo "错误: Python 未找到。请安装 Python 3。"
    exit 1
fi

echo "========================================"
echo "运行所有测试..."
echo "========================================"

# 切换到项目目录
cd "$PROJECT_DIR"

# 运行测试
python3 scripts/run_tests.py "$@"

# 保存退出码
EXIT_CODE=$?

echo ""
if [ $EXIT_CODE -eq 0 ]; then
    echo "========================================"
    echo "所有测试通过！"
    echo "========================================"
else
    echo "========================================"
    echo "测试失败！"
    echo "========================================"
fi

exit $EXIT_CODE
