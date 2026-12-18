#!/usr/bin/env python3
"""
TNAS Mobile iOS 真机冒烟测试（纯标准库，通过 Appium REST API）
前置：1) Appium 已启动  2) WDA 已签名装到真机并信任开发者证书
用法：python3 ~/tnas-mobile-ios/test_tnas_smoke.py
"""
import json
import time
import urllib.request
import urllib.error

APPIUM = "http://127.0.0.1:4723"
UDID = "00008150-001575D82E44401C"
BUNDLE_ID = "com.terramaster.mobile.max"  # TNAS mobile 3.5.107
# 若测 TNAS mobile 4，改为 com.terramaster.mobile.robust

CAPS = {
    "platformName": "iOS",
    "appium:automationName": "XCUITest",
    "appium:udid": UDID,
    "appium:deviceName": "qishiyi",
    "appium:bundleId": BUNDLE_ID,
    "appium:noReset": True,
    "appium:xcodeOrgId": "FQ4RPH6JLZ",
    "appium:xcodeSigningId": "Apple Development",
    "appium:updatedWDABundleId": "com.qimiao.WebDriverAgentRunner",
    # WDA 已由 build_wda.sh 签名装到真机并信任开发者证书，复用即可。
    # 设为 True 会让 Appium 每次重新安装 WDA，导致证书信任状态失效、启动失败。
    # WDA 签名过期（免费账号 7 天）需重签时，重跑 build_wda.sh 后再跑本脚本。
    "appium:useNewWDA": False,
    "appium:wdaLaunchTimeout": 180000,
    "appium:newCommandTimeout": 300,
}


def post(path, payload, timeout=180):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        APPIUM + path,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def get(path, timeout=60):
    with urllib.request.urlopen(APPIUM + path, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def delete(path, timeout=60):
    req = urllib.request.Request(APPIUM + path, method="DELETE")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def main():
    print("== 1. 检查 Appium 状态 ==")
    try:
        status = get("/status")
        print("   Appium ready:", status["value"]["ready"], "version:", status["value"]["build"]["version"])
    except Exception as e:
        print("   Appium 未启动或不可达:", e)
        print("   先运行: appium --address 127.0.0.1 --port 4723")
        return

    print("== 2. 创建会话（启动 TNAS Mobile）==")
    try:
        # 首次会话 Appium 要构建+签名 WDA（2-5 分钟），放宽客户端超时避免提前断开
        result = post("/session", {"capabilities": {"firstMatch": [{}], "alwaysMatch": CAPS}}, timeout=360)
        session_id = result["value"]["sessionId"]
        print("   sessionId:", session_id)
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print("   会话创建失败:", e.code)
        print("   ", body[:1500])
        print("   常见原因：WDA 未签名安装 / 未信任开发者证书 / bundleId 错误 / 隧道建立失败")
        return
    except Exception as e:
        print("   会话创建失败:", e)
        return

    try:
        base = f"/session/{session_id}"
        print("== 3. 冒烟检查 ==")
        # iOS 没有 Activity 概念：current_activity 是 Android 专用命令，XCUITest 会报
        # "Method has not yet been implemented"。改用官方支持的 app_state（4=前台运行）。
        try:
            state = post(base + "/appium/device/app_state", {"bundleId": BUNDLE_ID})["value"]
            state_text = {0: "未安装", 1: "未运行", 2: "后台挂起", 3: "后台", 4: "前台"}.get(state, str(state))
            print(f"   应用状态: {state} ({state_text})")
        except Exception as e:
            print("   app_state 检查失败（不影响主流程）:", e)
        page = get(base + "/source")["value"]
        print("   页面源长度:", len(str(page)))
        print("   页面源预览:", str(page)[:500])

        print("== 4. 截图 ==")
        import base64
        shot = get(base + "/screenshot")["value"]
        out = "/Users/mac/tnas-mobile-ios/tnas_smoke.png"
        with open(out, "wb") as f:
            f.write(base64.b64decode(shot))
        print("   截图已保存:", out)
        print("   冒烟测试通过 ✓")
    finally:
        print("== 5. 关闭会话 ==")
        try:
            delete(f"/session/{session_id}")
            print("   会话已关闭")
        except Exception as e:
            print("   关闭会话时出错:", e)


if __name__ == "__main__":
    main()
