@rem 运行所有测试的 Windows 批处理脚本
@echo off
rem ========================================
rem 医保申诉模拟器 - 测试运行脚本 (Windows)
rem ========================================

set SCRIPT_DIR=%~dp0
set PROJECT_DIR=%SCRIPT_DIR%..

rem 检查 Python 是否可用
python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo 错误: Python 未找到。请安装 Python。
    exit /b 1
)

echo ========================================
echo 运行所有测试...
echo ========================================

rem 切换到项目目录
cd /d "%PROJECT_DIR%"

rem 运行测试
python scripts/run_tests.py %*

rem 保存退出码
set EXIT_CODE=%ERRORLEVEL%

echo.
if %EXIT_CODE% EQU 0 (
    echo ========================================
    echo 所有测试通过！
    echo ========================================
) else (
    echo ========================================
    echo 测试失败！
    echo ========================================
)

exit /b %EXIT_CODE%
