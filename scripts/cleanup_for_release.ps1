# PowerShell 清理脚本 - 医保申诉模拟器发布准备
#
# 删除所有运行时数据、缓存、构建产物，确保项目可直接发布到 GitHub

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "清理脚本 - 医保申诉模拟器" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# 项目根目录
$scriptPath = Split-Path -Parent -Path $MyInvocation.MyCommand.Definition
$projectRoot = Split-Path -Parent -Path $scriptPath

Write-Host "项目根目录: $projectRoot" -ForegroundColor Yellow
Write-Host ""

# 函数：删除目录
function Remove-Directory {
    param ($path)
    if (Test-Path $path) {
        Remove-Item -Path $path -Recurse -Force
        Write-Host "  删除: $path" -ForegroundColor Green
    }
}

# 函数：删除 .pyc 文件
function Remove-PycFiles {
    param ($path)
    $pycFiles = Get-ChildItem -Path $path -Recurse -Include "*.pyc", "*.pyo" -File -ErrorAction SilentlyContinue
    if ($pycFiles) {
        $pycFiles | Remove-Item -Force
        Write-Host "  删除 $($pycFiles.Count) 个 .pyc/.pyo 文件" -ForegroundColor Green
    }
}

Write-Host "[步骤 1/7] 清理 __pycache__ 目录..." -ForegroundColor Yellow
Get-ChildItem -Path $projectRoot -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue | ForEach-Object {
    Remove-Directory $_.FullName
}
Write-Host "  完成" -ForegroundColor Green

Write-Host "[步骤 2/7] 删除 .pyc 和 .pyo 文件..." -ForegroundColor Yellow
Remove-PycFiles $projectRoot
Write-Host "  完成" -ForegroundColor Green

Write-Host "[步骤 3/7] 删除 .pytest_cache 目录..." -ForegroundColor Yellow
Remove-Directory "$projectRoot\.pytest_cache"
Write-Host "  完成" -ForegroundColor Green

Write-Host "[步骤 4/7] 删除 .mypy_cache 目录..." -ForegroundColor Yellow
Remove-Directory "$projectRoot\.mypy_cache"
Write-Host "  完成" -ForegroundColor Green

Write-Host "[步骤 5/7] 删除 logs 目录..." -ForegroundColor Yellow
Remove-Directory "$projectRoot\logs"
Write-Host "  完成" -ForegroundColor Green

Write-Host "[步骤 6/7] 删除临时文件夹..." -ForegroundColor Yellow
Remove-Directory "$projectRoot\data\temp_uploads"
Remove-Directory "$projectRoot\data\cache"
Write-Host "  完成" -ForegroundColor Green

Write-Host "[步骤 7/7] 删除 .env 文件..." -ForegroundColor Yellow
if (Test-Path "$projectRoot\.env") {
    Remove-Item -Path "$projectRoot\.env" -Force
    Write-Host "  删除: $projectRoot\.env" -ForegroundColor Green
} else {
    Write-Host "  .env 文件不存在，跳过" -ForegroundColor Green
}
Write-Host "  完成" -ForegroundColor Green

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "清理完成！" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "已删除:" -ForegroundColor Yellow
Write-Host "  - 所有 __pycache__ 目录"
Write-Host "  - 所有 .pyc 和 .pyo 文件"
Write-Host "  - .pytest_cache 目录"
Write-Host "  - .mypy_cache 目录"
Write-Host "  - logs 目录"
Write-Host "  - data/temp_uploads 目录"
Write-Host "  - data/cache 目录"
Write-Host "  - .env 文件"
Write-Host ""
Write-Host "保留的文件和目录:" -ForegroundColor Yellow
Write-Host "  - src/ - 源代码"
Write-Host "  - webapp/ - Web 应用"
Write-Host "  - tests/ - 测试文件"
Write-Host "  - docs/ - 文档"
Write-Host "  - data/ - 示例数据和规则文件"
Write-Host "  - scripts/ - 脚本文件"
Write-Host "  - README.md - 项目说明"
Write-Host "  - requirements.txt - 依赖列表"
Write-Host ""

# 验证清理后的结构
Write-Host "验证清理后的项目结构..." -ForegroundColor Cyan
python "$projectRoot\scripts\validate_structure.py"
