// The caravanserai puts who needs you first, keeps letters apart from approvals, and opens the Book of Roads.
import { test } from "node:test";
import assert from "node:assert/strict";
import { host } from "herdr";
import { stage, walk, Cx } from "./scene.mjs";
import { book } from "../../book.js";

const find = (tree, id) => [...walk(tree)].find((el) => el.elId === id);
const ids = (tree) => [...walk(tree)].map((el) => el.elId).filter(Boolean);

test("a new expedition shows its departure card, and its cargo can be chosen", async () => {
  const { view } = await stage("fresh", "sidebar");
  // First in this file: module state is shared, and this space has not set out in any test before it.
  const tree = view.render();
  const e = Object.values(book.ledger.expeditions)[0];
  assert.ok(find(tree, `goods-${e.id}-tea`), "the cargo question is asked");
  find(tree, `goods-${e.id}-tea`).handlers.on_click({}, new Cx());
  assert.equal(e.goods, "tea");
  assert.ok(find(view.render(), `trace-${e.id}`));
});

test("the caravanserai lists who needs your word first, oldest wait first, with a way to go to it", async () => {
  const { view } = await stage("twenty", "sidebar");
  const tree = view.render(), order = ids(tree);
  const waits = order.filter((id) => id.startsWith("wait-t"));
  assert.ok(waits.length >= 4);
  assert.ok(order.indexOf(waits[0]) < order.indexOf("caravans"), "before the list of caravans");
  const since = (id) => host.agents.find((a) => a.address === id.slice(5)).since;
  for (let i = 1; i < waits.length; i++) assert.ok(since(waits[i - 1]) <= since(waits[i]));
  host.runs.length = 0;
  find(tree, `wait-go-${waits[0].slice(5)}`).handlers.on_click({}, new Cx());
  assert.deepEqual(host.runs.at(-1), ["agent.focus", { terminal: waits[0].slice(5) }]);
});

test("rows keep their places as caravans move", async () => {
  const { view } = await stage("twenty", "sidebar");
  const rows = (tree) => ids(tree).filter((id) => id.startsWith("row-"));
  const before = rows(view.render());
  globalThis.__clock.t += 10 * 60000;
  assert.deepEqual(rows(view.render()).slice(0, 8), before.slice(0, 8));
});

test("a letter is read in the caravanserai and its choice is kept, without touching any agent", async () => {
  const { view } = await stage("five", "sidebar");
  const e = Object.values(book.ledger.expeditions)[0];
  book.ledger.letters["L"] = { id: "L", letter: "letter-khotan", expedition: e.id, space: e.space, at: Date.now(), place: "khotan",
    read: false, choice: null, decided: null };
  let tree = view.render();
  host.runs.length = 0;
  find(tree, "letter-L").handlers.on_click({}, new Cx());
  tree = view.render();
  find(tree, "choose-L-qinghai").handlers.on_click({}, new Cx());
  assert.deepEqual([book.ledger.letters.L.read, book.ledger.letters.L.choice], [true, "qinghai"]);
  assert.deepEqual(host.runs.filter(([name]) => !name.startsWith("space")), [], "no command reached an agent");
});

test("b opens the Book of Roads on the map, with the pace to choose", async () => {
  const { view } = await stage("five", "dialog");
  view.key({ key: "b", modifiers: {} }, new Cx(), []);
  const tree = view.render();
  assert.ok(find(tree, "book"));
  find(tree, "pace-pilgrimage").handlers.on_click({}, new Cx());
  assert.equal(book.ledger.settings.pace, "pilgrimage");
  view.key({ key: "b", modifiers: { platform: true } }, new Cx(), []);
  assert.ok(find(view.render(), "book"), "cmd-b is left to Herdr");
});

test("with the layout's Pace option, the book points to Settings instead of offering its own buttons", async () => {
  const { view } = await stage("five", "dialog");
  host.options = { pace: "expedition" };
  if (!find(view.render(), "book")) view.key({ key: "b", modifiers: {} }, new Cx(), []);
  const tree = view.render();
  assert.ok(find(tree, "book"));
  host.options = {};
  assert.equal(find(tree, "pace-express"), undefined);
  assert.ok([...walk(tree)].some((el) => el.kids.some((k) => typeof k === "string" && k.includes("Settings > Look > Pace"))));
});
