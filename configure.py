"""Print or create a repository-scoped hook config. Run from the example checkout."""
import argparse
import json
from pathlib import Path
import shlex
import sys

FILES = {"claude": ".claude/settings.local.json", "codex": ".codex/hooks.json",
         "cursor": ".cursor/hooks.json", "gemini": ".gemini/settings.json"}


def config(agent):
    command = shlex.join([sys.executable, str(Path(__file__).with_name("hook.py").resolve()), agent])
    if agent == "cursor":
        return {"version": 1, "hooks": {"preToolUse": [{"command": command}]}}
    entry = {"type": "command", "command": command}
    name = "BeforeTool" if agent == "gemini" else "PreToolUse"
    matcher = "run_shell_command" if agent == "gemini" else "Bash"
    return {"hooks": {name: [{"matcher": matcher, "hooks": [entry]}]}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agent", choices=FILES)
    parser.add_argument("--write", action="store_true", help="create config in this checkout")
    args = parser.parse_args()
    content = json.dumps(config(args.agent), indent=2) + "\n"
    if args.write:
        target = Path(__file__).resolve().parent / FILES[args.agent]
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            with target.open("x") as output:
                output.write(content)
        except FileExistsError:
            parser.exit(1, f"{target} already exists. Run without --write and merge the hooks entry.\n")
        print(target)
    else:
        print(content, end="")
