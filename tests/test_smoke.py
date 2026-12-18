"""L1 用例层 —— 结构化冒烟用例。

面试讲点：
1. 用例只描述业务意图（App 在前台 / 控件树可取 / 证据能落盘），
   不出现 HTTP、sessionId、urllib 等技术细节，那是 L4 的事。
2. marker 分组（smoke / regression）+ 参数化，是回答「用例怎么组织、
   CI 怎么挑选用例」的落点。
3. 断言来自 L3（显式等待、软断言），证据来自 L6（截图、页面源），
   用例层只负责编排。
"""
import pytest

from framework.evidence import Evidence
from framework.waits import SoftAssert, assert_app_foreground


@pytest.mark.smoke
def test_app_in_foreground(appium_session, caps):
    """被测 App 应处于前台（app_state=4）。"""
    assert_app_foreground(appium_session, caps["appium:bundleId"])


@pytest.mark.smoke
def test_page_source_available(home_page):
    """首页控件树可获取且结构有效——用软断言一次收集多个校验点。"""
    source = home_page.page_source()
    check = SoftAssert()
    check.check(len(source) > 100, f"页面源过短: {len(source)} 字符")
    check.check("XCUIElementType" in source, "页面源不含 XCUIElementType，可能不是 XCUITest 控件树")
    check.check(home_page.is_ready(), "首页未判定为就绪")
    check.assert_all()


@pytest.mark.smoke
def test_screenshot_evidence(appium_session):
    """失败可追溯：截图能成功落盘。"""
    path = Evidence(appium_session, "smoke_screenshot").screenshot()
    assert path is not None and path.exists() and path.stat().st_size > 0
