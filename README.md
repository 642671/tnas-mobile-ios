# TNAS Mobile iOS 真机自动化环境

一个从零搭建的 **iOS 真机自动化测试环境**，用于 TNAS Mobile（TerraMaster）App 的 UI 自动化。目标是可被 WSL 远程调用、在 macOS + Xcode + 真实 iPhone 上通过 Appium 驱动测试。

> 该项目用于面试展示：上半部分是**环境落地**（Mac 配置、SSH 免密互通、iOS 签名机制、Appium/XCUITest 工具链与真机调试），下半部分是**七层自动化框架**。面试讲解请直接看 [INTERVIEW_GUIDE.md](INTERVIEW_GUIDE.md)。

## 技术栈

| 层次 | 技术 |
|---|---|
| 自动化框架 | Appium 4.1.0 + XCUITest driver 13.10.1 |
| 远程通信 | appium-ios-remotexpc 6.2.5（iOS 17+ XPC 隧道） |
| 设备工具 | pymobiledevice3 11.77.5、libimobiledevice |
| 脚本与框架 | Python 3.13、pytest 9.2.0（驱动层用标准库直连 W3C 协议） |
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
├── INTERVIEW_GUIDE.md     # 面试讲解稿（分层讲解词、设计依据、Q&A、演示流程）
├── SETUP_REPORT.md        # 完整环境配置报告（排障过程 + 验收记录）
├── APPIUM_RUNBOOK.md      # Appium 跑 TNAS Mobile 的操作手册
├── README.md              # 本文件
├── test_tnas_smoke.py     # 独立冒烟脚本（纯标准库，环境验证用）
├── build_wda.sh           # 用 Personal Team 签名构建 WebDriverAgent
├── register_device.sh     # 一键把真机注册进 Personal Team
├── setup_ssh_from_mac.sh  # 打通 WSL → Mac 免密 SSH
├── fix_ssh_auth.sh        # 修复 SSH 公钥认证（StrictModes 权限问题）
├── setup_wsl_ssh.sh       # WSL 侧 SSH 配置脚本
├── DeviceRegApp/          # 设备注册用的最小 SwiftUI App
│
├── config/                # L5 配置层：caps.json + settings.py（三层覆盖）
├── framework/             # L3/L4/L6：waits / driver / preflight / evidence
├── pages/                 # L2 页面对象层：base_page / tnas_home / locators.json
├── tests/                 # L1 用例层 + L7 编排层：conftest.py、冒烟与单测
├── pytest.ini             # marker 分组与 pythonpath
├── Makefile               # L7 一键命令：check / unit / preflight / smoke
├── requirements.txt       # Python 依赖版本锁定
├── package.json           # Node/Appium 版本声明与复现命令
├── inspector-caps.json    # Appium Inspector 连接用的 capabilities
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

# 3. 另开终端跑独立冒烟脚本（环境验证）
python3 test_tnas_smoke.py

# 或跑框架化用例
make check       # 离线自检，不需要真机
make unit        # 框架自身单测
make preflight   # 真机环境自检
make smoke       # 3 条结构化冒烟用例
```

## 关键问题与解决

1. **WSL → Mac 免密 SSH**：公钥认证一直 `Permission denied`，根因是 Mac 家目录权限为 777，sshd 的 `StrictModes` 拒绝公钥认证。修正 `chmod 755 ~` 后打通。
2. **iOS 17+ 真机通信**：传统 usbmux 方式不再适用，改用 `appium-ios-remotexpc` 建立 XPC 隧道。
3. **免费账号签名 WDA**：默认 bundle id `com.facebook.WebDriverAgentRunner` 无法用免费 Personal Team 签名，通过 `updatedWDABundleId` 改为团队唯一 id。
4. **设备注册**：免费账号需把设备 UDID 写进 Provisioning Profile；通过签名安装一个最小 App 触发 Xcode 自动注册。
5. **签名有效期**：免费账号签名 7 天过期，需定期重签 WDA。

## 框架设计（七层）

环境跑通之后，把「一个能跑的脚本」重构成可讲解、可维护的框架。分层原则：**让变化只影响一层**——换设备动配置层，控件改版动 PO 层，换驱动实现动 L4，用例层始终不动。

| 层 | 文件 | 职责 |
|---|---|---|
| L1 用例层 | `tests/test_smoke.py` | pytest 组织业务用例、marker 分组，不出现 HTTP/sessionId |
| L2 页面对象层 | `pages/` | `BasePage` 封装定位与操作，locator 外置到 `locators.json` |
| L3 等待断言层 | `framework/waits.py` | 显式等待（轮询+超时）、软断言 |
| L4 驱动/会话层 | `framework/driver.py` | 标准库直连 W3C WebDriver 协议，`with` 管理会话、超时分层 |
| L5 配置层 | `config/` | capabilities 参数化，默认 < 环境变量 < 显式覆盖 |
| L6 基础设施 | `framework/preflight.py`、`evidence.py` | 启动前自检（Fail Fast）、日志、失败自动截图与页面源 |
| L7 编排层 | `tests/conftest.py`、`pytest.ini`、`Makefile` | fixtures 作用域、失败钩子、marker、一键命令 |

设计依据不是照模板搭的，而是把端到端排障中实测的 4 个根因（缺 profile、无隧道、证书未信任、`useNewWDA` 重装冲掉信任）变成 `preflight` 检查项与默认配置。逐层讲解词、选型对比、高频追问 Q&A 与 3 分钟演示流程见 **[INTERVIEW_GUIDE.md](INTERVIEW_GUIDE.md)**。

离线自检（不需要真机）：`make check` 收集 11 个用例，`make unit` 跑 8 个框架单测；真机未连接时 `make preflight` 给出阻断指引，`make smoke` 明确 skip 而非报错。

## Appium Inspector（元素定位）

已安装 **Appium Inspector 2026.12.1**（官方 dmg；brew cask 自 2026-09 起因 Gatekeeper 检查被禁用）。用于可视化抓取页面控件树、生成定位表达式，配合冒烟脚本写用例。

连接步骤：

1. 先启动 Appium 服务：`appium --address 127.0.0.1 --port 4723`（或 `npm run appium`），保持窗口开着。
2. 打开 Appium Inspector，启动页 **Remote Server** 填：
   - Address `127.0.0.1`，Port `4723`，Path 留空（Appium 4 用根路径，无需 `/wd/hub`）。
3. 切到 **Desired Capabilities** → 点 **JSON Representation** 编辑图标 → 把 `inspector-caps.json` 整段粘贴 → **Start Session**。
4. 手机需 USB 连接、解锁并已信任；首次会话 Appium 要构建/签名 WDA，等待 2–5 分钟属正常。

> `inspector-caps.json` 与 `test_tnas_smoke.py` 的 capabilities 基本一致，唯一差别是 `useNewWDA=false`——Inspector 复用设备上已装的 WDA 启动更快；WDA 签名过期需要重签时再改回 `true`。

## 依赖版本锁定与复现

环境依赖已声明在以下文件，换机/重建时按此对齐版本：

| 依赖项 | 版本 | 声明位置 |
|---|---|---|
| Python | 3.13.12 | `.python-version` |
| pytest | 9.2.0 | `requirements.txt` |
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

自动化 Agent 的执行环境无法访问 Xcode 的 KeychainService（日志可见 `No Accounts` / `No such process`），首次涉及 Apple 账号签名的步骤建议在用户自己的终端执行。但描述文件已生成、钥匙串已解锁并完成 codesign 授权后，`build_wda.sh` 也能直接跑通。**设备端的「信任开发者证书」只能在手机上点一次**，无法由命令行代劳（`amfi trust-app-signer` 会返回 `success: False`）。

## 端到端会话诊断（2026-12-18 实测）

在自动化执行环境内直接跑 `test_tnas_smoke.py`，Appium 4.1.0 能完成设备发现、Lockdown/TLS 握手与端口转发，但启动 WDA 时 `xcodebuild` 退出 `code 65`。开启 `showXcodeLog` 后拿到完整证据链，三个限制叠加：

| # | 根因 | 日志证据 | 解决方式 |
|---|---|---|---|
| 1 | 缺 provisioning profile（**直接原因**） | `No profiles for 'com.qimiao.WebDriverAgentRunner.xctrunner' were found ... Automatic signing is disabled` | 用户终端跑 `bash build_wda.sh`（带 `-allowProvisioningUpdates`）生成 profile |
| 2 | 无 RemoteXPC 隧道（iOS 17+ 跑 XCTest 必需） | `No RemoteXPC tunnel is available ... features that need a tunnel (e.g. XCTest) will fail` | `sudo appium driver run xcuitest tunnel-creation`（需 root） |
| 3 | 沙箱限制 CoreDevice 文件访问 | `CoreDevice was unable to create bookmark data. Access to the resource was denied by this process' sandbox` | 换普通终端执行 |

**关键实测结论**：XCUITest driver 13.10.1 **不识别** `appium:allowProvisioningUpdates`（日志：`The following provided capabilities were not recognized by this driver`），且 Appium 自身下发的 xcodebuild 命令不带 `-allowProvisioningUpdates`。因此会话内无法自动补 profile——这正是必须先用 `build_wda.sh` 预构建一次 WDA 的原因，也印证了「环境限制说明」的判断。

### 最终解决与根因 4

按上述顺序逐项解决后（生成 profile → 消除钥匙串弹窗 → 装 WDA → 信任证书），会话仍报 code 65，最后定位到**第 4 个根因**：

| # | 根因 | 解决方式 |
|---|---|---|
| 4 | `useNewWDA: true` 让 Appium 每次会话**重新安装 WDA**，导致设备端开发者证书信任状态失效 | 改为 `appium:useNewWDA: false`，复用已装并已信任的 WDA |

钥匙串弹窗可用 `security set-key-partition-list -S apple-tool:,apple:,codesign: -s -k <登录钥匙串密码> ~/Library/Keychains/login.keychain-db` 从根上消除（Xcode 无人值守签名标准做法）；设备端证书信任需在手机「设置 → 通用 → VPN 与设备管理」点一次。

**实测结果（2026-12-18 12:05）**：会话创建成功，页面源 24317 字符（TNAS mobile 控件树）、`app_state=4`（前台）、截图 1.89 MB 正常落盘，端到端跑通。隧道只是 warning（部分高级特性不可用），并非阻塞项。

## 状态

- [x] WSL → Mac 免密 SSH 打通并验收
- [x] Appium / XCUITest / pymobiledevice3 工具链安装
- [x] iPhone 真机识别、开发者模式、信任状态确认
- [x] 设备注册进 Personal Team
- [x] Appium capabilities 与冒烟脚本就绪
- [x] Appium Inspector 安装与连接配置
- [x] 端到端会话跑通（WDA 已签名装机，冒烟脚本可抓取页面源、应用状态与截图；见上节诊断）
- [x] 七层自动化框架骨架落地（离线自检与单测通过；业务控件用例待抓控件树后补齐）
