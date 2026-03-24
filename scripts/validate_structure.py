#!/usr/bin/env python3
"""
项目结构验证脚本 - 医保申诉模拟器发布前检查。

验证清理后的项目结构是否完整，确保所有必要文件和目录都存在。
"""

import os
import sys
from pathlib import Path


# 必须存在的目录
REQUIRED_DIRS = [
    "src",
    "src/parser",
    "src/analyzer",
    "src/generator",
    "src/storage",
    "src/utils",
    "webapp",
    "webapp/routes",
    "webapp/api",
    "webapp/api/v1",
    "webapp/templates",
    "webapp/static",
    "webapp/templates/admin",
    "tests",
    "tests/integration",
    "data",
    "data/mock_data",
    "data/policy_rules",
    "docs",
]

# 必须存在的文件
REQUIRED_FILES = [
    "README.md",
    "requirements.txt",
    "version.py",
    "init_db.py",
    "bin/claim_appeal.py",
]

# 可选文件（至少存在一个）
OPTIONAL_FILES = [
    ["CHANGELOG.md", "CHANGELOG"],
    ["CONTRIBUTING.md"],
]


def check_directory(base_path: Path, dir_name: str) -> bool:
    """检查目录是否存在。"""
    dir_path = base_path / dir_name
    exists = dir_path.is_dir()
    status = "OK" if exists else "MISSING"
    print(f"  [{'D'}] {dir_name}/ - {status}")
    return exists


def check_file(base_path: Path, file_name: str) -> bool:
    """检查文件是否存在。"""
    file_path = base_path / file_name
    exists = file_path.is_file()
    status = "OK" if exists else "MISSING"
    print(f"  [{'F'}] {file_name} - {status}")
    return exists


def validate_structure(base_path: Path) -> tuple[bool, list[str]]:
    """验证项目结构完整性。

    Args:
        base_path: 项目根目录路径

    Returns:
        (是否通过, 缺失的文件/目录列表)
    """
    missing = []

    print("=" * 60)
    print("项目结构验证 - 医保申诉模拟器")
    print("=" * 60)

    # 检查必要目录
    print("\n检查必要目录:")
    for dir_name in REQUIRED_DIRS:
        if not check_directory(base_path, dir_name):
            missing.append(f"dir:{dir_name}")

    # 检查必要文件
    print("\n检查必要文件:")
    for file_name in REQUIRED_FILES:
        if not check_file(base_path, file_name):
            missing.append(f"file:{file_name}")

    # 检查可选文件（至少存在一个）
    print("\n检查可选文件:")
    for options in OPTIONAL_FILES:
        found = False
        for file_name in options:
            if check_file(base_path, file_name):
                found = True
                break
        if not found:
            missing.append(f"optional:{options[0]}")

    # 检查 no-pycache
    print("\n检查无缓存文件:")
    pycache_dirs = []
    for root, dirs, files in os.walk(base_path):
        if "__pycache__" in dirs:
            pycache_dirs.append(root)

    if pycache_dirs:
        print(f"  [WARN] 发现 {len(pycache_dirs)} 个 __pycache__ 目录:")
        for path in pycache_dirs[:5]:
            print(f"    - {path}")
        missing.append(f"pycache:{len(pycache_dirs)}")
    else:
        print("  [OK] 无 __pycache__ 目录")

    pyc_files = list(base_path.glob("**/*.pyc"))
    if pyc_files:
        print(f"  [WARN] 发现 {len(pyc_files)} 个 .pyc 文件")
        missing.append(f"pyc:{len(pyc_files)}")
    else:
        print("  [OK] 无 .pyc 文件")

    print("\n" + "=" * 60)

    if missing:
        print(f"验证失败: 发现 {len(missing)} 个问题")
        return False, missing
    else:
        print("验证通过: 项目结构完整")
        return True, []


def main():
    """主函数。"""
    # 获取项目根目录
    script_dir = Path(__file__).parent
    project_root = script_dir.parent

    print(f"项目根目录: {project_root}")

    # 验证结构
    success, missing = validate_structure(project_root)

    if success:
        print("\n清理完成，项目已准备好发布！")
        sys.exit(0)
    else:
        print(f"\n错误: 发现 {len(missing)} 个问题:")
        for item in missing:
            print(f"  - {item}")
        sys.exit(1)


if __name__ == "__main__":
    main()
