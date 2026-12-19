import { test } from "node:test";
import assert from "node:assert/strict";
import { host } from "herdr";
import { step } from "../../world.js";
import { rateOf } from "../../ledger.js";

const start = Date.UTC(2026, 11, 20, 12);
const minute = 60000;
const member = (address, status, since) => ({ address, space: "camp", status, since: start + since * minute });

test("a camp stays where its agent stopped while a second agent in the same space rides on", () => {
  const keeper = {};
  const observe = (m, status, since) => {
    host.agents = [member("leader", "working", 0), member("other", status, since)];
    return step(keeper, start + m * minute).trips;
  };
  observe(0, "working", 0);
  const stopped = observe(5, "done", 5).other.km;
  const later = observe(10, "done", 5);
  assert.ok(later.leader.km > stopped);
  assert.equal(later.other.km, stopped, "the camp must not travel");
});

test("late observations pin distinct stops, and resumed work rejoins the company", () => {
  const keeper = {};
  const observe = (m, ...members) => {
    host.agents = members.map(a => ({...a, space:"staggered"}));
    return step(keeper, start + m * minute);
  };
  const leader = member("leader","working",20);
  observe(20, leader, member("a","working",20), member("b","working",20));
  const later = observe(35, leader, member("a","idle",27), member("b","blocked",23));
  const km = rateOf("caravan") * minute;
  assert.ok(Math.abs(later.trips.b.km - 3*km) < 1e-6);
  assert.ok(Math.abs(later.trips.a.km - 7*km) < 1e-6);
  assert.ok(Math.abs(later.trips.leader.km - 15*km) < 1e-6);
  const resumed = observe(40, leader, member("a","working",39), member("b","idle",38));
  assert.equal(resumed.trips.a.km,resumed.trips.leader.km);
  assert.equal(resumed.trips.b.km,later.trips.b.km);
  const e = resumed.book.ledger.expeditions[resumed.book.ledger.spaces.staggered.expedition];
  assert.deepEqual(Object.keys(e.camps),["b"]);
  const saved = JSON.parse(JSON.stringify(e.camps.b));
  const beyond = observe(600,leader,member("b","idle",38));
  assert.deepEqual(beyond.trips.b.path,saved.path);
  assert.equal(beyond.trips.b.d,saved.d);
  assert.notDeepEqual(beyond.trips.leader.path,saved.path);
});

test("a saved camp survives an empty host observation on restart", async () => {
  const { empty } = await import("../../ledger.js");
  const { found, step: advance } = await import("../../expedition.js");
  const ledger = empty(start), e = found(ledger,"camp",start);
  const a = member("a","working",0), b = member("b","idle",0);
  advance(ledger,e,[a,b],start);
  advance(ledger,e,[a,b],start + 8*minute);
  const restored = JSON.parse(JSON.stringify(e));
  advance(ledger,restored,[],start + 12*minute);
  advance(ledger,restored,[b],start + 13*minute);
  assert.equal(restored.camps.b.km,0);
  assert.ok(restored.km > 0);
});
