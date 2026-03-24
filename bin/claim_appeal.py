#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
医保申诉策略生成 CLI 工具

用法示例:
    # 生成策略（从文件）
    python bin/claim_appeal.py --input data/mock_data/deny_notice_material_sample.txt --output output/

    # 生成策略（从文本）
    python bin/claim_appeal.py --text "医院名称：XX医院..." --output output/

    # 交互式辩论模式
    python bin/claim_appeal.py --input data/mock_data/deny_notice_material_sample.txt --mode debate
"""

import logging
import os
import sys
import time
from pathlib import Path
from typing import Optional

import click
from tqdm import tqdm

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.parser.parser_factory import parse_file, parse_text
from src.analyzer.llm_analyzer import get_default_analyzer, LLMAnalysisResult
from src.generator.strategy_builder import build_strategy, get_strategy_builder, AppealStrategy
from src.generator.debate_simulator import (
    get_debate_simulator,
    run_interactive_debate,
    create_debate_simulator,
    DebateSimulator,
)
from version import VERSION

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class RichProgress:
    """ rich 风格的进度显示类 """

    def __init__(self, description: str = "", total: int = 100):
        self.description = description
        self.total = total
        self._progress = None

    def __enter__(self):
        self._progress = tqdm(
            total=self.total,
            desc=self.description,
            bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}]"
        )
        return self._progress

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._progress:
            self._progress.close()

    def update(self, n: int = 1):
        if self._progress:
            self._progress.update(n)

    def set_description(self, desc: str):
        if self._progress:
            self._progress.set_description(desc)


def print_success(message: str) -> None:
    """打印成功消息（绿色）"""
    click.secho(f"\u2713 {message}", fg="green")


def print_error(message: str) -> None:
    """打印错误消息（红色）"""
    click.secho(f"\u2717 {message}", fg="red")


def print_warning(message: str) -> None:
    """打印警告消息（黄色）"""
    click.secho(f"\u26a0\ufe0f {message}", fg="yellow")


def print_info(message: str) -> None:
    """打印信息消息（蓝色）"""
    click.secho(f"\u2139\ufe0f {message}", fg="blue")


def print_section(title: str) -> None:
    """打印分节标题"""
    click.echo(f"\n{click.style('=' * 60, dim=True)}")
    click.secho(f"  {title}", bold=True)
    click.echo(f"{click.style('=' * 60, dim=True)}")


def print_dim(message: str) -> None:
    """打印 dim 颜色的消息"""
    click.secho(message, dim=True)


@click.group()
@click.option(
    "--verbose", "-v",
    is_flag=True,
    help="显示详细日志",
)
@click.pass_context
def cli(ctx, verbose: bool):
    """医保申诉策略生成器 CLI 工具

    \b
    使用示例:
      # 从文件生成策略
      cliTool --input data/mock_data/deny_notice_material_sample.txt

      # 从文本生成策略
      cliTool --text "医院名称：XX医院..." --output output/

      # 交互式辩论模式
      cliTool --input input.txt --mode debate

      # 查看帮助
      cliTool --help
    """
    ctx.ensure_object(dict)

    # 设置日志级别
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        click.echo(click.style("详细日志已启用", dim=True))


@cli.command()
@click.option(
    "--input", "-i",
    type=click.Path(exists=True),
    help="拒付通知文件路径（支持 .txt, .pdf, .csv, .xlsx 等格式）",
)
@click.option(
    "--text", "-t",
    type=str,
    help="拒付通知文本内容",
)
@click.option(
    "--output", "-o",
    type=click.Path(),
    default="output",
    help="输出目录（默认: output）",
)
@click.option(
    "--llm",
    is_flag=True,
    help="启用 LLM 深度分析（需要配置 API Key）",
)
@click.option(
    "--rules-dir",
    type=click.Path(),
    default="",
    help="规则文件目录（默认使用内置规则）",
)
@click.option(
    "--personality",
    type=click.Choice(["strict", "standard", "lenient", "expert"]),
    default="standard",
    help="辩论模拟器中审核员性格（默认: standard）",
)
@click.pass_context
def strategy(ctx, input: str, text: str, output: str, llm: bool, rules_dir: str, personality: str):
    """生成申诉策略（默认模式）"""
    ctx.obj["mode"] = "strategy"
    ctx.obj["input"] = input
    ctx.obj["text"] = text
    ctx.obj["output"] = output
    ctx.obj["llm"] = llm
    ctx.obj["rules_dir"] = rules_dir
    ctx.obj["personality"] = personality

    # 验证输入
    if not input and not text:
        print_error("必须提供 --input 或 --text 参数")
        ctx.exit(1)

    try:
        run_strategy_mode(ctx)
    except FileNotFoundError as e:
        print_error(f"文件不存在: {e}")
        ctx.exit(1)
    except ValueError as e:
        print_error(f"参数错误: {e}")
        ctx.exit(1)
    except Exception as e:
        logger.exception(f"处理失败: {e}")
        print_error(f"处理失败: {e}")
        ctx.exit(1)


@cli.command()
@click.option(
    "--input", "-i",
    type=click.Path(exists=True),
    help="拒付通知文件路径",
)
@click.option(
    "--text", "-t",
    type=str,
    help="拒付通知文本内容",
)
@click.option(
    "--personality",
    type=click.Choice(["strict", "standard", "lenient", "expert"]),
    default="standard",
    help="辩论模拟器中审核员性格（默认: standard）",
)
@click.pass_context
def debate(ctx, input: str, text: str, personality: str):
    """交互式辩论模式"""
    ctx.obj["mode"] = "debate"
    ctx.obj["input"] = input
    ctx.obj["text"] = text
    ctx.obj["personality"] = personality

    # 验证输入
    if not input and not text:
        print_error("必须提供 --input 或 --text 参数")
        ctx.exit(1)

    try:
        run_debate_mode(ctx)
    except FileNotFoundError as e:
        print_error(f"文件不存在: {e}")
        ctx.exit(1)
    except ValueError as e:
        print_error(f"参数错误: {e}")
        ctx.exit(1)
    except Exception as e:
        logger.exception(f"处理失败: {e}")
        print_error(f"处理失败: {e}")
        ctx.exit(1)


@cli.command()
@click.pass_context
def wizard(ctx):
    """向导式交互流程"""
    click.echo(click.style("\n医保申诉策略生成器 - 向导模式", bold=True, fg="cyan"))
    click.echo("=" * 50)
    click.echo("本向导将引导您完成申诉策略生成的全过程。\n")

    # 步骤 1: 选择输入方式
    click.echo(click.style("步骤 1: 选择输入方式", bold=True))
    click.echo("  1. 从文件输入（推荐）")
    click.echo("  2. 直接输入文本")

    choice = click.prompt(
        "请选择 (1-2)",
        type=click.Choice(["1", "2"]),
        show_choices=False
    )

    input_data = None
    input_type = None

    if choice == "1":
        # 步骤 1a: 文件输入
        input_file = click.prompt(
            click.style("请输入拒付通知文件路径", fg="yellow"),
            type=click.Path(exists=True)
        )
        input_data = input_file
        input_type = "file"

        # 验证文件格式
        file_ext = Path(input_file).suffix.lower()
        if file_ext not in [".txt", ".pdf", ".csv", ".xlsx", ".xls"]:
            print_warning(f"不推荐的文件格式: {file_ext}")
            if not click.confirm("继续处理吗？", default=True):
                click.echo("操作已取消。")
                return

    else:
        # 步骤 1b: 文本输入
        click.echo(click.style("\n请输入拒付通知文本（按 Enter 结束，Ctrl+D 结束输入）:", fg="yellow"))
        lines = []
        try:
            while True:
                line = input()
                lines.append(line)
        except EOFError:
            pass

        input_data = "\n".join(lines)
        input_type = "text"

    # 步骤 2: 选择分析方式
    click.echo(click.style("\n步骤 2: 选择分析方式", bold=True))
    click.echo("  1. 基础分析（快速）")
    click.echo("  2. LLM 深度分析（推荐，需要 API Key）")

    analysis_choice = click.prompt(
        "请选择 (1-2)",
        type=click.Choice(["1", "2"]),
        show_choices=False
    )
    use_llm = analysis_choice == "2"

    # 步骤 3: 选择输出方式
    click.echo(click.style("\n步骤 3: 选择输出方式", bold=True))
    click.echo("  1. 仅显示结果（屏幕）")
    click.echo("  2. 保存到文件")
    click.echo("  3. 两者都做")

    output_choice = click.prompt(
        "请选择 (1-3)",
        type=click.Choice(["1", "2", "3"]),
        show_choices=False
    )

    output_dir = None
    if output_choice in ["2", "3"]:
        output_dir = click.prompt(
            click.style("请输入输出目录", fg="yellow"),
            type=click.Path(),
            default="output"
        )

    # 确认
    click.echo(click.style("\n步骤 4: 确认配置", bold=True))
    click.echo(f"输入来源: {click.style('文件' if input_type == 'file' else '文本', fg='cyan')}")
    click.echo(f"分析方式: {click.style('LLM 深度分析' if use_llm else '基础分析', fg='cyan')}")
    click.echo(f"输出方式: {click.style('保存文件' if output_choice in ['2', '3'] else '仅显示', fg='cyan')}")

    if not click.confirm("\n确认开始处理？", default=True):
        click.echo("操作已取消。")
        return

    # 执行分析
    click.echo(click.style("\n开始处理...", bold=True))
    process_with_config(
        input_data=input_data,
        input_type=input_type,
        use_llm=use_llm,
        output_dir=output_dir if output_choice in ["2", "3"] else None
    )


def process_with_config(input_data: str, input_type: str, use_llm: bool, output_dir: Optional[str]):
    """使用配置处理数据"""
    start_time = time.time()

    try:
        # 解析阶段
        click.echo(click.style("\n[1/4] 解析拒付通知...", fg="yellow"))
        with RichProgress(description="解析中", total=100) as progress:
            if input_type == "file":
                notice = parse_file(input_data)
            else:
                notice = parse_text(input_data, "text")
            time.sleep(0.5)  # 模拟处理时间
            progress.update(100)

        print_success("文件解析成功")
        print_info(f"医院: {notice.hospital_name or '未知'}")
        print_info(f"患者: {notice.patient_name or '未知'}")
        print_info(f"拒付金额: ¥{notice.deny_amount or 0:,.2f}")

        # 生成策略
        click.echo(click.style("\n[2/4] 生成申诉策略...", fg="yellow"))
        with RichProgress(description="生成策略", total=100) as progress:
            builder = get_strategy_builder()
            strategy = builder.build_strategy(
                denial_notice=notice,
                use_llm=use_llm,
                use_history=True,
            )
            time.sleep(1)  # 模拟处理时间
            progress.update(100)

        print_success("策略生成成功")

        # 显示结果
        click.echo(click.style("\n[3/4] 显示结果...", fg="yellow"))
        display_strategy(strategy)

        # 保存结果
        if output_dir:
            click.echo(click.style("\n[4/4] 保存结果...", fg="yellow"))
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)

            json_path = strategy.save_to_file(str(output_path))
            print_success(f"结果已保存到: {json_path}")

        elapsed = time.time() - start_time
        print_success(f"\n所有步骤完成！耗时: {elapsed:.2f} 秒")

    except Exception as e:
        logger.exception(f"处理失败: {e}")
        print_error(f"处理失败: {e}")


def display_strategy(strategy: AppealStrategy) -> None:
    """显示策略结果（增强版）"""
    print_section("申诉策略生成结果")

    click.echo(f"\n{click.style('📝 基本信息:', bold=True)}")
    click.echo(f"   策略编号: {click.style(strategy.strategy_id, fg='cyan')}")
    click.echo(f"   拒付类型: {click.style(strategy.denial_type, fg='yellow')}")
    click.echo(f"   拒付原因: {strategy.denial_reason[:100]}...")
    click.echo(f"   拒付金额: {click.style(f'¥{strategy.denial_amount:,.2f}', fg='green')}")

    click.echo(f"\n{click.style('📊 规则匹配结果:', bold=True)}")
    if strategy.rule_match_results:
        for i, match in enumerate(strategy.rule_match_results[:5], 1):
            score_style = "green" if match.match_score >= 80 else ("yellow" if match.match_score >= 50 else "red")
            click.echo(f"   {i}. {match.rule_name} ({click.style(f'匹配度: {match.match_score:.1f}%', fg=score_style)})")
    else:
        print_dim("   未匹配到任何规则")

    click.echo(f"\n{click.style('🤖 LLM 分析:', bold=True)}")
    if strategy.llm_analysis:
        click.echo(f"   置信度: {click.style(f'{strategy.llm_analysis.confidence_score:.1f}%', fg='cyan')}")
        if strategy.llm_analysis.medical_explanation:
            exp = strategy.llm_analysis.medical_explanation[:100] if strategy.llm_analysis.medical_explanation else '无'
            click.echo(f"   医学解释: {exp}")
    else:
        print_dim("   LLM 分析未启用或失败")

    click.echo(f"\n{click.style('⚖️  策略要点 (共 {} 条):', bold=True).format(len(strategy.strategy_points))}")
    for i, point in enumerate(strategy.strategy_points[:7], 1):
        click.echo(f"   {i}. [{click.style(point.point_type, fg='cyan')}] {point.title}")
        click.echo(f"      {point.content[:80]}...")

    click.echo(f"\n{click.style('📚 相似成功案例:', bold=True)}")
    if strategy.similar_cases:
        for i, case_result in enumerate(strategy.similar_cases[:3], 1):
            case = case_result.case
            click.echo(f"   {i}. {case.case_id}: {case.appeal_result} ({click.style(f'相关性: {case_result.relevance_score:.1f}%', fg='cyan')})")
    else:
        print_dim("   未找到相似案例")

    click.echo(f"\n{click.style('📈 综合评估:', bold=True)}")
    click.echo(f"   申诉成功率预测: {click.style(f'{strategy.success_probability:.1f}%', fg='green' if strategy.success_probability > 50 else 'yellow')}")
    click.echo(f"   策略置信度: {click.style(f'{strategy.confidence_score:.1f}%', fg='cyan')}")
    risk_style = "green" if strategy.risk_level == "低" else ("yellow" if strategy.risk_level == "中" else "red")
    click.echo(f"   风险等级: {click.style(strategy.risk_level, fg=risk_style)}")


def run_strategy_mode(ctx) -> None:
    """运行策略生成模式"""
    args = ctx.obj

    print_section("医保申诉策略生成模式")

    # 解析拒付通知
    print(f"\n步骤 1: 解析拒付通知")

    if args.get("input"):
        print(f"正在解析文件: {args['input']}")
        notice = parse_file(args["input"])
        print_success("文件解析成功")
    else:
        print("正在解析文本...")
        notice = parse_text(args["text"], "text")
        print_success("文本解析成功")

    # 显示解析结果
    print(f"\n解析得到的信息:")
    print(f"   医院名称: {notice.hospital_name or '未知'}")
    print(f"   患者姓名: {notice.patient_name or '未知'}")
    print(f"   病历号: {notice.medical_record_id or '未知'}")
    print(f"   拒付金额: ¥{notice.deny_amount or 0:,.2f}")

    # 构建策略
    print_section("步骤 2: 生成申诉策略")

    builder = get_strategy_builder(rules_dir=args.get("rules_dir", ""))
    strategy = builder.build_strategy(
        denial_notice=notice,
        medical_evidence=None,
        use_llm=args.get("llm", False),
        use_history=True,
    )

    print_success("策略生成成功")

    # 显示结果
    display_strategy(strategy)

    # 保存策略
    output_dir = args.get("output", "output")
    save_strategy(strategy, output_dir)

    print_success("所有步骤完成！")


def run_debate_mode(ctx) -> None:
    """运行交互式辩论模式"""
    args = ctx.obj
    print_section("医保申诉交互式辩论模式")

    # 解析拒付通知
    print(f"\n步骤 1: 解析拒付通知")

    if args.get("input"):
        print(f"正在解析文件: {args['input']}")
        notice = parse_file(args["input"])
        print_success("文件解析成功")
    else:
        print("正在解析文本...")
        notice = parse_text(args["text"], "text")
        print_success("文本解析成功")

    # 提取消息
    denial_type = notice.deny_reasons[0] if notice.deny_reasons else "未知"
    denial_reason = "\n".join(notice.deny_reasons) if notice.deny_reasons else "无详细说明"

    print(f"\n拒付类型: {denial_type}")
    print(f"拒付金额: ¥{notice.deny_amount or 0:,.2f}")

    # 启动辩论
    print_section("步骤 2: 启动辩论模拟器")
    print(f"\n审核员性格: {args['personality']}")

    # 运行交互式辩论
    run_interactive_debate(
        denial_type=denial_type,
        denial_reason=denial_reason,
        auditor_personality=args["personality"],
    )

    print_success("辩论模式结束")


def save_strategy(strategy, output_dir: str) -> None:
    """保存策略到文件"""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # 保存 JSON
    json_path = strategy.save_to_file(str(output_path))
    print_success(f"策略已保存到: {json_path}")


@cli.command()
@click.pass_context
def examples(ctx):
    """显示使用示例"""
    click.echo(click.style("\n使用示例", bold=True, fg="cyan"))
    click.echo("=" * 50)

    examples = [
        ("从文件生成策略", "claim_appeal strategy --input data/mock_data/deny_notice_sample.txt"),
        ("从文本生成策略", 'claim_appeal strategy --text "医院名称：XX医院..."'),
        ("保存到指定目录", "claim_appeal strategy --input input.txt --output my_output/"),
        ("启用 LLM 分析", "claim_appeal strategy --input input.txt --llm"),
        ("交互式辩论模式", "claim_appeal debate --input input.txt"),
        ("向导模式", "claim_appeal wizard"),
        ("查看版本", "claim_appeal --version"),
        ("详细日志", "claim_appeal --verbose strategy --input input.txt"),
    ]

    for desc, cmd in examples:
        click.echo(f"\n{click.style(desc, fg='yellow')}")
        click.echo(f"  {click.style(cmd, dim=True)}")

    click.echo("\n")


@cli.command()
@click.pass_context
def version(ctx):
    """显示版本信息"""
    click.echo(f"医保申诉策略生成器 CLI v{VERSION}")


if __name__ == "__main__":
    cli()
