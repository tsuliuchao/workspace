#!/usr/bin/env python3
# Claude Code 子任务状态栏：逐行展示每个 subagent 的运行状态/进度
import sys
import json


def main():
    raw = sys.stdin.read()
    if not raw.strip():
        return
    try:
        data = json.loads(raw)
    except Exception:
        return

    tasks = data.get("tasks") or []
    for t in tasks:
        tid = t.get("id")
        status = t.get("status") or "unknown"
        label = t.get("label") or t.get("description") or t.get("name") or "task"
        tokens = t.get("tokenCount")
        model = t.get("model")

        if status == "running":
            icon, color = "●", 33        # 黄色，进行中
        elif status == "completed":
            icon, color = "✓", 32        # 绿色，完成
        elif status == "failed":
            icon, color = "✗", 31        # 红色，失败
        else:
            icon, color = "○", 90        # 灰色，其它(killed 等)

        s = f"\033[{color}m{icon}\033[0m {label}"
        if tokens is not None:
            s += f"  \033[90m{tokens} tok\033[0m"
        if model:
            s += f"  \033[90m{model}\033[0m"

        print(json.dumps({"id": tid, "content": s}, ensure_ascii=False))


if __name__ == "__main__":
    main()
