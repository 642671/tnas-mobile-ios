#!/usr/bin/env bash
# 在 WSL (milo@10.18.15.119) 上执行：配置 WSL -> Mac 免密 SSH
# 用法：bash setup_wsl_ssh.sh
# 说明：本脚本只生成新密钥、只追加 ~/.ssh/config 片段，不动 Mac 上的任何文件。
set -euo pipefail

echo "== 0. 前提自检（应输出 Milo-Office / milo）=="
hostname; whoami

echo
echo "== 1. 生成专用密钥（已存在则跳过）=="
mkdir -p "$HOME/.ssh" && chmod 700 "$HOME/.ssh"
KEY="$HOME/.ssh/id_ed25519_mac"
if [ ! -f "$KEY" ]; then
  ssh-keygen -t ed25519 -N "" -C "milo-wsl-to-mac" -f "$KEY"
else
  echo "$KEY 已存在，跳过生成"
fi
chmod 600 "$KEY"

echo
echo "== 2. 把下面这行公钥追加到 Mac 的 ~/.ssh/authorized_keys =="
echo "----- BEGIN PUBLIC KEY -----"
cat "${KEY}.pub"
echo "----- END PUBLIC KEY -----"
echo
echo "在 Mac 上执行（蚚i）："
echo '  echo "粘贴的公钥" >> ~/.ssh/authorized_keys'
echo '  chmod 600 ~/.ssh/authorized_keys && chmod 700 ~/.ssh'

echo
echo "== 3. 写入/更新 ~/.ssh/config 的 Host mac =="
CFG="$HOME/.ssh/config"
touch "$CFG" && chmod 600 "$CFG"
if grep -qE '^Host mac[[:space:]]*$' "$CFG"; then
  echo "已存在 Host mac 条目，跳过写入（请人工核对 HostName=10.18.15.133 / User=mac）"
else
  cat >> "$CFG" <<'EOF'

Host mac
    HostName 10.18.15.133
    User mac
    IdentityFile ~/.ssh/id_ed25519_mac
    IdentitiesOnly yes
    ServerAliveInterval 30
EOF
  echo "已追加 Host mac 配置"
fi

echo
echo "== 4. Mac 端授权完成后，从 WSL 验收 =="
echo 'ssh -o BatchMode=yes -o ConnectTimeout=5 mac "sw_vers; uname -m; whoami"'
