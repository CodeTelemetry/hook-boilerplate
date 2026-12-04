# Devin CLI

Print the configuration for this checkout and put the `PreToolUse` entry in your project's `.devin/hooks.v1.json`. In this standalone file the event map is the root JSON object. Preserve any existing entries. In the alternative `.devin/config.json` location the event map lives under the `hooks` key.

```sh
python3 integrations/command_audit.py devin --config
```

Set `HOOK_DECISION_LOG` to a fresh local file before starting Devin CLI in this checkout. Ask it to run the two shell markers from the root README. The hook reads `tool_input.command` for Devin's `exec` tool, exits successfully with empty stdout for ordinary commands, and replies with `{"decision":"block","reason":"…"}` for the denial marker. It preserves `session_id` and an original `tool_use_id` when the agent supplies one. A `prompt_id` can cover multiple calls.

Use the published Connect client with `--client devin` for telemetry and choose the intended organization. The workspace policy runs independently of that collector.

[Devin hook configuration and event contracts](https://docs.devin.ai/cli/extensibility/hooks) · [CodeTelemetry Connect](https://github.com/CodeTelemetry/codetelemetry-mcp#antigravity-and-devin)
