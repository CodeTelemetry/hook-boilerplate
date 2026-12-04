// Both clients load extensions in-process. Adapt the public extension API to
// the same local decision program as the command-hook examples.
import { execFileSync } from "node:child_process";
import { basename } from "node:path";
import { fileURLToPath } from "node:url";

const hook = fileURLToPath(new URL("../../hook.py", import.meta.url));

export function register(api, agent) {
  api.on("tool_call", (event, ctx) => {
    if (event.toolName !== "bash") return;
    const input = {
      session_id: ctx.sessionManager.getSessionId(),
      tool_use_id: event.toolCallId,
      tool_name: event.toolName,
      tool_input: { command: event.input.command },
    };
    if (agent === "pi") {
      const file = ctx.sessionManager.getSessionFile();
      if (file) input.session_file_id = basename(file, ".jsonl");
    }
    const reply = execFileSync("python3", [hook, agent], {
      input: JSON.stringify(input),
      encoding: "utf8",
      timeout: 3000,
      stdio: ["pipe", "pipe", "inherit"],
    }).trim();
    if (reply) return JSON.parse(reply);
  });
}
