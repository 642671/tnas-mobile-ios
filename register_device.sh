#!/bin/bash
# 一键把已连接的 iPhone 注册进 Personal Team（免费账号）
# 原理：用一个 Personal Team 签名的最小 App 装到真机，触发 Xcode 自动注册设备 + 生成描述文件
# 运行方式：在 Mac 自己的终端里执行（不要用 AI 沙箱 —— Xcode 账号凭证服务在非 GUI 会话读不到）
#   bash ~/tnas-mobile-ios/register_device.sh
set -e

export PATH="$HOME/.local/bin:$HOME/.npm-global/bin:$PATH"
PROJ="$HOME/tnas-mobile-ios/DeviceRegApp"
TEAM="FQ4RPH6JLZ"
BUNDLE="com.qimiao.devicereg"
PROFILE_DIR="$HOME/Library/Developer/Xcode/UserData/Provisioning Profiles"

echo "== 1. 检测已连接的 iPhone =="
UDID=$(timeout 20 pymobiledevice3 usbmux list 2>/dev/null | python3 -c "
import sys,json
try:
    d=json.load(sys.stdin)
    phones=[x for x in d if x.get('DeviceClass')=='iPhone']
    if not phones: sys.exit(1)
    print(phones[0]['UniqueDeviceID'])
except Exception: sys.exit(1)
" || true)
if [ -z "$UDID" ]; then
  echo "未检测到 iPhone。请确认：已插 USB、手机已解锁、已点过信任此电脑。"
  exit 1
fi
echo "检测到 iPhone UDID: $UDID"

echo
echo "== 2. 编译并用 Personal Team 自动签名（此步触发设备注册）=="
cd "$PROJ"
xcodebuild -project DeviceRegApp.xcodeproj \
  -scheme DeviceRegApp \
  -configuration Debug \
  -destination "platform=iOS,id=$UDID" \
  -allowProvisioningUpdates \
  DEVELOPMENT_TEAM="$TEAM" \
  PRODUCT_BUNDLE_IDENTIFIER="$BUNDLE" \
  build

echo
echo "== 3. 安装到真机（失败也不影响注册，可跳过）=="
BUILT_APP=$(find "$HOME/Library/Developer/Xcode/DerivedData" -path '*/Build/Products/Debug-iphoneos/DeviceRegApp.app' -type d 2>/dev/null | head -1)
if [ -n "$BUILT_APP" ]; then
  xcrun devicectl device install app --device "$UDID" "$BUILT_APP" 2>&1 || echo "（安装跳过，注册已完成）"
else
  echo "（未找到编译产物，跳过安装）"
fi

echo
echo "== 4. 验证注册结果 =="
echo "自动生成的描述文件："
ls -1 "$PROFILE_DIR" 2>/dev/null | grep -i 'devicereg\|qimiao' || echo "（Xcode 可能把 profile 放在系统临时位置，请到 Accounts 页确认）"
echo
echo "请到 Xcode → Settings → Accounts → Apple ID(qishiyi77@gmail.com) → Personal Team"
echo "查看 On Device Testing 是否已从 0 变为 1。"
echo "本次设备 UDID: $UDID"
