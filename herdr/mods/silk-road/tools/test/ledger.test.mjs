// Saved journeys survive the new record: §4 of plans/the-long-journey.md.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { migrate, read, write, problems, crossedBy, KEY, SCHEMA } from "../../ledger.js";
import { spaceFor, tripOf } from "../../expedition.js";

const Storage = globalThis.__Storage, T = Date.UTC(2026, 11, 21, 9, 0);
const V2 = readFileSync(new URL("./fixtures/road-v2.json", import.meta.url), "utf8");
const road = () => JSON.parse(V2);

test("migration keeps every older trip where it was, and never changes the older record", () => {
  const store = new Storage({ road: V2 });
  const { ledger, note } = read(store, T);
  assert.equal(note, null);
  assert.deepEqual(problems(ledger), []);
  assert.equal(store.getItem("road"), V2, "the older record is left exactly as it was");
  const old = road();
  for (const [address, t] of Object.entries(old.trips)) {
    const kept = ledger.legacy[address];
    assert.deepEqual([kept.km, kept.lap, kept.start, kept.worked, kept.path.join(">"), kept.back],
      [t.km, t.lap, t.start, t.worked, t.path.join(">"), !!t.back], address);
  }
  assert.equal(ledger.settings.pace, "express", "an upgrade keeps the pace it had");
  assert.deepEqual(ledger.origin, { from: "road", record: 2, at: T, stamp: road().stamp });
});

test("discoveries come only from roads really ridden, with no invented dates", () => {
  const ledger = migrate(road(), T);
  const ridden = new Set();
  for (const [address, t] of Object.entries(road().trips)) for (const id of crossedBy(address, t).keys()) ridden.add(id);
  assert.deepEqual(new Set(Object.keys(ledger.discoveries)), ridden);
  for (const d of Object.values(ledger.discoveries)) assert.equal(d.first, null);
  const t = { home: "changan", lap: 0, start: 0, km: 500, path: ["changan", "tianshui", "lanzhou", "wuwei"] };
  assert.ok(!crossedBy("tx", t).has("changan"), "setting out from home is not a visit to it");
  assert.ok(crossedBy("tx", t).has("tianshui"));
});

test("an older caravan carries on as its space's expedition, at its place, at the old pace", () => {
  const ledger = migrate(road(), T), t = road().trips.t3;
  const s = spaceFor(ledger, { id: "spB", name: "billing" }, [{ address: "t3", status: "idle", since: T }], T);
  const trip = tripOf(ledger.expeditions[s.expedition]);
  assert.deepEqual([trip.km, trip.path.join(">"), trip.start, trip.d.toFixed(6)], [t.km, t.path.join(">"), t.start, t.d.toFixed(6)]);
});

test("migrating twice, or reloading, adds nothing twice", () => {
  const store = new Storage({ road: V2 });
  const first = read(store, T).ledger;
  assert.equal(write(store, first, T), "saved");
  const again = read(store, T + 1000).ledger;
  assert.deepEqual(again.discoveries, first.discoveries);
  assert.deepEqual(again.legacy, first.legacy);
  assert.equal(again.revision, first.revision);
  const third = migrate(road(), T);
  assert.deepEqual(Object.keys(third.discoveries), Object.keys(first.discoveries));
});

test("a trip that cannot be trusted is kept as it was, not carried over", () => {
  const bad = road();
  bad.trips.t5.km = "far";
  bad.trips.t6.path = ["changan", "atlantis"];
  const ledger = migrate(bad, T);
  assert.match(ledger.legacy.t5.invalid, /km/);
  assert.match(ledger.legacy.t6.invalid, /unknown places/);
  assert.ok(ledger.legacy.t5.raw.includes('"far"'));
  assert.deepEqual(problems(ledger), []);
});

test("a damaged save is kept aside and rebuilt from the road, with a message", () => {
  const store = new Storage({ road: V2, [KEY]: "{not json" });
  const { ledger, note } = read(store, T);
  assert.equal(store.getItem(`${KEY}.damaged`), "{not json");
  assert.match(note, /could not be read/);
  assert.ok(Object.keys(ledger.legacy).length > 0);
});

test("a save from a newer version is left alone and read only", () => {
  const newer = JSON.stringify({ schema: SCHEMA + 1, revision: 9 });
  const store = new Storage({ road: V2, [KEY]: newer });
  const { ledger, readOnly, note } = read(store, T);
  assert.equal(ledger, null);
  assert.ok(readOnly);
  assert.match(note, /newer version/);
  assert.equal(store.getItem(KEY), newer);
});

test("a failed write leaves the last good save, and a stale copy does not overwrite a newer one", () => {
  const store = new Storage({ road: V2 });
  const l = read(store, T).ledger;
  assert.equal(write(store, l, T), "saved");
  const good = store.getItem(KEY);
  store.fail = (key) => key === `${KEY}.next`;
  l.settings.pace = "pilgrimage";
  assert.equal(write(store, l, T + 1), "failed");
  assert.equal(store.getItem(KEY), good);
  store.fail = null;
  const stale = JSON.parse(good);
  store.setItem(`${KEY}.revision`, String(stale.revision + 5));
  assert.equal(write(store, stale, T + 2), "stale");
  assert.equal(store.getItem(KEY), good);
});
