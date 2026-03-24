"""性能测试 - 测试缓存系统和并发性能。"""

import json
import logging
import os
import time
import unittest
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# 设置日志级别
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 确保测试前导入正确
import sys

# 添加 src 目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root / "medicare-appeal-simulator" / "src"))

from src.utils.cache import (
    PerformanceCache,
    TimingContext,
    ConcurrentExecutor,
    cached,
    cached_async,
    timing,
    generate_evidence_cache_key,
    generate_retrieval_cache_key,
    generate_llm_cache_key,
    get_cache,
    reset_cache,
)


class TestPerformanceCache(unittest.TestCase):
    """性能缓存测试类。"""

    def setUp(self):
        """设置测试环境。"""
        reset_cache()
        self.cache = get_cache()
        self.test_data = {"key": "value", "number": 123, "list": [1, 2, 3]}

    def tearDown(self):
        """清理测试环境。"""
        self.cache.clear()

    def test_basic_set_get(self):
        """测试基本的 set 和 get 操作。"""
        key = "test:key1"
        self.cache.set(key, self.test_data)

        result = self.cache.get(key)
        self.assertIsNotNone(result)
        self.assertEqual(result["key"], "value")
        self.assertEqual(result["number"], 123)

    def test_get_nonexistent_key(self):
        """测试获取不存在的键。"""
        result = self.cache.get("nonexistent:key")
        self.assertIsNone(result)

    def test_delete_key(self):
        """测试删除键。"""
        key = "test:delete"
        self.cache.set(key, self.test_data)
        self.assertIsNotNone(self.cache.get(key))

        self.cache.delete(key)
        self.assertIsNone(self.cache.get(key))

    def test_cache_expiry(self):
        """测试缓存过期。"""
        key = "test:expiry"
        self.cache.set(key, self.test_data, expiry=1)  # 1秒过期

        self.assertIsNotNone(self.cache.get(key))
        time.sleep(2)  # 等待过期
        self.assertIsNone(self.cache.get(key))

    def test_cache_stats(self):
        """测试缓存统计。"""
        key1 = "test:stat1"
        key2 = "test:stat2"

        # 首次获取应为 miss
        self.assertIsNone(self.cache.get(key1))
        # 获取应为 hit
        self.cache.set(key1, "value")
        self.cache.get(key1)
        # 获取不存在的键
        self.cache.get(key2)

        stats = self.cache.get_stats()
        self.assertEqual(stats.total_hits, 1)
        self.assertEqual(stats.total_misses, 2)
        self.assertGreater(stats.entry_count, 0)

    def test_large_data(self):
        """测试大容量数据缓存。"""
        # 生成大约 1MB 的数据
        large_data = {
            "data": "x" * (1024 * 1024),
            "metadata": {"size": 1024 * 1024, "type": "test"}
        }

        key = "test:large"
        self.cache.set(key, large_data)

        result = self.cache.get(key)
        self.assertIsNotNone(result)
        self.assertEqual(len(result["data"]), 1024 * 1024)

    def test_cache_cleanup(self):
        """测试缓存清理。"""
        # 添加多个键
        for i in range(10):
            self.cache.set(f"test:cleanup:{i}", {"index": i})

        # 清理
        self.cache.clear()

        # 验证所有键都被删除
        for i in range(10):
            self.assertIsNone(self.cache.get(f"test:cleanup:{i}"))


class TestTimingContext(unittest.TestCase):
    """计时器测试类。"""

    def test_timing_context(self):
        """测试计时上下文。"""
        start_time = time.time()

        with TimingContext("test_operation", logging.INFO):
            time.sleep(0.1)

        end_time = time.time()
        elapsed = end_time - start_time

        self.assertGreater(elapsed, 0.09)  # 至少 0.09 秒

    def test_timing_decorator(self):
        """测试计时装饰器。"""

        @timing("decorated_operation", logging.INFO)
        def slow_operation():
            time.sleep(0.1)
            return "done"

        result = slow_operation()
        self.assertEqual(result, "done")


class TestConcurrentExecutor(unittest.TestCase):
    """并发执行器测试类。"""

    def setUp(self):
        """设置测试环境。"""
        self.executor = ConcurrentExecutor(max_workers=4)

    def tearDown(self):
        """清理测试环境。"""
        self.executor.shutdown()

    def test_concurrent_execution(self):
        """测试并发执行。"""
        tasks = [
            (time.sleep, (0.1,), {}),
            (time.sleep, (0.1,), {}),
            (time.sleep, (0.1,), {}),
            (time.sleep, (0.1,), {}),
        ]

        start_time = time.time()
        results = self.executor.run_concurrent(tasks)
        elapsed = time.time() - start_time

        # 并发执行应比串行快（4个0.1秒串行需要0.4秒）
        self.assertLess(elapsed, 0.35)  # 允许一定误差
        self.assertEqual(len(results), 4)

    def test_concurrent_with_result(self):
        """测试并发执行返回结果。"""
        def add(a, b):
            return a + b

        tasks = [
            (add, (1, 2), {}),
            (add, (3, 4), {}),
            (add, (5, 6), {}),
        ]

        results = self.executor.run_concurrent(tasks)
        self.assertEqual(results, [3, 7, 11])

    def test_error_handling(self):
        """测试错误处理。"""
        def failing_func():
            raise ValueError("Intentional error")

        def successful_func():
            time.sleep(0.05)
            return "success"

        tasks = [
            (failing_func, (), {}),
            (successful_func, (), {}),
        ]

        results = self.executor.run_concurrent(tasks)
        # 失败的任务应返回 None
        self.assertIsNone(results[0])
        # 成功的任务应返回结果
        self.assertEqual(results[1], "success")


class TestCachedFunctions(unittest.TestCase):
    """缓存函数测试类。"""

    def setUp(self):
        """设置测试环境。"""
        reset_cache()
        self.call_count = 0
        self.cache = get_cache()  # 添加这行

    def tearDown(self):
        """清理测试环境。"""
        if hasattr(self, 'cache'):
            self.cache.clear()

    def test_cached_decorator(self):
        """测试缓存装饰器。"""

        @cached("test:cached_func", expiry=None)
        def expensive_function(x, y):
            self.call_count += 1
            return x + y

        # 第一次调用
        result1 = expensive_function(1, 2)
        self.assertEqual(result1, 3)
        self.assertEqual(self.call_count, 1)

        # 第二次调用应使用缓存
        result2 = expensive_function(1, 2)
        self.assertEqual(result2, 3)
        self.assertEqual(self.call_count, 1)  # 应该仍然是1

        # 不同参数应调用新函数
        result3 = expensive_function(2, 3)
        self.assertEqual(result3, 5)
        self.assertEqual(self.call_count, 2)

    def test_cache_key_generation(self):
        """测试缓存键生成。"""
        # 证据提取键
        key1 = generate_evidence_cache_key("test text", ["rule1", "rule2"])
        key2 = generate_evidence_cache_key("test text", ["rule1", "rule2"])
        key3 = generate_evidence_cache_key("different text", ["rule1", "rule2"])

        self.assertEqual(key1, key2)  # 相同参数应生成相同键
        self.assertNotEqual(key1, key3)  # 不同参数应生成不同键

        # 案例检索键
        retrieval_key1 = generate_retrieval_cache_key("材料不全", "缺手术记录", 10)
        retrieval_key2 = generate_retrieval_cache_key("材料不全", "缺手术记录", 10)
        self.assertEqual(retrieval_key1, retrieval_key2)

        # LLM 缓存键
        llm_key1 = generate_llm_cache_key("denial text", use_reasoning=True)
        llm_key2 = generate_llm_cache_key("denial text", use_reasoning=True)
        llm_key3 = generate_llm_cache_key("denial text", use_reasoning=False)
        self.assertEqual(llm_key1, llm_key2)
        self.assertNotEqual(llm_key1, llm_key3)


class TestCacheIntegration(unittest.TestCase):
    """缓存集成测试。"""

    def setUp(self):
        """设置测试环境。"""
        reset_cache()
        self.cache = get_cache()

    def tearDown(self):
        """清理测试环境。"""
        self.cache.clear()

    def test_end_to_end_workflow(self):
        """测试端到端工作流。"""
        # 注意：此测试使用独立 cache 实例以避免与其它测试冲突
        test_cache = PerformanceCache(cache_dir="cache_test", expiry_seconds=60)

        # 模拟性能优化工作流
        workflow_steps = []

        # 步骤1: 规则匹配（模拟）
        with TimingContext("规则匹配", logging.INFO):
            time.sleep(0.05)
            workflow_steps.append("规则匹配")

        # 步骤2: LLM 分析（带缓存）
        cache_key = generate_llm_cache_key("test denial notice", use_reasoning=False)
        cached_result = test_cache.get(cache_key)
        if cached_result is None:
            with TimingContext("LLM 分析", logging.INFO):
                time.sleep(0.1)  # 模拟 LLM 调用
                test_cache.set(cache_key, {"analysis": "done"})
            workflow_steps.append("LLM 分析")
        else:
            workflow_steps.append("LLM 分析 (缓存)")

        # 步骤3: 证据提取（带缓存）
        evidence_key = generate_evidence_cache_key("test medical text", None)
        evidence_result = test_cache.get(evidence_key)
        if evidence_result is None:
            with TimingContext("证据提取", logging.INFO):
                time.sleep(0.08)
                test_cache.set(evidence_key, [{"evidence": "extracted"}])
            workflow_steps.append("证据提取")
        else:
            workflow_steps.append("证据提取 (缓存)")

        # 步骤4: 案例检索（带缓存）
        retrieval_key = generate_retrieval_cache_key("材料不全", "缺证明材料", 5)
        retrieval_result = test_cache.get(retrieval_key)
        if retrieval_result is None:
            with TimingContext("案例检索", logging.INFO):
                time.sleep(0.06)
                test_cache.set(retrieval_key, [{"case": "found"}])
            workflow_steps.append("案例检索")
        else:
            workflow_steps.append("案例检索 (缓存)")

        # 验证工作流完成
        self.assertEqual(len(workflow_steps), 4)
        self.assertIn("规则匹配", workflow_steps)
        self.assertIn("LLM 分析", workflow_steps)

        # 验证缓存命中 - 检查条目数量而非命中率（因为每次运行都是新的 cache）
        stats = test_cache.get_stats()
        self.assertEqual(stats.entry_count, 3)  # 应该有3个缓存条目

        # 清理
        test_cache.clear()


class TestPerformanceSimulator(unittest.TestCase):
    """性能模拟器测试类。"""

    def test_latency_simulation(self):
        """测试延迟模拟。"""
        from src.utils.cache import LLMLatencySimulator

        simulator = LLMLatencySimulator(base_latency=0.1, variance=0.02)

        start = time.time()
        latency = simulator.simulate()
        elapsed = time.time() - start

        # 验证延迟时间
        self.assertGreaterEqual(elapsed, 0.08)
        self.assertLess(elapsed, 0.2)


def run_performance_benchmark():
    """运行性能基准测试。"""
    print("\n" + "=" * 60)
    print("性能基准测试")
    print("=" * 60)

    cache = PerformanceCache(cache_dir="cache_benchmark", expiry_seconds=60)

    # 测试 1: 基础性能
    print("\n[测试 1] 基础读写性能")
    data = {"test": "data" * 100}

    start = time.time()
    for i in range(100):
        cache.set(f"bench:key:{i}", data)
    write_time = time.time() - start
    print(f"  100次写入耗时: {write_time:.3f}秒")

    start = time.time()
    for i in range(100):
        cache.get(f"bench:key:{i}")
    read_time = time.time() - start
    print(f"  100次读取耗时: {read_time:.3f}秒")

    # 测试 2: 并发性能
    print("\n[测试 2] 并发性能")
    executor = ConcurrentExecutor(max_workers=8)

    start = time.time()
    tasks = [(lambda i: cache.get(f"bench:key:{i}"), (i,), {}) for i in range(50)]
    executor.run_concurrent(tasks)
    concurrent_time = time.time() - start
    print(f"  50次并发读取耗时: {concurrent_time:.3f}秒")

    executor.shutdown()

    # 测试 3: 缓存命中率
    print("\n[测试 3] 缓存命中率")
    stats = cache.get_stats()
    total = stats.total_hits + stats.total_misses
    if total > 0:
        hit_rate = stats.total_hits / total * 100
        print(f"  命中率: {hit_rate:.1f}%")
        print(f"  总命中: {stats.total_hits}, 总未命中: {stats.total_misses}")
    else:
        print("  无缓存统计")

    # 清理
    cache.clear()

    print("\n基准测试完成")


if __name__ == "__main__":
    # 运行单元测试
    unittest.main(verbosity=2)
