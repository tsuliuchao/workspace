#!/usr/bin/env python3
"""Git clean filter: redact secrets before committing settings.json."""
import json
import re
import sys

SENSITIVE_KEY = re.compile(r"(TOKEN|SECRET|PASSWORD|PASSWD|API_KEY|AUTH_KEY|COOKIE)", re.I)
SENSITIVE_VALUE = re.compile(r"(sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})")
PLACEHOLDER = "<REDACTED>"


def redact(obj):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if isinstance(k, str) and SENSITIVE_KEY.search(k) and isinstance(v, str) and v:
                out[k] = PLACEHOLDER
            else:
                out[k] = redact(v)
        return out
    if isinstance(obj, list):
        return [redact(x) for x in obj]
    if isinstance(obj, str):
        return SENSITIVE_VALUE.sub(PLACEHOLDER, obj)
    return obj


def main():
    raw = sys.stdin.read()
    if not raw.strip():
        return
    try:
        data = json.loads(raw)
    except Exception:
        sys.stdout.write(raw)
        return
    sys.stdout.write(json.dumps(redact(data), ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
