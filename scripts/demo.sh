#!/bin/bash
# Medicare Appeal Simulator - 一键演示脚本
# 演示医保拒付通知解析、申诉策略生成和辩论模拟功能

set -e

echo "=========================================="
echo "医保申诉模拟器 - 一键演示"
echo "=========================================="
echo ""

# 设置项目目录
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../medicare-appeal-simulator" && pwd)"
cd "$PROJECT_DIR"

echo "[步骤 1/5] 检查 Python 环境..."
if command -v python3 &> /dev/null; then
    python3 --version
elif command -v python &> /dev/null; then
    python --version
else
    echo "错误: 未找到 Python"
    exit 1
fi
echo ""

echo "[步骤 2/5] 加载环境变量..."
if [ -f ".env" ]; then
    echo "发现 .env 文件，将使用真实 API（如果配置）"
else
    echo "未发现 .env 文件，将使用模拟模式演示"
fi
echo ""

echo "[步骤 3/5] 演示 1: 解析拒付通知 (文本格式)"
echo "-------------------------------------------"
echo "文件: data/demo/denial_notice_text.txt"
echo ""
python3 scripts/demo_parser.py data/demo/denial_notice_text.txt
echo ""

echo "[步骤 4/5] 演示 2: 生成申诉策略"
echo "-------------------------------------------"
echo "输入: data/demo/denial_notice_text.txt"
echo "输出: data/output/strategy_$(date +%Y%m%d_%H%M%S).json"
echo ""
python3 scripts/demo_generator.py data/demo/denial_notice_text.txt
echo ""

echo "[步骤 5/5] 演示 3: 辩论模拟"
echo "-------------------------------------------"
echo "模拟医保审核员与医院代表的申诉辩论..."
echo ""
echo "注意: 演示模式使用预设答案进行模拟"
echo "按回车键开始演示..."
read

python3 scripts/demo_debate.py
echo ""

echo "=========================================="
echo "演示完成!"
echo "=========================================="
echo ""
echo "生成的文件位于: data/output/"
echo "查看策略详情: cat data/output/strategy_*.json"
echo ""
echo "下一步:"
echo "1. 运行 Web 应用: python3 -m webapp"
echo "2. 访问 http://localhost:5000"
echo "3. 上传自己的拒付通知进行分析"
echo ""
