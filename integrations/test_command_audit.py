import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("command_audit.py")


class PreToolUseConfigTests(unittest.TestCase):
    def test_project_configs_and_decisions(self):
        for agent in ["antigravity", "devin"]:
            with self.subTest(agent=agent), tempfile.TemporaryDirectory() as temp:
                log = Path(temp) / "decisions.jsonl"
                config = json.loads(subprocess.check_output([sys.executable, SCRIPT, agent, "--config"]))
                if agent == "antigravity":
                    config = config["example.command-policy"]
                group, = config["PreToolUse"]
                entry, = group["hooks"]
                for case in ["allow", "deny"]:
                    cmd = "printf hook-demo-" + case
                    if agent == "devin":
                        payload = {"session_id": "sample", "prompt_id": "turn", "tool_use_id": "call-" + case,
                                   "tool_name": "exec", "tool_input": {"command": cmd}}
                    else:
                        payload = {"conversationId": "sample", "stepIdx": 42,
                                   "toolCall": {"id": "call-" + case, "name": "run_command", "args": {"CommandLine": cmd}}}
                    p = subprocess.run(shlex.split(entry["command"]), input=json.dumps(payload), capture_output=True,
                                       env={**os.environ, "HOOK_DECISION_LOG": str(log)}, text=True, check=True)
                    if case == "deny":
                        self.assertEqual(json.loads(p.stdout)["decision"], "block" if agent == "devin" else "deny")
                    elif agent == "devin":
                        self.assertEqual(p.stdout, "")
                    else:
                        self.assertEqual(json.loads(p.stdout), {"decision": "allow"})
                rows = [json.loads(line) for line in log.read_text().splitlines()]
                self.assertEqual([r["tool_call_id"] for r in rows], ["call-allow", "call-deny"])
                self.assertEqual([r["reason_code"] for r in rows], ["no_rule_matched", "demo_command_blocked"])
                self.assertNotIn("printf ", log.read_text())
                self.assertEqual(group["matcher"], "^exec$" if agent == "devin" else "^run_command$")


if __name__ == "__main__":
    unittest.main()
