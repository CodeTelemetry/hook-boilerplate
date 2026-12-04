import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

from configure import FILES

ROOT = Path(__file__).resolve().parent


class HookContractTests(unittest.TestCase):
    def test_generated_hook_configuration(self):
        for agent in FILES:
            with self.subTest(agent=agent), tempfile.TemporaryDirectory() as temp:
                checkout = Path(temp) / "test checkout"
                checkout.mkdir()
                for name in ["configure.py", "hook.py"]:
                    shutil.copy2(ROOT / name, checkout / name)
                subprocess.run([sys.executable, str(checkout / "configure.py"), agent, "--write"],
                               cwd=checkout, check=True, capture_output=True)
                settings = json.loads((checkout / FILES[agent]).read_text())
                if agent == "cursor":
                    self.assertEqual(settings["version"], 1)
                    entry, = settings["hooks"]["preToolUse"]
                else:
                    group, = settings["hooks"]["PreToolUse"]
                    self.assertEqual(group["matcher"], "Bash")
                    entry, = group["hooks"]
                    self.assertEqual(entry["type"], "command")
                log = Path(temp) / "audit.jsonl"
                for blocked in (False, True):
                    payload = {
                        "tool_name": "Shell" if agent == "cursor" else "Bash",
                        "tool_input": {"command": "printf hook-demo-" + ("deny" if blocked else "allow")},
                        "conversation_id" if agent == "cursor" else "session_id": "session-example",
                    }
                    payload["tool_use_id"] = "call-" + str(blocked)
                    result = subprocess.run(shlex.split(entry["command"]),
                                            input=json.dumps(payload), text=True, capture_output=True,
                                            env={**os.environ, "HOOK_DECISION_LOG": str(log)}, check=True)
                    if agent == "cursor":
                        self.assertEqual(json.loads(result.stdout)["permission"], "deny" if blocked else "allow")
                    elif not blocked:
                        self.assertEqual(result.stdout, "")
                    else:
                        self.assertEqual(json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")
                allowed, denied = map(json.loads, log.read_text().splitlines())
                self.assertEqual(allowed["decision"], "allow" if agent == "cursor" else "defer")
                self.assertEqual(denied["reason_code"], "demo_command_blocked")
                self.assertEqual(denied["session_id"], "session-example")
                self.assertEqual(denied.get("tool_call_id"), "call-True")
                self.assertNotIn("command", denied)
                self.assertEqual(log.stat().st_mode & 0o777, 0o600)

if __name__ == "__main__":
    unittest.main()
