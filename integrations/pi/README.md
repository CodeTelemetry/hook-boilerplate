# pi and oh-my-pi extensions

Both clients load an extension in the agent process. Run one of the following commands from this repository. Each starts a new client with the example enabled for that process:

```sh
export HOOK_DECISION_LOG="$(mktemp)"
pi -e ./integrations/pi/pi.ts
# Or, for oh-my-pi:
omp -e ./integrations/pi/omp.ts
```

Ask for two separate bash calls: `printf hook-demo-allow` and `printf hook-demo-deny`. The extension registers a `tool_call` callback, reads the command from `event.input.command` and sends the call ID from `event.toolCallId` and session ID from `ctx.sessionManager.getSessionId()` to this repository's Python policy. Returning no value defers to the client and other extensions. Returning `{block: true, reason: "..."}` blocks the call and communicates the reason to the agent. Read the two decisions with `cat "$HOOK_DECISION_LOG"`.

For hosted telemetry, pi needs the `pi-otel` extension and OTLP configuration. oh-my-pi has a built-in trace exporter. Configure these separately for the intended workspace; the command-policy extension only writes the local audit log. Run the adapter contract tests with `node --test integrations/pi/test.mjs`.

[pi extensions](https://docs.pi.dev/latest/extensions) · [pi-otel](https://github.com/NikiforovAll/pi-otel) · [oh-my-pi extensions](https://github.com/can1357/oh-my-pi/blob/main/docs/extensions.md) · [oh-my-pi telemetry](https://codetelemetry.com/docs/integrations/oh-my-pi)

## Repeatable client smoke

From a clone with the client installed, run `python3 integrations/pi/smoke.py pi` or `python3 integrations/pi/smoke.py omp`. The script runs the real CLI with its committed extension and a fresh temporary profile. A loopback-only fixture model issues the two fixed shell calls. The script checks the tool results sent back to the model, both hook decisions and their call IDs, then prints the audit records. The fixture requires no model account.

Telemetry is disabled by default. To export these smoke sessions, set `OTEL_EXPORTER_OTLP_ENDPOINT` and `OTEL_EXPORTER_OTLP_HEADERS` for your chosen workspace and append `--export`. For pi, also supply `--pi-otel /absolute/path/to/pi-otel/dist/index.js`. In pi-otel 0.3.0 the native session field is derived from the session filename. The pi example includes that filename stem as `session_file_id` when available, alongside the logical `session_id`. Compare the stored tool span's `gen_ai.tool.call.id` with the hook's `tool_call_id` within the same workspace and session.
