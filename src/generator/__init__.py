# generator module
"""申诉策略生成器模块 - 包含策略生成、CLI 工具和辩论模拟器等功能。"""

from .strategy_builder import (
    AppealStrategy,
    StrategyPoint,
    StrategyBuilder,
    get_strategy_builder,
    build_strategy,
)
from .debate_simulator import (
    DebateSimulator,
    DebateMessage,
    DebateTurn,
    DebateRoundResult,
    DebatePhase,
    DebateRecord,
    DebateTurnRecord,
    DebateStatistics,
    DebateStorage,
    AuditorRole,
    create_debate_simulator,
    get_debate_simulator,
    run_interactive_debate,
)

__all__ = [
    # Strategy builder - Data models
    "AppealStrategy",
    "StrategyPoint",
    # Strategy builder - Classes
    "StrategyBuilder",
    # Strategy builder - Convenience functions
    "get_strategy_builder",
    "build_strategy",
    # Debate simulator - Enums
    "DebateTurn",
    "DebateRoundResult",
    "DebatePhase",
    # Debate simulator - Data models
    "DebateMessage",
    "DebateTurnRecord",
    "DebateRecord",
    "DebateStatistics",
    # Debate simulator - Classes
    "DebateSimulator",
    "DebateStorage",
    "AuditorRole",
    # Debate simulator - Convenience functions
    "create_debate_simulator",
    "get_debate_simulator",
    "run_interactive_debate",
]
