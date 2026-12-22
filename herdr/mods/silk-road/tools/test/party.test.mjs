// Expedition parties: everyone in a space travels together, scouts ahead, the rest in the wagon, a camp at each halt.
import { test } from "node:test";
import assert from "node:assert/strict";
import { stage, walk, observe } from "./scene.mjs";
import { partyOf, tierOf, roleOf, SHIFT } from "../../party.js";
import { rideAlong, lands, drying, FRAME, CAMP_FRAME } from "../../ride.js";
import { routeFor } from "../../journey.js";
import { EDGES } from "../../scene.js";
import { empty } from "../../ledger.js";
import { found, step as advance } from "../../expedition.js";

const clock = globalThis.__clock, MIN = 60000;
const texts = (tree) => [...walk(tree)].flatMap((el) => el.kids.filter((k) => typeof k === "string"));
const sources = (tree) => [...walk(tree)].filter((el) => el.kind === "image").map((el) => el.src);

test("the party drawn on the map grows with how many work: one, two or three, four to six, seven or more", () => {
  assert.deepEqual([0, 1, 2, 3, 4, 6, 7, 40].map(tierOf), [0, 1, 2, 2, 3, 3, 4, 4]);
});

test("each member has one part: working rides ahead, waiting or failed carries a pennant, the rest are in the wagon", () => {
  const a = (address, status) => ({ address, status, since: 0 });
  const errors = new Set(["e"]);
  assert.deepEqual(["working", "blocked", "done", "idle"].map((s) => roleOf(a("x", s), errors)), ["scout", "waiting", "resting", "resting"]);
  assert.equal(roleOf(a("e", "idle"), errors), "error");
  assert.equal(roleOf(a("e", "blocked"), errors), "error");
  const p = partyOf([a("w", "working"), a("e", "idle"), a("b", "blocked"), a("d", "done")], { halt: null, now: 0, errors });
  assert.deepEqual([p.working, p.resting.length, p.attention.map((m) => m.address), p.stage], [1, 1, ["e", "b"], "moving"]);
  assert.equal(partyOf([a("d", "done")], { halt: -45000, now: 0 }).stage, "fire");
});

test("however many work together, the expedition rides at one pace", () => {
  const ride = (n) => {
    const l = empty(0, { pace: "caravan" }), e = found(l, "s", 0);
    const team = (t) => Array.from({ length: n }, (_, i) => ({ address: `a${i}`, space: "s", status: "working", since: 0 }));
    advance(l, e, team(0), 0);
    advance(l, e, team(60), 60 * MIN);
    return e.km;
  };
  assert.equal(ride(9), ride(1));
});

test("a large party is one capped formation on the map; its members stand at its place unseen, and its sidebar counts them", async () => {
  const { view } = await stage("crowd", "band");
  const placed = [...view.at.entries()].filter(([address]) => address.startsWith("t"));
  const lead = placed.filter(([, pos]) => pos.party);
  assert.equal(lead.length, 1, "one formation for the space");
  const [address, pos] = lead[0];
  assert.equal(address, "t1", "the first to start work leads");
  const units = pos.units.map((u) => u.sprite);
  assert.equal(units.filter((u) => /^(camel|horse|monk)$/.test(u)).length, 4, "seven or more working show four riders");
  assert.equal(units.filter((u) => u === "wagon").length, 1);
  assert.equal(pos.units.find((u) => u.sprite === "wagon").flag, "error", "a failure is told apart from a wait");
  assert.ok(placed.filter(([a]) => a !== "t1").every(([, q]) => q.hidden && q.x === pos.x && q.y === pos.y));
  const sidebar = texts(view.caravanserai([...view.parties.get("spA").members], new Map(), clock.t, () => []));
  for (const word of ["2 need you", "2 resting in the wagon"]) assert.ok(sidebar.includes(word), word);
  assert.equal(sidebar.filter((t) => t === "riding ahead").length, 9, "each rider says so");
  assert.ok(sidebar.includes("has failed"), "a failure is told apart from a wait");
});

test("at the very start of the road the pennant rides with the lead when there is no room behind for the wagon", async () => {
  const { view } = await stage("start", "band");
  assert.equal(view.book.ledger.expeditions[view.book.ledger.spaces.spD.expedition].km, 0, "a new expedition, at home");
  const pos = view.at.get("t1");
  assert.ok(pos.party);
  assert.equal(pos.units.filter((u) => u.sprite === "wagon").length, 0);
  assert.equal(pos.units[0].flag, "wait");
});

test("the Classic style keeps a caravan for each agent", async () => {
  const { view } = await stage("five", "band");
  view.book.ledger.settings.style = "classic";
  view.render();
  assert.equal(view.parties, null);
  assert.ok(["t1", "t2"].every((a) => !view.at.get(a).hidden && !view.at.get(a).party));
  view.book.ledger.settings.style = "expedition";
});

test("Ride Along keeps the pace of the party, not of the member followed", async () => {
  const { view } = await stage("five", "dialog");
  // In the first space t1 works and t2 waits for you.
  view.selected = "t2";
  view.cinema = true;
  view.render();
  assert.equal(view.paceNow("work", clock.t), FRAME, "t2 waits, but its party rides on");
  view.book.ledger.settings.style = "classic";
  view.render();
  assert.equal(view.paceNow("work", clock.t), CAMP_FRAME, "alone, a waiting caravan camps, and its camp moves more slowly");
  view.book.ledger.settings.style = "expedition";
  view.cinema = false;
});

// Ride Along, drawn straight from a party.
const NOW = Date.UTC(2026, 11, 21, 12);
const scene = (members, stage = "moving", extra = {}) => {
  const party = { name: "atlas", stage, working: members.filter((m) => m.role === "scout").length,
    members: members.map(([address, role, ago = 600000]) => ({ address, name: address, kind: "camel", role, since: NOW - ago,
      status: { scout: "working", resting: "idle", waiting: "blocked", error: "idle" }[role] })) };
  party.working = party.members.filter((m) => m.role === "scout").length;
  return rideAlong({ trip: { path: ["tus", "nishapur"], d: 0.5 }, agent: { address: members[0][0], status: party.members[0].status },
    name: members[0][0], kind: "camel", season: "summer", sky: { hour: 12, dawn: 0, dusk: 0, night: 0 }, width: 1584, height: 390,
    elapsed: 2600, now: NOW, party, ...extra });
};
const riderLefts = (tree) => [...walk(tree)].filter((el) => /walk-camel-rider(-v\d)?-\d+\.png$/.test(el.src ?? "")).map((el) => el.style.left);

test("Ride Along shows every member: named scouts ahead, the wagon with those resting, a pennant for each that needs you", () => {
  const tree = scene([["ana", "scout"], ["bo", "scout"], ["cy", "scout"], ["di", "resting"], ["ed", "resting"], ["fa", "waiting"], ["gu", "error"]]);
  const src = sources(tree), words = texts(tree);
  assert.equal(riderLefts(tree).length, 3);
  assert.ok(src.some((s) => /walk-wagon-\d+\.png$/.test(s)) && src.some((s) => /walk-camel-pack-\d+\.png$/.test(s)), "the wagon and its animal");
  assert.ok(src.some((s) => /signal-wait/.test(s)) && src.some((s) => /signal-error/.test(s)));
  for (const word of ["ana", "bo", "cy", "fa", "gu", "2 resting"]) assert.ok(words.includes(word), word);
  assert.ok(words.some((w) => /atlas .*3 riding .*2 resting .*2 need you/.test(w)));
  assert.ok(!src.some((s) => /camp-/.test(s)), "no camp while it moves");
});

test("a member who starts work comes up from the rear, and one who stops falls back to the wagon", () => {
  const settled = riderLefts(scene([["ana", "scout"], ["bo", "scout"]]));
  const joining = riderLefts(scene([["ana", "scout"], ["bo", "scout", 1000]]));
  assert.ok(joining[0] < settled[0] - 50, "the newcomer is still behind its place");
  assert.deepEqual(riderLefts(scene([["ana", "scout"], ["bo", "scout", 1000]], "moving", { still: true })), settled, "a still view shows where it ends up");
  assert.equal(riderLefts(scene([["ana", "scout"], ["bo", "resting", SHIFT / 2]])).length, 2, "one stopping still rides, dropping back");
  assert.equal(riderLefts(scene([["ana", "scout"], ["bo", "resting", SHIFT + 1]])).length, 1, "then it is in the wagon");
});

test("seven or more scouts: eight are drawn and the rest are counted", () => {
  const tree = scene(Array.from({ length: 12 }, (_, i) => [`s${i}`, "scout"]));
  assert.equal(riderLefts(tree).length, 8);
  assert.ok(texts(tree).includes("+4 more"));
});

test("at a halt everyone dismounts at once; the fire comes after half a minute, the tents after five, and a settled camp after an hour", () => {
  const camp = (stage) => sources(scene([["ana", "resting"], ["bo", "resting"], ["cy", "waiting"]], stage));
  const has = (src, re) => src.some((s) => re.test(s));
  const halted = camp("halted"), fire = camp("fire"), tents = camp("tents"), settled = camp("settled");
  assert.ok(!has(halted, /camp-fire/) && has(halted, /walk-camel-pack-still/) && has(halted, /walk-guide-still/), "standing by the animals");
  assert.ok(has(halted, /walk-wagon-still/) && !has(halted, /walk-camel-rider/), "the wagon stopped, nobody riding");
  assert.ok(has(fire, /camp-fire/) && has(fire, /camp-sitter/) && !has(fire, /camp-(tent|yurt)/));
  assert.ok(has(tents, /camp-(tent|yurt)/) && has(tents, /camp-camel/) && !has(tents, /camp-lantern/));
  assert.ok(has(settled, /camp-lantern/) && has(settled, /camp-pot/));
  for (const src of [halted, fire, tents, settled]) assert.ok(has(src, /signal-wait/), "the one that needs you keeps its pennant");
});

// At sea, on the real crossing of the Black Sea: land to 147 km, sea to 1143 km, then land again.
const ROUTE = ["nicaea", "constantinople", "trebizond", "erzurum"];
const seaAt = (path, d) => {
  const r = routeFor({ path }), km = d * r.km, g = r.segs.find((s) => km < s.k1) ?? r.segs.at(-1);
  return !!EDGES[g.edge].sea;
};
// Puts a space's expedition at a km of ROUTE, and renders the map there.
const sail = (view, space, km) => {
  const l = view.book.ledger, e = l.expeditions[l.spaces[space].expedition];
  Object.assign(e, { path: [...ROUTE], start: 0, km, itinerary: null, next: null });
  clock.t += 1000;
  view.render();
  return e;
};

test("at sea a party is one ship: sails set while anyone works, furled at anchor, the pennant aboard; no wagon, camp or fire", async () => {
  const { view } = await stage("five", "band");
  sail(view, "spA", 600);
  sail(view, "spB", 600);
  const moving = view.at.get("t1"), anchored = [...view.at.values()].find((p) => p.party?.space === "spB");
  assert.ok(view.parties.get("spA").sea);
  assert.deepEqual(moving.units.map((u) => [u.sprite, !!u.moving, u.flag ?? null]), [["felucca", true, "wait"]]);
  assert.deepEqual(anchored.units.map((u) => [u.sprite, !!u.moving]), [["felucca-furled", false]]);
  assert.equal(anchored.camp, false);
  assert.ok(!view.at.fires.some((f) => Math.hypot(f.x - anchored.x, f.y - anchored.y) < 60), "no camp fire on the water");
  const sidebar = texts(view.caravanserai([...view.parties.get("spA").members], new Map(), clock.t, () => []));
  assert.ok(sidebar.includes("crewing the ship") && !sidebar.some((t) => t.includes("wagon")));
});

test("near a shore, on the map, nobody trails on the water: going aboard or coming ashore", async () => {
  const { view } = await stage("five", "band");
  for (const km of [140, 150, 1140, 1150, 1170]) {
    sail(view, "spA", km);
    const pos = view.at.get("t1"), at = km / routeFor({ path: ROUTE }).km;
    if (seaAt(ROUTE, at)) assert.deepEqual(pos.units.map((u) => u.sprite), ["felucca"], `${km} km`);
    else {
      assert.ok(pos.units.every((u) => !seaAt(ROUTE, u.d)), `${km} km: every unit ashore`);
      assert.ok(pos.units.some((u) => u.flag === "wait"), `${km} km: the pennant is kept`);
    }
  }
});

test("Ride Along at sea: the crew on deck, the passengers aft, pennants at the bow, and at anchor the sail furled", () => {
  const voyage = (stage, members) => scene(members, stage, { trip: { path: ROUTE, d: 600 / routeFor({ path: ROUTE }).km } });
  const sailing = voyage("moving", [["ana", "scout"], ["bo", "scout"], ["di", "resting"], ["fa", "waiting"]]);
  const src = sources(sailing), words = texts(sailing);
  assert.ok(src.some((s) => /ship-sail/.test(s)) && !src.some((s) => /walk-(wagon|camel)|camp-(fire|tent|yurt)/.test(s)));
  assert.equal(src.filter((s) => /walk-guide-(\d+|still)\.png$/.test(s)).length, 3, "two crew and one at the bow");
  assert.ok(src.some((s) => /camp-sitter/.test(s)) && src.some((s) => /signal-wait/.test(s)));
  assert.ok(["ana", "bo", "fa"].every((w) => words.includes(w)) && words.some((w) => /Under sail .*2 sailing/.test(w)));
  const anchored = voyage("settled", [["di", "resting"], ["fa", "error"]]);
  const at = sources(anchored);
  assert.ok(at.some((s) => /ship-anchored/.test(s)) && at.some((s) => /signal-error/.test(s)));
  assert.ok(!at.some((s) => /camp-(fire|tent|yurt|lantern)|walk-wagon/.test(s)), "no land camp at sea");
  assert.ok(texts(anchored).some((w) => /At anchor/.test(w)));
});

test("Ride Along near a shore keeps the party on land: riders stop short of the sea ahead, the wagon waits clear of it behind", () => {
  const W = 1584, H = 390, scale = H / 180, span = W / scale, perKm = span * 0.017 + 2;
  // The party rides a little forward and back in the view.
  const lead = (km) => span * 0.46 + 20 * Math.sin(km * perKm / 1500 * 2 * Math.PI);
  const shore = (km) => drying(lands({ path: ROUTE, d: km / routeFor({ path: ROUTE }).km }, "summer")).filter((p) => p.land.biome === "sea" && !p.step);
  const party = [["ana", "scout"], ["bo", "scout"], ["cy", "scout"], ["di", "resting"], ["fa", "waiting"]];
  const boxes = (tree, re) => [...walk(tree)].filter((el) => re.test(el.src ?? "")).map((el) => [el.style.left, el.style.left + el.style.w]);
  const before = scene(party, "moving", { trip: { path: ROUTE, d: 140 / routeFor({ path: ROUTE }).km } });
  const water = (lead(140) + shore(140).find((p) => p.from > 0).from * perKm) * scale;
  assert.ok(boxes(before, /walk-camel-rider/).every(([, right]) => right < water), "no rider out on the water");
  const after = scene(party, "moving", { trip: { path: ROUTE, d: 1150 / routeFor({ path: ROUTE }).km } });
  const coast = (lead(1150) + shore(1150).filter((p) => p.to <= 0).at(-1).to * perKm) * scale;
  assert.ok(boxes(after, /walk-(wagon|guide)-/).every(([left]) => left > coast), "the wagon and the pennant ashore");
});

test("the Classic style still sails alone, and the shared pace holds at sea", () => {
  const classic = rideAlong({ trip: { path: ROUTE, d: 0.4 }, agent: { address: "solo", status: "working" }, name: "solo", kind: "camel",
    season: "summer", sky: { hour: 12, dawn: 0, dusk: 0, night: 0 }, width: 1584, height: 390, elapsed: 2600, now: NOW });
  assert.ok(sources(classic).some((s) => /felucca-[ab]-r/.test(s)) && !sources(classic).some((s) => /ship-/.test(s)));
  const ride = (n) => {
    const l = empty(0, { pace: "expedition" }), e = found(l, "s", 0);
    Object.assign(e, { path: [...ROUTE], start: 0, km: 200, itinerary: null });
    const team = Array.from({ length: n }, (_, i) => ({ address: `a${i}`, space: "s", status: "working", since: 0 }));
    advance(l, e, team, 0);
    advance(l, e, team, 60 * MIN);
    return e.km;
  };
  assert.equal(ride(7), ride(1));
  assert.ok(seaAt(ROUTE, ride(1) / routeFor({ path: ROUTE }).km), "an hour on, still at sea");
});
