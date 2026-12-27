import { test } from "node:test";
import assert from "node:assert/strict";
import { host } from "herdr";
import { step } from "../../world.js";
import { T0 } from "./timeline.mjs";

const clock = globalThis.__clock, MIN = 60000;
const agent = (address, status, since) => ({ address, pane: `p-${address}`, space: "spA", space_name: "a", tab: "tb", tab_index: 1,
  tab_name: address, status, since, title: address, pane_name: address, program: { key: "claude", name: "Claude Code" }, seq: 1 });

// Agent a works for 20 minutes, then is blocked from minute 20.
function day(until, { visible = () => true, answered = Infinity } = {}) {
  for (let t = T0; t <= T0 + until * MIN; t += 15000) {
    clock.t = t;
    const m = (t - T0) / MIN;
    host.visible = visible(m);
    host.agents = [m < 20 ? agent("a", "working", T0) : m < answered ? agent("a", "blocked", T0 + 20 * MIN) : agent("a", "working", T0 + answered * MIN)];
    step({}, t);
  }
}

test("a storm warning waits for the window to be seen, then goes out once", () => {
  host.notes.length = 0;
  day(70, { visible: (m) => m < 45 || m > 60 });
  const storms = host.notes.filter((n) => /has waited/.test(n.title));
  assert.equal(storms.length, 1);
  assert.match(storms[0].title, /has waited 40m/, "sent when the window is back, with the wait then");
});

test("a warning for an agent answered while the window was away is dropped", () => {
  host.notes.length = 0;
  globalThis.localStorage = new globalThis.__Storage();
  day(70, { visible: (m) => m < 45, answered: 55 });
  host.visible = true;
  assert.equal(host.notes.filter((n) => /has waited/.test(n.title)).length, 0);
});

test("copies asking at the same moment share one step", () => {
  clock.t = T0 + 500 * MIN;
  host.agents = [agent("b", "working", clock.t - MIN)];
  const first = step({}, clock.t), writes = localStorage.writes;
  const again = step({}, clock.t + 20);
  assert.equal(again, first, "the second copy is given the same road");
  assert.ok(localStorage.writes - writes <= 4, "and at most brings its own storage up to date: road and ledger");
  host.agents = [agent("b", "blocked", clock.t)];
  assert.notEqual(step({}, clock.t + 30), first, "a changed status is never served from the shared step");
});

test("the layout's Pace option sets the pace, and the expedition stays where it was", async () => {
  const { book } = await import("../../book.js");
  globalThis.localStorage = new globalThis.__Storage();
  host.options = {};
  host.spaces = [{ id: "spA", name: "a", index: 1, active: true, tabs: [] }];
  const keeper = {}, start = T0 + 1000 * MIN;
  clock.t = start;
  host.agents = [agent("p1", "working", start)];
  step(keeper, start);
  assert.equal(book.ledger.settings.pace, "expedition", "without the option, the saved pace");
  step(keeper, start + 10 * MIN);
  const e = Object.values(book.ledger.expeditions).find((x) => x.space === "spA"), km = e.km;
  host.options = { pace: "pilgrimage" };
  step(keeper, start + 10 * MIN + 200);
  assert.equal(book.ledger.settings.pace, "pilgrimage");
  assert.ok(Math.abs(e.km - km) < 1, "the change itself moves nothing");
  step(keeper, start + 70 * MIN + 200);
  assert.ok(Math.abs(e.km - km - 11285.9 / 160) < 1, "the next hour rides at the new pace");
  host.options = {};
});

test("a new Expedition default does not carry an absent agent through the weekend", async () => {
  const { book } = await import("../../book.js");
  const keeper = {}, start = T0 + 3000 * MIN;
  host.options = { pace: "caravan" };
  host.agents = [agent("returning", "working", start)];
  step(keeper, start);
  step(keeper, start + MIN);
  const e = book.ledger.expeditions[book.ledger.spaces.spA.expedition], before = e.km;
  host.agents = [];
  host.options = { pace: "expedition" };
  step(keeper, start + 3 * 24 * 60 * MIN);
  assert.equal(e.km, before);
  assert.equal(book.ledger.settings.pace, "expedition");
  host.options = {};
});
