"""缓存系统 - 为 LLM 调用、证据提取和案例检索提供性能优化。

提供：
- 基于 diskcache 的持久化缓存
- LLM 调用结果缓存
- 证据提取结果缓存
- 案例检索结果缓存
- 可配置的缓存过期策略
"""

import hashlib
import json
import logging
import os
import pickle
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from functools import wraps
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, TypeVar, cast

from diskcache import Cache as DiskCache

# 配置日志
logger = logging.getLogger(__name__)

# 缓存目录配置
CACHE_DIR = os.environ.get('CACHE_DIR', 'cache')
CACHE_EXPIRY_SECONDS = int(os.environ.get('CACHE_EXPIRY_SECONDS', 24 * 3600))  # 默认24小时


@dataclass
class CacheStats:
    """缓存统计信息。"""
    total_hits: int = 0
    total_misses: int = 0
    total_size_bytes: int = 0
    entry_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            'total_hits': self.total_hits,
            'total_misses': self.total_misses,
            'total_size_bytes': self.total_size_bytes,
            'entry_count': self.entry_count,
        }


# 全局缓存实例
_default_cache: Optional['PerformanceCache'] = None


class PerformanceCache:
    """高性能缓存管理器 - 使用 diskcache 实现持久化缓存。"""

    def __init__(self, cache_dir: str = CACHE_DIR, expiry_seconds: int = CACHE_EXPIRY_SECONDS):
        """初始化缓存管理器。

        Args:
            cache_dir: 缓存目录
            expiry_seconds: 缓存过期时间（秒）
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.expiry_seconds = expiry_seconds
        self._cache: Optional[DiskCache] = None
        self._stats = CacheStats()

        # 初始化 diskcache
        self._init_cache()

    def _init_cache(self) -> None:
        """初始化 diskcache 实例。"""
        try:
            self._cache = DiskCache(self.cache_dir)
            # 清理过期条目（兼容不同版本的 diskcache）
            try:
                self._cache.evict(tag=None)
            except TypeError:
                # 旧版本的 diskcache 不需要 tag 参数
                pass
        except Exception as e:
            logger.error(f"初始化缓存失败: {e}")
            self._cache = None

    def _get_cache_instance(self) -> Optional[DiskCache]:
        """获取缓存实例，如不可用则返回 None。"""
        if self._cache is None:
            try:
                self._init_cache()
            except Exception as e:
                logger.warning(f"缓存不可用: {e}")
                return None
        return self._cache

    def _generate_key(self, prefix: str, *args, **kwargs) -> str:
        """生成缓存键。

        Args:
            prefix: 键前缀
            *args: 位置参数
            **kwargs: 关键字参数

        Returns:
            MD5 哈希键
        """
        # 将参数序列化为字符串
        key_data = {
            'args': str(args),
            'kwargs': str(sorted(kwargs.items())),
            'prefix': prefix
        }
        key_str = json.dumps(key_data, sort_keys=True)

        # 生成 MD5 哈希
        hash_value = hashlib.md5(key_str.encode('utf-8')).hexdigest()[:16]

        return f"{prefix}:{hash_value}"

    def get(self, key: str) -> Optional[Any]:
        """从缓存获取值。

        Args:
            key: 缓存键

        Returns:
            缓存值或 None
        """
        cache = self._get_cache_instance()
        if cache is None:
            return None

        try:
            if key in cache:
                self._stats.total_hits += 1
                return cache.get(key)
            else:
                self._stats.total_misses += 1
                return None
        except Exception as e:
            logger.warning(f"缓存读取失败: {e}")
            self._stats.total_misses += 1
            return None

    def set(self, key: str, value: Any, expiry: Optional[int] = None) -> bool:
        """设置缓存值。

        Args:
            key: 缓存键
            value: 缓存值
            expiry: 过期时间（秒），None 使用默认值

        Returns:
            True 如果成功
        """
        cache = self._get_cache_instance()
        if cache is None:
            return False

        try:
            if expiry is None:
                expiry = self.expiry_seconds
            cache.set(key, value, expire=expiry)
            return True
        except Exception as e:
            logger.warning(f"缓存写入失败: {e}")
            return False

    def delete(self, key: str) -> bool:
        """删除缓存键。

        Args:
            key: 缓存键

        Returns:
            True 如果成功
        """
        cache = self._get_cache_instance()
        if cache is None:
            return False

        try:
            if key in cache:
                del cache[key]
            return True
        except Exception as e:
            logger.warning(f"缓存删除失败: {e}")
            return False

    def clear(self) -> bool:
        """清空所有缓存。

        Returns:
            True 如果成功
        """
        cache = self._get_cache_instance()
        if cache is None:
            return False

        try:
            cache.clear()
            self._stats = CacheStats()
            return True
        except Exception as e:
            logger.warning(f"清空缓存失败: {e}")
            return False

    def get_stats(self) -> CacheStats:
        """获取缓存统计信息。

        Returns:
            CacheStats 对象
        """
        cache = self._get_cache_instance()
        if cache is None:
            return self._stats

        try:
            # 获取缓存目录大小
            total_size = 0
            entry_count = 0
            for item in cache.iterkeys():
                entry_count += 1
                try:
                    total_size += len(pickle.dumps(cache.get(item)))
                except:
                    pass

            self._stats.total_size_bytes = total_size
            self._stats.entry_count = entry_count
        except Exception as e:
            logger.warning(f"获取缓存统计失败: {e}")

        return self._stats

    def cleanup_expired(self) -> int:
        """清理过期条目。

        Returns:
            清理的条目数量
        """
        cache = self._get_cache_instance()
        if cache is None:
            return 0

        try:
            # 获取所有键
            keys = list(cache.iterkeys())

            # 统计过期条目
            expired_count = 0
            for key in keys:
                if cache.get(key) is None and key in cache:
                    # 条目已过期
                    expired_count += 1

            # 实际清理
            cache.invalidate()

            return expired_count
        except Exception as e:
            logger.warning(f"清理过期条目失败: {e}")
            return 0


def get_cache() -> PerformanceCache:
    """获取全局默认缓存实例。

    Returns:
        PerformanceCache 实例
    """
    global _default_cache
    if _default_cache is None:
        _default_cache = PerformanceCache()
    return _default_cache


def reset_cache() -> None:
    """重置全局缓存（用于测试）。"""
    global _default_cache
    _default_cache = None


# 缓存装饰器
T = TypeVar('T')


def cached(prefix: str, expiry: Optional[int] = None):
    """缓存装饰器。

    Args:
        prefix: 缓存键前缀
        expiry: 过期时间（秒）

    Returns:
        装饰器函数
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs):
            cache = get_cache()

            # 生成缓存键
            cache_key = cache._generate_key(prefix, args, kwargs)

            # 尝试从缓存获取
            cached_value = cache.get(cache_key)
            if cached_value is not None:
                logger.debug(f"缓存命中: {cache_key}")
                return cached_value

            # 执行函数
            result = func(*args, **kwargs)

            # 存入缓存
            cache.set(cache_key, result, expiry)

            return result

        return wrapper

    return decorator


def cached_async(prefix: str, expiry: Optional[int] = None):
    """异步缓存装饰器。

    Args:
        prefix: 缓存键前缀
        expiry: 过期时间（秒）

    Returns:
        异步装饰器函数
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            cache = get_cache()

            # 生成缓存键
            cache_key = cache._generate_key(prefix, args, kwargs)

            # 尝试从缓存获取
            cached_value = cache.get(cache_key)
            if cached_value is not None:
                logger.debug(f"缓存命中: {cache_key}")
                return cached_value

            # 执行函数
            result = await func(*args, **kwargs)

            # 存入缓存
            cache.set(cache_key, result, expiry)

            return result

        return wrapper

    return decorator


# LLM 缓存
class LLMLatencySimulator:
    """LLM 调用延迟模拟器 - 用于性能测试。"""

    def __init__(self, base_latency: float = 2.0, variance: float = 0.5):
        """初始化模拟器。

        Args:
            base_latency: 基础延迟（秒）
            variance: 延迟方差
        """
        self.base_latency = base_latency
        self.variance = variance

    def simulate(self) -> float:
        """模拟 LLM 调用延迟。

        Returns:
            模拟的延迟时间（秒）
        """
        import random
        import time

        # 简单延迟模拟
        latency = self.base_latency + random.uniform(-self.variance, self.variance)
        latency = max(0.1, latency)  # 最小延迟 0.1 秒
        time.sleep(latency)

        return latency


# 函数调用计时器
class TimingContext:
    """性能计时上下文管理器。"""

    def __init__(self, operation_name: str, log_level: int = logging.DEBUG):
        """初始化计时器。

        Args:
            operation_name: 操作名称
            log_level: 日志级别
        """
        self.operation_name = operation_name
        self.log_level = log_level
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
        self.logger = logging.getLogger(__name__)

    def __enter__(self):
        """进入上下文，开始计时。"""
        self.start_time = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文，结束计时并记录日志。"""
        self.end_time = time.time()
        duration = self.end_time - self.start_time if self.start_time else 0
        self.logger.log(self.log_level, f"[耗时] {self.operation_name}: {duration:.3f}秒")
        return False

    @property
    def elapsed(self) -> float:
        """已耗时（秒）。

        Returns:
            从开始到现在的时间（秒）
        """
        if self.start_time is None:
            return 0
        if self.end_time:
            return self.end_time - self.start_time
        return time.time() - self.start_time


def timing(operation_name: str, log_level: int = logging.DEBUG):
    """性能计时装饰器。

    Args:
        operation_name: 操作名称
        log_level: 日志级别

    Returns:
        装饰器函数
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs):
            with TimingContext(operation_name, log_level):
                return func(*args, **kwargs)

        return wrapper

    return decorator


# 并发工具
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager


class ConcurrentExecutor:
    """并发执行器 - 提供简单的多线程执行能力。"""

    def __init__(self, max_workers: int = 4):
        """初始化并发执行器。

        Args:
            max_workers: 最大线程数
        """
        self.max_workers = max_workers
        self._executor: Optional[ThreadPoolExecutor] = None
        self._lock = threading.Lock()

    @contextmanager
    def executor(self):
        """获取线程池执行器（上下文管理器）。

        Yields:
            ThreadPoolExecutor 实例
        """
        with self._lock:
            if self._executor is None:
                self._executor = ThreadPoolExecutor(max_workers=self.max_workers)
            yield self._executor
            # 不自动关闭，由外部控制

    def run_concurrent(self, tasks: List[tuple]) -> List[Any]:
        """并发执行多个任务。

        Args:
            tasks: 任务列表，每个任务为 (func, args, kwargs) 元组

        Returns:
            结果列表
        """
        results = []

        with self.executor() as executor:
            # 提交所有任务
            future_to_index = {}
            for i, (func, args, kwargs) in enumerate(tasks):
                future = executor.submit(func, *args, **kwargs)
                future_to_index[future] = i
                results.append(None)  # 占位

            # 收集结果
            for future in as_completed(future_to_index):
                index = future_to_index[future]
                try:
                    results[index] = future.result()
                except Exception as e:
                    logger.error(f"任务执行失败 (索引 {index}): {e}")
                    results[index] = None

        return results

    def shutdown(self) -> None:
        """关闭执行器。"""
        with self._lock:
            if self._executor:
                self._executor.shutdown(wait=True)
                self._executor = None


# 全局并发执行器
_default_executor: Optional[ConcurrentExecutor] = None


def get_executor(max_workers: int = 4) -> ConcurrentExecutor:
    """获取全局默认并发执行器。

    Args:
        max_workers: 最大线程数

    Returns:
        ConcurrentExecutor 实例
    """
    global _default_executor
    if _default_executor is None:
        _default_executor = ConcurrentExecutor(max_workers=max_workers)
    return _default_executor


def reset_executor() -> None:
    """重置全局并发执行器。"""
    global _default_executor
    if _default_executor:
        _default_executor.shutdown()
    _default_executor = None


# 证据提取缓存键生成
def generate_evidence_cache_key(medical_text: str, rules_info: Optional[List] = None) -> str:
    """生成证据提取缓存键。

    Args:
        medical_text: 医疗文本
        rules_info: 规则信息

    Returns:
        缓存键字符串
    """
    data = {
        'text_hash': hashlib.md5(medical_text.encode('utf-8')).hexdigest()[:16],
        'rules': str(rules_info or []),
    }
    return f"evidence:{json.dumps(data, sort_keys=True)}"


# 案例检索缓存键生成
def generate_retrieval_cache_key(
    denial_type: str,
    denial_reason: str,
    limit: int = 10
) -> str:
    """生成案例检索缓存键。

    Args:
        denial_type: 拒付类型
        denial_reason: 拒付原因
        limit: 返回数量限制

    Returns:
        缓存键字符串
    """
    data = {
        'denial_type': denial_type,
        'denial_reason': denial_reason,
        'limit': limit,
    }
    return f"retrieval:{json.dumps(data, sort_keys=True)}"


# LLM 分析缓存键生成
def generate_llm_cache_key(
    denial_text: str,
    use_reasoning: bool = True,
    with_evidence: bool = False,
    evidence_hash: Optional[str] = None
) -> str:
    """生成 LLM 分析缓存键。

    Args:
        denial_text: 拒付文本
        use_reasoning: 是否使用推理
        with_evidence: 是否包含证据
        evidence_hash: 证据哈希

    Returns:
        缓存键字符串
    """
    data = {
        'text_hash': hashlib.md5(denial_text.encode('utf-8')).hexdigest()[:16],
        'reasoning': use_reasoning,
        'with_evidence': with_evidence,
        'evidence_hash': evidence_hash or 'none',
    }
    return f"llm:{json.dumps(data, sort_keys=True)}"


# 优化版本的证据提取器（带缓存）
class CachedEvidenceExtractor:
    """带缓存的证据提取器包装器。"""

    def __init__(self, extractor):
        """初始化包装器。

        Args:
            extractor: 原始 EvidenceExtractor 实例
        """
        self.extractor = extractor
        self.cache = get_cache()

    def extract_from_text(
        self,
        medical_text: str,
        rules: Optional[List] = None,
        use_cache: bool = True
    ) -> List[Any]:
        """从电子病历文本中提取证据（带缓存）。

        Args:
            medical_text: 电子病历文本
            rules: 相关拒付规则列表
            use_cache: 是否使用缓存

        Returns:
            提取的证据项列表
        """
        if not use_cache:
            return self.extractor.extract_from_text(medical_text, rules)

        # 生成缓存键
        cache_key = generate_evidence_cache_key(medical_text, rules)

        # 尝试从缓存获取
        cached_value = self.cache.get(cache_key)
        if cached_value is not None:
            logger.debug(f"证据提取缓存命中")
            return cached_value

        # 执行提取
        result = self.extractor.extract_from_text(medical_text, rules)

        # 存入缓存
        self.cache.set(cache_key, result)

        return result


# 优化版本的案例检索器（带缓存）
class CachedCaseRetriever:
    """带缓存的案例检索器包装器。"""

    def __init__(self, retriever):
        """初始化包装器。

        Args:
            retriever: 原始 CaseRetriever 实例
        """
        self.retriever = retriever
        self.cache = get_cache()

    def retrieve_similar_cases(
        self,
        denial_type: str,
        denial_reason: str,
        limit: int = 10,
        use_cache: bool = True
    ) -> List[Any]:
        """检索相似案例（带缓存）。

        Args:
            denial_type: 拒付类型
            denial_reason: 拒付原因
            limit: 返回数量限制
            use_cache: 是否使用缓存

        Returns:
            检索结果列表
        """
        if not use_cache:
            return self.retriever.retrieve_similar_cases(denial_type, denial_reason, limit)

        # 生成缓存键
        cache_key = generate_retrieval_cache_key(denial_type, denial_reason, limit)

        # 尝试从缓存获取
        cached_value = self.cache.get(cache_key)
        if cached_value is not None:
            logger.debug(f"案例检索缓存命中")
            return cached_value

        # 执行检索
        result = self.retriever.retrieve_similar_cases(denial_type, denial_reason, limit)

        # 存入缓存
        self.cache.set(cache_key, result)

        return result


# 优化版本的 LLM 分析器（带缓存）
class CachedLLMAnalyzer:
    """带缓存的 LLM 分析器包装器。"""

    def __init__(self, analyzer):
        """初始化包装器。

        Args:
            analyzer: 原始 LLMDenialAnalyzer 实例
        """
        self.analyzer = analyzer
        self.cache = get_cache()

    def analyze_deny_notice(
        self,
        deny_text: str,
        use_reasoning: bool = True,
        use_cache: bool = True
    ) -> Any:
        """分析拒付通知（带缓存）。

        Args:
            deny_text: 拒付通知文本
            use_reasoning: 是否使用推理
            use_cache: 是否使用缓存

        Returns:
            分析结果
        """
        if not use_cache:
            return self.analyzer.analyze_deny_notice(deny_text, use_reasoning)

        # 生成缓存键
        cache_key = generate_llm_cache_key(deny_text, use_reasoning)

        # 尝试从缓存获取
        cached_value = self.cache.get(cache_key)
        if cached_value is not None:
            logger.debug(f"LLM 分析缓存命中")
            # 从字典恢复对象
            result_dict = cached_value
            # 简单返回字典格式（实际使用时需要转换）
            return result_dict

        # 执行分析
        result = self.analyzer.analyze_deny_notice(deny_text, use_reasoning)

        # 存入缓存（存储为字典）
        self.cache.set(cache_key, result.to_dict())

        return result
