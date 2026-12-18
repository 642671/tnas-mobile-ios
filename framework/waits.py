"""L3 等待与断言层 —— 稳定性设计。

面试讲点：
1. 显式等待（轮询 + 超时）替代 sleep，是降低 flaky 用例的第一原则。
2. 谓词可注入，任何条件都能复用；超时消息带上下文，失败时能直接定位。
3. SoftAssert 软断言：一次执行收集多个失败点，适合冒烟页批量校验，
   避免「改一个错、跑一次、再报下一个错」。
"""
from __future__ import annotations

import time
from typing import Callable


class WaitTimeout(AssertionError):
    pass


def wait_until(predicate: Callable[[], object], timeout: float = 10,
               interval: float = 0.5, desc: str = "condition") -> object:
    """轮询直到谓词返回真值；返回该真值，超时抛 WaitTimeout。"""
    deadline = time.monotonic() + timeout
    last: object = None
    while time.monotonic() < deadline:
        try:
            last = predicate()
            if last:
                return last
        except Exception:  # 元素尚未出现等瞬时异常，继续轮询
            pass
        time.sleep(interval)
    raise WaitTimeout(f"等待超时 ({timeout}s): {desc}；最后一次结果: {last!r}")


class SoftAssert:
    """收集多个断言结果，最后一次性报告。"""

    def __init__(self):
        self.errors: list[str] = []

    def check(self, condition: bool, message: str) -> None:
        if not condition:
            self.errors.append(message)

    def check_equal(self, actual, expected, message: str) -> None:
        self.check(actual == expected, f"{message}: 期望 {expected!r}，实际 {actual!r}")

    def assert_all(self) -> None:
        if self.errors:
            raise AssertionError("软断言失败 " + str(len(self.errors)) + " 项:\n  - " +
                                 "\n  - ".join(self.errors))


def assert_app_foreground(session, bundle_id: str, timeout: float = 10) -> int:
    """等待 App 进入前台（app_state 4=前台运行）。"""
    return wait_until(lambda: session.app_state(bundle_id) == 4,
                      timeout=timeout, desc=f"{bundle_id} 进入前台")
