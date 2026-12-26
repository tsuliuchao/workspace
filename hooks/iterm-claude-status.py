#!/usr/bin/env python3
import sys
import json
import os
import re

EVENT = sys.argv[1] if len(sys.argv) > 1 else ""

try:
    data = json.load(sys.stdin)
except Exception:
    data = {}

# 四种状态及对应颜色
STATES = {
    "Working": ("22AA66", "Working"),
    "Waiting": ("D99B22", "Waiting"),
    "Idle":    ("888888", "Idle"),
    "Error":   ("DD4444", "Error"),
}

state = None

if EVENT in ("UserPromptSubmit", "PreToolUse", "PostToolUse"):
    state = "Working"

elif EVENT == "PermissionRequest":
    state = "Waiting"

elif EVENT == "Notification":
    notification = data.get("notification_type", "")
    if notification in ("permission_prompt", "elicitation_dialog"):
        state = "Waiting"
    elif notification == "idle_prompt":
        state = "Idle"

elif EVENT in ("PostToolUseFailure", "StopFailure"):
    state = "Error"

elif EVENT in ("Stop", "SessionEnd", "SessionStart"):
    state = "Idle"

if not state:
    sys.exit(0)

color, label = STATES[state]

# 获取当前项目或 Worktree 名称
cwd = data.get("cwd") or data.get("workspace", {}).get("current_dir") or os.getcwd()
project = os.path.basename(os.path.normpath(cwd)) or "Claude"

# 清理标题中的控制字符
project = re.sub(r"[\x00-\x1f\x7f;]", "", project)[:40]
title = f"Claude | {project} | {label}"

try:
    # 直接向当前终端输出，避免把控制序列写进 Claude 上下文
    with open("/dev/tty", "w") as tty:
        r, g, b = (
            int(color[0:2], 16),
            int(color[2:4], 16),
            int(color[4:6], 16)
        )

        # iTerm2 Tab 背景颜色
        tty.write(f"\033]6;1;bg;red;brightness;{r}\a")
        tty.write(f"\033]6;1;bg;green;brightness;{g}\a")
        tty.write(f"\033]6;1;bg;blue;brightness;{b}\a")

        # Tab 标题
        tty.write(f"\033]0;{title}\a")

        # iTerm2 Tab 状态指示器及副标题
        tty.write(
            f"\033]21337;indicator=#{color};"
            f"status={label};status-color=#{color}\033\\"
        )

        tty.flush()

except (OSError, IOError):
    pass
