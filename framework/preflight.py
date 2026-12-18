"""L6 基础设施（启动前自检）—— Fail Fast 设计。

面试讲点：
1. 把真机自动化踩过的 4 个真实根因变成启动前自动检查，而不是让人肉排障：
   ① 缺 provisioning profile  ② 无 RemoteXPC 隧道
   ③ 开发者证书未信任        ④ useNewWDA 重装冲掉信任
2. 检查项分「阻断」与「警告」：证书信任、隧道属于设备侧 GUI / root 权限
   操作，CLI 无法代劳也不该假装能修，只给明确指引。
3. 真机未连接时返回可执行命令，不抛 traceback；CI 里可据此 skip 而非 fail。
"""
from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from framework.driver import server_status

_PMD = Path.home() / ".local/bin/pymobiledevice3"


@dataclass
class CheckResult:
    name: str
    ok: bool
    level: str          # "blocker" | "warning"
    detail: str


class PreflightError(RuntimeError):
    """存在阻断级检查失败。"""


def _pmd() -> str | None:
    return str(_PMD) if _PMD.exists() else shutil.which("pymobiledevice3")


def _pmd_json(*args: str, timeout: int = 20) -> object | None:
    tool = _pmd()
    if not tool:
        return None
    try:
        out = subprocess.run([tool, *args], capture_output=True, text=True,
                             timeout=timeout, check=False)
        return json.loads(out.stdout) if out.returncode == 0 and out.stdout.strip() else None
    except (subprocess.TimeoutExpired, json.JSONDecodeError, OSError):
        return None


def check_appium() -> CheckResult:
    status = server_status()
    if status and status.get("value", {}).get("ready"):
        version = status["value"].get("build", {}).get("version", "?")
        return CheckResult("Appium 服务", True, "blocker", f"ready, v{version}")
    return CheckResult("Appium 服务", False, "blocker",
                       "未就绪；执行: appium --address 127.0.0.1 --port 4723")


def check_device(expected_udid: str) -> CheckResult:
    devices = _pmd_json("usbmux", "list")
    if devices is None:
        return CheckResult("真机连接", False, "blocker",
                           "无法读取设备列表（pymobiledevice3 不可用或超时）")
    phones = [d for d in devices if d.get("DeviceClass") == "iPhone"]
    if not phones:
        return CheckResult("真机连接", False, "blocker",
                           "未检测到 iPhone；插线、解锁、信任此电脑")
    udid = phones[0].get("UniqueDeviceID", "")
    ok = (not expected_udid) or udid == expected_udid
    return CheckResult("真机连接", ok, "blocker",
                       f"{phones[0].get('DeviceName')} / iOS {phones[0].get('ProductVersion')} / {udid}"
                       + ("" if ok else f"（配置期望 {expected_udid}）"))


def check_wda_installed() -> CheckResult:
    apps = _pmd_json("apps", "list", timeout=30)
    if apps is None:
        return CheckResult("WDA 已安装", False, "warning", "应用列表读取失败，跳过")
    hits = [k for k in apps if "WebDriverAgent" in k or "xctrunner" in k.lower()]
    if hits:
        return CheckResult("WDA 已安装", True, "blocker", ", ".join(hits))
    return CheckResult("WDA 已安装", False, "blocker",
                       "真机上没有 WDA；执行: bash build_wda.sh")


def check_signing_and_trust() -> list[CheckResult]:
    """设备侧 GUI 才做的事，只给指引，不做假检查。"""
    return [
        CheckResult("开发者证书信任", True, "warning",
                    "CLI 无法验证；首次装 WDA 后需手机 设置→通用→VPN与设备管理→信任"),
        CheckResult("RemoteXPC 隧道", True, "warning",
                    "iOS 17+ 跑 XCTest 需要；异常时执行: sudo appium driver run xcuitest tunnel-creation"),
        CheckResult("useNewWDA", True, "warning",
                    "保持 false 复用已装 WDA；true 会重装并冲掉证书信任（实测根因 4）"),
    ]


def run_preflight(caps: dict, require_device: bool = True,
                  raise_on_blocker: bool = True) -> list[CheckResult]:
    """返回全部检查结果；raise_on_blocker=True 时遇阻断项抛 PreflightError。

    CLI 入口传 False，pytest fixture 传 True（用于 skip 判定）。
    """
    results = [check_appium()]
    if require_device:
        results.append(check_device(caps.get("appium:udid", "")))
        results.append(check_wda_installed())
    results.extend(check_signing_and_trust())

    blockers = [r for r in results if r.level == "blocker" and not r.ok]
    if blockers and raise_on_blocker:
        raise PreflightError("环境自检未通过:\n  - " +
                             "\n  - ".join(f"{r.name}: {r.detail}" for r in blockers))
    return results


def format_report(results: list[CheckResult]) -> str:
    lines = ["== 环境自检 (preflight) =="]
    for r in results:
        if r.ok:
            mark = "NOTE" if r.level == "warning" else "OK  "
        else:
            mark = "WARN" if r.level == "warning" else "FAIL"
        lines.append(f"  [{mark}] {r.name}: {r.detail}")
    return "\n".join(lines)


def main() -> int:
    """独立 CLI 入口：python3 -m framework.preflight（演示/排障用，不打栈）。"""
    from config.settings import load_caps

    results = run_preflight(load_caps(), raise_on_blocker=False)
    print(format_report(results))
    blockers = [r for r in results if r.level == "blocker" and not r.ok]
    if blockers:
        print("\n存在阻断项，按上面指引处理后重试。")
        return 1
    print("\n自检通过，可以跑 make smoke。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
