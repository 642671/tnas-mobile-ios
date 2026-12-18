#!/bin/bash
# 在 Mac 的普通终端里执行（不是 AI 沙箱会话）：打通 WSL → Mac 免密 SSH
# 用法：bash ~/tnas-mobile-ios/setup_ssh_from_mac.sh
set -e

WSL="milo@10.18.15.119"
PUB="$HOME/tnas-mobile-ios/wsl_mac.pub"

echo "== 1. 从 WSL 读取公钥（不存在则生成；只读取 .pub，不触碰私钥）=="
ssh "$WSL" 'mkdir -p ~/.ssh && chmod 700 ~/.ssh; [ -f ~/.ssh/id_ed25519_mac ] || ssh-keygen -t ed25519 -N "" -C "milo-wsl-to-mac" -f ~/.ssh/id_ed25519_mac >/dev/null; cat ~/.ssh/id_ed25519_mac.pub' > "$PUB"
echo "公钥已保存到 $PUB:"
cat "$PUB"

echo
echo "== 2. 追加公钥到 Mac 的 authorized_keys（只追加，不覆盖）=="
if grep -qF "$(cat "$PUB")" ~/.ssh/authorized_keys 2>/dev/null; then
  echo "该公钥已存在，跳过追加"
else
  cat "$PUB" >> ~/.ssh/authorized_keys
  echo "已追加"
fi
chmod 700 ~/.ssh && chmod 600 ~/.ssh/authorized_keys
echo "authorized_keys 行数: $(wc -l < ~/.ssh/authorized_keys)"

echo
echo "== 3. 在 WSL 写入 Host mac 配置（只追加，不动已有内容）=="
ssh "$WSL" 'CFG=~/.ssh/config; touch "$CFG" && chmod 600 "$CFG"; if grep -qE "^Host mac[[:space:]]*$" "$CFG"; then echo "Host mac 已存在，跳过"; else cat >> "$CFG" <<EOF

Host mac
    HostName 10.18.15.133
    User mac
    IdentityFile ~/.ssh/id_ed25519_mac
    IdentitiesOnly yes
    ServerAliveInterval 30
EOF
echo "已写入 Host mac"; fi'

echo
echo "== 4. 修复 WSL 侧 known_hosts 中 Mac 的旧主机密钥 =="
echo "    （Host key verification failed 的根因：Mac 升级后 sshd 主机密钥变了）"
ssh "$WSL" 'ssh-keygen -R 10.18.15.133 >/dev/null 2>&1; ssh-keyscan -H -T 8 10.18.15.133 >> ~/.ssh/known_hosts 2>/dev/null; chmod 600 ~/.ssh/known_hosts; echo "known_hosts 已刷新，旧条目备份为 ~/.ssh/known_hosts.old"'

echo
echo "== 5. 从 WSL 免密验收 =="
ssh "$WSL" 'ssh -o BatchMode=yes -o ConnectTimeout=5 mac "sw_vers; uname -m; whoami"'

echo
echo "完成。若第 5 步输出了 sw_vers/uname/whoami 三行，则 WSL→Mac 免密 SSH 全部打通。"
