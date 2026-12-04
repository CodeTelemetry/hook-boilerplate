# Tool hook boilerplate

Use a harmless shell command to exercise the hook or extension interface of all eight coding agents recognized by CodeTelemetry. Command hooks exchange JSON or exit codes with the agent. pi and oh-my-pi register an in-process callback. Each example writes its own decision to a local log. Native permission checks and other hooks can also affect the outcome.

## Run the Claude Code example

Use Python 3.8+ on Linux or macOS. Clone this repository, enter the checkout, and generate a project-scoped configuration for your agent. The generator writes absolute paths to this checkout and its Python interpreter. Run it again if either moves.

```sh
python3 configure.py claude --write
export HOOK_DECISION_LOG="$(mktemp)"
claude
```

Substitute `codex` or `cursor` in the configuration command for the other adapters, then launch that agent in this checkout. For Cursor use the Agent CLI or start the editor with the log variable in its environment. Review and trust the project and hooks in the client when prompted. Run the generator without `--write` to print the JSON for merging into existing settings. The writer refuses to replace an existing file.

Ask the agent to run `printf hook-demo-allow` using its shell tool, then `printf hook-demo-deny`. The first command is harmless and proceeds if other permissions allow it. The example hook rejects shell commands containing the second marker before execution. Inspect the two local decisions with `cat "$HOOK_DECISION_LOG"`. This substring check is a teaching example.

## Set up your agent

The following commands and configuration files register the example policy. Configure your agent’s telemetry exporter separately for the intended organization. The verification notes record which client versions and hosted signals have been checked.

### Command hooks

| Agent | Project config and event | Hook input identity | Decision reply |
|---|---|---|---|
| Claude Code | `.claude/settings.local.json`, `PreToolUse` | `session_id`, `tool_use_id` | A deny goes in `hookSpecificOutput.permissionDecision`. Empty stdout defers to normal approval. |
| Codex | `.codex/hooks.json`, `PreToolUse` | `session_id`, `tool_use_id` | Same deny envelope. The example defers on ordinary commands. Project hook activation and trust depend on client version. |
| Cursor | `.cursor/hooks.json`, `preToolUse` | `conversation_id`, `tool_use_id` when supplied | A top-level `permission` carries the hook's allow or deny. |
| [Kiro CLI V3](integrations/kiro/) | `.kiro/hooks/*.json`, `PreToolUse` | `session_id` verified at session scope. | Exit 0 to defer or exit 2 with the reason on stderr to block. |
| [Antigravity CLI](integrations/antigravity/) | Named entry in `.agents/hooks.json`, `PreToolUse` | `conversationId`, `toolCall.id` when available | Return a top-level `decision` for the `run_command` tool. |
| [Devin CLI](integrations/devin/) | `.devin/hooks.v1.json`, `PreToolUse` | `session_id`, `tool_use_id` when available | Defer with empty stdout or return `{"decision":"block","reason":"…"}` for the `exec` tool. |

See the [Claude Code](https://code.claude.com/docs/en/hooks), [Codex](https://developers.openai.com/codex/hooks), and [Cursor](https://cursor.com/docs/agent/hooks) hook references for supported versions and other hook events.

### Extension hooks

[pi and oh-my-pi setup](integrations/pi/) has one entry point for each client. Load the corresponding extension with `pi -e ./integrations/pi/pi.ts` or `omp -e ./integrations/pi/omp.ts`. The handler receives a `tool_call` event and returns a block verdict for the deny marker. The agent’s extension API supplies the session and invocation identities. The pi example also records the session filename stem used by pi-otel 0.3.0.

## Identify the author of a decision

Each invocation can append one decision record to the local file named by `HOOK_DECISION_LOG`. The field names below are an example convention. Sample identifiers are illustrative.

```json
{"event":"hook_decision","timestamp":"2026-01-01T12:00:00+00:00","agent":"claude","hook_name":"example.command-policy","decision":"deny","reason_code":"demo_command_blocked","session_id":"example-session","tool_name":"Bash","tool_call_id":"example-call"}
```

Keep the hook's audit channel separate from its stdout reply to the agent. This example writes no prompt text, command arguments, or credentials to the audit record. Missing IDs are omitted. Logging is optional and bounded to 4 MiB per file. For the next run, choose a fresh file. A logging error is reported on stderr and the policy reply still goes to stdout.

To collect these records, configure your own OTLP emitter or a collector with a file-log receiver, JSON parsing, and an authenticated exporter. The example itself runs locally. An agent configured to export native telemetry sends its own account of the call. On Claude Code, `tool_decision` with `decision=reject` and `source=hook` identifies a blocked call. A matcher such as `PreToolUse:Bash` can cover several hooks. A plugin registration identifies a plugin present in a session.

When both records are available, match within the authenticated workspace on agent, session ID and the original invocation ID. Confirm how the native reader represents that ID for the client/version. Keep distinct hook decisions if several hooks inspect a call. Where no invocation ID is available, report session-level evidence. Timestamps and tool names alone are ambiguous when a call repeats.

## Verify the adapters locally

```sh
./scripts/check-hooks.sh
```

Use Python 3.8+ and Node.js 20+ on Linux or macOS. The same command runs in public CI. It reads the example configurations, invokes their commands with sample agent inputs, and exercises the registered extension callback. It checks the marker decisions and audit records without an agent account or network access.

[Integration guide for hook authors](https://codetelemetry.com/docs/integrations/hook-developers)

[Live smoke results and how to reproduce them](VERIFICATION.md)
