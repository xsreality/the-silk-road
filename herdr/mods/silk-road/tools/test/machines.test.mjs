// Machines in the caravanserai: spaces under their machine, helpers under the agent that started them, and a map that
// goes where the terminal's focus goes.
import { test } from "node:test";
import assert from "node:assert/strict";
import { host } from "herdr";
import { stage, walk, fire, Cx, SCENES } from "./scene.mjs";
import { ask, machineOf, silence, stateOf, towersOf } from "../../machines.js";
import { PLACE } from "../../routes.js";

const clock = globalThis.__clock, MIN = 60000;
const find = (tree, id) => [...walk(tree)].find((el) => el.elId === id);
const ids = (tree) => [...walk(tree)].map((el) => el.elId).filter(Boolean);
const text = (el) => [...walk(el)].flatMap((x) => x.kids).filter((k) => typeof k === "string").join(" ");
const helper = (address, parent, status) => ({ address, parent, state: "live", status, name: address.split("/").at(-1) });

// Agent t1 has three helpers on forge, one of them with a helper of its own, and one here. Agent forge/t9 has a space there.
const agent = (address, space) => ({ ...SCENES.one.agents[0], address, pane: `p-${address}`, space, space_name: space });
SCENES.forge = { agents: [agent("t1", "spA"), agent("t2", "spB"), agent("forge/t9", "forge/spL")] };
// Each scene sets the clock back, but what is known of the machines is shared, so each is asked about later than the last.
let later = 0;
async function forge(role = "sidebar", { helpers, state = "connected", layout = "ready", silent } = {}) {
  SCENES.forge.helpers = helpers ?? [helper("forge/tests", "t1", "done"), helper("forge/lint", "t1", "working"),
    helper("forge/fix", "forge/lint", "working"), helper("notes", "t1", "working")];
  const { view, cx } = await stage("forge", role);
  host.spaces = [{ id: "spA", name: "Workshop", index: 1, active: true, machine: null, tabs: [] },
    { id: "spB", name: "Office", index: 2, active: false, machine: null, tabs: [] },
    { id: "forge/spL", name: "Library", index: 3, active: false, machine: "forge", tabs: [] }];
  host.machines = [{ name: "forge", layout }];
  clock.t += later += MIN;
  host.hcMachines = [{ name: "forge", state, since_ms: silent && clock.t - silent, temporary: false }];
  ask(clock.t, cx, () => {});
  await cx.spawned;
  return { view, cx };
}

test("with no other machine there are no headings", async () => {
  const { view } = await stage("five", "sidebar");
  assert.deepEqual(ids(view.render()).filter((id) => id.startsWith("machine-")), []);
});

test("spaces stand under their machine, this computer first, and a heading counts the helpers there for others", async () => {
  const { view } = await forge();
  const tree = view.render();
  assert.deepEqual(ids(tree).filter((id) => /^(machine|block)-/.test(id)),
    ["machine-here", "block-spA", "block-spB", "machine-forge", "block-forge/spL"]);
  assert.match(text(find(tree, "machine-forge")), /at .+ · 3 helpers/);
});

test("helpers sit under the agent that started them, in their branches, and name their machine only when it is another", async () => {
  const { view } = await forge();
  const tree = view.render(), rows = ids(tree).filter((id) => /^(row|kin)-(?!fold)/.test(id));
  assert.deepEqual(rows.slice(0, 5), ["row-t1", "kin-forge/tests", "kin-forge/lint", "kin-forge/fix", "kin-notes"]);
  assert.match(text(find(tree, "kin-forge/tests")), /tests forge done/);
  assert.equal(text(find(tree, "kin-notes")), "notes working");
});

test("helpers fold away, but not while one needs you", async () => {
  const { view } = await forge();
  find(view.render(), "kin-fold-t1").handlers.on_click({}, new Cx());
  assert.equal(find(view.render(), "kin-notes"), undefined);
  host.terminals.find((k) => k.address === "forge/lint").status = "blocked";
  const tree = view.render();
  assert.ok(find(tree, "kin-notes") && /needs you/.test(text(find(tree, "kin-forge/lint"))));
  assert.equal(find(tree, "kin-fold-t1").handlers.on_click, undefined);
  host.terminals.find((k) => k.address === "forge/lint").status = "working";
  find(view.render(), "kin-fold-t1").handlers.on_click({}, new Cx());
  assert.ok(find(view.render(), "kin-notes"));
});

test("a helper with no pane is peeked at, and one that is an agent is gone to", async () => {
  const { view } = await forge("sidebar", { helpers: [helper("forge/tests", "t1", "done"), helper("t2", "t1", "working")] });
  const tree = view.render();
  host.runs.length = 0;
  find(tree, "kin-forge/tests").handlers.on_click({}, new Cx());
  find(tree, "kin-t2").handlers.on_click({}, new Cx());
  assert.deepEqual(host.runs, [["terminal.peek", { terminal: "forge/tests" }], ["pane.focus", { terminal: "t2" }]]);
});

test("a machine that wants a login says so, and its button opens the login on this computer", async () => {
  const { view } = await forge("sidebar", { state: "needs_login", layout: "unavailable" });
  const tree = view.render();
  assert.match(text(find(tree, "machine-forge")), /needs a login/);
  host.runs.length = 0;
  find(tree, "login-forge").handlers.on_click({}, new Cx());
  assert.deepEqual(host.runs, [["tab.new", { name: "Log in to forge", argv: ["hc", "machine", "login", "forge"], space: "spA" }]]);
});

test("a silent machine says for how long, and its agents are shown as last seen", async () => {
  const { view } = await forge("sidebar", { state: "unreachable", layout: "unavailable", silent: 4 * MIN });
  const tree = view.render();
  assert.match(text(find(tree, "machine-forge")), /no word for 4 min/);
  assert.equal(find(tree, "login-forge"), undefined);
  assert.equal(find(tree, "block-forge/spL").style.opacity, 0.55);
  assert.equal(find(tree, "kin-forge/lint").style.opacity, 0.55);
  assert.equal(find(tree, "kin-notes").style.opacity, undefined);
});

test("Herdr's own word on a machine counts before hc is asked again", async () => {
  await forge();
  host.machines = [{ name: "forge", layout: "unavailable" }];
  assert.deepEqual(stateOf("forge"), { state: "cold", since: null });
  await forge("sidebar", { state: "unreachable", layout: "ready", silent: MIN });
  assert.equal(stateOf("forge").state, "lit");
});

test("hc is asked every 15 seconds, once for all copies, and at once when a machine is lost", async () => {
  const { cx } = await forge();
  const before = host.asked, now = clock.t;
  for (const t of [1000, 5000, 14000]) ask(now + t, cx, () => {});
  assert.equal(host.asked, before);
  host.machines = [{ name: "forge", layout: "unavailable" }];
  ask(now + 14100, cx, () => {});
  assert.equal(host.asked, before + 1);
  ask(now + 30000, cx, () => {});
  assert.equal(host.asked, before + 2);
  host.visible = false;
  ask(now + 60000, cx, () => {});
  host.visible = true;
  assert.equal(host.asked, before + 2, "not while the window is hidden");
});

test("a temporary machine is left out", async () => {
  const { view, cx } = await forge("sidebar", { helpers: [helper("sandbox/x", "t1", "working")] });
  host.hcMachines = [...host.hcMachines, { name: "sandbox", state: "connected", temporary: true }];
  clock.t += 20000;
  ask(clock.t, cx, () => {});
  await cx.spawned;
  assert.equal(find(view.render(), "machine-sandbox"), undefined);
});

test("a machine's town depends on its name alone, is nobody's home, and is never shared", () => {
  const names = Array.from({ length: 40 }, (_, i) => `m${i}`), towns = towersOf(names);
  assert.deepEqual(towersOf([...names].reverse()), towns);
  assert.equal(new Set(towns.values()).size, names.length);
  for (const id of towns.values()) assert.ok(!PLACE[id].home && /city|town/.test(PLACE[id].kind));
  assert.equal(machineOf("forge/t1"), "forge");
  assert.equal(machineOf("t1"), null);
  assert.deepEqual([0, 3, 130, 3000].map((m) => silence(0, m * MIN)), ["no word", "no word for 3 min", "no word for 2 h", "no word for 2 days"]);
});

test("the map follows the terminal's focus, however it moved, and stays while the focus stays", async () => {
  const { view } = await forge("band");
  const go = (space, terminal, pane = "p") => { host.focused = { space, terminal, pane, agent: "t2" }; view.render(); return view.selected; };
  assert.equal(go("spB", "t2"), "t2");
  assert.equal(go("spA", "t1"), "t1");
  assert.equal(view.follow, "t1");
  assert.equal(go("forge/spL", "forge/t9"), "forge/t9");
  assert.equal(go("spA", "shell"), "t1", "a plain terminal brings its space's caravan");
  assert.equal(go("spB", "forge/fix"), "t1", "a helper brings the agent that started it");
  view.select("t2", new Cx());
  view.render();
  assert.equal(view.selected, "t2", "the map can pick another until the focus moves");
  assert.equal(go("spA", "forge/lint", null), "t2", "a peek leaves the map where it is");
  host.focused = null;
});

test("the sidebar's clock goes on after the window was hidden", async () => {
  const { cx } = await stage("five", "sidebar");
  host.visible = false;
  clock.t += 20000;
  fire(cx);
  host.visible = true;
  assert.ok(cx.tasks.some((t) => !t.done && Number.isFinite(t.ms)));
});
