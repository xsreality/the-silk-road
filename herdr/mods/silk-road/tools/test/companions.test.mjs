// Travellers of history keeping a party company: falling in, the greeting, kindness and keepsake, recognition, tales,
// parting, and what the Book of Roads keeps.
import { test } from "node:test";
import assert from "node:assert/strict";
import { empty } from "../../ledger.js";
import { found, tripOf } from "../../expedition.js";
import { visitsAt, FAMOUS } from "../../famous.js";
import { accompany, conversation, apart, WORDS, REACH, PART, LINE, GIFT_AT, KINDNESS_AT, FAREWELL } from "../../companions.js";
import { EDGES } from "../../scene.js";
import { rideAlong } from "../../ride.js";
import { walk } from "./scene.mjs";

const MIN = 60000, T0 = Date.UTC(2026, 11, 20, 6);
const who = (key) => FAMOUS.find((f) => f.key === key);
// A party set down on a traveller's road, `ahead` km in front of them.
function beside(v, ahead = 50) {
  const l = empty(T0, { pace: "express" }), e = found(l, "spA", T0);
  Object.assign(e, { path: [...v.route.path], start: 0, km: Math.min(v.route.km - 1, v.d * v.route.km + ahead), itinerary: null, legs: 1 });
  return { l, e };
}
const meet = (l, e, v, now) => accompany(l, e, tripOf(e), [v], now, v.route.path[0]);
const first = visitsAt(T0).find((v) => v.d > 0.2 && v.d < 0.7) ?? visitsAt(T0)[0];

test("roads are measured along themselves: on one road, or on two that meet, and never across country", () => {
  const e = EDGES.findIndex((x) => x.km > 100), f = EDGES.findIndex((x, i) => i !== e && (x.a === EDGES[e].b || x.b === EDGES[e].b));
  assert.equal(apart({ edge: e, off: 10 }, { edge: e, off: 60 }), 50);
  const end = EDGES[f].a === EDGES[e].b ? 5 : EDGES[f].km - 5;
  assert.ok(Math.abs(apart({ edge: e, off: EDGES[e].km - 10 }, { edge: f, off: end }) - 15) < 1e-6);
  const far = EDGES.findIndex((x) => ![x.a, x.b].some((n) => [EDGES[e].a, EDGES[e].b].includes(n)));
  assert.equal(apart({ edge: e, off: 0 }, { edge: far, off: 0 }), Infinity);
});

test("a traveller on the party's road falls in with it, and greets it with an introduction and their own words", () => {
  const { l, e } = beside(first);
  const news = meet(l, e, first, T0);
  assert.deepEqual(news.map((n) => n.kind), ["joined"]);
  assert.equal(e.companion.key, first.who.key);
  const lines = Array.from({ length: 4 }, (_, i) => conversation(l, e, first.who, T0 + i * LINE + 10, false)[0]);
  assert.equal(lines[0][1], WORDS[first.who.key].hello);
  assert.equal(lines[1][0], "party");
  if (WORDS[first.who.key].said) assert.deepEqual([lines[2][1], lines[2][2]], [`“${WORDS[first.who.key].said.text}”`, true]);
  assert.deepEqual(conversation(l, e, first.who, T0 + 3 * LINE), conversation(l, e, first.who, T0 + 3 * LINE), "every copy hears the same");
});

test("a kindness after the greeting, a keepsake on a long first ride, and a farewell that recalls the road together", () => {
  const { l, e } = beside(first);
  meet(l, e, first, T0);
  const kinds = [];
  for (let t = T0; t <= T0 + 9 * MIN; t += 10000) kinds.push(...meet(l, e, first, t).map((n) => n.kind));
  assert.deepEqual(kinds, ["kindness", "gift"]);
  assert.equal(conversation(l, e, first.who, T0 + KINDNESS_AT + 10)[0][1], WORDS[first.who.key].kindness.give);
  assert.equal(l.companions[first.who.key].gift.item.length > 3, true);
  e.km += 200;
  const before = JSON.stringify([e.path, e.start, e.km]), at = T0 + 10 * MIN;
  assert.deepEqual(meet(l, e, first, at - 1), [], "still within reach, still together");
  assert.equal(JSON.stringify([e.path, e.start, e.km]), before, "keeping company never moves the journey");
  e.km += PART;
  assert.ok(meet(l, e, first, at).some((n) => n.kind === "parted"));
  const bye = conversation(l, e, first.who, at + 100)[0][1];
  assert.match(bye, /km together from|shared a fire/);
  assert.deepEqual(conversation(l, e, first.who, at + FAREWELL + 1), []);
  const m = l.companions[first.who.key];
  assert.equal(m.meetings.length, 1);
  assert.ok(m.km > 0);
});

test("met again, they recognise the party and recall the kindness; from the third meeting, a tale", () => {
  const { l, e } = beside(first);
  l.companions = { [first.who.key]: { meetings: [{ at: T0 - 9e8, until: T0 - 8e8, place: "kucha", to: "aksu", km: 120, expedition: e.id }],
    km: 120, kindness: { at: T0 - 9e8, place: "kucha", expedition: e.id }, gift: null, heard: [] } };
  meet(l, e, first, T0);
  const again = conversation(l, e, first.who, T0 + 10)[0][1], recall = conversation(l, e, first.who, T0 + 2 * LINE + 10)[0][1];
  assert.equal(again, WORDS[first.who.key].again.replace("{place}", "Kucha"));
  assert.equal(recall, WORDS[first.who.key].kindness.recall.replace("{place}", "Kucha"));
  const kinds = [];
  for (let t = T0; t <= T0 + GIFT_AT + 20000; t += 5000) kinds.push(...meet(l, e, first, t).map((n) => n.kind));
  assert.deepEqual(kinds, ["gift"], "a second meeting brings the keepsake without a long ride");
  l.companions[first.who.key].meetings.push({ at: T0 - 7e8, until: T0 - 6e8, place: "aksu", to: "kashgar", km: 80, expedition: e.id });
  e.companion = null;
  e.parted = null;
  meet(l, e, first, T0 + 1);
  assert.match(conversation(l, e, first.who, T0 + 2 * LINE + 10)[0][1], /^Have I told you this\?/);
  assert.equal(l.companions[first.who.key].heard.length, 1);
});

test("far away, nobody falls in; within reach on the road, they do", () => {
  const { l, e } = beside(first, REACH + 200);
  assert.deepEqual(meet(l, e, first, T0), []);
  e.km -= 250;
  assert.equal(meet(l, e, first, T0)[0].kind, "joined");
});

test("a traveller keeps one party company at a time, however many are within reach", () => {
  const { l, e } = beside(first), b = found(l, "spB", T0);
  Object.assign(b, { path: [...e.path], start: e.start, km: e.km + 20, itinerary: null, legs: 1 });
  assert.equal(meet(l, e, first, T0)[0].kind, "joined");
  assert.deepEqual(meet(l, b, first, T0), [], "already riding with the other party");
  assert.ok(!b.companion);
  b.companion = { ...e.companion, since: T0 + 1000 };
  assert.equal(meet(l, b, first, T0 + 2000)[0].kind, "parted", "a party that took them second lets them go");
  assert.deepEqual(meet(l, e, first, T0 + 2000), [], "the first party keeps them");
});

test("every traveller has their own greeting, recognition, kindness, fireside talk and farewell, and sources for their words", () => {
  for (const f of FAMOUS) {
    const w = WORDS[f.key];
    assert.ok(w, f.key);
    assert.ok(w.hello && w.again.includes("{place}") && w.kindness.give && w.kindness.recall.includes("{place}") && w.farewell.includes("{together}"), f.key);
    assert.ok(w.road.length >= 2 && w.fire.length >= 2, f.key);
    if (w.said) assert.ok(w.said.source && ["history", "account", "legend"].includes(w.said.kind), f.key);
  }
  assert.ok(FAMOUS.filter((f) => WORDS[f.key].said).length >= 12);
});

test("in Ride Along the companion rides beside the party under a gold plate, and sits across the fire at camp", () => {
  const key = first.who.key, members = [{ address: "a", name: "ana", kind: "camel", role: "scout", status: "working", since: T0 - 600000 }];
  const draw = (stage, working, extra = {}) => rideAlong({ trip: { path: ["tus", "nishapur"], d: .5 }, agent: { address: "a", status: working ? "working" : "idle" },
    name: "ana", kind: "camel", season: "summer", sky: { hour: 12, dawn: 0, dusk: 0, night: 0, moon: 4, moonlight: 1 }, width: 1584, height: 390,
    elapsed: 2600, now: T0 + 60000, party: { name: "p", stage, members: members.map((m) => ({ ...m, role: working ? "scout" : "resting" })), working: working ? 1 : 0 },
    companion: { key, kind: first.who.kind, name: first.who.name, since: T0, parting: null }, ...extra });
  const texts = (tree) => [...walk(tree)].flatMap((el) => el.kids.filter((k) => typeof k === "string"));
  const srcs = (tree) => [...walk(tree)].filter((el) => el.kind === "image").map((el) => el.src ?? "");
  const riding = draw("moving", true), camp = draw("settled", false);
  assert.ok(texts(riding).includes(`★ ${first.who.name}`));
  assert.ok(texts(camp).includes(`★ ${first.who.name}`));
  assert.ok(srcs(riding).some((s) => s.includes(`famous-${key}-`) || /walk-(camel|horse)-lead|walk-monk/.test(s)));
  assert.ok(srcs(camp).some((s) => s.includes(`famous-${key}-sit-`) || /camp-sitter/.test(s)));
});
