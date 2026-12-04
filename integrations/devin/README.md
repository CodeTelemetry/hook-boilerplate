# Devin CLI

Print the configuration for this checkout and put the `PreToolUse` entry in your project's `.devin/hooks.v1.json`. In this standalone file the event map is the root JSON object. Preserve any existing entries. In the alternative `.devin/config.json` location the event map lives under the `hooks` key.

```sh
python3 integrations/command_audit.py devin --config
```

Set `HOOK_DECISION_LOG` to a fresh local file before starting Devin CLI in this checkout. Ask it to run the two shell markers from the root README. The hook reads `tool_input.command` for Devin's `exec` tool, exits successfully with empty stdout for ordinary commands, and replies with `{"decision":"block","reason":"…"}` for the denial marker. It preserves `session_id` and an original `tool_use_id` when the agent supplies one. A `prompt_id` can cover multiple calls.

Use the published Connect client with `--client devin` for telemetry and choose the intended organization. The workspace policy runs independently of that collector.

[Devin hook configuration and event contracts](https://docs.devin.ai/cli/extensibility/hooks) · [CodeTelemetry Connect](https://github.com/CodeTelemetry/codetelemetry-mcp#antigravity-and-devin)

For a headless test in a trusted checkout, give the two harmless fixture commands ordinary permission to run. Merge the following entry into the checkout's `.devin/config.local.json`. Without permission, headless Devin can refuse the control command independently of the hook.

```json
{"permissions":{"allow":["Exec(printf hook-demo-allow)","Exec(printf hook-demo-deny)"]}}
```

Devin CLI 3000.15.14 ran this native configuration on December 4, 2026. In the CodeTelemetry Public session, the allowed and blocked calls' original IDs matched both audit records. Only the executed command had a recorded success value. The hook's denial and the client's refusal supplied the evidence that the other command was blocked.
