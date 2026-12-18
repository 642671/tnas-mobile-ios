"""框架自身的离线单元测试 —— 不依赖真机即可验证各层契约。

面试讲点：框架不是「只能在真机上跑的脚本集合」，核心逻辑（配置覆盖、
显式等待、软断言、定位库守卫、自检报告）都能离线单测，CI 里跑这一层
做门禁，真机用例另外调度。
"""
import pytest

from config.settings import load_caps
from framework.driver import AppiumSession
from framework.preflight import CheckResult, format_report
from framework.waits import SoftAssert, WaitTimeout, wait_until
from pages.base_page import LocatorNotConfigured
from pages.tnas_home import TnasHomePage


def test_caps_has_required_keys():
    caps = load_caps()
    assert caps["platformName"] == "iOS"
    assert caps["appium:automationName"] == "XCUITest"
    # 实测根因 4：true 会重装 WDA 并冲掉证书信任
    assert caps["appium:useNewWDA"] is False


def test_env_override(monkeypatch):
    monkeypatch.setenv("TNAS_BUNDLE_ID", "com.example.override")
    assert load_caps()["appium:bundleId"] == "com.example.override"


def test_explicit_override_wins(monkeypatch):
    monkeypatch.setenv("TNAS_UDID", "ENV-UDID")
    assert load_caps({"appium:udid": "EXPLICIT"})["appium:udid"] == "EXPLICIT"


def test_wait_until_returns_value():
    calls = []

    def predicate():
        calls.append(1)
        return "ready" if len(calls) >= 3 else None

    assert wait_until(predicate, timeout=2, interval=0.01) == "ready"
    assert len(calls) == 3


def test_wait_until_timeout():
    with pytest.raises(WaitTimeout):
        wait_until(lambda: False, timeout=0.05, interval=0.01, desc="永不满足")


def test_soft_assert_collects_all():
    check = SoftAssert()
    check.check(False, "失败一")
    check.check_equal(1, 2, "失败二")
    with pytest.raises(AssertionError) as e:
        check.assert_all()
    assert "失败一" in str(e.value) and "失败二" in str(e.value)


def test_locator_placeholder_guard():
    """占位 locator 应抛明确错误，而不是拿 TODO 字符串去查元素。"""
    page = TnasHomePage(AppiumSession.__new__(AppiumSession))
    with pytest.raises(LocatorNotConfigured):
        page.locator("nav_title")


def test_preflight_report_format():
    results = [CheckResult("Appium 服务", True, "blocker", "ready, v4.1.0"),
               CheckResult("证书信任", True, "warning", "需手机端确认")]
    text = format_report(results)
    assert "Appium 服务" in text and "证书信任" in text
    assert "[NOTE]" in text and "WARN" not in text
