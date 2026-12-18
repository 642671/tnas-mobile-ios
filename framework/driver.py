"""L4 驱动/会话层 —— 封装 W3C WebDriver 协议与会话生命周期。

面试讲点：
1. 为什么用标准库 urllib 而不是 Appium-Python-Client：本项目刻意展示
   「理解协议层」——建会话、取页面源、截图都是普通 HTTP 请求；换官方
   client 只需替换本文件，上层 fixtures / PO / 用例完全不动（分层价值）。
2. 上下文管理器 with：保证异常路径也一定 DELETE 会话，不泄漏真机占用。
3. 超时分层：会话创建 360s（首次要构建+签名 WDA 2-5 分钟），普通命令 60s。
   这是实测 code 65 / 客户端提前断开之后定下的，不是拍脑袋。
4. 错误包装：把 HTTP 错误体读出来拼进异常，排障不靠猜日志。
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

from config.settings import appium_base_url, load_caps


class AppiumError(RuntimeError):
    """Appium 请求失败，消息里带完整响应体片段。"""


def _request(method: str, url: str, payload: dict | None = None, timeout: int = 60) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode()[:1500]
        raise AppiumError(f"{method} {url} -> HTTP {e.code}: {body}") from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise AppiumError(f"{method} {url} -> {e}") from e


class AppiumSession:
    """一次真机会话；用 with 语句使用。"""

    def __init__(self, caps: dict | None = None, base_url: str | None = None,
                 session_timeout: int = 360, command_timeout: int = 60):
        self.caps = caps if caps is not None else load_caps()
        self.base_url = base_url or appium_base_url()
        self.session_timeout = session_timeout
        self.command_timeout = command_timeout
        self.session_id: str | None = None

    # ---- 生命周期（L4 的核心职责）----
    def create(self) -> "AppiumSession":
        payload = {"capabilities": {"alwaysMatch": self.caps, "firstMatch": [{}]}}
        result = _request("POST", f"{self.base_url}/session", payload,
                          timeout=self.session_timeout)
        value = result.get("value", {})
        sid = value.get("sessionId")
        if not sid:
            raise AppiumError(f"会话创建未返回 sessionId: {str(value)[:800]}")
        self.session_id = sid
        return self

    def close(self) -> None:
        if self.session_id:
            try:
                _request("DELETE", f"{self.base_url}/session/{self.session_id}",
                         timeout=self.command_timeout)
            finally:
                self.session_id = None

    def __enter__(self) -> "AppiumSession":
        return self.create()

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    # ---- 命令封装 ----
    def _path(self, path: str) -> str:
        if not self.session_id:
            raise AppiumError("会话尚未创建")
        return f"{self.base_url}/session/{self.session_id}{path}"

    def get(self, path: str, timeout: int | None = None) -> dict:
        return _request("GET", self._path(path), timeout=timeout or self.command_timeout)

    def post(self, path: str, payload: dict | None = None,
             timeout: int | None = None) -> dict:
        return _request("POST", self._path(path), payload,
                        timeout=timeout or self.command_timeout)

    def page_source(self) -> str:
        return self.get("/source")["value"]

    def screenshot_b64(self) -> str:
        return self.get("/screenshot")["value"]

    def app_state(self, bundle_id: str) -> int:
        return self.post("/appium/device/app_state", {"bundleId": bundle_id})["value"]

    def find_element(self, using: str, value: str) -> str:
        """返回 W3C element id，供 PO 层继续操作。"""
        resp = self.post("/element", {"using": using, "value": value})
        return resp["value"]["element-6066-11e4-a52e-4f735466cecf"]


def server_status(base_url: str | None = None, timeout: int = 5) -> dict | None:
    """探测 Appium 是否就绪，供 preflight 使用。"""
    try:
        return _request("GET", f"{base_url or appium_base_url()}/status", timeout=timeout)
    except AppiumError:
        return None
