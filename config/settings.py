"""L5 配置层 —— 能力参数化与环境解耦。

面试讲点：
1. 配置与代码分离：capabilities 放在 caps.json，改设备/账号不用改测试代码。
2. 三层覆盖优先级：默认值 < 环境变量 < 命令行/fixture 显式覆盖。
3. 敏感信息（UDID / Team ID）虽在示例配置里，但支持环境变量注入，
   真实团队项目应改为密钥管理 + CI 变量，不进版本库。
4. 这是回答「换一台设备/换一个 App 怎么改」的标准答案：只动配置层。
"""
from __future__ import annotations

import json
import os
from pathlib import Path

CAPS_FILE = Path(__file__).with_name("caps.json")

# 环境变量 -> capability key。命名统一前缀 TNAS_，避免与其他项目冲突。
ENV_OVERRIDES = {
    "TNAS_UDID": "appium:udid",
    "TNAS_DEVICE_NAME": "appium:deviceName",
    "TNAS_BUNDLE_ID": "appium:bundleId",
    "TNAS_TEAM_ID": "appium:xcodeOrgId",
    "TNAS_WDA_BUNDLE_ID": "appium:updatedWDABundleId",
}


def appium_base_url() -> str:
    """Appium 服务地址，可用 TNAS_APPIUM_URL 覆盖（便于指向远程 Mac / CI runner）。"""
    return os.getenv("TNAS_APPIUM_URL", "http://127.0.0.1:4723").rstrip("/")


def load_caps(overrides: dict | None = None) -> dict:
    """加载 capabilities，按 默认值 -> 环境变量 -> 显式覆盖 依次生效。"""
    with CAPS_FILE.open(encoding="utf-8") as f:
        caps = json.load(f)

    for env_key, cap_key in ENV_OVERRIDES.items():
        value = os.getenv(env_key)
        if value:
            caps[cap_key] = value

    if overrides:
        caps.update({k: v for k, v in overrides.items() if v is not None})

    return caps


def bundle_id(overrides: dict | None = None) -> str:
    """当前被测 App 的 bundle id，供 app_state 等命令复用。"""
    return load_caps(overrides)["appium:bundleId"]


def device_udid(overrides: dict | None = None) -> str:
    return load_caps(overrides)["appium:udid"]
