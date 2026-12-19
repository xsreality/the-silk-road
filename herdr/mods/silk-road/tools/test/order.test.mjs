// Every copy of the mod moves the same road. Whichever copy draws first, the day must bring the same journeys, the
// same trades, one sound per piece of news and one warning per storm.
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const MOD = fileURLToPath(new URL("../../", import.meta.url));
// Each order runs in a process of its own, so each starts from an empty road.
const day = (order) => JSON.parse(execFileSync(process.execPath, ["--import", "./tools/test/register.mjs", "./tools/test/order-run.mjs",
  order.join(",")], { cwd: MOD, env: { ...process.env, TZ: "UTC" }, encoding: "utf8" }).trim().split("\n").at(-1));
const ORDERS = [["sidebar", "band", "dialog", "bar"], ["bar", "dialog", "band", "sidebar"], ["dialog", "sidebar", "bar", "band"],
  ["sidebar", "bar"], ["dialog"], ["bar"]];

test("the order the copies draw in changes nothing", async () => {
  const results = ORDERS.map((order) => [order.join(","), day(order)]);
  for (const [name, r] of results) {
    assert.deepEqual(r.storms, ["caravan t2 has waited 30m", "caravan t5 has waited 30m"], `storm warnings when ${name} draw`);
  }
  const [first, ...rest] = results;
  for (const [name, r] of rest) {
    assert.deepEqual(r.km, first[1].km, `distance when ${name} draw`);
    assert.deepEqual(r.trades, first[1].trades, `trades when ${name} draw`);
  }
});
