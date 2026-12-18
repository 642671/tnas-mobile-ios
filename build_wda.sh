#!/bin/bash
# 用 Personal Team 签名并安装 WebDriverAgent 到真机（iOS 17+ / Xcode 27）
# 免费账号必须用团队唯一 bundle id，不能用默认的 com.facebook.WebDriverAgentRunner
# 运行方式：在 Mac 自己的终端执行（需访问 Xcode 账号凭证）
#   bash ~/tnas-mobile-ios/build_wda.sh
set -e

export PATH="$HOME/.local/bin:$HOME/.npm-global/bin:$PATH"
WDA="$HOME/.appium/node_modules/appium-xcuitest-driver/node_modules/appium-webdriveragent"
TEAM="FQ4RPH6JLZ"
BUNDLE_RUNNER="com.qimiao.WebDriverAgentRunner"
BUNDLE_LIB="com.qimiao.WebDriverAgentLib"
BUNDLE_APP="com.qimiao.WebDriverAgentRunner.xctrunner"

echo "== 0. 检测 iPhone =="
UDID=$(timeout 20 pymobiledevice3 usbmux list 2>/dev/null | python3 -c "
import sys,json
try:
    d=json.load(sys.stdin)
    phones=[x for x in d if x.get('DeviceClass')=='iPhone']
    if not phones: sys.exit(1)
    print(phones[0]['UniqueDeviceID'])
except Exception: sys.exit(1)
" || true)
[ -z "$UDID" ] && { echo "未检测到 iPhone，请插线解锁并信任"; exit 1; }
echo "UDID: $UDID"

echo
echo "== 1. 备份并改写 WDA 的 bundle id（免费账号必需）=="
PBX="$WDA/WebDriverAgent.xcodeproj/project.pbxproj"
cp -n "$PBX" "$PBX.bak"
sed -i '' "s/com.facebook.WebDriverAgentRunner.xctrunner/$BUNDLE_APP/g; s/com.facebook.WebDriverAgentRunner/$BUNDLE_RUNNER/g; s/com.facebook.WebDriverAgentLib/$BUNDLE_LIB/g" "$PBX"
echo "bundle id 已改为 $BUNDLE_APP"

echo
echo "== 2. 用 Personal Team 签名构建 WDA 到真机 =="
cd "$WDA"
xcodebuild -project WebDriverAgent.xcodeproj \
  -scheme WebDriverAgentRunner \
  -destination "platform=iOS,id=$UDID" \
  -allowProvisioningUpdates \
  DEVELOPMENT_TEAM="$TEAM" \
  CODE_SIGN_STYLE=Automatic \
  build-for-testing

echo
echo "== 3. 安装 WDA Runner 到真机 =="
DERIVED=$(xcodebuild -project WebDriverAgent.xcodeproj -scheme WebDriverAgentRunner \
  -destination "platform=iOS,id=$UDID" -showBuildSettings 2>/dev/null \
  | grep ' BUILD_DIR = ' | head -1 | sed 's/.*= //')
RUNNER_APP=$(find "$DERIVED" -path '*Debug-iphoneos/WebDriverAgentRunner-Runner.app' -type d 2>/dev/null | head -1)
if [ -n "$RUNNER_APP" ]; then
  xcrun devicectl device install app --device "$UDID" "$RUNNER_APP" 2>&1
else
  echo "未找到 Runner.app，产物目录：$DERIVED"
  find "$DERIVED" -maxdepth 2 -name '*.app' -type d 2>/dev/null | head
fi

echo
echo "== 4. 在手机上信任开发者证书（首次必需）=="
echo "手机：设置 → 通用 → VPN与设备管理 → 选 qi miao / qishiyi77@gmail.com → 信任"
echo
echo "== 5. WDA bundle id（配 Appium capabilities 用）=="
echo "$BUNDLE_APP"
