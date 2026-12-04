import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";
import { register } from "./command-policy.mjs";

test("both adapters bind the native event, preserve IDs and return a denial", () => {
  const dir = mkdtempSync(join(tmpdir(), "command-policy-"));
  const previous = process.env.HOOK_DECISION_LOG;
  try {
    for (const agent of ["pi", "omp"]) {
      const path = join(dir, agent);
      process.env.HOOK_DECISION_LOG = path;
      let onCall;
      register({ on(name, handler) { assert.equal(name, "tool_call"); onCall = handler; } }, agent);
      const ctx = { sessionManager: { getSessionId: () => "session-id",
        getSessionFile: () => "/tmp/private/2026-01-01_session-id.jsonl" } };
      for (const marker of ["allow", "deny"]) {
        const reply = onCall({ toolName: "bash", input: { command: "printf hook-demo-" + marker },
          toolCallId: marker + "-call" }, ctx);
        if (marker === "deny") {
          assert.equal(reply.block, true);
          assert.match(reply.reason, /example.command-policy/);
        } else {
          assert.equal(reply, undefined);
        }
      }
      const rows = readFileSync(path, "utf8").trim().split("\n").map(line => JSON.parse(line));
      assert.equal(rows[1].session_file_id, agent === "pi" ? "2026-01-01_session-id" : undefined);
      assert.deepEqual(rows.map(row => [row.agent, row.session_id, row.tool_call_id, row.decision]),
        [[agent, "session-id", "allow-call", "defer"], [agent, "session-id", "deny-call", "deny"]]);
    }
  } finally {
    if (previous === undefined) delete process.env.HOOK_DECISION_LOG;
    else process.env.HOOK_DECISION_LOG = previous;
    rmSync(dir, { recursive: true, force: true });
  }
});
