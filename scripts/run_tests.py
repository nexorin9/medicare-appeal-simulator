#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""测试运行脚本 - 用于运行所有单元测试和集成测试。

使用方法：
    python run_tests.py              # 运行所有测试
    python run_tests.py --verbose    # 显示详细输出
    python run_tests.py --coverage   # 生成覆盖率报告（需要 coverage 包）
    python run_tests.py --test test_parser  # 只运行指定测试文件
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path


def find_test_files(tests_dir: Path) -> list:
    """查找所有测试文件。

    Args:
        tests_dir: 测试目录路径

    Returns:
        测试文件路径列表
    """
    test_files = []

    # 查找 tests/ 目录下的所有 test_*.py 文件
    for file_path in tests_dir.glob("test_*.py"):
        test_files.append(str(file_path))

    # 查找 tests/integration/ 目录下的所有测试文件
    integration_dir = tests_dir / "integration"
    if integration_dir.exists():
        for file_path in integration_dir.glob("*.py"):
            if file_path.name.startswith("test_"):
                test_files.append(str(file_path))

    return sorted(test_files)


def run_tests(test_files: list, verbose: bool = False, coverage: bool = False) -> int:
    """运行测试。

    Args:
        test_files: 测试文件路径列表
        verbose: 是否显示详细输出
        coverage: 是否生成覆盖率报告

    Returns:
        退出码（0 表示成功，非 0 表示失败）
    """
    # 构建 pytest 命令
    cmd = [sys.executable, "-m", "pytest"]

    if verbose:
        cmd.append("-v")
    else:
        cmd.append("-q")

    if coverage:
        cmd.extend(["--cov=src", "--cov-report=term-missing", "--cov-report=html"])

    # 添加测试文件
    cmd.extend(test_files)

    print("=" * 70)
    print("运行所有测试...")
    print("=" * 70)
    print(f"测试命令: {' '.join(cmd)}")
    print()

    try:
        result = subprocess.run(cmd)
        return result.returncode
    except FileNotFoundError:
        print("错误: pytest 未找到。请安装: pip install pytest")
        return 1


def run_with_unittest(test_files: list, verbose: bool = False) -> int:
    """使用 unittest 运行测试（作为 pytest 的备选方案）。

    Args:
        test_files: 测试文件路径列表
        verbose: 是否显示详细输出

    Returns:
        退出码（0 表示成功，非 0 表示失败）
    """
    print("=" * 70)
    print("使用 unittest 运行测试...")
    print("=" * 70)

    # 构建测试套件
    loader = __import__('unittest').TestLoader()
    suite = loader.loadTestsFromNames(test_files)

    # 运行测试
    runner = __import__('unittest').TextTestRunner(
        verbosity=2 if verbose else 1
    )
    result = runner.run(suite)

    return 0 if result.wasSuccessful() else 1


def main():
    """主函数。

    Returns:
        退出码
    """
    parser = argparse.ArgumentParser(
        description="运行医保申诉模拟器的所有测试"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="显示详细输出"
    )
    parser.add_argument(
        "-c", "--coverage",
        action="store_true",
        help="生成覆盖率报告（需要 coverage 包）"
    )
    parser.add_argument(
        "--test",
        type=str,
        help="只运行指定测试文件（不带 .py 扩展名）"
    )
    parser.add_argument(
        "--runner",
        type=str,
        choices=["pytest", "unittest"],
        default="pytest",
        help="测试运行器（默认: pytest）"
    )

    args = parser.parse_args()

    # 确定测试目录
    script_dir = Path(__file__).parent
    project_dir = script_dir.parent
    tests_dir = project_dir / "tests"

    if not tests_dir.exists():
        print(f"错误: 测试目录不存在: {tests_dir}")
        return 1

    # 获取测试文件
    if args.test:
        test_file = str(tests_dir / f"{args.test}.py")
        if not os.path.exists(test_file):
            test_file = str(tests_dir / "integration" / f"{args.test}.py")
            if not os.path.exists(test_file):
                print(f"错误: 测试文件不存在: {args.test}")
                return 1
        test_files = [test_file]
    else:
        test_files = find_test_files(tests_dir)

    if not test_files:
        print("警告: 未找到测试文件")
        return 0

    print(f"找到 {len(test_files)} 个测试文件:")
    for f in test_files:
        print(f"  - {f}")
    print()

    # 运行测试
    if args.runner == "pytest":
        try:
            import pytest  # NOQA
            return run_tests(test_files, verbose=args.verbose, coverage=args.coverage)
        except ImportError:
            print("pytest 未安装，使用 unittest...")
            return run_with_unittest(test_files, verbose=args.verbose)
    else:
        return run_with_unittest(test_files, verbose=args.verbose)


if __name__ == "__main__":
    sys.exit(main())
