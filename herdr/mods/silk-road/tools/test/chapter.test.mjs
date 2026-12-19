// One chapter of the Jade Road ridden over two sessions, with a different agent each time: §6's exit check.
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const MOD = fileURLToPath(new URL("../../", import.meta.url));
const session = (...args) => JSON.parse(execFileSync(process.execPath, ["--import", "./tools/test/register.mjs", "./tools/test/session-run.mjs",
  ...args.map(String)], { cwd: MOD, env: { ...process.env, TZ: "UTC", PACE: "express" }, encoding: "utf8" }).trim().split("\n").at(-1));

test("an expedition set out by one agent is finished by another, a day later, and the passport keeps it all", () => {
  const store = join(mkdtempSync(join(tmpdir(), "silk-")), "store.json");
  // Friday: forty minutes of work at Express pace, then the agent is closed and Herdr quits.
  const friday = session(store, "t1", 40, 0);
  assert.equal(friday.chapters, 0);
  // Saturday: the expedition is where Friday left it, and a new agent of the same space carries it on.
  const saturday = session(store, "t7", 0, 24 * 60);
  assert.deepEqual(saturday.at, friday.at, "it camped where it stopped");
  assert.equal(saturday.expedition, friday.expedition);
  const monday = session(store, "t7", 60, 3 * 24 * 60);
  assert.equal(monday.chapters, 1);
  assert.deepEqual(monday.stamps, ["khotan", "yumen"]);
  assert.deepEqual(monday.cargo, [`${monday.expedition}:white-jade`]);
  assert.equal(monday.letters.length, 1);
  assert.deepEqual(monday.letters[0].slice(3), ["jade-gate"], "unanswered, the letter's road was the default");
  assert.ok(monday.found >= 15);
});

test("an answered letter takes the expedition the chosen way, across a restart", () => {
  const store = join(mkdtempSync(join(tmpdir(), "silk-")), "store.json");
  session(store, "t1", 30, 0, "qinghai");
  const done = session(store, "t2", 60, 24 * 60, "qinghai");
  assert.deepEqual(done.stamps, ["khotan", "xining"]);
  assert.deepEqual(done.letters[0].slice(1), [true, "qinghai", "qinghai"]);
});
