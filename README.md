# TNAS Mobile iOS 真机自动化环境

一个从零搭建的 **iOS 真机自动化测试环境**，用于 TNAS Mobile（TerraMaster）App 的 UI 自动化。目标是可被 WSL 远程调用、在 macOS + Xcode + 真实 iPhone 上通过 Appium 驱动测试。

> 该项目用于面试展示：涵盖 Mac 环境配置、SSH 免密互通、iOS 签名机制、Appium/XCUITest 工具链与真机调试的完整落地过程。

## 技术栈

| 层次 | 技术 |
|---|---|
| 自动化框架 | Appium 4.1.0 + XCUITest driver 13.10.1 |
| 远程通信 | appium-ios-remotexpc 6.2.5（iOS 17+ XPC 隧道） |
| 设备工具 | pymobiledevice3 11.77.5、libimobiledevice |
| 脚本 | Python 3.13（Appium-Python-Client 6.7.9） |
| 原生环境 | macOS 27.3、Xcode 27.3 (27C47)、Apple M2 |
| 远程调用 | WSL → Mac 免密 SSH |

## 测试对象

| App | Bundle ID | 版本 |
|---|---|---|
| TNAS mobile | `com.terramaster.mobile.max` | 3.5.107 |
| TNAS mobile 4 | `com.terramaster.mobile.robust` | 4.0.018 |

真机：iPhone（iPhone18,2）/ iOS 26.7.3，开发者模式开启，已注册进 Personal Team。

## 目录结构

```
.
├── SETUP_REPORT.md        # 完整环境配置报告（排障过程 + 验收记录）
├── APPIUM_RUNBOOK.md      # Appium 跑 TNAS Mobile 的操作手册
├── README.md              # 本文件
├── test_tnas_smoke.py     # 冒烟测试（纯标准库调用 Appium REST API）
├── build_wda.sh           # 用 Personal Team 签名构建 WebDriverAgent
├── register_device.sh     # 一键把真机注册进 Personal Team
├── setup_ssh_from_mac.sh  # 打通 WSL → Mac 免密 SSH
├── fix_ssh_auth.sh        # 修复 SSH 公钥认证（StrictModes 权限问题）
├── setup_wsl_ssh.sh       # WSL 侧 SSH 配置脚本
├── DeviceRegApp/          # 设备注册用的最小 SwiftUI App
├── requirements.txt       # Python 依赖版本锁定
├── package.json           # Node/Appium 版本声明与复现命令
├── .python-version        # Python 3.13.12
└── .nvmrc                 # Node 22.23.4
```

## 快速开始

前置：手机 USB 连接并解锁、已信任此电脑；Xcode 已登录 Personal Team。

```bash
# 1. 构建并签名 WebDriverAgent（免费账号需唯一 bundle id）
bash build_wda.sh

# 2. 启动 Appium
appium --address 127.0.0.1 --port 4723

# 3. 另开终端跑冒烟测试
python3 test_tnas_smoke.py
```

## 关键问题与解决

1. **WSL → Mac 免密 SSH**：公钥认证一直 `Permission denied`，根因是 Mac 家目录权限为 777，sshd 的 `StrictModes` 拒绝公钥认证。修正 `chmod 755 ~` 后打通。
2. **iOS 17+ 真机通信**：传统 usbmux 方式不再适用，改用 `appium-ios-remotexpc` 建立 XPC 隧道。
3. **免费账号签名 WDA**：默认 bundle id `com.facebook.WebDriverAgentRunner` 无法用免费 Personal Team 签名，通过 `updatedWDABundleId` 改为团队唯一 id。
4. **设备注册**：免费账号需把设备 UDID 写进 Provisioning Profile；通过签名安装一个最小 App 触发 Xcode 自动注册。
5. **签名有效期**：免费账号签名 7 天过期，需定期重签 WDA。

## 依赖版本锁定与复现

环境依赖已声明在以下文件，换机/重建时按此对齐版本：

| 依赖项 | 版本 | 声明位置 |
|---|---|---|
| Python | 3.13.12 | `.python-version` |
| Appium-Python-Client | 6.7.9 | `requirements.txt` |
| pymobiledevice3 | 11.77.5 | `requirements.txt` |
| Node | 22.23.4 | `.nvmrc` |
| npm | 10.9.9 | `package.json` engines |
| Appium | 4.1.0 | `package.json` config |
| XCUITest driver | 13.10.1 | `package.json` config |

复现命令（在 Mac 普通终端）：

```bash
# Python 侧
pyenv install 3.13.12 && pyenv local 3.13.12   # 或用任意方式安装该版本
python3 -m pip install -r requirements.txt

# Node / Appium 侧
nvm use                                        # 读取 .nvmrc → 22.23.4
npm install -g appium@4.1.0
appium driver install xcuitest@13.10.1
```

> 注意：当前机器上的 Python/Node **并非系统自带**，而是 WorkBuddy 内置路径
> (`~/.workbuddy/binaries/...`)。脱离该环境后这些路径不存在，需按上表自行安装。
> Appium 为全局 CLI + driver 机制，`package.json` 仅作版本声明，不含 `dependencies`
> 以避免与全局安装冲突；`npm run` 提供了启动/复现的快捷命令。

## 环境限制说明

自动化 Agent 的执行环境无法访问 Xcode 的 KeychainService（报 `No Accounts`），因此涉及 Apple 账号签名的步骤（WDA 构建、设备注册）需在用户自己的终端执行。脚本已封装好，只需复制粘贴命令。

## 状态

- [x] WSL → Mac 免密 SSH 打通并验收
- [x] Appium / XCUITest / pymobiledevice3 工具链安装
- [x] iPhone 真机识别、开发者模式、信任状态确认
- [x] 设备注册进 Personal Team
- [x] Appium capabilities 与冒烟脚本就绪
- [ ] 端到端会话跑通（待首次 WDA 签名构建后验证）
