#!/usr/bin/env bash
# 将 ~/.claude 的受跟踪配置提交并推送到远程备份仓库（https://github.com/tsuliuchao/workspace.git）
# 用法: backup-claude-config.sh [提交说明]
set -uo pipefail
cd "$HOME/.claude" || exit 0
git rev-parse --git-dir >/dev/null 2>&1 || exit 0
git add -A -- . 2>/dev/null || exit 0
if git diff --cached --quiet; then
  exit 0
fi
msg="${1:-backup: claude config $(date '+%Y-%m-%d %H:%M:%S')}"
if git commit -q -m "$msg" && git push -q origin HEAD 2>/dev/null; then
  echo "claude-config backup pushed: $(git rev-parse --short HEAD)"
else
  echo "claude-config backup push failed (will retry next session)" >&2
  exit 1
fi
