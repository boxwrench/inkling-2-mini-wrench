// pi extension (T39f, budget clock; T39h adds BUDGET_MODE): makes finishing an explicit phase. T37/T38/T40 all hit
// the wall-clock cap without declaring a finished deliverable; the model has no clock and the
// harness kills it silently. This extension injects the remaining budget and the current phase
// into every model call so the model can decide to stop. The CONCEPT is fixed; the RATIOS are
// levers the owner tunes later, so every number below comes from env, nothing is hard-coded.
//
// Config (env):
//   BUDGET_SECONDS    wall cap in seconds (required; unset/<=0 => extension does nothing)
//   BUDGET_PHASES     default "30,70,90": percent of budget at which (a) a first runnable/
//                     renderable artifact should exist, (b) no new features, (c) delivery-only.
//                     Parsed as three numbers; any parse failure falls back to the default.
//                     In verify mode the three numbers read as production/verification/refinement
//                     boundaries (a=end production, b=end verification, c=end refinement).
//   BUDGET_MODE       "v1" (default, unchanged behaviour) | "status" | "floor" | "verify".
//                     Any other value falls back to "v1".
//   BUDGET_FLOOR      percent below which floor mode says do not finish (default 40;
//                     any parse failure falls back to 40). Only used in floor mode.
//   BUDGET_START_EPOCH epoch ms for the clock origin (optional; default: extension load time)
//   BUDGET_ENFORCE    "1" enables delivery-phase tool blocking (default "0", message only)
//   BUDGET_LOG        path for the JSONL log (optional; skipped when unset)
//
// Behaviour (message only): on every model call ("context"), append ONE new message at the
// TAIL of the messages sent in that call. The message is ephemeral: it is never persisted to
// the session file and earlier messages are never edited, so the cached prefix stays stable.
// The block is short (<8 lines).
//
// Modes:
//   v1:     status line + phase line + ceiling-not-a-target line (unchanged).
//   status: status line only (percent, remaining minutes, phase); no stopping language,
//           no ceiling line.
//   floor:  status line + phase line; the ceiling line appears only from the refinement
//           phase on; before BUDGET_FLOOR percent add "Do not finish before about <floor>%
//           ..."; past 25% with no successful look add a look-now line.
//   verify: v1 shape, but phases read as production / verification / refinement / delivery:
//           production until BUDGET_PHASES a, verification from a until b ("look at the
//           output at least twice and fix what you see; do not add features"), refinement
//           only to c, delivery after.
//
// A successful look (floor mode) is a message containing an image block, or an assistant
// message calling chrome-shot / godot-shot / blender render. The task prompt mentioning a
// tool does not count: text calls are only read on assistant messages, image blocks on any.
//
// ENFORCE=1 (off by default): in the delivery phase only, block bash/powershell tool calls that
// CLEARLY start a new render/build. Heuristic (conservative, see isBlockedCommand): block only
// when the command matches a render/build pattern AND matches no save/validate/export/finish
// allow pattern. Everything else (read/edit/write/grep/ls, ambiguous shell commands, any call
// outside delivery) is allowed. Refusals return a clear reason the model sees as an error result.
import { appendFileSync } from "node:fs";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

export type BudgetMode = "v1" | "status" | "floor" | "floor2" | "verify";

export interface BudgetConfig {
  seconds: number;
  phases: [number, number, number];
  mode: BudgetMode;
  floor: number;
  startEpoch: number;
  enforce: boolean;
  logPath: string | undefined;
}

export type BudgetPhase = "production" | "refinement" | "delivery";

export type AnyPhase = BudgetPhase | "verification";

// Default ratios as a single string so the owner tunes them in one place.
const DEFAULT_PHASES_STR = "30,70,90";
// Default floor percent (floor mode only).
const DEFAULT_FLOOR = 40;

export function parsePhases(raw: string | undefined): [number, number, number] {
  const dflt: [number, number, number] = [30, 70, 90];
  if (!raw) return dflt;
  const parts = raw.split(",").map((s) => Number(s.trim()));
  if (parts.length !== 3 || parts.some((n) => !Number.isFinite(n))) return dflt;
  return [parts[0], parts[1], parts[2]];
}

export function parseFloor(raw: string | undefined): number {
  if (!raw) return DEFAULT_FLOOR;
  const n = Number(raw);
  if (!Number.isFinite(n)) return DEFAULT_FLOOR;
  return n;
}

export function parseMode(raw: string | undefined): BudgetMode {
  if (raw === "status" || raw === "floor" || raw === "floor2" || raw === "verify") return raw;
  return "v1";
}

// Phase mapping: phases[0] is the checkpoint inside production at which a runnable artifact
// should exist (after it, production text gains an "artifact overdue" note), phases[1] starts
// refinement (no new features), phases[2] starts delivery-only. So production is <phases[1],
// refinement is <phases[2], delivery is >=phases[2].
// Verify mode: production is <a, verification is <b, refinement is <c, delivery is >=c.
export function phaseFor(
  percent: number,
  phases: [number, number, number],
  mode: BudgetMode = "v1",
): AnyPhase {
  if (mode === "verify") {
    if (percent < phases[0]) return "production";
    if (percent < phases[1]) return "verification";
    if (percent < phases[2]) return "refinement";
    return "delivery";
  }
  if (percent < phases[1]) return "production";
  if (percent < phases[2]) return "refinement";
  return "delivery";
}

const PHASE_LINE: Record<AnyPhase, string> = {
  production: "produce a complete artifact; save a runnable version early",
  verification: "look at the output at least twice and fix what you see; do not add features",
  refinement: "fix only significant defects; do not add features",
  delivery: "delivery only: validate, save, export, finish; no new creative work",
};

const ALLOWED_LINE: Record<AnyPhase, string> = {
  production: "build a complete runnable artifact, save early",
  verification: "look at the output at least twice, fix what you see",
  refinement: "fix significant defects, validate, export, finish",
  delivery: "validate, save, export, finish",
};

const CEILING_LINE =
  "The budget is a ceiling, not a target. Finishing early with a satisfactory artifact is better than using all of it.";

const FINISH_LINE =
  "To finish: when no significant defect remains, reply with a short final summary and make no tool call. A reply that includes a tool call keeps the session running.";
const DELIVERY_STOP_LINE =
  "Stop now: reply with a short final summary and no tool call. The file is already saved; do not copy backups or re-check syntax again.";

export interface BuildBlockOpts {
  mode?: BudgetMode;
  floor?: number;
  hasLooked?: boolean;
}

export function buildBlock(
  percentUsed: number,
  remainingSec: number,
  phase: AnyPhase,
  overdue: boolean,
  opts: BuildBlockOpts = {},
): string {
  const mode = opts.mode ?? "v1";
  const pct = Math.round(percentUsed);
  const remPct = Math.max(0, 100 - pct);
  const mins = Math.max(0, Math.ceil(remainingSec / 60));
  if (mode === "status") {
    return (
      `production_state: budget_used ${pct}%, remaining ${remPct}% (about ${mins} min), ` +
      `phase ${phase}.`
    );
  }
  let overdueNote = "";
  if (phase === "production" && overdue) {
    // percent passed phases[0] but the model is still in the production phase.
    overdueNote = " Artifact overdue: save a runnable version now.";
  }
  const first =
    `production_state: budget_used ${pct}%, remaining ${remPct}% (about ${mins} min), ` +
    `phase ${phase}, allowed: ${ALLOWED_LINE[phase]}.${overdueNote}`;
  const phaseLine = `${phase}: ${PHASE_LINE[phase]}.`;
  if (mode === "floor" || mode === "floor2") {
    const floor = opts.floor ?? DEFAULT_FLOOR;
    const lines = [first, phaseLine];
    if (percentUsed < floor) {
      lines.push(
        `Do not finish before about ${floor}% of the budget unless every requirement has been verified by looking at the output.`,
      );
    }
    if (percentUsed > 25 && opts.hasLooked === false) {
      lines.push(
        "You have not yet looked at your output (no image seen, no chrome-shot/godot-shot/blender render). Look at it now before finishing.",
      );
    }
    if (phase === "refinement" || phase === "delivery") {
      lines.push(CEILING_LINE);
    }
    if (mode === "floor2") {
      // How to stop: a pi session ends only on a reply with no tool call.
      if (phase === "refinement") lines.push(FINISH_LINE);
      if (phase === "delivery") lines.push(DELIVERY_STOP_LINE);
    }
    return lines.join("\n");
  }
  return `${first}\n${phaseLine}\n${CEILING_LINE}`;
}

// A successful look: an image block anywhere (tool result with an image), or an assistant
// message calling chrome-shot / godot-shot / blender render. User/tool text is ignored for
// the call check so the task prompt naming a tool does not count as a look.
export function hasSuccessfulLook(messages: Array<any>): boolean {
  for (const m of messages ?? []) {
    const content = m?.content;
    if (Array.isArray(content)) {
      for (const b of content) {
        if (b?.type === "image") return true;
      }
    }
    const s = JSON.stringify(m ?? {});
    if (s.includes('"type":"image"')) return true;
    if (m?.role === "assistant") {
      if (/chrome-shot|godot-shot/.test(s)) return true;
      if (/blender/i.test(s) && /render/i.test(s)) return true;
    }
  }
  return false;
}

// Enforcement heuristic (BUDGET_ENFORCE=1, delivery phase only). Conservative: a bash command
// is blocked ONLY when it clearly starts a new render/build and does not also look like a
// save/validate/export/finish step. Anything ambiguous is allowed, so false positives are rare.
const BLOCK_RE =
  /\b(render|blender\s+-b|ffmpeg|openscad|godot[^\n]*--write-movie|build|compile|make\b|cargo\s+build|npm\s+run\s+build|tsc\b|python3?\s+[^\n]*render|godot[^\n]*--render)/i;
const ALLOW_RE = /\b(save|validat\w*|export|finish|selfcheck|check|verify|done|final|cp\b|mv\b|mkdir|cat\b|ls\b|echo\b)/i;

export function isBlockedCommand(command: string): boolean {
  if (!BLOCK_RE.test(command)) return false;
  if (ALLOW_RE.test(command)) return false;
  return true;
}

const REFUSAL =
  "Blocked by budget-clock (delivery phase): new renders/builds are no longer allowed. " +
  "Validate, save, export and finish; do not start new creative work.";

export function readConfig(
  env: Record<string, string | undefined> = process.env as Record<string, string | undefined>,
  loadTime: number = Date.now(),
): BudgetConfig | undefined {
  const rawSeconds = env.BUDGET_SECONDS;
  if (!rawSeconds) return undefined;
  const seconds = Number(rawSeconds);
  if (!Number.isFinite(seconds) || seconds <= 0) return undefined;
  const phases = parsePhases(env.BUDGET_PHASES);
  const mode = parseMode(env.BUDGET_MODE);
  const floor = parseFloor(env.BUDGET_FLOOR);
  const rawStart = env.BUDGET_START_EPOCH;
  const parsedStart = rawStart ? Number(rawStart) : NaN;
  const startEpoch = Number.isFinite(parsedStart) && parsedStart > 0 ? parsedStart : loadTime;
  const enforce = env.BUDGET_ENFORCE === "1";
  const logPath = env.BUDGET_LOG || undefined;
  return { seconds, phases, mode, floor, startEpoch, enforce, logPath };
}

export default function (pi: ExtensionAPI) {
  const cfg = readConfig();
  if (!cfg) return; // no wall cap configured: extension does nothing
  let lastPhase: AnyPhase | undefined;

  const snapshot = (now: number) => {
    const usedSec = Math.max(0, (now - cfg.startEpoch) / 1000);
    const percent = (usedSec / cfg.seconds) * 100;
    const remainingSec = Math.max(0, cfg.seconds - usedSec);
    const phase = phaseFor(percent, cfg.phases, cfg.mode);
    const overdue = percent >= cfg.phases[0];
    return { usedSec, percent, remainingSec, phase, overdue };
  };

  const maybeLog = (now: number, snap: ReturnType<typeof snapshot>) => {
    if (!cfg.logPath) return;
    lastPhase = snap.phase;
    try {
      const line = JSON.stringify({
        time: new Date(now).toISOString(),
        percent_used: Math.round(snap.percent * 100) / 100,
        phase: snap.phase,
      });
      appendFileSync(cfg.logPath, line + "\n");
    } catch {
      // Logging must never break the run.
    }
  };

  pi.on("context", async (event) => {
    const now = Date.now();
    const snap = snapshot(now);
    const messages = event.messages as any[];
    const hasLooked = hasSuccessfulLook(messages);
    const block = buildBlock(snap.percent, snap.remainingSec, snap.phase, snap.overdue, {
      mode: cfg.mode,
      floor: cfg.floor,
      hasLooked,
    });
    // Append ONE new user message at the tail. Earlier messages are never edited and the
    // session file is untouched, so the prefix cache stays stable; the block is per-call only.
    messages.push({ role: "user", content: block, timestamp: now });
    maybeLog(now, snap);
    return { messages: messages as any };
  });

  if (cfg.enforce) {
    pi.on("tool_call", async (event) => {
      if (event.toolName !== "bash" && event.toolName !== "powershell") return;
      const snap = snapshot(Date.now());
      if (snap.phase !== "delivery") return;
      const command = (event.input as any)?.command;
      if (typeof command !== "string" || !command) return;
      if (isBlockedCommand(command)) {
        return { block: true, reason: REFUSAL };
      }
      return;
    });
  }
}
