#!/usr/bin/env node
// What each copy of the map builds and how often it wakes, in fixed scenes, without Herdr: elements built per render,
// elements in the tree, native loops, render time, storage writes, timer wakeups and renders a minute, and a hash of
// what can be seen. Compares with tools/render-baseline.json.
//
//   node tools/test/measure.mjs                 # the whole matrix, compared with the baseline
//   node tools/test/measure.mjs --only band     # cases whose name contains "band"
//   node tools/test/measure.mjs --save          # keep this run as the baseline
//   node tools/test/measure.mjs --dump /tmp/v   # write each case's visible tree to /tmp/v/<case>.txt, for diffing
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync, existsSync, mkdirSync, appendFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const HERE = dirname(fileURLToPath(import.meta.url)), MOD = join(HERE, "../.."), TOOLS = join(HERE, "..");
const BASELINE = join(TOOLS, "render-baseline.json"), HISTORY = join(TOOLS, "render-history.jsonl");

export const CASES = {
  "band/empty": { scene: "empty", role: "band" },
  "band/one": { scene: "one", role: "band" },
  "band/five": { scene: "five", role: "band", seconds: 60 },
  "band/five/close": { scene: "five", role: "band", camera: "close" },
  "band/twenty": { scene: "twenty", role: "band" },
  "band/resting": { scene: "resting", role: "band", seconds: 60 },
  "band/night": { scene: "night", role: "band" },
  "band/festival": { scene: "festival", role: "band" },
  "band/still": { scene: "five", role: "band", bench: { still: true }, seconds: 60 },
  "band/covered": { scene: "five", role: "band", covered: true, seconds: 60 },
  "dialog/empty": { scene: "empty", role: "dialog" },
  "dialog/five": { scene: "five", role: "dialog", seconds: 60 },
  "dialog/five/close": { scene: "five", role: "dialog", camera: "close" },
  "dialog/five/west": { scene: "five", role: "dialog", camera: "west" },
  "dialog/five/city": { scene: "five", role: "dialog", camera: "city" },
  "dialog/five/desert": { scene: "five", role: "dialog", camera: "desert" },
  "dialog/twenty": { scene: "twenty", role: "dialog" },
  "dialog/twenty/city": { scene: "twenty", role: "dialog", camera: "city" },
  "dialog/night/close": { scene: "night", role: "dialog", camera: "close" },
  "dialog/festival/close": { scene: "festival", role: "dialog", camera: "close" },
  "dialog/still/close": { scene: "five", role: "dialog", camera: "close", bench: { still: true } },
  "dialog/five/north": { scene: "five", role: "dialog", camera: "north" },
  "dialog/five/south": { scene: "five", role: "dialog", camera: "south" },
  "dialog/five/east": { scene: "five", role: "dialog", camera: "east" },
  "dialog/five/westEdge": { scene: "five", role: "dialog", camera: "westEdge" },
  "band/twenty/city": { scene: "twenty", role: "band", camera: "city" },
  "sidebar/five": { scene: "five", role: "sidebar", seconds: 60 },
  "sidebar/twenty": { scene: "twenty", role: "sidebar" },
  "bar/five": { scene: "five", role: "bar", seconds: 60 },
  "bar/empty": { scene: "empty", role: "bar" },
};

const COLUMNS = ["built", "nodes", "loops", "ms", "writes", "bytes", "wakeups", "renders"];

function run(name, spec, dump) {
  const out = execFileSync(process.execPath, ["--import", "./tools/test/register.mjs", "./tools/test/render-one.mjs",
    JSON.stringify({ ...spec, ...(dump ? { dump: join(dump, `${name.replaceAll("/", "_")}.txt`) } : {}) })],
  { cwd: MOD, env: { ...process.env, TZ: "UTC" }, encoding: "utf8" });
  return JSON.parse(out.trim().split("\n").at(-1));
}

function main() {
  const args = process.argv.slice(2), flag = (f) => args.includes(f), val = (f) => (args.includes(f) ? args[args.indexOf(f) + 1] : null);
  const only = val("--only"), dump = val("--dump"), label = val("--label") ?? "";
  if (dump) mkdirSync(dump, { recursive: true });
  const base = existsSync(BASELINE) ? JSON.parse(readFileSync(BASELINE, "utf8")).cases : {};
  const results = {};
  const cell = (v, b) => (v == null ? "" : b == null || b === v ? String(v) : `${v} (${b})`).padStart(14);
  console.log(`${"case".padEnd(24)}${COLUMNS.map((c) => c.padStart(14)).join("")}  visible`);
  for (const [name, spec] of Object.entries(CASES)) {
    if (only && !name.includes(only)) continue;
    const r = results[name] = run(name, spec, dump), b = base[name] ?? {};
    const same = !b.visible ? "" : r.visible === b.visible ? "same" : "CHANGED";
    console.log(`${name.padEnd(24)}${COLUMNS.map((c) => cell(r[c], b[c])).join("")}  ${same}`);
  }
  const record = { at: new Date().toISOString().slice(0, 19), label, cases: results };
  appendFileSync(HISTORY, JSON.stringify(record) + "\n");
  if (flag("--save") || !existsSync(BASELINE)) {
    writeFileSync(BASELINE, JSON.stringify(record, null, 1) + "\n");
    console.log(`\nSaved as the baseline: ${BASELINE}`);
  } else console.log("\nIn brackets: the baseline, where it differs.");
}

main();
