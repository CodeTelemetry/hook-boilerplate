import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from configure import FILES, config

ROOT = Path(__file__).resolve().parent


class HookContractTests(unittest.TestCase):
    def test_stdio_contracts(self):
        for agent in FILES:
            with self.subTest(agent=agent), tempfile.TemporaryDirectory() as temp:
                log = Path(temp) / "audit.jsonl"
                for blocked in (False, True):
                    payload = {
                        "tool_name": {"cursor": "Shell", "gemini": "run_shell_command"}.get(agent, "Bash"),
                        "tool_input": {"command": "printf hook-demo-" + ("deny" if blocked else "allow")},
                        "conversation_id" if agent == "cursor" else "session_id": "session-example",
                    }
                    if agent != "gemini":
                        payload["tool_use_id"] = "call-" + str(blocked)
                    result = subprocess.run([sys.executable, str(ROOT / "hook.py"), agent],
                                            input=json.dumps(payload), text=True, capture_output=True,
                                            env={**os.environ, "HOOK_DECISION_LOG": str(log)}, check=True)
                    if agent == "cursor":
                        self.assertEqual(json.loads(result.stdout)["permission"], "deny" if blocked else "allow")
                    elif not blocked:
                        self.assertEqual(result.stdout, "")
                    elif agent == "gemini":
                        self.assertEqual(json.loads(result.stdout)["decision"], "deny")
                    else:
                        self.assertEqual(json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")
                allowed, denied = map(json.loads, log.read_text().splitlines())
                self.assertEqual(allowed["decision"], "allow" if agent == "cursor" else "defer")
                self.assertEqual(denied["reason_code"], "demo_command_blocked")
                self.assertEqual(denied["session_id"], "session-example")
                self.assertEqual(denied.get("tool_call_id"), None if agent == "gemini" else "call-True")
                self.assertNotIn("command", denied)
                self.assertEqual(log.stat().st_mode & 0o777, 0o600)

    def test_config_dispatches_to_matching_adapter(self):
        for agent in FILES:
            groups = next(iter(config(agent)["hooks"].values()))
            entry = groups[0] if agent == "cursor" else groups[0]["hooks"][0]
            self.assertIn("hook.py", entry["command"])
            self.assertTrue(entry["command"].endswith(agent))


if __name__ == "__main__":
    unittest.main()
