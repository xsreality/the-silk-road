// What the ride shows of other machines and spaces: towers and their fires, smoke over the horizon, and mist.
import { test } from "node:test";
import assert from "node:assert/strict";
import { host } from "herdr";
import { stage, walk, hasArt, Cx, SCENES } from "./scene.mjs";
import { rideAlong } from "../../ride.js";
import { ask, towersOf } from "../../machines.js";
import { leadsOn } from "../../towers.js";
import { routeOf } from "../../routes.js";
import { RUN } from "../../news.js";

const clock = globalThis.__clock, NOW = Date.UTC(2026, 11, 21, 12), PATH = ["merv", "balkh", "kunduz"];
const noon = { hour: 11, dawn: 0, dusk: 0, night: 0, moon: 4, moonlight: 1 }, midnight = { ...noon, hour: 23, night: 1 };
const all = (tree) => [...walk(tree)], find = (tree, id) => all(tree).find((el) => el.elId === id);
const text = (el) => all(el).flatMap((x) => x.kids).filter((k) => typeof k === "string").join(" ");
const draw = (signals, { sky = noon, d = 0.31, path = PATH, still = false } = {}) => rideAlong({ trip: { path, d }, agent: { address: "a", status: "working" }, name: "a",
  kind: "camel", season: "autumn", sky, width: 1728, height: 300, elapsed: 2600, now: NOW, still, signals });
const seen = (tree, re) => all(tree).filter((el) => re.test(el.src ?? "") && !/shade/.test(el.src)), at = (list) => list.map((el) => el.style.left).sort((a, b) => a - b);
const TOWER = /watch-tower\.png/, FIRE = /watch-(fire|alarm)-\d/;

test("towers stand along the road only while the party has helpers on another machine", () => {
  assert.equal(seen(draw(undefined), /watch-/).length, 0);
  for (let d = 0.2; d < 0.45; d += 0.01) assert.ok(seen(draw({ towers: true }, { d }), TOWER).length > 1, `towers in view at ${d}`);
  assert.equal(seen(draw({ towers: true }), FIRE).length, 0);
  for (const el of seen(draw({ towers: true }, { sky: midnight }), /watch-/)) assert.ok(hasArt(el.src.split("silk-road/").at(-1)), el.src);
});

test("the fire runs in from the machine's side and then burns on every tower, red when a helper needs you", () => {
  const lit = (since, ahead, urgent = false) => at(seen(draw({ towers: true, ahead, fire: { since, urgent } }), FIRE)), full = lit(RUN * 2, true);
  assert.equal(full.length, seen(draw({ towers: true }), TOWER).length);
  const early = [lit(RUN * 0.5, true), lit(RUN * 0.5, false)];
  for (const some of early) assert.ok(some.length > 0 && some.length < full.length);
  // A fire that has just caught is a little wider.
  assert.ok(Math.abs(early[0].at(-1) - full.at(-1)) < 4, "from ahead");
  assert.ok(Math.abs(early[1][0] - full[0]) < 4, "from behind");
  assert.ok(seen(draw({ towers: true, ahead: true, fire: { since: Infinity, urgent: true } }), FIRE).every((el) => /alarm/.test(el.src)));
  assert.equal(lit(Infinity, true).length, full.length);
});

test("red smoke marks each other space that needs you, and a click goes there", () => {
  let went = null;
  const smokes = [{ id: "spB", name: "Office", x: 0.8, go: () => { went = "spB"; } }, { id: "spC", name: "Library", x: 0.81, go() {} }], tree = draw({ smokes });
  assert.equal(seen(tree, /watch-smoke-red/).length, 2);
  assert.match(text(find(tree, "smoke-spB")), /Office needs you/);
  find(tree, "smoke-spB").handlers.on_click({}, new Cx());
  assert.equal(went, "spB");
  const [a, b] = ["spB", "spC"].map((id) => find(tree, `smoke-${id}`).style);
  assert.ok(Math.abs(a.left - b.left) >= Math.min(a.w, b.w), "their plates keep apart");
  for (const x of [-3, 0, 1, 4]) { const { left, w } = find(draw({ smokes: [{ ...smokes[0], x }] }), "smoke-spB").style; assert.ok(left >= 0 && left + w <= 1728); }
});

test("a party on a machine out of reach rides in mist", () => {
  const thick = (tree) => seen(tree, /wx-mist/).length;
  assert.ok(thick(draw({ lost: true })) > thick(draw({})));
});

test("which way the machine lies follows the road", () => {
  const route = routeOf(["merv", "balkh", "kunduz", "kashgar"].slice(0, 3));
  assert.equal(leadsOn("dujiangyan", route, 0.5), true);
  assert.equal(leadsOn("dujiangyan", routeOf(["kunduz", "balkh", "merv"]), 0.5), false);
});

const agent = (address, space, status = "working") => ({ ...SCENES.one.agents[0], address, changes: [[-20, status]], pane: `p-${address}`, space, space_name: space });
async function ride({ agents, helpers = [], state = "connected", silent = 0 }) {
  SCENES.signals = { agents, helpers };
  // Far enough on the road in a minute to be among the towers.
  host.options = { pace: "caravan" };
  host.machines = [];
  const { view, cx } = await stage("signals", "band", { bench: { ride: true } });
  const lost = state !== "connected";
  host.spaces = [...new Set(agents.map((a) => a.space))].map((id, i) => ({ id, name: id, index: i + 1, active: i === 0, machine: id.includes("/") ? "forge" : null, tabs: [] }));
  host.machines = [{ name: "forge", layout: lost ? "unavailable" : "ready" }];
  clock.t += 60000 + (ride.later = (ride.later ?? 0) + 60000);
  host.hcMachines = [{ name: "forge", state, since_ms: clock.t - silent, temporary: false }];
  ask(clock.t, cx, () => {});
  await cx.spawned;
  view.cinema = true;
  view.select(agents[0].address, new Cx());
  view.hear(clock.t);
  return view;
}
const helper = (address, status = "working") => ({ address, name: address.split("/").at(-1), parent: "t1", state: "live", status, turn: 1, labels: {} });

test("a helper on another machine is at its tower, not beside the wagon; the others stay", async () => {
  const tree = (await ride({ agents: [agent("t1", "spA")], helpers: [helper("forge/tests"), helper("forge/lint"), helper("notes")] })).render();
  assert.match(text(tree), /1 helper(?!s)/);
  assert.match(text(tree), /2 helpers at forge/);
  assert.ok(seen(tree, TOWER).length > 0);
});

test("another space that needs you smokes on the horizon of the ride, and a click goes to its agent", async () => {
  const tree = (await ride({ agents: [agent("t1", "spA"), agent("t2", "spB", "blocked")] })).render();
  host.runs.length = 0;
  find(tree, "smoke-spB").handlers.on_click({}, new Cx());
  assert.deepEqual(host.runs.at(-1), ["agent.focus", { terminal: "t2" }]);
});

test("a party on a machine that went silent or wants a login says so over the ride", async () => {
  const there = [agent("forge/t9", "forge/spL")];
  assert.match(text(find((await ride({ agents: there, state: "unreachable", silent: 4 * 60000 })).render(), "lost-plate")), /No word from forge for \d+ min/);
  const tree = (await ride({ agents: there, state: "needs_login" })).render();
  assert.match(text(find(tree, "lost-plate")), /forge needs a login/);
  host.runs.length = 0;
  find(tree, "lost-login").handlers.on_click({}, new Cx());
  assert.deepEqual(host.runs.at(-1)[1].argv, ["hc", "machine", "login", "forge"]);
  assert.equal(find((await ride({ agents: there })).render(), "lost-plate"), undefined);
  const both = (await ride({ agents: [...there, agent("t1", "spA")], helpers: [helper("forge/tests", "done")], state: "needs_login" })).render();
  assert.ok(find(both, "news-plate") && find(both, "lost-plate"), "news does not hide it");
});
