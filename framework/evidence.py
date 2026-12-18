"""L6 基础设施 —— 日志与失败留证。

面试讲点：
1. 失败自动截图 + 页面源落盘：报告可追溯，不用复现就能看现场。
2. 证据按时间戳分目录、文件名带用例名，便于 CI 归档为 artifacts。
3. 日志统一入口，避免 print 散落（项目早期脚本就是 printf 风格，
   重构时把它收敛到这一层，是「可维护性」的具体体现）。
"""
from __future__ import annotations

import base64
import logging
from datetime import datetime
from pathlib import Path

REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"


def get_logger(name: str = "tnas") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("[%(asctime)s] %(levelname)s %(name)s: %(message)s",
                                              "%H:%M:%S"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


def run_dir() -> Path:
    path = REPORTS_DIR / datetime.now().strftime("%Y%m%d-%H%M%S")
    path.mkdir(parents=True, exist_ok=True)
    return path


class Evidence:
    """绑定一次会话的证据收集器。"""

    def __init__(self, session, tag: str = "case"):
        self.session = session
        self.tag = "".join(c if c.isalnum() or c in "-_" else "_" for c in tag)
        self.dir = run_dir()
        self.log = get_logger()

    def screenshot(self, suffix: str = "") -> Path | None:
        try:
            data = base64.b64decode(self.session.screenshot_b64())
            path = self.dir / f"{self.tag}{'_' + suffix if suffix else ''}.png"
            path.write_bytes(data)
            self.log.info("截图已保存: %s", path)
            return path
        except Exception as e:
            self.log.warning("截图失败: %s", e)
            return None

    def page_source(self, suffix: str = "") -> Path | None:
        try:
            source = self.session.page_source()
            path = self.dir / f"{self.tag}{'_' + suffix if suffix else ''}.xml"
            path.write_text(str(source), encoding="utf-8")
            self.log.info("页面源已保存: %s (%d 字符)", path, len(str(source)))
            return path
        except Exception as e:
            self.log.warning("页面源保存失败: %s", e)
            return None

    def on_failure(self, exc: BaseException | None = None) -> None:
        """用例失败钩子：一次性留下截图 + 页面源。"""
        self.log.error("用例失败，收集现场证据%s", f": {exc}" if exc else "")
        self.screenshot("failure")
        self.page_source("failure")
