# Antigravity CLI

Print a configuration for this checkout, then place its named group in your workspace's `.agents/hooks.json`. Preserve other named groups, including your collector. The generator writes absolute command paths because hook processes can use a different working directory.

```sh
python3 integrations/command_audit.py antigravity --config
```

Set `HOOK_DECISION_LOG` to a fresh local file before launching `agy` from this checkout. Ask it to run the two shell markers in the root README. On `PreToolUse`, this hook inspects `toolCall.args.CommandLine` for the `run_command` tool. It replies with `{"decision":"allow"}` to continue to ordinary permission checks or `{"decision":"deny","reason":"…"}` to block. The audit record captures `conversationId` and the original `toolCall.id` when supplied. `stepIdx` belongs to the agent's trajectory; it is not an invocation ID.

The policy and the CodeTelemetry collector have separate configurations. Use the published Connect client with `--client antigravity` for telemetry and choose the intended organization.

[Antigravity hook configuration and event contracts](https://antigravity.google/docs/hooks) · [CodeTelemetry Connect](https://github.com/CodeTelemetry/codetelemetry-mcp#antigravity-and-devin)
