import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


class KiroHookContracts(unittest.TestCase):
    def test_configured_command_defers_and_blocks(self):
        config = json.loads((HERE / "hooks.json").read_text())
        self.assertEqual(config["version"], "v1")
        hook, = config["hooks"]
        self.assertEqual((hook["trigger"], hook["matcher"]), ("PreToolUse", "shell"))
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "decisions.jsonl"
            for marker, status in [("allow", 0), ("deny", 2)]:
                event = {"hook_event_name": "PreToolUse", "session_id": "same-session",
                         "tool_name": "shell", "tool_input": {"command": f"printf hook-demo-{marker}"}}
                result = subprocess.run(shlex.split(hook["action"]["command"]), cwd=ROOT,
                                        env={**os.environ, "HOOK_DECISION_LOG": str(log)},
                                        input=json.dumps(event), capture_output=True, text=True)
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertEqual(result.stdout, "")
                if status:
                    self.assertIn("example.command-policy", result.stderr)
            records = [json.loads(line) for line in log.read_text().splitlines()]
            self.assertEqual([r["decision"] for r in records], ["defer", "deny"])
            self.assertTrue(all(r["session_id"] == "same-session" for r in records))
            self.assertTrue(all("tool_call_id" not in r for r in records))


if __name__ == "__main__":
    unittest.main()
