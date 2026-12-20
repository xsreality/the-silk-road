// The travellers of history: overlapping journeys on the wall clock, stops, rumours, and each departure told once.
import { test } from "node:test";
import assert from "node:assert/strict";
import { visitsAt, visitAt, nextOut, rumourAt, FAMOUS } from "../../famous.js";
import { PLACE } from "../../routes.js";

const MIN = 60000, HOUR = 60 * MIN, T0 = Date.UTC(2026, 11, 20, 0);
const week = Array.from({ length: 7 * 24 * 12 }, (_, i) => T0 + i * 5 * MIN);
const journeys = new Map();
for (const t of week) for (const v of visitsAt(t)) journeys.set(v.slot, v);

test("two to four travellers are usually on the road, never none, and the same at every look", () => {
  const counts = week.map((t) => visitsAt(t).length);
  assert.ok(counts.every((n) => n >= 1 && n <= 6), String(Math.max(...counts)));
  assert.ok(counts.filter((n) => n >= 2 && n <= 4).length / counts.length > 0.9);
  assert.deepEqual(visitsAt(T0 + 7777777).map((v) => [v.slot, v.d]), visitsAt(T0 + 7777777).map((v) => [v.slot, v.d]));
});

test("each journey takes two to six hours, and they set out one to two hours apart", () => {
  const all = [...journeys.values()].sort((a, b) => a.start - b.start);
  for (const v of all) assert.ok(v.end - v.start >= 2 * HOUR - 1 && v.end - v.start <= 6 * HOUR + 1, `${v.who.key} ${(v.end - v.start) / HOUR}`);
  for (let i = 1; i < all.length; i++) {
    const gap = all[i].start - all[i - 1].start;
    assert.ok(gap >= 60 * MIN && gap <= 120 * MIN, String(gap / MIN));
  }
  assert.equal(new Set(all.map((v) => v.who.key)).size, FAMOUS.length, "everyone rides in a week");
});

test("nobody is on the road twice at once", () => {
  for (const t of week) {
    const keys = visitsAt(t).map((v) => v.who.key);
    assert.equal(new Set(keys).size, keys.length);
  }
});

test("they stop for five to twenty minutes at places on their way, and linger where they would", () => {
  const stops = [...journeys.values()].flatMap((v) => v.parts.filter((p) => p.stop).map((p) => ({ who: v.who.key, ...p.stop, route: v.route })));
  assert.ok(stops.length > 50);
  for (const s of stops) {
    assert.ok(s.ms >= 5 * MIN && s.ms <= 20 * MIN, String(s.ms / MIN));
    assert.ok(s.route.path.includes(s.id));
  }
  const marco = stops.filter((s) => s.who === "marcopolo" && s.long);
  assert.ok(marco.length && marco.every((s) => PLACE[s.id].kind === "city" || ["ayas", "acre", "erzurum", "jiuquan", "zhangye", "kerman", "hormuz", "yazd"].includes(s.id)));
});

test("a journey moves only forward, holds still at a stop, and passes each point once", () => {
  const v0 = [...journeys.values()].find((v) => v.parts.some((p) => p.stop));
  let last = -1;
  for (let t = v0.start; t < v0.end; t += 2 * MIN) {
    const v = visitAt(t, v0.who.key);
    assert.ok(v.d >= last - 1e-9);
    if (v.stop) assert.equal(v.near, v.stop.name);
    last = v.d;
  }
  const v = visitAt(v0.start + 1000, v0.who.key);
  assert.ok(Math.abs(v.timeAt(0.5) - visitAt(v.timeAt(0.5) + 1, v.who.key).timeAt(0.5)) < 2);
});

test("each time a traveller sets out, they ride on from where their last journey ended", () => {
  const xuanzang = [...journeys.values()].filter((v) => v.who.key === "xuanzang").sort((a, b) => a.start - b.start);
  assert.ok(xuanzang.length >= 2);
  for (let i = 1; i < xuanzang.length; i++) {
    if (xuanzang[i].leg === 0) continue;
    assert.equal(xuanzang[i].route.path[0], xuanzang[i - 1].route.path.at(-1));
  }
});

test("instead of a countdown, the road has rumours: where they are, who sets out next, and who is coming your way", () => {
  const lines = week.slice(0, 400).map((t) => rumourAt(t)?.text).filter(Boolean);
  assert.ok(lines.length > 300);
  assert.ok(lines.every((x) => !/\d+ ?m(in)?\b/.test(x)), "no minutes counted down");
  assert.ok(lines.some((x) => / at .* says /.test(x)));
  const v = visitsAt(T0)[0], ahead = v.route.stops.filter((s) => s.d > v.d + 0.05).map((s) => s.id);
  const hints = Array.from({ length: 8 }, (_, i) => rumourAt(T0 + i * 30000, { ahead })?.text);
  assert.ok(hints.some((x) => x?.includes("coming your way")), hints.join("\n"));
  assert.ok(nextOut(T0).every((p) => p.start > T0));
});

test("each departure goes into the chronicle once, whichever copy hears of it first, and never again after a reload", async () => {
  const { herald } = await import("../../famous.js");
  const a = {}, b = {}, told = [];
  for (let t = T0; t < T0 + 12 * HOUR; t += 7 * MIN) for (const keeper of [a, b]) told.push(...herald(keeper, t).map((v) => v.slot));
  assert.equal(new Set(told).size, told.length);
  assert.ok(told.length >= 6);
  assert.deepEqual(herald({}, T0 + 12 * HOUR - 7 * MIN), []);
});
