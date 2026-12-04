"""PreToolUse adapters for Antigravity and Devin (POSIX)."""
import argparse
import datetime
import json
import os
from pathlib import Path
import shlex
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hook import DENY_REASON, MAX_INPUT, append_record


def config(agent):
    command = shlex.join([sys.executable, str(Path(__file__).resolve()), agent])
    tool = "exec" if agent == "devin" else "run_command"
    group = {"matcher": f"^{tool}$", "hooks": [{"type": "command", "command": command}]}
    hooks = {"PreToolUse": [group]}
    if agent == "devin":
        return hooks
    return {"example.command-policy": hooks}


def decision_for(agent, payload):
    if agent == "devin":
        session = payload.get("session_id")
        call_id = payload.get("tool_use_id")
        tool = payload.get("tool_name")
        args = payload.get("tool_input")
        command = args.get("command") if isinstance(args, dict) and tool == "exec" else None
    else:
        session = payload.get("conversationId")
        call = payload.get("toolCall") or {}
        call_id = call.get("id")
        tool = call.get("name")
        args = call.get("args")
        command = args.get("CommandLine") if isinstance(args, dict) and tool == "run_command" else None

    blocked = isinstance(command, str) and "hook-demo-deny" in command
    # The hooks use different wires: an unopinionated Devin hook can return
    # nothing, while Antigravity's "allow" delegates to its ordinary policy.
    if agent == "devin":
        reply = {"decision": "block", "reason": DENY_REASON} if blocked else None
        verdict = "deny" if blocked else "defer"
    else:
        verdict = "deny" if blocked else "allow"
        reply = {"decision": verdict}
        if blocked:
            reply["reason"] = DENY_REASON

    record = {"event": "hook_decision", "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "agent": agent, "hook_name": "example.command-policy", "decision": verdict,
              "reason_code": "demo_command_blocked" if blocked else "no_rule_matched"}
    for name, value in (("session_id", session), ("tool_name", tool), ("tool_call_id", call_id)):
        if isinstance(value, str) and 0 < len(value.encode("utf-8")) <= 512:
            record[name] = value
    return record, reply


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agent", choices=["antigravity", "devin"])
    parser.add_argument("--config", action="store_true", help="print this checkout's project hook configuration")
    options = parser.parse_args()
    if options.config:
        print(json.dumps(config(options.agent), indent=2))
        sys.exit(0)

    data = sys.stdin.buffer.read(MAX_INPUT + 1)
    if len(data) > MAX_INPUT:
        raise SystemExit("hook input exceeds 1 MiB")
    payload = json.loads(data)
    if not isinstance(payload, dict):
        raise SystemExit("expected a JSON object")
    record, reply = decision_for(options.agent, payload)
    if path := os.environ.get("HOOK_DECISION_LOG"):
        try:
            append_record(path, record)
        except OSError as error:
            print(f"Decision logging unavailable: {error.strerror or error}", file=sys.stderr)
    if reply is not None:
        print(json.dumps(reply))
