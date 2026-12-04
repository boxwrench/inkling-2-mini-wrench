// Tiny no-model test for budget-clock (T39f + T39h BUDGET_MODE): loads the extension with a
// fake context event and shows the tail block at 10/30/50/80/95% of a 100s budget for each
// mode, plus the unset case. Default (v1) output is asserted byte-identical against the
// pre-T39h golden blocks below.
// Run: node bench-suite-local/pi/ext/budget-clock.test.mjs
import mod from "./budget-clock.ts";

const ext = mod.default ?? mod;

function fakePi() {
  const handlers = {};
  return {
    handlers,
    on(event, handler) { handlers[event] = handler; return () => {}; },
  };
}

async function blockAt(percent, opts = {}) {
  const now = Date.now();
  const start = now - (percent / 100) * 100 * 1000;
  process.env.BUDGET_SECONDS = "100";
  process.env.BUDGET_PHASES = opts.phases ?? "30,70,90";
  process.env.BUDGET_START_EPOCH = String(start);
  process.env.BUDGET_ENFORCE = "0";
  delete process.env.BUDGET_LOG;
  if (opts.mode === undefined) delete process.env.BUDGET_MODE;
  else process.env.BUDGET_MODE = opts.mode;
  if (opts.floor === undefined) delete process.env.BUDGET_FLOOR;
  else process.env.BUDGET_FLOOR = String(opts.floor);
  const pi = fakePi();
  ext(pi);
  const handler = pi.handlers["context"];
  if (!handler) return { error: "no context handler registered" };
  const base = opts.messages ?? [{ role: "user", content: "hello", timestamp: now }];
  const event = { type: "context", messages: base.slice() };
  const result = await handler(event, {});
  const sent = (result?.messages ?? event.messages);
  const tail = sent[sent.length - 1];
  const prefixIntact = sent.length === base.length + 1 && JSON.stringify(sent[0]) === JSON.stringify(base[0]);
  return { tail, sent, prefixIntact };
}

let failures = 0;
function check(name, ok, detail = "") {
  console.log(`${ok ? "PASS" : "FAIL"}: ${name}${detail ? ` -- ${detail}` : ""}`);
  if (!ok) failures++;
}

// Golden v1 blocks from before T39h (BUDGET_MODE unset). If any of these change, the
// default behaviour changed and this test must fail.
const GOLDEN = {
  10: "production_state: budget_used 10%, remaining 90% (about 2 min), phase production, allowed: build a complete runnable artifact, save early.\nproduction: produce a complete artifact; save a runnable version early.\nThe budget is a ceiling, not a target. Finishing early with a satisfactory artifact is better than using all of it.",
  30: "production_state: budget_used 30%, remaining 70% (about 2 min), phase production, allowed: build a complete runnable artifact, save early. Artifact overdue: save a runnable version now.\nproduction: produce a complete artifact; save a runnable version early.\nThe budget is a ceiling, not a target. Finishing early with a satisfactory artifact is better than using all of it.",
  50: "production_state: budget_used 50%, remaining 50% (about 1 min), phase production, allowed: build a complete runnable artifact, save early. Artifact overdue: save a runnable version now.\nproduction: produce a complete artifact; save a runnable version early.\nThe budget is a ceiling, not a target. Finishing early with a satisfactory artifact is better than using all of it.",
  80: "production_state: budget_used 80%, remaining 20% (about 1 min), phase refinement, allowed: fix significant defects, validate, export, finish.\nrefinement: fix only significant defects; do not add features.\nThe budget is a ceiling, not a target. Finishing early with a satisfactory artifact is better than using all of it.",
  95: "production_state: budget_used 95%, remaining 5% (about 1 min), phase delivery, allowed: validate, save, export, finish.\ndelivery: delivery only: validate, save, export, finish; no new creative work.\nThe budget is a ceiling, not a target. Finishing early with a satisfactory artifact is better than using all of it.",
};

console.log("=== budget-clock default (v1): byte-identical to pre-T39h ===");
for (const p of [10, 30, 50, 80, 95]) {
  const { tail, prefixIntact } = await blockAt(p);
  console.log(`\n--- ${p}% used ---`);
  console.log(tail.content);
  console.log(`lines: ${tail.content.split("\n").length} (must be <8), prefix intact: ${prefixIntact}`);
  check(`default ${p}% unchanged`, tail.content === GOLDEN[p]);
  check(`default ${p}% prefix intact`, prefixIntact === true);
}

console.log("\n=== budget-clock status (BUDGET_MODE=status): status only ===");
for (const p of [10, 30, 50, 80, 95]) {
  const { tail } = await blockAt(p, { mode: "status" });
  console.log(`\n--- ${p}% used ---`);
  console.log(tail.content);
  const single = tail.content.split("\n").length === 1;
  const hasCeiling = tail.content.includes("The budget is a ceiling");
  const hasStopping = tail.content.includes("Do not finish") || tail.content.includes("fix only significant");
  check(`status ${p}% one line, no ceiling/stopping`, single && !hasCeiling && !hasStopping);
  check(`status ${p}% shows phase`, tail.content.includes(", phase "));
}

console.log("\n=== budget-clock floor (BUDGET_MODE=floor, phases 30,70,90, floor 40, no look yet) ===");
for (const p of [10, 30, 50, 80, 95]) {
  const { tail } = await blockAt(p, { mode: "floor", phases: "30,70,90", floor: 40 });
  console.log(`\n--- ${p}% used ---`);
  console.log(tail.content);
  const hasFloor = tail.content.includes("Do not finish before about 40%");
  const hasLookWarn = tail.content.includes("You have not yet looked at your output");
  const hasCeiling = tail.content.includes("The budget is a ceiling");
  check(`floor ${p}% floor-line ${p < 40 ? "present" : "absent"}`, hasFloor === (p < 40));
  check(`floor ${p}% look-warn ${p > 25 ? "present" : "absent"}`, hasLookWarn === (p > 25));
  // refinement starts at phases[1]=70: ceiling only from refinement on
  check(`floor ${p}% ceiling ${p >= 70 ? "present" : "absent"}`, hasCeiling === (p >= 70));
}
{
  // After a successful look (image block), the look warning disappears.
  const { tail } = await blockAt(50, {
    mode: "floor", phases: "30,70,90", floor: 40,
    messages: [
      { role: "user", content: "hello" },
      { role: "assistant", content: [{ type: "tool_use", command: "chrome-shot index.html shot.png" }] },
      { role: "tool", content: [{ type: "image", data: "..." }] },
    ],
  });
  console.log("\n--- floor 50% after image look ---");
  console.log(tail.content);
  check("floor look suppresses warning", !tail.content.includes("You have not yet looked"));
}
{
  // Custom floor is honoured.
  const { tail } = await blockAt(35, { mode: "floor", phases: "30,70,90", floor: 60 });
  check("floor 35% with floor 60 warns", tail.content.includes("Do not finish before about 60%"));
}

console.log("\n=== budget-clock verify (BUDGET_MODE=verify, phases 25,55,90) ===");
for (const p of [10, 30, 50, 80, 95]) {
  const { tail } = await blockAt(p, { mode: "verify", phases: "25,55,90" });
  console.log(`\n--- ${p}% used ---`);
  console.log(tail.content);
  check(`verify ${p}% has ceiling (v1 shape)`, tail.content.includes("The budget is a ceiling"));
}
const { tail: t30 } = await blockAt(30, { mode: "verify", phases: "25,55,90" });
check("verify 30% is verification", t30.content.includes("phase verification"));
check(
  "verify 30% names look-twice step",
  t30.content.includes("verification: look at the output at least twice and fix what you see; do not add features."),
);
const { tail: t50 } = await blockAt(50, { mode: "verify", phases: "25,55,90" });
check("verify 50% still verification", t50.content.includes("phase verification"));
const { tail: t80 } = await blockAt(80, { mode: "verify", phases: "25,55,90" });
check("verify 80% is refinement", t80.content.includes("phase refinement"));
const { tail: t10 } = await blockAt(10, { mode: "verify", phases: "25,55,90" });
check("verify 10% is production", t10.content.includes("phase production"));

console.log("\n=== budget-clock floor2 (finish instructions) ===");
{
  const r = await blockAt(80, { mode: "floor2", phases: "30,70,90", floor: 40 });
  check("floor2 80% refinement has finish line", r.tail.content.includes("reply with a short final summary and make no tool call"));
  const d = await blockAt(95, { mode: "floor2", phases: "30,70,90", floor: 40 });
  check("floor2 95% delivery has stop-now line", d.tail.content.includes("Stop now: reply with a short final summary and no tool call"));
  const q = await blockAt(50, { mode: "floor2", phases: "30,70,90", floor: 40 });
  check("floor2 50% production has no finish line", !q.tail.content.includes("final summary"));
  const f = await blockAt(95, { mode: "floor", phases: "30,70,90", floor: 40 });
  check("floor 95% unchanged (no stop-now line)", !f.tail.content.includes("Stop now"));
}

console.log("\n--- BUDGET_SECONDS unset: extension does nothing ---");
delete process.env.BUDGET_SECONDS;
delete process.env.BUDGET_PHASES;
delete process.env.BUDGET_MODE;
delete process.env.BUDGET_FLOOR;
delete process.env.BUDGET_START_EPOCH;
delete process.env.BUDGET_ENFORCE;
{
  const pi = fakePi();
  ext(pi);
  const names = Object.keys(pi.handlers);
  console.log(`registered handlers: ${names.length === 0 ? "(none)" : names.join(",")}`);
  console.log(names.length === 0 ? "OK: nothing injected when BUDGET_SECONDS is unset" : "FAIL: handler registered without budget");
  check("unset registers nothing", names.length === 0);
}

console.log(failures === 0 ? "\nALL CHECKS PASSED" : `\n${failures} CHECK(S) FAILED`);
process.exit(failures === 0 ? 0 : 1);
