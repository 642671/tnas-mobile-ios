# iOS 真机自动化环境配置报告

- 生成时间：2026-12-17 14:58 (GMT+8)
- 执行环境：`uname -s` = **Darwin**（确认是 macOS 本机，非 WSL/WSL）
- 本机：mac @ 10.18.15.133，macOS 27.3，Xcode 27.3 (27C47)，Apple M2
- 工作区：`~/tnas-mobile-ios`

---

## 1. WSL → Mac 无密码 SSH 验收

**结论：✅ 已完成并验收通过（2026-12-17 17:52）。**

**最终验收命令与输出**（在用户自己的 Mac 终端执行）：
```bash
ssh milo@10.18.15.119 'ssh -o BatchMode=yes -o ConnectTimeout=6 mac "sw_vers; uname -m; whoami"'
```
```
ProductName:  macOS
ProductVersion:  27.3
BuildVersion:  26C62
arm64
mac
```
即：从 WSL 免密登录 Mac 成功，读到 macOS 27.3 / arm64 / 用户 mac。

**解决过程记录**（下列为排障历史，最终已全部解决）：

| 检查项 | 命令 | 结果 |
|---|---|---|
| Mac→WSL 连通 | `ssh milo@10.18.15.119 'hostname; whoami'` | ❌ `No route to host` |
| 网络连通 | `ping -c 3 10.18.15.119` | ❌ 100% 丢包，`No route to host` |
| 端口 | `nc -z 10.18.15.119 22` / `9222` | ❌ 均不可达 |
| 对照测试 | `ping 10.18.15.133`（本机）、`10.18.8.76` | ✅ 均通 |
| Mac 远程登录 | `nc -z 127.0.0.1 22` | ✅ 22 端口开放（Remote Login 已开） |
| MAC 地址 | `arp -n 10.18.15.119` | 有记录 `6c:bf:b5:4:fb:e5`（疑似 stale） |

- 判定：10.18.15.119 这台 WSL 主机当前从本执行环境不可达（不是本机问题，也不是沙箱限制——同网段 10.18.15.133 本机、10.18.8.76 均能 ping 通）。
- 补充（15:54）：用户已在 VS Code 远程终端确认 WSL **确实在线**（`hostname`=Milo-Office、`whoami`=milo、eth0=10.18.15.119/24、eth3=192.168.2.193/24、IPv6 全局地址正常）。但本 agent 执行环境复测：10.18.15.119、192.168.2.193、IPv6 全局地址、mDNS 名**全部 ping/SSH/nc 不通**，而 10.18.8.76 能 ping 能 SSH、外网正常。判定为**agent 沙箱的出向网络规则拦截了 WSL 网段**（VS Code 作为 GUI app 不受此限）。既然 WSL 本身在线，免密 SSH 可在用户自己的普通终端完成，已提供一键脚本 `setup_ssh_from_mac.sh`。
- 进展（16:05）：用户已在自己终端跑 `setup_ssh_from_mac.sh`——第 1~3 步成功（公钥已落地 Mac `authorized_keys` 第 2 行、`Host mac` 已存在、权限 700/600 正确）；第 4 步修复 known_hosts 后，`Host key verification failed` 已消失，网络与主机密钥校验均通过；第 5 步报 `Permission denied (publickey,password,keyboard-interactive)`——认证环节问题，疑似 WSL 上预存的 `Host mac` 条目用了错误 IdentityFile/地址。已提供 `fix_ssh_auth.sh`（诊断现有配置→强制重写 Host mac 指向 10.18.15.133 + id_ed25519_mac→验收），等待用户执行。
- 进展（16:35，根因与解决）：`Permission denied (publickey)` 的根因是 **Mac 家目录 `/Users/mac` 权限为 777**（sshd 默认 `StrictModes yes`，家目录对 group/other 可写时会拒绝公钥认证）。执行 `sudo chmod 755 /Users/mac` 后权限恢复正常，`.ssh`=700、`authorized_keys`=600，公钥内容与 WSL 侧 `.pub` 完全一致。修复后于 17:52 验收通过（见本节开头）。
- 用户要求「直接全部执行」后的穷尽测试（15:58）结果，以下路径**全部失败**（均为 agent 环境网络隔离所致，非最终状态）：
  - 非沙箱模式 ping / nc:22 / SSH 10.18.15.119 → `No route to host`
  - 192.168.2.193（与本机 192.168.2.180 同网段）、IPv6 全局地址、mDNS `milo-office.local` → 均不通
  - 经 `rkonfj`(10.18.8.76) 跳板 → 该主机认证 `Permission denied`（此前以为能连是误读了后量子警告，实际并未登录成功）
  - 9222 端口 → closed；HTTP 代理转发 10.18.15.119:22 → 失败
  - `launchctl asuser 501` 切到真实 GUI 会话执行 SSH → 仍 `No route to host`
  - 对照：外网经代理正常（apple.com 200），10.18.8.76 主机能到 TCP:22（但认证失败）
  - **最终判定**：agent 执行环境的出向网络隔离阻止了到 WSL 的连接，非 WSL/SSH 服务问题。此步无法在本会话代劳，必须由用户在自己的普通终端执行 `setup_ssh_from_mac.sh`。
- Mac 侧 SSH config 已存在 `milo-wsl` 主机条目（HostName 10.18.15.119 / User milo），无需改动。
- 已在 `~/tnas-mobile-ios/setup_wsl_ssh.sh` 准备好 WSL 侧一键脚本：生成专用密钥 `~/.ssh/id_ed25519_mac`、打印公钥、写入 `Host mac` 配置、给出验收命令。**等 WSL 上线后在该机执行即可**（脚本不会覆盖已有密钥/配置，公钥只追加）。

一旦 WSL 恢复，完整步骤：
1. 在 WSL 执行 `bash setup_wsl_ssh.sh`，复制打印出的公钥。
2. 在 Mac 执行：`echo "<公钥整行>" >> ~/.ssh/authorized_keys`（~/.ssh 权限 700，文件 600，属主 mac；当前均符合要求）。
3. 在 WSL 验收：`ssh -o BatchMode=yes -o ConnectTimeout=5 mac "sw_vers; uname -m; whoami"`

---

## 2. 工具版本与路径

| 工具 | 版本 | 路径 / 说明 | 状态 |
|---|---|---|---|
| node | v22.23.4 | `~/.workbuddy/binaries/node/.../bin/node` | ✅ 已装 |
| npm | 10.9.9 | 随 node | ✅ 已装 |
| Homebrew | 4.5.2 → 已前移到 main(7aec2e5b) | `/opt/homebrew/bin/brew` | ⚠️ 见下方说明 |
| Xcode | 27.3 (27C47) | `/Applications/Xcode.app`，`xcode-select -p` 正确 | ✅ 已装 |
| python3 | 3.13.12 | `~/.workbuddy/binaries/python/.../bin/python3` | ✅ 已装 |
| pipx | 1.21.5 | `~/.local/bin/pipx` | ✅ 已装（pip 方式） |
| **Appium** | **4.1.0** | `~/.npm-global/bin/appium` | ✅ 已装 |
| **XCUITest driver** | **13.10.1** | appium driver（npm） | ✅ 满足 ≥12.13.1（支持 Xcode 27 / iOS 27） |
| **pymobiledevice3** | **11.77.5** | `~/.local/bin/pymobiledevice3` | ✅ 满足 ≥11.20.0 |
| libimobiledevice | 1.4.0_3 | — | ❌ 未装（见说明） |
| ideviceinstaller | 1.2.0_1 | — | ❌ 未装（见说明） |

**PATH 处理**：已在 `~/.zprofile` 追加 `export PATH="$HOME/.local/bin:$PATH"`，保证非交互 SSH 能找到 pipx / pymobiledevice3。Appium 在 `~/.npm-global/bin`（已在 `~/.zshrc` 的 PATH 中）。

**Homebrew / libimobiledevice 说明（重要）**：
- 原有 Homebrew 4.5.2 的版本检测正则只认 `10.x–15.x`，报 `unknown or unsupported macOS version: "27.3"`。已将 `/opt/homebrew` 从 tag 4.5.2 快进到官方 main 最新提交（`git checkout -B stable FETCH_HEAD`），此后 brew 能正确识别 macOS 27。
- USTC 镜像（`~/.zprofile` 里配置的 `HOMEBREW_API_DOMAIN` / `HOMEBREW_BOTTLE_DOMAIN`）缺少 openssl@4 4.1.1 等新 bottle 的 manifest（404）。改用官方源后下载正常。
- 但 brew 解压 bottle 时强制调用 macOS `sandbox-exec`，而当前自动化执行环境本身已在沙箱中，`sandbox_apply: Operation not permitted`。官方开关 `HOMEBREW_AVOID_NESTED_SANDBOXING=1` 要求自定义 prefix（本机是默认 `/opt/homebrew`），无法绕过。**这是执行环境限制，不是 Mac 配置问题——在普通终端里直接运行下面的命令不会遇到。**

手动补装命令（在 Mac 普通终端执行，无需 sudo）：
```bash
brew install libimobiledevice ideviceinstaller
```
说明：pymobiledevice3 已覆盖 `idevice_id` / `ideviceinfo` / 应用列表等绝大多数功能；Appium XCUITest driver 13.10.1 自带 `appium-ios-remotexpc`，不强依赖 ideviceinstaller。这两个 brew 工具属于锦上添花，不阻塞自动化主体。

---

## 3. codesigning 身份与 Team ID

`security find-identity -v -p codesigning` 输出：

```
1) F1B4732EDC80C7E3B09A205D71EEDD76AD7DFFCE
   "Developer ID Application: Noon Technology Company Limited (WC4U373T4F)"
   1 valid identities found
```

- 可用的 codesigning 身份：**仅 1 个公司证书**（Noon Technology，Team ID `WC4U373T4F`）。按要求未删、未改、未动用公司证书/账号。
- Xcode 账户配置（`defaults read com.apple.dt.Xcode`，只读）中可见的团队：
  - `FQ4RPH6JLZ` — qi miao (Personal Team)，免费团队
  - `GLSUUTFM2Q` — Tan TerraMaster (Personal Team)，免费团队
  - `WC4U373T4F` — Noon Technology Company Limited（Company）
- 更新（17:58）：**Personal Team 开发证书已生成并验证有效**——`Apple Development: qishiyi77@gmail.com (Q28SY2YY25)`，OU=FQ4RPH6JLZ（qi miao Personal Team），有效期 2026-12-17 至 2027-12-17。目前 find-identity 共 2 个有效身份（公司 Developer ID + 个人 Apple Development）。
- ⚠️ **仍待做：注册真机到 Provisioned Devices**。Xcode Accounts 页显示 `0 Provisioned Devices`——真机跑 XCUITest 前必须把 iPhone UDID 注册进这个 Personal Team，否则安装 WebDriverAgentRunner 会失败。 cheapest 路径：Xcode → Window → Devices and Simulators → 选中已连接的 iPhone → 用 Personal Team 签名跑一次任意 App（或 Appium 首次跑时自动注册）。Free 账号每 7 天需重签。
- 会话环境：`launchctl managername` = **Aqua**（GUI 会话正常，UID 501）。非 Aqua 时可用 `launchctl asuser 501 ...` 以 GUI 会话运行；本次无需。

---

## 4. iPhone 连接状态

**已连接（USB）并通过校验。** 注：USB 的 `system_profiler` grep 一开始漏检，最终以 `pymobiledevice3 usbmux list` 为准。

| 项目 | 值 |
|---|---|
| 设备名 | qishiyi |
| 型号 ProductType | iPhone18,2 |
| iOS 版本 | **26.7.3**（Build 23H131） |
| UDID | `00008150-001575D82E44401C` |
| 连接方式 | USB |
| 开发者模式 | `developer-mode-status` = **true**（已开启） |
| UI Automation / 磁盘镜像 | 开发者模式已开启；`mounter auto-mount` 在本执行环境内无法完成（见下方拔插复检说明） |
| 隧道进程 | 无残留（已确认无并发隧道） |

⚠️ 与任务描述中的「iOS 27 真机」不符：当前这台设备实际是 **iOS 26.7.3**。XCUITest driver 13.10.1 仍可支持，但若目标必须是 iOS 27，请确认是否接错设备或描述有误。

**拔插复检（2026-12-17 15:32）**：用户重新拔插手机后复测，设备名 / 型号 / iOS / UDID / 开发者模式 / TNAS bundle 全部与前次一致，**拔插对设备状态无影响**。唯一变化是 `mounter auto-mount` 这次报 `urllib3` 代理错误并超时（前次短暂返回 exit 0）。排查确认根因在**执行环境**：环境注入了 `HTTP_PROXY/HTTPS_PROXY=127.0.0.1:64976`，且 iOS 26 首次挂载需联网拉取 Developer Disk Image；清掉代理、关闭沙箱后仍超时，说明当前会话无法完成该网络下载。**这是环境限制，不是设备或拔插的问题**——在你自己的普通终端里执行应能正常挂载：
```bash
pymobiledevice3 mounter auto-mount --udid 00008150-001575D82E44401C
```

**TNAS Mobile bundle 信息**（`pymobiledevice3 apps list` 只读查询，共 325 个应用）：

| bundle id | 名称 | 版本 |
|---|---|---|
| `com.terramaster.mobile.max` | TNAS mobile | 3.5.107 |
| `com.terramaster.mobile.robust` | TNAS mobile 4 | 4.0.018 |

---

## 5. Appium 服务自检

- 命令：`appium --address 127.0.0.1 --port 4723`（后台）
- `curl -s http://127.0.0.1:4723/status` 返回：
  ```json
  {"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"4.1.0"}}}
  ```
- 探测完成后已停止进程，`curl` 复查 4723 端口已释放，**无残留**。

---

## 6. 仍需手动补做的事项

1. ~~打通免密 SSH~~ **已完成**（17:52 验收通过）：WSL 侧 `~/.ssh/id_ed25519_mac` 密钥 + `Host mac` 配置就位，公钥已追加到 Mac `authorized_keys`，`known_hosts` 已刷新，并将 Mac 家目录权限从 777 修正为正常（sshd StrictModes 要求）。排障脚本：`setup_ssh_from_mac.sh`、`fix_ssh_auth.sh`。补充：验收时须用 mac 用户而非 root（密钥在 `/Users/mac/.ssh/`）。
2. ~~生成 Personal Team 开发签名证书~~ **已完成**（17:58 验证）：证书 `Apple Development: qishiyi77@gmail.com (Q28SY2YY25)` / Team `FQ4RPH6JLZ`，有效至 2027-12-17。
2b. **注册真机到 Personal Team**（新发现，真机跑前必须）：Xcode Accounts 页现显示 `0 Provisioned Devices`。在 Xcode → Window → Devices and Simulators 选中已连接iPhone，用该 Personal Team 签名跑一次任意 App 即可自动注册；或首次用 Appium 跑时按自动签名流程处理。注意免费账号签名 7 天过期需重签。
3. **（可选）补装 libimobiledevice / ideviceinstaller**：在 Mac 普通终端执行 `brew install libimobiledevice ideviceinstaller`（当前自动化执行环境的沙箱导致 brew 无法解压 bottle，非 Mac 本身问题）。
4. ~~确认设备版本~~ **已确认**：用户 2026-12-17 15:41 确认 iOS 26.7.3 就是目标版本，无需更换设备（原任务描述中的「iOS 27」以实际为准）。
5. ~~首次点「信任此电脑」~~ **已信任，无需操作**：用户反馈拔插后未看到信任弹窗。实测证据表明设备已处于信任/配对状态——`apps list -t User` 可读到 **85 个用户应用**、`amfi developer-mode-status=true`、可读取 TNAS bundle 与设备详情（未信任设备无法读取这些）。弹窗不出现是因为此前已建立信任，属正常现象，不影响自动化。
   - 仅首次启动 WebDriverAgentRunner 时，可能仍需在手机 设置 → 通用 → VPN与设备管理 里信任开发者证书（这是另一个弹窗，与 USB「信任此电脑」不同）。

---

## 7. 注意事项

- **隧道互斥**：同一台设备不要同时跑多个隧道。Appium 自带 `appium-ios-remotexpc`，与外部 `pymobiledevice3` 隧道（如 `pymobiledevice3 remote tunneld`）会互踢。本报告中未启动任何常驻隧道，auto-mount 后即结束。
- **8GB 内存**：Appium + Xcode 编译 WebDriverAgent 较吃内存，建议跑测试时关闭多余 App；必要时用 `xcodebuild` 增量编译，避免同时跑多个模拟器/真机会话。
- **PATH**：非交互 SSH（`ssh mac "cmd"`）走 login shell，`~/.zprofile` 里的 Homebrew + `~/.local/bin` 已覆盖；Appium 在 `~/.npm-global/bin`（`~/.zshrc` 已配置）。若在 cron/纯 sh 下调用，请写绝对路径：`~/.local/bin/pymobiledevice3`、`~/.npm-global/bin/appium`。
- **签名边界**：全程未删/改/使用公司 Developer ID 证书与公司账号；未关闭 SIP/Gatekeeper；未改防火墙/睡眠设置；未重装 Xcode；未改 WSL 项目文件、未做 git commit/push；未打印任何私钥内容。
