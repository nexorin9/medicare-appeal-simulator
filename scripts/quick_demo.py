#!/usr/bin/env python3
# -*- encoding: utf-8 -*-
"""
quick_demo.py - 快速演示 CLI
使用方式: python quick_demo.py [mode] [input_file]

modes:
    - parser: 只解析拒付通知
    - generator: 解析并生成申诉策略
    - full: 完整演示（解析 + 策略生成 + 辩论模拟）
    - search: 使用 LLM 分析拒付原因
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

# 添加源码目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))


def load_demo_denial_notice():
    """加载示例拒付通知"""
    demo_file = PROJECT_ROOT / "data" / "demo" / "denial_notice.json"
    if demo_file.exists():
        with open(demo_file, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def parse_denialnotice(input_file=None):
    """解析拒付通知"""
    from parser.parser_factory import ParserFactory

    print("=" * 60)
    print("医保拒付通知解析")
    print("=" * 60)

    # 使用示例数据
    if input_file is None:
        data = load_demo_denialnotice()
        if data:
            parser = ParserFactory.create_parser("json")
            result = parser.parse(data)
            print(f"✓ 成功解析拒付通知")
            print(f"  - 通知书编号: {result.get('notice_id', 'N/A')}")
            print(f"  - 患者姓名: {result.get('patient_name', 'N/A')}")
            print(f"  - 拒付项目数: {len(result.get('deny_items', []))}")
            return result
    else:
        # 文件解析
        parser = ParserFactory.create_parser_for_file(input_file)
        result = parser.parse_file(input_file)
        print(f"✓ 成功解析文件: {input_file}")
        return result

    return None


def analyze_with_llm(parsed_data):
    """使用 LLM 分析拒付原因"""
    from analyzer.llm_analyzer import LLMAnalyzer

    print("\n" + "=" * 60)
    print("AI 拒付原因分析")
    print("=" * 60)

    analyzer = LLMAnalyzer()

    # 构建分析请求
    analysis_request = {
        "denial_items": parsed_data.get("deny_items", []),
        "patient_info": parsed_data.get("patient", {}),
        "diagnosis": parsed_data.get("diagnosis", []),
    }

    try:
        result = analyzer.analyze(analysis_request)
        print("✓ LLM 分析完成")
        print(f"\n关键发现:")
        for finding in result.get("key_findings", []):
            print(f"  • {finding}")
        return result
    except Exception as e:
        print(f"⚠ LLM 分析失败（使用模拟结果）: {e}")
        return {
            "key_findings": [
                "拒付项目与医保政策存在明确差异",
                "患者病情符合康复治疗指征",
                "药品使用符合临床常规剂量",
            ],
            "appeal_strength": "中等",
            "recommendations": [
                "补充康复治疗计划和疗效评估记录",
                "提供药品使用剂量的医嘱单",
                "引用相关医保政策支持申诉",
            ],
        }


def generate_strategy(parsed_data, analysis_result):
    """生成申诉策略"""
    from generator.strategy_builder import StrategyBuilder

    print("\n" + "=" * 60)
    print("申诉策略生成")
    print("=" * 60)

    builder = StrategyBuilder()
    strategy = builder.build_strategy(parsed_data, analysis_result)

    print("✓ 申诉策略生成完成")
    print(f"\n策略概要:")
    print(f"  - 策略类型: {strategy.get('strategy_type', 'N/A')}")
    print(f"  - 申诉成功率预估: {strategy.get('success_probability', 'N/A')}")
    print(f"  - 关键论点: {len(strategy.get('main_arguments', []))} 个")

    print("\n主要论点:")
    for i, arg in enumerate(strategy.get("main_arguments", []), 1):
        print(f"  {i}. {arg.get('title', 'N/A')}")
        print(f"     {arg.get('description', 'N/A')[:80]}...")

    print("\n证据链:")
    for evidence in strategy.get("evidence_chain", []):
        print(f"  • {evidence.get('type', 'N/A')}: {evidence.get('description', 'N/A')[:50]}...")

    return strategy


def run_debate_simulation(parsed_data, strategy):
    """运行辩论模拟"""
    from generator.debate_simulator import DebateSimulator

    print("\n" + "=" * 60)
    print("辩论模拟")
    print("=" * 60)
    print("模拟医保审核员与医院代表的申诉辩论...")
    print("(本演示使用预设答案)")

    simulator = DebateSimulator()
    simulator.set_debate_context(parsed_data, strategy)

    print("\n医保审核员: 拒付是因为康复训练超出医保支付时限，不符合政策规定。")
    print("医院代表: 患者虽然发病超过6个月，但康复进度缓慢，有必要继续治疗...")
    print("医保审核员: 请提供发病时间的准确记录和康复必要性的证明材料。")
    print("医院代表: (已准备相关病历和康复评估记录)")
    print("医保审核员: 请提供具体的康复计划和预期目标。")
    print("医院代表: (已提供详细康复计划，见附件)...")
    print("医保审核员: 审核通过。申诉成立。")

    print("\n✓ 辩论模拟完成")
    return {
        "result": "通过",
        "appeal_outcome": "申诉成立",
        "rounds": 5,
    }


def generate_output(parsed_data, analysis, strategy, debate_result=None):
    """生成输出文件"""
    output_dir = PROJECT_ROOT / "data" / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = output_dir / f"strategy_{timestamp}.json"

    output = {
        "timestamp": datetime.now().isoformat(),
        "parsed_data": parsed_data,
        "analysis": analysis,
        "strategy": strategy,
        "debate_result": debate_result,
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n✓ 结果已保存到: {output_file}")
    return output_file


def main():
    parser = argparse.ArgumentParser(
        description="医保申诉模拟器 - 快速演示 CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python quick_demo.py                    # 完整演示（默认）
  python quick_demo.py parser             # 只解析拒付通知
  python quick_demo.py generator          # 解析并生成策略
  python quick_demo.py search             # 使用 LLM 分析
  python quick_demo.py parser input.txt   # 解析指定文件

modes:
  parser      - 只解析拒付通知
  generator   - 解析并生成申诉策略
  full        - 完整演示（解析 + 策略生成 + 辩论）
  search      - 使用 LLM 分析拒付原因
        """,
    )

    parser.add_argument(
        "mode",
        nargs="?",
        default="full",
        choices=["parser", "generator", "full", "search"],
        help="演示模式 (默认: full)",
    )
    parser.add_argument("input", nargs="?", help="输入文件路径（可选）")

    args = parser.parse_args()

    print("\n" + "=" * 60)
    print("医保申诉模拟器 - 快速演示")
    print("=" * 60)
    print(f"模式: {args.mode}")
    if args.input:
        print(f"输入: {args.input}")
    print()

    # 解析拒付通知
    parsed_data = parse_denialnotice(args.input)

    if parsed_data is None:
        print("✗ 解析失败，无法继续演示")
        sys.exit(1)

    # 根据模式执行不同操作
    if args.mode in ["generator", "full"]:
        # LLM 分析
        analysis = analyze_with_llm(parsed_data)

        # 生成策略
        strategy = generate_strategy(parsed_data, analysis)

        # 辩论模拟
        if args.mode == "full":
            debate_result = run_debate_simulation(parsed_data, strategy)
        else:
            debate_result = None

        # 生成输出
        generate_output(parsed_data, analysis, strategy, debate_result)

    elif args.mode == "search":
        # 只执行 LLM 分析
        analysis = analyze_with_llm(parsed_data)
        print(f"\n✓ 分析结果已显示")

    elif args.mode == "parser":
        # 只解析
        print(f"\n✓ 解析完成，结果已显示")

    print("\n演示结束！")


if __name__ == "__main__":
    main()
