"""A pre-tool hook for the harmless hook-boilerplate shell demo (POSIX)."""
import datetime
import fcntl
import json
import os
import stat
import sys

AGENTS = ("claude", "codex", "cursor", "pi", "omp")
DENY_REASON = "The example.command-policy hook blocks the hook-demo-deny marker."
SHELL_TOOLS = {"Bash", "bash", "Shell", "shell", "run_shell_command", "exec_command"}
MAX_INPUT = 1024 * 1024
MAX_LOG = 4 * 1024 * 1024


def decision_for(agent, payload):
    tool = payload.get("tool_name")
    args = payload.get("tool_input")
    command = args.get("command") if isinstance(args, dict) else None
    blocked = tool in SHELL_TOOLS and isinstance(command, str) and "hook-demo-deny" in command
    # Cursor's preToolUse protocol returns an explicit permission.
    decision = "deny" if blocked else ("allow" if agent == "cursor" else "defer")
    record = {
        "event": "hook_decision",
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "agent": agent,
        "hook_name": "example.command-policy",
        "decision": decision,
        "reason_code": "demo_command_blocked" if blocked else "no_rule_matched",
    }
    fields = {
        "session_id": payload.get("conversation_id" if agent == "cursor" else "session_id"),
        "tool_name": tool,
        "tool_call_id": payload.get("tool_use_id"),
    }
    if agent == "pi":
        fields["session_file_id"] = payload.get("session_file_id")
    for name, value in fields.items():
        if isinstance(value, str) and 0 < len(value.encode("utf-8")) <= 512:
            record[name] = value

    if agent == "cursor":
        reply = {"permission": decision}
        if blocked:
            reply.update(user_message=DENY_REASON, agent_message=DENY_REASON)
    elif not blocked:
        reply = None
    elif agent in ("pi", "omp"):
        reply = {"block": True, "reason": DENY_REASON}
    else:
        reply = {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                        "permissionDecision": "deny",
                                        "permissionDecisionReason": DENY_REASON}}
    return record, reply


def append_record(path, record):
    flags = os.O_APPEND | os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK
    line = (json.dumps(record, separators=(",", ":")) + "\n").encode("utf-8")
    with os.fdopen(os.open(path, flags, 0o600), "ab", buffering=0) as log:
        if not stat.S_ISREG(os.fstat(log.fileno()).st_mode):
            raise OSError("expected a regular file")
        fcntl.flock(log, fcntl.LOCK_EX)
        if os.fstat(log.fileno()).st_size + len(line) > MAX_LOG:
            raise OSError("demo log reached 4 MiB")
        log.write(line)


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in AGENTS:
        raise SystemExit("Usage: python3 hook.py {claude,codex,cursor,pi,omp}")
    raw = sys.stdin.buffer.read(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT:
        raise SystemExit("hook input exceeds 1 MiB")
    payload = json.loads(raw)
    if not isinstance(payload, dict):
        raise SystemExit("expected a JSON object")
    record, reply = decision_for(sys.argv[1], payload)
    if path := os.environ.get("HOOK_DECISION_LOG"):
        try:
            append_record(path, record)
        except OSError as error:
            print(f"Decision logging unavailable: {error.strerror or error}", file=sys.stderr)
    if reply is not None:
        print(json.dumps(reply))


if __name__ == "__main__":
    main()
