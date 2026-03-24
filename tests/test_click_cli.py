#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CLI 交互测试脚本 - test_click.py

测试 click 重构后的 CLI 工具
"""

import os
import sys
import tempfile
from pathlib import Path

import pytest

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


class TestCLICommandsExist:
    """测试 CLI 命令是否存在"""

    def test_all_commands_exist(self):
        """测试所有命令都存在"""
        from bin.claim_appeal import cli

        commands = list(cli.commands.keys())
        expected_commands = ["strategy", "debate", "wizard", "examples", "version"]

        for cmd in expected_commands:
            assert cmd in commands, f"命令 {cmd} 不存在"

    def test_strategy_command_has_options(self):
        """测试 strategy 命令有预期的选项"""
        from bin.claim_appeal import cli
        import click

        strategy_cmd = cli.commands.get("strategy")
        assert strategy_cmd is not None

        # 检查 option names
        option_names = [opt.name for opt in strategy_cmd.params]
        assert "input" in option_names or "input_file" in option_names
        assert "text" in option_names
        assert "output" in option_names

    def test_debate_command_has_options(self):
        """测试 debate 命令有预期的选项"""
        from bin.claim_appeal import cli

        debate_cmd = cli.commands.get("debate")
        assert debate_cmd is not None

        # 检查 option names
        option_names = [opt.name for opt in debate_cmd.params]
        assert "input" in option_names or "input_file" in option_names
        assert "text" in option_names
        assert "personality" in option_names


class TestUtils:
    """测试工具函数"""

    def test_print_functions_exist(self):
        """测试打印函数存在"""
        from bin.claim_appeal import (
            print_success, print_error, print_warning, print_info, print_section
        )

        # 这些函数存在即可，不实际调用
        assert callable(print_success)
        assert callable(print_error)
        assert callable(print_warning)
        assert callable(print_info)
        assert callable(print_section)

    def test_rich_progress_exists(self):
        """测试 RichProgress 类存在"""
        from bin.claim_appeal import RichProgress

        # 测试上下文管理器
        with RichProgress(description="测试", total=100) as progress:
            progress.update(50)
            progress.set_description("更新中")
            progress.update(50)


class TestImports:
    """测试模块导入"""

    def test_main_module_imports(self):
        """测试主模块导入"""
        from bin.claim_appeal import (
            cli,
            RichProgress,
            print_success,
            print_error,
            print_warning,
            print_info,
            print_section,
        )

        assert cli is not None
        assert RichProgress is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
