import { test } from "node:test";
import assert from "node:assert/strict";
import { host } from "herdr";
import { step } from "../../world.js";
import { empty, rateOf } from "../../ledger.js";
import { found, step as advance, haltOf, tripOf } from "../../expedition.js";
import { stageOf } from "../../party.js";

const start = Date.UTC(2026, 11, 20, 12);
const minute = 60000, second = 1000;
const member = (address, status, since, space = "camp") => ({ address, space, status, since: start + since * minute });

test("a member that stops rides on with its party instead of staying behind", () => {
  const keeper = {};
  const observe = (m, status, since) => {
    host.agents = [member("leader", "working", 0), member("other", status, since)];
    return step(keeper, start + m * minute).trips;
  };
  observe(0, "working", 0);
  const stopped = observe(5, "done", 5).other.km;
  const later = observe(10, "done", 5);
  assert.ok(later.other.km > stopped, "the resting member travels in the wagon");
  assert.equal(later.other.km, later.leader.km);
  assert.deepEqual(later.other.path, later.leader.path);
});

test("a handoff from one agent to the next rides straight on: no halt between them and no gap counted", () => {
  const l = empty(start, { pace: "caravan" }), e = found(l, "camp", start);
  advance(l, e, [member("a", "working", 0), member("b", "idle", 0)], start);
  advance(l, e, [member("a", "done", 10), member("b", "working", 10)], start + 10 * minute);
  assert.equal(haltOf(e), null, "still moving");
  advance(l, e, [member("a", "done", 10), member("b", "working", 10)], start + 20 * minute);
  assert.equal(e.worked, 20 * minute);
  assert.ok(Math.abs(e.km - 20 * minute * rateOf("caravan")) < 1e-9);
});

test("the last worker stopping halts the party at that moment, however late it is seen, and the camp goes up by stages", () => {
  const l = empty(start, { pace: "caravan" }), e = found(l, "camp", start);
  advance(l, e, [member("a", "working", 0)], start);
  advance(l, e, [member("a", "done", 7)], start + 12 * minute);
  assert.equal(haltOf(e), start + 7 * minute);
  assert.equal(e.worked, 7 * minute, "nothing is ridden after the stop");
  const at = (m, s = 0) => stageOf(haltOf(e), start + m * minute + s * second);
  assert.deepEqual([at(7), at(7, 29), at(7, 30), at(11, 59), at(12), at(66, 59), at(67)],
    ["halted", "halted", "fire", "fire", "tents", "tents", "settled"]);
});

test("work resumes promptly: the first agent to start again sets the halted party moving", () => {
  const l = empty(start, { pace: "caravan" }), e = found(l, "camp", start);
  advance(l, e, [member("a", "working", 0), member("b", "idle", 0)], start);
  advance(l, e, [member("a", "done", 5), member("b", "idle", 0)], start + 6 * minute);
  const km = e.km;
  advance(l, e, [member("a", "done", 5), member("b", "working", 90)], start + 90 * minute + 2 * second);
  assert.equal(haltOf(e), null);
  assert.equal(e.runFrom, start + 90 * minute);
  assert.ok(e.km > km);
  assert.equal(e.worked, 5 * minute + 2 * second, "the halt itself adds nothing");
});

test("an older save that kept members at camps of their own brings them back to the party", () => {
  const keeper = {}, other = "camp-old";
  host.agents = [member("lead", "working", 0, other), member("left", "idle", 0, other)];
  const first = step(keeper, start).book.ledger;
  const e = first.expeditions[first.spaces[other].expedition];
  e.camps = { left: { ...tripOf(e), km: 0 } };
  const road = step(keeper, start + 5 * minute);
  assert.equal(e.camps, undefined);
  assert.equal(road.trips.left.km, road.trips.lead.km);
});
