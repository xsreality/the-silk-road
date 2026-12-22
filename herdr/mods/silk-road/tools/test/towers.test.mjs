// The beacon towers on the map: one for each other machine, its plate and card, and the small ones along the road to
// the selected party that has helpers there.
import { test } from "node:test";
import assert from "node:assert/strict";
import { host } from "herdr";
import { stage, walk, hasArt, Cx, SCENES } from "./scene.mjs";
import { ask, towersOf } from "../../machines.js";
import { relay, siteOf, thread } from "../../towers.js";
import { TOWER_SITES } from "../../beacons.js";
import { EDGES, PLACES } from "../../scene.js";
import { along, routeOf } from "../../routes.js";

const clock = globalThis.__clock, MIN = 60000;
const all = (tree) => [...walk(tree)], find = (tree, id) => all(tree).find((el) => el.elId === id);
const text = (el) => all(el).flatMap((x) => x.kids).filter((k) => typeof k === "string").join(" ");
const pictures = (el) => all(el).map((x) => x.src?.split("/").at(-1)).filter(Boolean);
const helper = (address, parent, status) => ({ address, parent, state: "live", status, name: address.split("/").at(-1) });
const agent = (address, space) => ({ ...SCENES.one.agents[0], address, pane: `p-${address}`, space, space_name: space });
SCENES.towers = { agents: [agent("t1", "spA"), agent("t2", "spB"), agent("forge/t9", "forge/spL")] };
let later = 0;

async function map({ state = "connected", layout = "ready", silent, front = "spA", machine = true, night = false, camera } = {}) {
  SCENES.towers.helpers = machine ? [helper("forge/tests", "t1", "done"), helper("forge/lint", "t1", "blocked"), helper("notes", "t1", "working")] : [];
  if (!machine) SCENES.towers.agents.length = 2;
  else if (SCENES.towers.agents.length < 3) SCENES.towers.agents.push(agent("forge/t9", "forge/spL"));
  host.machines = [];
  const { view, cx } = await stage("towers", "dialog", { camera });
  host.spaces = [["spA", "Workshop"], ["spB", "Office"], ...(machine ? [["forge/spL", "Library"]] : [])]
    .map(([id, name], i) => ({ id, name, index: i + 1, active: id === front, machine: id.includes("/") ? "forge" : null, tabs: [] }));
  host.machines = machine ? [{ name: "forge", layout }] : [];
  clock.t += later += MIN;
  host.hcMachines = machine ? [{ name: "forge", state, since_ms: silent && clock.t - silent, temporary: false }] : [];
  ask(clock.t, cx, () => {});
  await cx.spawned;
  view.mode = night ? "night" : "noon";
  const { x, y } = siteOf(towersOf(["forge"]).get("forge"));
  view.follow = null;
  Object.assign(view.cam, { x, y });
  return view;
}

test("with no other machine the map has no tower", async () => {
  const view = await map({ machine: false });
  assert.deepEqual(all(view.render()).filter((el) => /^(tower|plate|relay)-/.test(el.elId ?? "")), []);
});

test("each machine has a tower with its name and helpers, its fire lit while it is connected", async () => {
  const tree = (await map()).render();
  assert.equal(text(find(tree, "plate-forge")), "forge · 2 helpers");
  const seen = pictures(find(tree, "tower-forge"));
  assert.ok(seen.some((f) => f.startsWith("beacon-fire-")) && !seen.includes("beacon-dark.png"), String(seen));
});

test("at night its lamps burn, and the fire lights the tower", async () => {
  const seen = pictures(find((await map({ night: true })).render(), "tower-forge"));
  for (const f of ["beacon-dark.png", "beacon-glow.png", "beacon-lit.png"]) assert.ok(seen.includes(f), f);
  for (const f of seen) assert.ok(hasArt(`art/${f}`), f);
});

test("a machine that wants a login has a yellow fire, and a silent one none", async () => {
  const login = (await map({ state: "needs_login", layout: "unavailable", night: true })).render();
  assert.equal(text(find(login, "plate-forge")), "forge · needs a login");
  assert.ok(pictures(find(login, "tower-forge")).some((f) => f.startsWith("beacon-ember-")));
  const cold = (await map({ state: "unreachable", layout: "unavailable", silent: 4 * MIN, night: true })).render();
  assert.equal(text(find(cold, "plate-forge")), "forge · no word for 4 min");
  assert.ok(!pictures(find(cold, "tower-forge")).some((f) => /fire|ember|lit|glow/.test(f)));
});

test("a click on the tower opens its card: its town, spaces and helpers, who waits first, and a new space there", async () => {
  const view = await map();
  find(view.render(), "tower-forge").handlers.on_click({}, new Cx());
  const card = find(view.render(), "info-card");
  assert.match(text(card), /forge Another machine · connected/);
  assert.match(text(card), /Stands by \S+/);
  assert.match(text(card), /Library · 1 agent /);
  assert.match(text(card), /lint · needs you · for .+tests · done · for /);
  host.runs.length = 0;
  find(card, "card-helper-forge/lint").handlers.on_click({}, new Cx());
  find(card, "card-space-forge/spL").handlers.on_click({}, new Cx());
  find(card, "tower-space").handlers.on_click({}, new Cx());
  assert.deepEqual(host.runs.filter(([name]) => name !== "overlay.close"),
    [["terminal.peek", { terminal: "forge/lint" }], ["space.select", { id: "forge/spL" }], ["space.new", { machine: "forge" }]]);
});

test("the card of a machine that wants a login logs in, and a silent one offers nothing", async () => {
  const opened = (view) => { view.pin = "t:forge"; return find(view.render(), "info-card"); };
  const card = opened(await map({ state: "needs_login", layout: "unavailable" }));
  host.runs.length = 0;
  find(card, "tower-login").handlers.on_click({}, new Cx());
  assert.deepEqual(host.runs.at(-1), ["tab.new", { name: "Log in to forge", argv: ["hc", "machine", "login", "forge"], space: "spA" }]);
  const cold = opened(await map({ state: "unreachable", layout: "unavailable", silent: MIN }));
  assert.deepEqual(all(cold).map((el) => el.elId).filter((id) => /^tower-/.test(id ?? "")), []);
});

test("small towers lead to the machine from the selected party while it has helpers there, whatever space is in front", async () => {
  for (const front of ["spA", "spB"]) {
    const view = await map({ front });
    const drawn = (address) => { view.select(address, new Cx()); return all(view.render()).filter((el) => el.elId?.startsWith("relay-")).length; };
    assert.ok(drawn("t1") > 0, front);
    assert.equal(drawn("t2"), 0, front);
    assert.equal(drawn("forge/t9"), 0, front);
  }
});

test("a line of dots joins the selected party to the machine that has its helpers, grey while that is out of reach", async () => {
  const dots = (view, address) => { view.select(address, new Cx()); return all(view.render()).filter((el) => el.elId?.startsWith("thread-")); };
  const view = await map({ front: "spB" }), lit = dots(view, "t1");
  assert.ok(lit.length > 5);
  assert.equal(dots(view, "t2").length, 0);
  const cold = dots(await map({ state: "unreachable", layout: "unavailable", silent: MIN }), "t1");
  assert.notEqual(cold[0].style.bg, lit[0].style.bg);
});

test("the dots run all the way from the machine's town to the party, over the mountains too", () => {
  const route = routeOf(["merv", "balkh", "kunduz"]), d = 0.4, line = thread("dujiangyan", route, d), p = along(route, d), town = PLACES.find((q) => q.id === "dujiangyan");
  const gaps = [town, ...line, p].slice(1).map((q, i) => Math.hypot(q.x - [town, ...line, p][i].x, q.y - [town, ...line, p][i].y));
  assert.ok(Math.max(...gaps) < 25, `a gap of ${Math.max(...gaps)}`);
  const later = new Map(thread("dujiangyan", route, d - 0.05).map((q) => [q.k, q]));
  for (const q of line) if (later.has(q.k)) assert.ok(Math.hypot(q.x - later.get(q.k).x, q.y - later.get(q.k).y) < 0.01, `${q.k} moved`);
});

test("relay towers stand beside the road on land, 150 km apart or more, and none moves as the party rides", () => {
  const route = routeOf(["samarkand", "bukhara", "merv", "nishapur"]), seen = new Map();
  for (let d = 0; d <= 1; d += 0.02) {
    const line = relay("dujiangyan", route, d);
    const kms = line.map((p) => +p.id.split("-").at(-1));
    assert.ok(line.length > 2 && kms.every((k, i) => k % 150 === 0 && k > (kms[i - 1] ?? 0)), `${kms} at ${d}`);
    assert.ok(kms.some((k, i) => k - kms[i - 1] === 150), `closest at ${d}`);
    for (const p of line) {
      const was = seen.get(p.id) ?? p;
      seen.set(p.id, was);
      assert.ok(Math.hypot(p.x - was.x, p.y - was.y) < 0.01, `${p.id} moved`);
    }
  }
  const sea = EDGES.find((e) => e.sea && e.km > 600), aboard = routeOf([sea.a, sea.b]);
  const [ashore, afloat] = [0, 0.4].map((d) => relay("kandahar", aboard, d).length);
  assert.ok(afloat <= ashore + 1, "none on the water");
});

test("every town a machine can have has a site, and two towers never touch while there is room", () => {
  const towns = [...towersOf(Array.from({ length: 12 }, (_, i) => `m${i}`)).values()];
  for (const a of towns) for (const b of towns) if (a !== b) assert.ok(Math.hypot(TOWER_SITES[a][0] - TOWER_SITES[b][0], TOWER_SITES[a][1] - TOWER_SITES[b][1]) >= 62, `${a} and ${b}`);
  for (const p of PLACES) if ((p.kind === "city" || p.kind === "town") && !p.home) assert.ok(TOWER_SITES[p.id], p.id);
});
