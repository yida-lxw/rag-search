import time
from functools import wraps

from loguru import logger


def get_time(f):
    """装饰器：统计函数执行时间（秒）"""

    @wraps(f)
    def inner(*arg, **kwarg):
        s_time = time.time()
        res = f(*arg, **kwarg)
        e_time = time.time()
        print('耗时：{:.2f}秒'.format(e_time - s_time))
        return res

    return inner


class Timer:
    """计时器类：用于统计各阶段执行时间"""

    def __init__(self, name: str = ""):
        self.name = name
        self.start_time = None
        self.end_time = None

    def __enter__(self):
        """进入上下文管理器"""
        self.start_time = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文管理器"""
        self.end_time = time.perf_counter()
        elapsed_ms = (self.end_time - self.start_time) * 1000
        logger.info(f"⏱️  {self.name}: {elapsed_ms:.2f} 毫秒")

    def elapsed_ms(self) -> float:
        """获取已经过的时间（毫秒）"""
        if self.end_time:
            return (self.end_time - self.start_time) * 1000
        else:
            return (time.perf_counter() - self.start_time) * 1000


def time_it(name: str = ""):
    """装饰器：统计函数执行时间（毫秒）"""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            timer_name = name or func.__name__
            start_time = time.perf_counter()
            result = func(*args, **kwargs)
            end_time = time.perf_counter()
            elapsed_ms = (end_time - start_time) * 1000
            logger.info(f"⏱️  {timer_name}: {elapsed_ms:.2f} 毫秒")
            return result

        return wrapper

    return decorator
