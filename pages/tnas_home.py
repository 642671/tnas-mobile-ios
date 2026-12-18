"""L2 示例页面对象 —— TNAS Mobile 首页。

面试讲点：
1. 业务页面继承 BasePage 即可获得定位/点击/输入/等待能力，新增页面成本很低。
2. 这里刻意不编造业务控件：真实控件树需要插上真机、用 Appium Inspector
   抓取后填入 locators.json。框架展示的是「扩展方式」而非硬编码的假用例。
3. 页面方法用语义命名（如 nav_title），用例读起来像业务描述。
"""
from pages.base_page import BasePage


class TnasHomePage(BasePage):
    section = "tnas_home"

    def nav_title_locator(self) -> tuple[str, str]:
        return self.locator("nav_title")

    def tap_primary_button(self) -> None:
        self.click_named("primary_button")

    def is_ready(self, timeout: float = 10) -> bool:
        """页面级就绪判断：页面源能取到且有内容即可（不依赖未配置的 locator）。"""
        try:
            from framework.waits import wait_until
            return bool(wait_until(lambda: len(self.page_source()) > 100,
                                  timeout=timeout, desc="首页加载出控件树"))
        except AssertionError:
            return False
