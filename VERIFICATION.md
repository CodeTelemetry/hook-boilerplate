# Live hook verification

We ran the examples from this public repository on December 4, 2026, at commit `22fb1767215c072dfa51e41ef74d3181f2ac6b53`. Each live coding-agent session used an ingest key belonging to the **CodeTelemetry Public** organization. We verified the organization on the stored telemetry and compared the hook's local JSON lines with the native records for the same session.

| Client | What ran | What the stored telemetry showed |
|---|---|---|
| Claude Code 2.1.280 | Two sessions, one per marker. The hook deferred on the first and denied the second. | The allowed command had an `accept` decision from `config` and a tool result. The blocked command had a `reject` decision from `hook`. The hook record's invocation ID matched the Claude decision in each session. |
| Codex CLI 0.158.0 | One session using both markers. The first command executed. The hook denied the second. | The allowed tool result used the hook's invocation ID. On the blocked nested command the inner command span matched the hook's ID. The outer failed tool result carried Codex's pre-tool block message and a different ID. |
| Cursor Agent CLI 2026.11.22-e9042b2 | One headless session using both markers with the Cursor collector enabled. The hook allowed the first call and denied the second. | The allowed and blocked calls had successful and failed result rows respectively. Both original `cursor.tool_use_id` values matched the hook log, while the stored invocation IDs had suffixes. The failed result included the example hook's message. |
| Gemini CLI | Subprocess contract tests supplied documented `BeforeTool` inputs to the Python adapter. | Local tests verified the deny reply, reason, and session-level audit record. Live telemetry verification is pending. |

## Repeat the check in your workspace

1. Start from a clean clone. Select the destination workspace in your telemetry setup and configure the client with that workspace's ingest key. For tests in a shared lab, verify the **organization** before launching the agent. Keep credentials outside the checkout.
2. Follow the adapter setup in the README. Keep the example hook and your telemetry collector active together if the client uses hooks for collection. In the test terminal, set `HOOK_DECISION_LOG` to a new local file.
3. Ask the client to run `printf hook-demo-allow` and `printf hook-demo-deny` as separate shell calls. Check the hook log and the agent's tool result or refusal. A model's closing summary alone does not establish execution.
4. Find the same session in the selected organization. Compare each native decision, result, or span with the original tool-call ID. Record the client version and whether you matched an exact invocation, an inner span, or only the session.

[Hook configuration and decision record](README.md) · [CodeTelemetry client instrumentation](https://codetelemetry.com/docs/client-instrumentation)
