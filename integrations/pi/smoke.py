"""Drive a real pi or omp extension through two shell calls with a local model fixture."""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from threading import Thread
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
MODEL = "marker-model"
MARKERS = ("allow", "deny")


class FixtureModel(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        size = int(self.headers.get("Content-Length", 0))
        if self.path != "/v1/chat/completions" or not 0 < size <= 1024 * 1024:
            self.send_error(400)
            return
        request = json.loads(self.rfile.read(size))
        turn = len(self.server.responses)
        if request.get("model") != MODEL or turn > 2:
            self.send_error(400)
            return

        self.server.responses.append([m for m in request["messages"] if m["role"] == "tool"])
        if turn < 2:
            tool = next(t["function"] for t in request["tools"] if t["function"]["name"] == "bash")
            arguments = {"command": "printf hook-demo-" + MARKERS[turn]}
            if "_i" in tool["parameters"].get("required", []):
                arguments["_i"] = "Exercise harmless hook marker"
            call = {"index": 0, "id": "call_" + uuid.uuid4().hex[:20], "type": "function",
                    "function": {"name": "bash", "arguments": json.dumps(arguments)}}
            delta, finish = {"role": "assistant", "tool_calls": [call]}, "tool_calls"
        else:
            delta, finish = {"role": "assistant", "content": "Fixture complete."}, "stop"

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for payload, reason in [(delta, None), ({}, finish)]:
            chunk = {"id": "chatcmpl-demo", "created": int(time.time()), "model": MODEL,
                     "object": "chat.completion.chunk",
                     "choices": [{"index": 0, "delta": payload, "finish_reason": reason}]}
            self.wfile.write(("data: " + json.dumps(chunk) + "\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")


def exercise(args, home, server):
    agent_dir = home / (".pi" if args.agent == "pi" else ".omp") / "agent"
    agent_dir.mkdir(parents=True)
    model = {"id": MODEL, "name": "Local hook exercise", "reasoning": False,
             "input": ["text"], "contextWindow": 65536, "maxTokens": 2000,
             "cost": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0}}
    provider = {"baseUrl": f"http://127.0.0.1:{server.server_port}/v1", "apiKey": "fixture",
                "api": "openai-completions", "models": [model]}
    models_file = agent_dir / ("models.json" if args.agent == "pi" else "models.yml")
    models_file.write_text(json.dumps({"providers": {"hookfixture": provider}}))
    audit = home / "decisions.jsonl"
    env = {"PATH": os.environ["PATH"], "HOME": str(home), "LANG": "C.UTF-8",
           "PI_CODING_AGENT_DIR": str(agent_dir), "HOOK_DECISION_LOG": str(audit),
           "PI_SKIP_VERSION_CHECK": "1", "OTEL_SDK_DISABLED": "true"}
    if args.export:
        for name in ("OTEL_EXPORTER_OTLP_ENDPOINT", "OTEL_EXPORTER_OTLP_HEADERS"):
            if not os.environ.get(name):
                raise SystemExit(f"Set {name} for the intended workspace before using --export.")
            env[name] = os.environ[name]
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        env.update(OTEL_SDK_DISABLED="false", OTEL_EXPORTER_OTLP_PROTOCOL="http/protobuf",
                   OTEL_LOGS_EXPORTER="none", OTEL_METRICS_EXPORTER="none",
                   OTEL_RESOURCE_ATTRIBUTES=f"process.working_directory={ROOT},vcs.ref.head.revision={revision}")

    cli = shutil.which(args.binary or args.agent)
    if cli is None:
        raise SystemExit(f"Could not locate {args.binary or args.agent}")
    cmd = [cli, "--no-extensions", "-e", str(ROOT / "integrations/pi" / (args.agent + ".ts")),
           "--tools", "bash", "--no-skills", "--mode", "json", "--thinking", "off",
           "--system-prompt", "Test the example hooks.", "--model", "hookfixture/" + MODEL]
    if args.agent == "pi":
        cmd.append("--no-mcp")
        if args.export:
            if not args.pi_otel:
                raise SystemExit("For pi with --export, supply --pi-otel PATH to pi-otel/dist/index.js.")
            cmd.extend(["-e", str(args.pi_otel.resolve())])
    else:
        cmd.extend(["--no-context-files", "--no-rules", "--no-title", "--no-prewalk",
                    "--no-lsp", "--max-time", "45"])
    subprocess.run(cmd + ["-p", "Run the two harmless hook-boilerplate shell markers."],
                   env=env, cwd=ROOT, stdout=subprocess.DEVNULL, check=True, timeout=65)

    rows = [json.loads(line) for line in audit.read_text().splitlines()]
    results = server.responses[-1]
    if (len(server.responses) != 3 or [r["decision"] for r in rows] != ["defer", "deny"]
            or [r["tool_call_id"] for r in rows] != [r["tool_call_id"] for r in results]
            or results[0]["content"] != "hook-demo-allow"
            or "example.command-policy" not in results[1]["content"]):
        raise SystemExit("The client did not return the two expected decisions and tool results.")
    for row in rows:
        print(json.dumps(row))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agent", choices=("pi", "omp"))
    parser.add_argument("--binary", help="path to the coding agent executable")
    parser.add_argument("--export", action="store_true", help="send real client traces using the OTLP environment")
    parser.add_argument("--pi-otel", type=Path, help="installed pi-otel extension entry file")
    with tempfile.TemporaryDirectory(prefix="hook-smoke-") as tmp:
        with HTTPServer(("127.0.0.1", 0), FixtureModel) as fixture:
            fixture.responses = []
            thread = Thread(target=fixture.serve_forever, daemon=True)
            thread.start()
            try:
                exercise(parser.parse_args(), Path(tmp), fixture)
            finally:
                fixture.shutdown()
                thread.join()
