// The caravanserai puts who needs you first, keeps letters apart from approvals, and opens the Book of Roads.
import { test } from "node:test";
import assert from "node:assert/strict";
import { host } from "herdr";
import { stage, walk, Cx } from "./scene.mjs";
import { book } from "../../book.js";

const find = (tree, id) => [...walk(tree)].find((el) => el.elId === id);
const ids = (tree) => [...walk(tree)].map((el) => el.elId).filter(Boolean);

test("a new expedition shows its departure card, where its cargo and its journey can be chosen", async () => {
  const { view } = await stage("fresh", "sidebar");
  // First in this file: module state is shared, and this space has not set out in any test before it.
  const e = Object.values(book.ledger.expeditions)[0];
  assert.equal(find(view.render(), `goods-${e.id}-tea`), undefined, "the choices wait behind one line");
  find(view.render(), `depart-${e.space}`).handlers.on_click({}, new Cx());
  const tree = view.render();
  assert.ok(find(tree, `goods-${e.id}-tea`), "the cargo question is asked");
  find(tree, `goods-${e.id}-tea`).handlers.on_click({}, new Cx());
  assert.equal(e.goods, "tea");
  assert.ok(find(view.render(), `trace-${e.id}`));
  find(view.render(), `way-${e.id}-discover`).handlers.on_click({}, new Cx());
  assert.equal(e.journey?.mode, "discover");
  assert.equal(e.path.at(-1), e.journey.to);
  assert.equal(e.goods, "tea");
  assert.ok(find(view.render(), `way-${e.id}-jade`));
});

test("the caravanserai lists who needs your word first in each space, and its header goes to the longest waiting", async () => {
  const { view } = await stage("twenty", "sidebar");
  const tree = view.render();
  const rows = ids(tree).filter((id) => id.startsWith("row-")).map((id) => host.agents.find((a) => a.address === id.slice(4)));
  const waiting = host.agents.filter((a) => a.status === "blocked").sort((a, b) => a.since - b.since);
  assert.ok(waiting.length >= 4);
  for (const space of new Set(rows.map((a) => a.space))) {
    const mine = rows.filter((a) => a.space === space), blocked = mine.filter((a) => a.status === "blocked");
    assert.deepEqual(mine.slice(0, blocked.length), blocked, "who needs you comes first");
    for (let i = 1; i < blocked.length; i++) assert.ok(blocked[i - 1].since <= blocked[i].since);
  }
  host.runs.length = 0;
  find(tree, "cvs-waiting").handlers.on_click({}, new Cx());
  assert.deepEqual(host.runs.at(-1), ["agent.focus", { terminal: waiting[0].address }]);
});

test("rows keep their places as caravans move", async () => {
  const { view } = await stage("twenty", "sidebar");
  const rows = (tree) => ids(tree).filter((id) => id.startsWith("row-"));
  const before = rows(view.render());
  globalThis.__clock.t += 10 * 60000;
  assert.deepEqual(rows(view.render()).slice(0, 8), before.slice(0, 8));
});

test("one click on an agent in the sidebar follows it on the map and opens its terminal", async () => {
  const { view } = await stage("five", "sidebar");
  const target = host.agents.find((a) => a.address !== view.selected);
  host.runs.length = 0;
  find(view.render(), `row-${target.address}`).handlers.on_click({ click_count: 1 }, new Cx());
  assert.equal(view.follow, target.address);
  assert.deepEqual(host.runs.filter(([name]) => name === "pane.focus"), [["pane.focus", { pane: target.pane }]]);
  find(view.render(), `row-${target.address}`).handlers.on_click({ click_count: 2 }, new Cx());
  assert.equal(view.follow, target.address, "the second click of a double-click changes nothing");
  assert.equal(host.runs.filter(([name]) => name === "pane.focus").length, 1);
});

test("in the map dialog one click only selects, so the map stays open", async () => {
  const { view } = await stage("five", "dialog");
  const target = host.agents.find((a) => a.address !== view.selected);
  view.follow = null;
  host.runs.length = 0;
  find(view.render(), `row-${target.address}`).handlers.on_click({ click_count: 1 }, new Cx());
  assert.equal(view.selected, target.address);
  assert.equal(view.follow, null);
  assert.deepEqual(host.runs.filter(([name]) => name === "pane.focus" || name === "overlay.close"), []);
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

test("a letter read and answered waits on a shelf in its space, and comes back with a click", async () => {
  const { view } = await stage("five", "sidebar");
  const e = Object.values(book.ledger.expeditions)[0];
  book.ledger.letters["R"] = { id: "R", letter: "letter-khotan", expedition: e.id, space: e.space, at: Date.now(), place: "khotan",
    read: true, choice: "qinghai", decided: { choice: "qinghai" } };
  view.reading = null;
  assert.equal(find(view.render(), "letter-R"), undefined, "out of the way");
  find(view.render(), `shelf-${e.space}`).handlers.on_click({}, new Cx());
  assert.ok(find(view.render(), "letter-R"));
  delete book.ledger.letters.R;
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

test("the passport shows each region, and a place not found yet can be made the next journey", async () => {
  const map = (await stage("five", "dialog")).view;
  if (!find(map.render(), "book")) map.key({ key: "b", modifiers: {} }, new Cx(), []);
  let tree = map.render();
  assert.ok(find(tree, "region-china") && find(tree, "region-rome"));
  find(tree, "region-persia").handlers.on_click({}, new Cx());
  tree = map.render();
  const go = [...walk(tree)].find((el) => el.elId?.startsWith("go-"));
  assert.ok(go, "a place not found yet can be chosen");
  go.handlers.on_click({}, new Cx());
  const queued = Object.values(book.ledger.expeditions).find((x) => x.nextJourney?.mode === "place");
  assert.equal(queued?.nextJourney.to, go.elId.slice(3));
});
