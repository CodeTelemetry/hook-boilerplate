# Kiro CLI V3

Run from the root of a trusted clone on Linux or macOS. Install the workspace hook without replacing any existing configuration:

```sh
mkdir -p .kiro/hooks
cp -i integrations/kiro/hooks.json .kiro/hooks/example-command-policy.json
export HOOK_DECISION_LOG="$(mktemp)"
kiro-cli chat --v3
```

Approve the reviewed workspace hook if prompted. Ask Kiro to run `printf hook-demo-allow` and `printf hook-demo-deny` in two separate shell calls. Kiro launches the configured Python command before matching shell calls, passing a JSON event on standard input. The sample returns exit 0 to defer. For the demo marker, it writes the reason to standard error and returns exit 2 to block execution.

`HOOK_DECISION_LOG` receives the session ID when present, tool name, hook name, and decision. The documented Kiro CLI PreToolUse input provides session-level identity. Only attribute a decision to an individual stored call when you have also verified an unambiguous shared invocation ID. CodeTelemetry's Kiro collector reads V3 transcripts independently of this policy hook.

```sh
python3 -m unittest discover -s integrations/kiro -p 'test_*.py' -v
```

[Workspace hook format](https://kiro.dev/docs/cli/v3/hooks-migration/#current-standalone-file-format) · [Pre Tool Use input](https://kiro.dev/docs/hooks/types/#pre-tool-use) · [CLI hook exit codes](https://kiro.dev/docs/cli/reference/exit-codes/#hook-exit-codes)
