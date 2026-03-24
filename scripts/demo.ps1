@rem Medicare Appeal Simulator - Windows 一键演示脚本
@rem 演示医保拒付通知解析、申诉策略生成和辩论模拟功能

@echo off
setlocal enabledelayedexpansion

echo ==========================================
echo 医保申诉模拟器 - 一键演示
echo ==========================================
echo.

REM 设置项目目录
set PROJECT_DIR=%~dp0..\medicare-appeal-simulator
cd /d "%PROJECT_DIR%"

echo [步骤 1/5] 检查 Python 环境...
where python >nul 2>&1
if %errorlevel%==0 (
    python --version
) else (
    echo 错误: 未找到 Python
    pause
    exit /b 1
)
echo.

echo [步骤 2/5] 加载环境变量...
if exist .env (
    echo 发现 .env 文件，将使用真实 API（如果配置）
) else (
    echo 未发现 .env 文件，将使用模拟模式演示
)
echo.

echo [步骤 3/5] 演示 1: 解析拒付通知 (文本格式)
echo -------------------------------------------
echo 文件: data/demo/denial_notice_text.txt
echo.
python scripts/demo_parser.py data/demo/denial_notice_text.txt
if %errorlevel% neq 0 (
    echo 演示解析失败，继续演示其他功能...
)
echo.

echo [步骤 4/5] 演示 2: 生成申诉策略
echo -------------------------------------------
echo 输入: data/demo/denial_notice_text.txt
echo 输出: data/output/strategy_*.json
echo.
python scripts/demo_generator.py data/demo/denial_notice_text.txt
if %errorlevel% neq 0 (
    echo 演示生成失败，继续演示其他功能...
)
echo.

echo [步骤 5/5] 演示 3: 辩论模拟
echo -------------------------------------------
echo 模拟医保审核员与医院代表的申诉辩论...
echo.
echo 注意: 演示模式使用预设答案进行模拟
pause

python scripts/demo_debate.py
if %errorlevel% neq 0 (
    echo 演示辩论失败，演示结束。
)
echo.

echo ==========================================
echo 演示完成!
echo ==========================================
echo.
echo 生成的文件位于: data/output\
echo.
echo 下一步:
echo 1. 运行 Web 应用: python -m webapp
echo 2. 访问 http://localhost:5000
echo 3. 上传自己的拒付通知进行分析
echo.
pause
