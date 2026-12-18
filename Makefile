# L7 编排层：一键命令（面试演示时从这里开始讲）
.PHONY: check unit test smoke preflight inspect

check:          ## 离线自检：语法检查 + 用例收集（不需要真机）
	python3 -m compileall -q config framework pages tests
	python3 -m pytest --collect-only -q

unit:           ## 框架自身单测（不需要真机）
	python3 -m pytest tests/test_framework_unit.py -q

preflight:      ## 真机环境自检（Fail Fast，独立 CLI 入口）
	python3 -m framework.preflight

smoke:          ## 跑冒烟用例（需要真机 + Appium）
	python3 -m pytest -m smoke -v -s

test:           ## 跑全部用例
	python3 -m pytest -v -s

inspect:        ## 抓页面源与截图，落盘到 reports/ 供填 locators.json
	python3 -m pytest -m smoke -v -s
