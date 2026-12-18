"""L7 编排层 —— pytest fixtures 与生命周期钩子。

面试讲点：
1. 依赖注入：用例只声明「要什么 fixture」，不关心会话怎么建、怎么关。
2. 作用域：appium_session 是 session 级，真机会话创建很贵（首次要构建
   WDA），一次建、多用例复用；关闭由 with 上下文保证。
3. pytest_runtest_makereport hook：失败自动截图 + 页面源落盘，
   用例里不写一行 try/except（横切关注点统一在编排层处理）。
4. 命令行开关 --no-preflight / --udid / --bundle-id：本地调试与 CI
   切换环境不用改代码，答案在「配置层 + 编排层」两处。
"""
from __future__ import annotations

import pytest

from config.settings import load_caps
from framework.driver import AppiumSession
from framework.evidence import Evidence
from framework.preflight import PreflightError, format_report, run_preflight
from pages.tnas_home import TnasHomePage


def pytest_addoption(parser):
    group = parser.getgroup("tnas")
    group.addoption("--no-preflight", action="store_true", default=False,
                    help="跳过真机环境自检（仅调试框架本身时使用）")
    group.addoption("--udid", action="store", default=None, help="覆盖设备 UDID")
    group.addoption("--bundle-id", action="store", default=None, help="覆盖被测 App bundle id")


@pytest.fixture(scope="session")
def caps(request) -> dict:
    return load_caps({
        "appium:udid": request.config.getoption("--udid"),
        "appium:bundleId": request.config.getoption("--bundle-id"),
    })


@pytest.fixture(scope="session")
def appium_session(request, caps):
    """建一次会话供全部用例复用；真机不可用时明确 skip 而非 fail。"""
    try:
        results = run_preflight(caps, require_device=not request.config.getoption("--no-preflight"))
    except PreflightError as e:
        pytest.skip(f"真机环境未就绪，跳过设备用例:\n{e}")
    print("\n" + format_report(results))
    with AppiumSession(caps) as session:
        yield session


@pytest.fixture
def home_page(appium_session) -> TnasHomePage:
    return TnasHomePage(appium_session)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """失败留证钩子：只对真正用了会话的用例生效。"""
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed:
        session = item.funcargs.get("appium_session")
        if session is not None:
            Evidence(session, item.name).on_failure(report.longreprtext[:200])
