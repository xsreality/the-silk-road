// One session of Herdr with the mod: storage is read from a file and written back when the copy closes.
//   node --import register.mjs session-run.mjs <store.json> <agent address> <minutes of work> <start minute> [choice]
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { host } from "herdr";
import { step, close, choose } from "../../world.js";

const [file, address, minutes, from, choice] = process.argv.slice(2);
const clock = globalThis.__clock, MIN = 60000, T0 = Date.UTC(2026, 11, 18, 9, 0);
globalThis.localStorage = new globalThis.__Storage(existsSync(file) ? JSON.parse(readFileSync(file, "utf8")) : {});
host.spaces = [{ id: "spJade", name: "jade", index: 1, active: true, tabs: [] }];
const keeper = {}, start = T0 + Number(from) * MIN;
let road = null;
clock.t = start;
host.agents = [];
step(keeper, start);
if (process.env.PACE) choose.pace(keeper, process.env.PACE, start);
for (let m = 0; m <= Number(minutes); m += 0.5) {
  clock.t = start + m * MIN;
  host.agents = [{ address, pane: `p-${address}`, space: "spJade", space_name: "jade", tab: "tb", tab_index: 1, tab_name: address,
    status: m < Number(minutes) ? "working" : "done", since: m < Number(minutes) ? start : start + Number(minutes) * MIN, title: address,
    pane_name: address, program: { key: "claude", name: "Claude Code" }, seq: 1 }];
  road = step(keeper, clock.t);
  const letter = Object.values(road.book.ledger.letters)[0];
  if (choice && letter && !letter.choice) choose.letter(keeper, letter.id, { read: true, choice });
}
close(keeper, clock.t);
writeFileSync(file, JSON.stringify(localStorage.dump()));
const l = road.book.ledger, e = Object.values(l.expeditions)[0];
console.log(JSON.stringify({ km: e.km, chapters: e.chapters.length, stamps: l.journal.filter((j) => j.kind === "stamp").map((j) => j.place),
  letters: Object.values(l.letters).map((x) => [x.letter, x.read, x.choice, x.decided?.choice ?? null]), found: Object.keys(l.discoveries).length,
  cargo: Object.keys(l.cargo), expedition: e.id, at: tripOf(e) }));

function tripOf(e) { return { path: e.path.join(">"), d: +((e.km - e.start)).toFixed(1) }; }
