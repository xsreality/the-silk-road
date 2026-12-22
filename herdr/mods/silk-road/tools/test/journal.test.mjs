// The journals and the news speak of the places the map shows a caravan at.
import { test } from "node:test";
import assert from "node:assert/strict";
import { host } from "herdr";
import { stage, SCENES } from "./scene.mjs";
import * as journey from "../../journey.js";
import { step } from "../../world.js";

const { innAt, stopAt } = journey;

const clock = globalThis.__clock, MIN = 60000;
const agent = (address, space, changes) => ({ ...SCENES.one.agents[0], address, pane: `p-${address}`, space, space_name: space, changes });
// Two agents of one space work by turns, so the party is far ahead of where either would be alone.
const TURNS = [agent("j1", "spJ", [[-300, "working"], [-240, "done"], [-90, "working"], [-60, "blocked"], [-50, "working"], [-20, "idle"]]),
  agent("j2", "spJ", [[-230, "working"], [-120, "done"], [-70, "working"], [-10, "done"]])];
const STOPS = new Set(["working", "done", "idle", "blocked"]);

test("a line of the journal or the news names the place its party is at, and says who rides on without whom", async () => {
  SCENES.journal = { agents: TURNS };
  const { view } = await stage("journal", "band", {}), base = clock.t, seen = new Set(), told = new Set();
  let lines = 0;
  for (let m = 1; m <= 200; m++) {
    const t = base + m * MIN;
    clock.t = t;
    host.agents = TURNS.map(({ changes, ...a }, i) => {
      const phase = Math.floor((m + i * 7) / 13) % 4, since = t - ((m + i * 7) % 13) * MIN;
      return { ...a, status: ["working", "done", "working", "idle"][phase], since, seq: m };
    });
    const road = step(view, t);
    for (const a of host.agents) for (const e of road.trips[a.address].log) {
      const key = `${a.address}:${e.at}:${e.text}`;
      if (seen.has(key)) continue;
      seen.add(key);
      if (e.at < base) continue;
      assert.ok(e.kind !== "pass" && e.kind !== "turn", e.text);
      const trip = road.trips[a.address], places = [stopAt(trip).near, innAt(trip)?.name].filter(Boolean);
      assert.ok(places.some((p) => e.text.includes(p)), `${e.text} | the party is near ${places}`);
      lines++;
    }
    for (const e of road.events) {
      const key = `${e.at}:${e.text}`;
      if (told.has(key)) continue;
      told.add(key);
      if (e.at >= base && STOPS.has(e.status)) assert.equal(e.place, stopAt(road.trips.j1).near, e.text);
    }
  }
  assert.ok(lines > 10, `${lines} lines`);
  assert.ok([...seen].some((k) => /in the wagon|into the wagon/.test(k)), "who stops while others work rides in the wagon");
});

test("lines written for another trip than the party's are deleted once, and trades and meetings stay", () => {
  const { wipe } = journey;
  const log = [{ at: 1, text: "Rested at the caravanserai in Herat", kind: "idle" }, { at: 2, text: "Passed Merv", kind: "pass" }, { at: 3, text: "Met Xuanzang near Balkh", kind: "famous" }, { at: 4, text: "Traded silk", kind: "trade" }];
  const old = { trips: { j1: { log } }, events: [{ at: 1, text: "worker rests", status: "idle" }, { at: 2, text: "Marco Polo sets out", status: "famous" }] };
  assert.equal(wipe(old), true);
  assert.deepEqual(old.trips.j1.log.map((e) => e.kind), ["famous", "trade"]);
  assert.deepEqual(old.events.map((e) => e.status), ["famous"]);
  old.trips.j1.log.push(log[0]);
  assert.equal(wipe(old), false, "only once");
  assert.equal(old.trips.j1.log.length, 3);
});
