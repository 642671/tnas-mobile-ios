# Appium 跑 TNAS Mobile 操作手册

目标：在 iOS 真机（iPhone qishiyi / iOS 26.7.3）上用 Appium 启动 TNAS Mobile 并做冒烟测试。

## 前置状态（已全部就绪）

| 项目 | 状态 |
|---|---|
| Appium | 4.1.0（`~/.npm-global/bin/appium`） |
| XCUITest driver | 13.10.1（含 appium-ios-remotexpc 6.2.5，支持 iOS 17+ 隧道） |
| Appium Python Client | 6.7.9（冒烟脚本用纯 HTTP，不依赖它也可） |
| 设备注册 | ✅ 已注册进 Personal Team（描述文件含 UDID `00008150-001575D82E44401C`） |
| 开发证书 | ✅ `Apple Development: qishiyi77@gmail.com (Q28SY2YY25)`，Team `FQ4RPH6JLZ`，有效至 2027-12-17 |
| TNAS Mobile | `com.terramaster.mobile.max` 3.5.107 / `com.terramaster.mobile.robust` 4.0.018 |

## 关键机制

- iOS 26 真机自动化需要 **WebDriverAgent（WDA）** 签名安装到手机 + 建立 XPC 隧道（driver 自带 `appium-ios-remotexpc` 自动处理）。
- 免费 Personal Team **不能**用 WDA 默认的 `com.facebook.WebDriverAgentRunner`，必须换成团队唯一 bundle id → 脚本里已设 `appium:updatedWDABundleId = com.qimiao.WebDriverAgentRunner`，Appium 构建时自动替换并签名。
- 免费账号签名 **7 天过期**，过期后重新跑一次 WDA 构建即可。
- 隧道互斥：同一设备不要同时跑多个隧道（Appium 自带的 vs 外部 pymobiledevice3 tunneld）。

## 执行步骤（在你自己的 Mac 终端，不是 AI 沙箱）

> 为什么必须你自己的终端：Xcode 账号凭证服务（KeychainService）只认 GUI 会话，AI 沙箱读不到 Apple ID 凭证，xcodebuild 会报 `No Accounts`。

### 第 1 步：手机就绪
- USB 连着、解锁、已信任此电脑（已记忆信任，通常不弹窗）
- 设置 → 通用 → VPN与设备管理 → 确认 `qishiyi77@gmail.com` 已信任

### 第 2 步：（可选）预构建 WDA 验证签名
```bash
bash ~/tnas-mobile-ios/build_wda.sh
```
这一步会改 WDA bundle id 并签名构建，顺便验证签名链路。若报 CodeSign 失败，不影响——第 3 步 Appium 会自己构建。

### 第 3 步：启动 Appium
```bash
appium --address 127.0.0.1 --port 4723
```
保持这个窗口开着。

### 第 4 步：跑冒烟测试（另开一个终端）
```bash
python3 ~/tnas-mobile-ios/test_tnas_smoke.py
```
脚本会：检查 Appium → 创建会话启动 TNAS Mobile → 打印页面源 → 截图 `~/tnas-mobile-ios/tnas_smoke.png` → 关闭会话。

首次会话 Appium 要自动构建+签名 WDA，需要 2-5 分钟，耐心等。

## 常见问题

| 现象 | 原因 / 处理 |
|---|---|
| `No Accounts` | 在 AI 沙箱里跑了，换你自己的终端 |
| `Could not find a connected device` | 手机没插/没解锁/没信任；`pymobiledevice3 usbmux list` 确认识别 |
| WDA 签名失败 / `No provisioning profile` | bundle id 没改；确认 `updatedWDABundleId` 已设；先跑 `build_wda.sh` |
| 手机上 WDA 装了但一闪而过 | 未信任开发者证书：设置 → 通用 → VPN与设备管理 → 信任 |
| 会话创建超时 | 首次构建 WDA 慢，增大 `wdaLaunchTimeout`；或看 Appium 窗口日志 |
| 7 天后突然不能跑 | 免费签名过期，重跑 `build_wda.sh` |

## 文件清单

- `build_wda.sh` — WDA 签名构建安装脚本
- `test_tnas_smoke.py` — 冒烟测试（纯标准库 HTTP）
- `register_device.sh` — 设备注册脚本（已完成，留档）
- `DeviceRegApp/` — 设备注册用的最小 App（已完成，留档）
- `SETUP_REPORT.md` — 完整环境配置报告
