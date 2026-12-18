#!/bin/bash
# 修复 WSL → Mac 免密 SSH 最后一环：Permission denied (publickey)
# 根因：WSL 上已有的 Host mac 条目用了错误的 IdentityFile 或旧地址
# 用法：bash ~/tnas-mobile-ios/fix_ssh_auth.sh
set -e
WSL="milo@10.18.15.119"

echo "== 1. 诊断：WSL 上现有的 Host mac 配置 =="
ssh "$WSL" 'grep -n -A8 -i "^[[:space:]]*Host[[:space:]]\+mac" ~/.ssh/config 2>/dev/null || echo "(未找到 Host mac 条目)"'

echo
echo "== 2. 重写 WSL 的 Host mac 配置（指向 10.18.15.133 + 专用密钥）=="
ssh "$WSL" 'bash -s' <<'REMOTE'
python3 - <<'PY'
import os, re
p = os.path.expanduser('~/.ssh/config')
s = open(p).read() if os.path.exists(p) else ''
# 删除已有的 Host mac 块（直到下一个 Host 指令或文件末尾）
s = re.sub(r'(?ms)^Host mac[ \t]*$.*?(?=^Host |\Z)', '', s)
s = s.rstrip()
s += '''

Host mac
    HostName 10.18.15.133
    User mac
    IdentityFile ~/.ssh/id_ed25519_mac
    IdentitiesOnly yes
    ServerAliveInterval 30
'''
open(p, 'w').write(s + '\n')
os.chmod(p, 0o600)
print('Host mac 已重写')
PY
echo "--- 新配置 ---"
grep -A6 '^Host mac' ~/.ssh/config
echo "--- 密钥文件存在性 ---"
ls -l ~/.ssh/id_ed25519_mac ~/.ssh/id_ed25519_mac.pub
REMOTE

echo
echo "== 3. 验收（WSL → Mac 免密）=="
ssh "$WSL" 'ssh -o BatchMode=yes -o ConnectTimeout=6 mac "sw_vers; uname -m; whoami"'

echo
echo "完成。若上面输出了 sw_vers / uname / whoami 三行，则 WSL→Mac 免密 SSH 全部打通。"
