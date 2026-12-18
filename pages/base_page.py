"""L2 页面对象层基类 —— 元素定位与通用操作。

面试讲点：
1. PO 模式：定位表达式与操作细节收敛在 pages/，用例只调用语义化方法；
   控件改版只改一处，避免「一个 locator 散落在 20 个用例里」。
2. iOS 定位优先级：accessibility id > -ios predicate string > -ios class chain
   > xpath。前两者基于原生属性，比 xpath 快且不易随布局变化而失效。
3. 定位库外置到 locators.json：抓完控件树填 JSON 即可扩展新页面，
   不需要改框架代码（开闭原则的具体落点）。
"""
from __future__ import annotations

import json
from pathlib import Path

from framework.driver import AppiumSession
from framework.waits import wait_until

LOCATORS_FILE = Path(__file__).with_name("locators.json")
_W3C_ELEMENT_KEY = "element-6066-11e4-a52e-4f735466cecf"


class LocatorNotConfigured(RuntimeError):
    """定位库里的占位值尚未替换为真实 locator。"""


class BasePage:
    """所有页面对象的父类；持有会话，不负责建会话（职责由 L4 承担）。"""

    section = ""

    def __init__(self, session: AppiumSession):
        self.session = session

    # ---- 定位库 ----
    @staticmethod
    def _locators() -> dict:
        with LOCATORS_FILE.open(encoding="utf-8") as f:
            return json.load(f)

    def locator(self, name: str) -> tuple[str, str]:
        entry = self._locators().get(self.section, {}).get(name)
        if not entry or "TODO" in str(entry.get("value", "")):
            raise LocatorNotConfigured(
                f"{self.section}.{name} 尚未配置真实 locator；"
                f"用 Appium Inspector 抓取控件树后填入 pages/locators.json")
        return entry["using"], entry["value"]

    # ---- 通用操作 ----
    def find(self, using: str, value: str) -> str:
        resp = self.session.post("/element", {"using": using, "value": value})
        val = resp.get("value", {})
        eid = val.get(_W3C_ELEMENT_KEY) if isinstance(val, dict) else val
        if not eid:
            raise RuntimeError(f"未找到元素: {using}={value!r} -> {str(val)[:300]}")
        return eid

    def find_elements(self, using: str, value: str) -> list[str]:
        resp = self.session.post("/elements", {"using": using, "value": value})
        out = []
        for item in resp.get("value", []):
            out.append(item.get(_W3C_ELEMENT_KEY) if isinstance(item, dict) else item)
        return out

    def click(self, using: str, value: str) -> None:
        self.session.post(f"/element/{self.find(using, value)}/click", {})

    def send_keys(self, using: str, value: str, text: str) -> None:
        self.session.post(f"/element/{self.find(using, value)}/value", {"text": text})

    def text(self, using: str, value: str) -> str:
        return self.session.get(f"/element/{self.find(using, value)}/text")["value"]

    def wait_visible(self, using: str, value: str, timeout: float = 10) -> str:
        """显式等待元素出现（L3 能力在 PO 层的复用）。"""
        return wait_until(lambda: self.find(using, value), timeout=timeout,
                          desc=f"元素出现 {using}={value!r}")

    def click_named(self, name: str) -> None:
        """用例层调用这个方法，只传语义名，不碰 locator。"""
        using, value = self.locator(name)
        self.click(using, value)

    # ---- 页面级信息 ----
    def page_source(self) -> str:
        return self.session.page_source()

    def screenshot_b64(self) -> str:
        return self.session.screenshot_b64()
