"""Kiro CLI V3 shell hook. Read the event on stdin and signal a block with exit 2."""
import datetime
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hook import DENY_REASON, MAX_INPUT, append_record


def main():
    raw = sys.stdin.buffer.read(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT:
        raise SystemExit("Kiro hook input exceeds 1 MiB")
    event = json.loads(raw)
    if not isinstance(event, dict) or event.get("hook_event_name") != "PreToolUse":
        raise SystemExit("expected a Kiro PreToolUse event")
    args = event.get("tool_input")
    command = args.get("command") if isinstance(args, dict) else None
    blocked = isinstance(command, str) and "hook-demo-deny" in command
    record = {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "event": "hook_decision",
        "agent": "kiro",
        "hook_name": "example.command-policy",
        "decision": "deny" if blocked else "defer",
        "reason_code": "demo_command_blocked" if blocked else "no_rule_matched",
    }
    for key in ("session_id", "tool_name"):
        value = event.get(key)
        if isinstance(value, str) and 0 < len(value.encode("utf-8")) <= 512:
            record[key] = value
    if log := os.environ.get("HOOK_DECISION_LOG"):
        try:
            append_record(log, record)
        except OSError as error:
            print(f"Decision logging unavailable: {error}", file=sys.stderr)
    if blocked:
        print(DENY_REASON, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
