// Word from helpers on other machines: the plate over the map and the ride, and the fire along the road.
import { test } from "node:test";
import assert from "node:assert/strict";
import { host } from "herdr";
import { stage, walk, Cx, SCENES } from "./scene.mjs";
import { ask } from "../../machines.js";
import { RUN } from "../../news.js";

const clock = globalThis.__clock;
const all = (tree) => [...walk(tree)], find = (tree, id) => all(tree).find((el) => el.elId === id);
const text = (el) => all(el).flatMap((x) => x.kids).filter((k) => typeof k === "string").join(" ");
const agent = (address, space) => ({ ...SCENES.one.agents[0], address, pane: `p-${address}`, space, space_name: space });
const helper = (name, status, turn, seen, parent = "t1", at = 0) => ({ address: `forge/${name}`, name, parent, state: "live", status, turn, status_ms: at,
  labels: seen == null ? {} : { "herdr.seen": String(seen) } });

async function band(helpers, { ride = false, role = "band" } = {}) {
  SCENES.news = { agents: [agent("t1", "spA"), agent("t2", "spB")], helpers };
  host.machines = [];
  const { view, cx } = await stage("news", role, { bench: { ride } });
  host.spaces = [["spA", "Workshop"], ["spB", "Office"]].map(([id, name], i) => ({ id, name, index: i + 1, active: i === 0, machine: null, tabs: [] }));
  host.machines = [{ name: "forge", layout: "ready" }];
  host.hcMachines = [{ name: "forge", state: "connected", temporary: false }];
  clock.t += 60000;
  ask(clock.t, cx, () => {});
  await cx.spawned;
  view.cinema = ride;
  view.select("t1", new Cx());
  view.hear(clock.t);
  return view;
}
const burning = (tree) => all(tree).filter((el) => el.elId?.startsWith("thread-") && el.style.bg !== "#ff7a2a").length;
const threads = (tree) => all(tree).filter((el) => el.elId?.startsWith("thread-")).length;

test("a helper that is done or needs you is news until someone looks at it, on the map and on the ride", async () => {
  for (const ride of [false, true]) {
    assert.match(text(find((await band([helper("tests", "done", 2, 1)], { ride })).render(), "news-plate")), /Word from forge: tests is done.*Look/);
    assert.match(text(find((await band([helper("lint", "blocked", 1)], { ride })).render(), "news-plate")), /Word from forge: lint needs you/);
    for (const old of [helper("tests", "done", 2, 2), helper("tests", "working", 2, 1), helper("tests", "done", 0), { ...helper("tests", "done", 2, 1), turn: undefined }])
      assert.equal(find((await band([old], { ride })).render(), "news-plate"), undefined);
  }
});

test("one plate for several: those that need you first, then the first to finish, and the space when it is not the one selected", async () => {
  const say = async (...helpers) => text(find((await band(helpers)).render(), "news-plate"));
  assert.match(await say(helper("a", "done", 1), helper("b", "done", 1), helper("c", "done", 1)), /Word from forge: 3 helpers are done/);
  assert.match(await say(helper("a", "done", 1), helper("b", "blocked", 1)), /b needs you · 1 more/);
  assert.match(await say(helper("a", "done", 1, null, "t2")), /a is done · for Office/);
});

test("Look opens the first helper to finish and leaves the space and the selection alone", async () => {
  const view = await band([helper("late", "done", 1, null, "t1", 900), helper("early", "done", 1, null, "t1", 100)]);
  host.runs.length = 0;
  find(view.render(), "news-look").handlers.on_click({}, new Cx());
  assert.deepEqual(host.runs.filter(([name]) => name !== "overlay.close"), [["terminal.peek", { terminal: "forge/early" }]]);
  assert.equal(view.selected, "t1");
});

test("the dialog shows the plate too", async () => {
  assert.match(text(find((await band([helper("tests", "done", 1)], { role: "dialog" })).render(), "news-plate")), /tests is done/);
});

test("the fire runs along the road from the machine, burns until you look, and then goes out", async () => {
  const work = helper("tests", "working", 1, 1), view = await band([work]);
  assert.equal(burning(view.render()), 0);
  Object.assign(host.terminals.find((k) => k.address === work.address), { status: "done", turn: 2 });
  const at = clock.t += 1000;
  view.hear(at);
  assert.ok(view.paceNow(view.modeNow(at), at) <= 100, "quick redraws while it runs");
  const seen = [0.25, 0.6, 1].map((t) => { clock.t = at + RUN * t; return burning(view.render()); });
  assert.ok(seen[0] < seen[1] && seen[1] < seen[2], String(seen));
  assert.equal(seen[2], threads(view.render()));
  clock.t = at + RUN * 2;
  assert.ok(view.paceNow(view.modeNow(clock.t), clock.t) > 100, "then the usual pace");
  host.terminals.find((k) => k.address === work.address).labels = { "herdr.seen": "2" };
  view.hear(clock.t);
  assert.equal(burning(view.render()), 0);
});

test("news that was there before the map opened burns at once, and lights the road of a party that is not selected", async () => {
  const mine = await band([helper("tests", "done", 1)]), tree = mine.render();
  assert.ok(burning(tree) > 0 && burning(tree) === threads(tree));
  const other = (await band([helper("tests", "done", 1, null, "t2")])).render();
  assert.ok(burning(other) > 0);
});
