// The time model of plans/the-long-journey.md §5 and the first chapter of §6.
import { test } from "node:test";
import assert from "node:assert/strict";
import { empty } from "../../ledger.js";
import { found, step, setPace, spaceFor, tripOf } from "../../expedition.js";
import { KM_PER_HOUR } from "../../scene.js";

const MIN = 60000, HOUR = 60 * MIN, T0 = Date.UTC(2026, 11, 21, 9, 0);
const member = (address, status, since) => ({ address, space: "spA", status, since });

function fresh(pace = "express") {
  const l = empty(T0, { pace });
  const e = found(l, "spA", T0);
  return { l, e };
}

// Steps an expedition through [minute, [[address, status, sinceMinute]...]] observations.
function live(l, e, looks) {
  const events = [];
  for (const [m, members] of looks) step(l, e, members.map(([a, s, since]) => member(a, s, T0 + since * MIN)), T0 + m * MIN, events);
  return events;
}

test("an hour at Express, then an hour at Expedition pace, rides 11,568.0475 km", () => {
  const { l, e } = fresh();
  live(l, e, [[0, [["a", "working", 0]]], [60, [["a", "working", 0]]]]);
  setPace(l, "expedition", T0 + 60 * MIN);
  live(l, e, [[120, [["a", "working", 0]]]]);
  assert.equal(e.km.toFixed(4), "11568.0475");
  assert.equal(e.worked, 2 * HOUR);
});

test("a change of pace with no time gone adds nothing", () => {
  const { l, e } = fresh();
  live(l, e, [[0, [["a", "working", 0]]], [30, [["a", "working", 0]]]]);
  const km = e.km;
  setPace(l, "pilgrimage", T0 + 30 * MIN);
  setPace(l, "express", T0 + 30 * MIN);
  live(l, e, [[30, [["a", "working", 0]]]]);
  assert.equal(e.km, km);
});

test("two agents working minutes 0-10 and 5-15 give the expedition 15 minutes", () => {
  const { l, e } = fresh();
  live(l, e, [
    [0, [["a", "working", 0]]], [5, [["a", "working", 0], ["b", "working", 5]]], [10, [["a", "done", 10], ["b", "working", 5]]],
    [15, [["a", "done", 10], ["b", "done", 15]]], [16, [["a", "idle", 16], ["b", "done", 15]]],
  ]);
  assert.equal(e.worked, 15 * MIN);
  assert.equal(e.km.toFixed(4), ((KM_PER_HOUR * 15) / 60).toFixed(4));
});

test("a gap between one agent stopping and the next starting is not counted, however late it is seen", () => {
  const { l, e } = fresh();
  live(l, e, [[0, [["a", "working", 0]]], [13, [["a", "done", 10], ["b", "working", 12]]], [20, [["a", "done", 10], ["b", "done", 20]]]]);
  assert.equal(e.worked, 18 * MIN);
});

test("a weekend away adds nothing", () => {
  const { l, e } = fresh();
  live(l, e, [[0, [["a", "working", 0]]], [60, [["a", "done", 60]]]]);
  const km = e.km;
  live(l, e, [[60 * 24 * 2.5, [["a", "idle", 61]]], [60 * 24 * 2.5 + 1, []]]);
  assert.equal(e.km, km);
});

test("work nobody saw is not counted after a restart; work the host vouches for is", () => {
  const { l, e } = fresh();
  live(l, e, [[0, [["a", "working", 0]]], [10, [["a", "working", 0]]]]);
  const saved = JSON.parse(JSON.stringify(l)), back = saved.expeditions[e.id];
  // The app was closed at minute 10. At 70 the agent is working again, but since minute 65: 10 to 65 is unknown.
  live(saved, back, [[70, [["a", "working", 65]]]]);
  assert.equal(back.worked, 15 * MIN);
  // The same agent still reporting the same start has worked all along.
  const kept = JSON.parse(JSON.stringify(l)), on = kept.expeditions[e.id];
  live(kept, on, [[70, [["a", "working", 0]]]]);
  assert.equal(on.worked, 70 * MIN);
});

test("the same observations at different paces of looking give the same road", () => {
  const run = (every) => {
    const { l, e } = fresh();
    const looks = [];
    for (let m = 0; m <= 300; m += every) looks.push([m, [["a", m < 200 ? "working" : "done", m < 200 ? 0 : 200]]]);
    looks.push([300, [["a", "done", 200]]]);
    const events = live(l, e, looks);
    return { km: e.km.toFixed(6), places: events.filter((x) => x.kind !== "fork").map((x) => `${x.kind}:${x.place}@${x.at}`) };
  };
  const fast = run(0.25), slow = run(7), odd = run(13);
  assert.deepEqual(slow, fast);
  assert.deepEqual(odd, fast);
  assert.ok(fast.places.length > 20);
});

test("the Jade Road: a stamp, white jade and one letter at Khotan, and the default road when no word comes", () => {
  const { l, e } = fresh();
  const events = live(l, e, [[0, [["a", "working", 0]]], [600, [["a", "working", 0]]]]);
  const at = (place) => events.filter((x) => x.kind === "arrival" && x.place === place);
  assert.equal(at("khotan").length, 1);
  assert.equal(Object.keys(l.cargo).length, 1);
  assert.equal(Object.values(l.letters).length, 1);
  const fork = events.find((x) => x.kind === "fork");
  assert.deepEqual([fork.choice, fork.defaulted], ["jade-gate", true]);
  assert.equal(at("yumen").length, 1, "the chapter ends at the Jade Gate");
  assert.equal(e.chapters.length, 1);
  assert.equal(l.journal.filter((j) => j.kind === "stamp").length, 2);
  // Passing Xining on the way to Khotan (from Chang'an) did not end the chapter early.
  assert.equal(at("xining").length, 0);
});

test("a choice made in the letter applies at the fork, and only from there on", () => {
  const { l, e } = fresh();
  const events = [];
  for (let m = 0; m <= 600; m += 5) {
    step(l, e, [member("a", "working", T0)], T0 + m * MIN, events);
    const letter = Object.values(l.letters)[0];
    if (letter && !letter.choice) letter.choice = "qinghai";
  }
  const fork = events.find((x) => x.kind === "fork");
  assert.deepEqual([fork.choice, fork.defaulted], ["qinghai", false]);
  assert.ok(events.some((x) => x.kind === "arrival" && x.place === "xining"));
  assert.ok(!events.some((x) => x.kind === "arrival" && x.place === "yumen"));
});

test("arriving again, or reloading, adds no second letter, stamp or cargo", () => {
  const { l, e } = fresh();
  live(l, e, [[0, [["a", "working", 0]]], [400, [["a", "working", 0]]]]);
  const copy = JSON.parse(JSON.stringify(l)), again = copy.expeditions[e.id];
  const counts = (x) => [Object.keys(x.letters).length, Object.keys(x.cargo).length, x.journal.filter((j) => j.kind === "stamp").length];
  const before = counts(copy);
  // Rewind the copy a little and ride the same stretch again.
  again.km -= 50;
  again.start = Math.min(again.start, again.km);
  live(copy, again, [[401, [["a", "working", 0]]], [402, [["a", "working", 0]]]]);
  assert.deepEqual(counts(copy), before);
});

test("a space with older caravans carries on the furthest; the others are kept to choose from", () => {
  const l = empty(T0, { pace: "express" });
  l.legacy = {
    t1: { address: "t1", home: "changan", worked: 1000, km: 100, lap: 0, start: 0, path: ["changan", "tianshui", "lanzhou"], attached: null },
    t2: { address: "t2", home: "changan", worked: 9000, km: 300, lap: 0, start: 0, path: ["changan", "tianshui", "lanzhou"], attached: null },
  };
  const s = spaceFor(l, { id: "spA", name: "atlas" }, [member("t1", "idle", T0), member("t2", "idle", T0)], T0);
  assert.equal(l.expeditions[s.expedition].legacy, "t2");
  assert.equal(s.archived.length, 1);
  assert.equal(tripOf(l.expeditions[s.expedition]).km, 300);
});

test("an older caravan that never left home does not hold its space back from the Jade Road", () => {
  const l = empty(T0, { pace: "express" });
  l.legacy = { t1: { address: "t1", home: "changan", worked: 0, km: 0, lap: 0, start: 0, path: ["changan", "tianshui"], attached: null } };
  const s = spaceFor(l, { id: "spA", name: "atlas" }, [member("t1", "idle", T0)], T0);
  assert.equal(l.expeditions[s.expedition].itinerary?.id, "jade");
  assert.equal(l.expeditions[s.expedition].legacy, null);
});
