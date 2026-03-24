#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
版本管理测试 - test_version.py

测试版本号管理和 CLI/Web 版本显示功能。
"""

import os
import sys
import pytest

# 添加项目根目录到 Python 路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

# 导入版本模块
import version


class TestVersionModule:
    """测试版本模块"""

    def test_version_exists(self):
        """测试 VERSION 变量存在"""
        assert hasattr(version, 'VERSION')
        assert version.VERSION is not None

    def test_version_string_format(self):
        """测试版本号格式（语义化版本）"""
        version_str = version.VERSION
        # 检查格式 X.Y.Z
        parts = version_str.split('.')
        assert len(parts) == 3, "版本号格式应为 X.Y.Z"
        # 检查每个部分都是数字
        for part in parts:
            assert part.isdigit(), f"版本号部分 '{part}' 应为数字"

    def test_app_name_exists(self):
        """测试应用名称存在"""
        assert hasattr(version, 'APP_NAME')
        assert version.APP_NAME is not None
        assert len(version.APP_NAME) > 0

    def test_version_constant(self):
        """测试版本常量"""
        assert version.VERSION == "1.0.0"


class TestCLIVersion:
    """测试 CLI 版本显示"""

    def test_cli_version_command_exists(self):
        """测试 CLI 版本命令存在"""
        from bin.claim_appeal import cli
        # 检查 version 命令是否注册
        assert 'version' in cli.commands

    def test_version_import_in_cli(self):
        """测试 CLI 正确导入版本信息"""
        from bin.claim_appeal import VERSION
        assert VERSION is not None
        assert len(VERSION) > 0


class TestWebVersion:
    """测试 Web 版本显示"""

    def test_version_in_app_config(self):
        """测试版本信息在 Flask 应用配置中"""
        from webapp.app import create_app

        app = create_app()
        assert 'VERSION' in app.config
        assert app.config['VERSION'] is not None

    def test_version_in_template_context(self):
        """测试版本信息在模板上下文中"""
        from webapp.app import create_app

        app = create_app()

        with app.test_client() as client:
            response = client.get('/')
            assert response.status_code == 200
            # 检查响应中包含版本号
            assert version.VERSION.encode() in response.data

    def test_statistics_page_version(self):
        """测试统计页面版本显示"""
        from webapp.app import create_app

        app = create_app()

        with app.test_client() as client:
            response = client.get('/statistics')
            assert response.status_code == 200
            # 检查响应中包含版本号
            assert version.VERSION.encode() in response.data

    def test_about_page_version(self):
        """测试关于页面版本显示"""
        from webapp.app import create_app

        app = create_app()

        with app.test_client() as client:
            response = client.get('/about')
            assert response.status_code == 200
            # 检查响应中包含版本号
            assert version.VERSION.encode() in response.data


class TestChangelog:
    """测试更新日志"""

    def test_changelog_exists(self):
        """测试 CHANGELOG.md 文件存在"""
        changelog_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'CHANGELOG.md'
        )
        assert os.path.exists(changelog_path), "CHANGELOG.md 应该存在"

    def test_changelog_contains_version(self):
        """测试 CHANGELOG.md 包含版本号"""
        changelog_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'CHANGELOG.md'
        )
        with open(changelog_path, 'r', encoding='utf-8') as f:
            content = f.read()
        assert version.VERSION in content, "CHANGELOG.md 应包含当前版本号"

    def test_changelog_has_format(self):
        """测试 CHANGELOG.md 格式"""
        changelog_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'CHANGELOG.md'
        )
        with open(changelog_path, 'r', encoding='utf-8') as f:
            content = f.read()
        # 检查包含版本标题
        assert '[1.0.0]' in content, "CHANGELOG.md 应包含版本标题"
        # 检查包含日期
        assert '2026-03-24' in content, "CHANGELOG.md 应包含发布日期"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
