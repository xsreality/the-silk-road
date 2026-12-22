// The road's bookkeeping, shared by the map and the status bar: where every agent is, what it has
// passed, how long it has waited, and how much of the map its travels have painted.
import { LANDMARKS, ALT_TOP, PROFILE, FOG, KM_PER_HOUR, PLACES } from "./scene.js";
import { PLACE, homeOf, plan, routeOf, along, stopAt as stopOn, stretches } from "./routes.js";

const MIN = 60000, HOUR = 3600000;
// An hour of work carries a caravan the length of the classic road, Chang'an to Constantinople.
export const CROSSING = 60 * MIN;
export const SPEED = KM_PER_HOUR / CROSSING;
// Minutes a blocked agent waits before its trouble grows: a broken wheel, then vultures, then a storm.
const TROUBLE = [0, 10, 30];
// The map stays clear this long after a caravan passes, then the dark closes back in by the second time.
const FADE = [20 * HOUR, 60 * HOUR];
// How near a town a caravan must stop to lodge at its caravanserai, in km.
const INN_REACH = 80;
// Places with a caravanserai, and the landmark standing at a place.
const LODGES = new Set(["city", "town", "port", "ruin"]);
const LANDMARK_AT = Object.fromEntries(LANDMARKS.map((m) => [m.place, m]));

export const thousands = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
export const kms = (k) => `${thousands(Math.round(k / 10) * 10)} km`;
export const clock = (t) => new Date(t).toTimeString().slice(0, 5);
export const camped = (a) => a.status === "done" || a.status === "idle";
export const fresh = (trip) => !trip?.d && !trip?.lap;

// A trip's path laid out as one line, and where on it the caravan is.
export const routeFor = (trip) => routeOf(trip?.path ?? [trip?.home ?? "changan"]);
export const placeOf = (trip) => along(routeFor(trip), trip?.d ?? 0);
export const altOf = (trip) => placeOf(trip).alt;
export const metres = (trip) => `${thousands(Math.round(altOf(trip) / 10) * 10)} m`;
// How far the caravan is from where it set out on this trip, and from where.
export const kmFrom = (trip) => { const r = routeFor(trip); return `${kms((trip?.d ?? 0) * r.km)} from ${r.stops[0].name}`; };
export const homeName = (trip) => PLACE[trip?.home]?.name ?? "home";

export function duration(ms) {
  const m = Math.floor(ms / MIN);
  if (m < 1) return "under a minute";
  if (m < 60) return `${m}m`;
  const h = Math.floor(m / 60);
  return h < 24 ? `${h}h ${m % 60}m` : `${Math.floor(h / 24)}d`;
}

const clean = (s) => (s ?? "").replace(/^[^\p{L}\p{N}\p{Ps}\p{Pi}]+/u, "").replace(/^\[ [!.] \] /, "").trim();

export function nameOf(a) {
  if (a.pane_name) return a.pane_name;
  const live = clean(a.title);
  const telling = live && live !== a.address && live !== a.program?.name && live.toLowerCase() !== a.program?.key && !/^[~/]/.test(live);
  if (telling) return live;
  // A helper outside any tab has no tab name.
  return a.tab_name && !/^\d+$/.test(a.tab_name) ? a.tab_name : a.program?.name || a.address;
}

// The town whose caravanserai takes in a caravan stopped where its trip has brought it, if one is near enough.
export function innAt(trip) {
  const r = routeFor(trip), d = trip?.d ?? 0;
  const towns = r.stops.filter((s) => LODGES.has(s.kind));
  if (!towns.length) return null;
  const town = towns.reduce((best, x) => (Math.abs(x.d - d) < Math.abs(best.d - d) ? x : best));
  return Math.abs(town.d - d) * r.km <= INN_REACH ? town : null;
}

export const lodging = (a, trip) => (camped(a) && !fresh(trip) ? innAt(trip) : null);

// The places around a caravan: the nearest, the next ahead, and the stretch being ridden.
export const stopAt = (trip) => stopOn(routeFor(trip), trip?.d ?? 0);

// How far a road's cross-section rises above its foot, for a picture plotH tall, and where the ground lies at d of a route.
export function riseOf(m, plotH) {
  const span = PROFILE.h - PROFILE.base - PROFILE.top;
  return (plotH * (PROFILE.base + span * (Math.max(0, m) / ALT_TOP) ** 0.8)) / PROFILE.h;
}

export const groundY = (route, d, plotH) => plotH - riseOf(along(route, d).alt, plotH);

// 0 for an agent that is not blocked, then 1 to 3 as its wait grows.
export function troubleOf(a, now) {
  if (a.status !== "blocked") return 0;
  const waited = (now - (a.since ?? now)) / MIN;
  return waited >= TROUBLE[2] ? 3 : waited >= TROUBLE[1] ? 2 : 1;
}

export const stormAt = (trip) => (altOf(trip) > 2800 ? "snow" : "sand");

// The map's heartbeat, so the status bar knows when the map is open to say things itself.
let mapDrawn = 0;
export const mapDraws = (now) => { mapDrawn = now; };
export const mapIsOpen = (now) => now - mapDrawn < 12000;

// One record for every copy of the mod, so the map and the status bar read and change the same journeys.
// Copies do not share localStorage: each keeps its own copy of the record up to date, and the newest one wins at start.
// RECORD changes when journeys are kept in a new shape: an older record is set aside and every caravan starts again at home.
const RECORD = 2;
const road = { trips: {}, events: [], fog: {}, heralded: null, noted: [], stamp: 0, record: RECORD };
// Fog and talk change all the time and are written at most this often; anything else at once.
const ROUTINE_EVERY = 15000;
let version = 0, urgent = 0;

function open(keeper) {
  if (keeper.roadVersion != null) return;
  keeper.roadVersion = -1;
  try {
    const mine = JSON.parse(localStorage.getItem("road") ?? "null");
    if (mine && mine.record === RECORD && mine.stamp > road.stamp) Object.assign(road, mine);
  } catch { /* a damaged record starts again */ }
}

function close(keeper, dirty, now, critical = true, force = false) {
  if (dirty) {
    version++;
    road.stamp = now;
    if (critical) urgent = version;
  }
  if (keeper.roadVersion === version) return;
  if (!force && keeper.roadVersion >= urgent && now - (keeper.roadWrote ?? 0) < ROUTINE_EVERY) return;
  keeper.roadVersion = version;
  keeper.roadWrote = now;
  localStorage.setItem("road", JSON.stringify(road));
}

// Writes whatever this copy has not yet written, as it closes.
export function flush(keeper, now) {
  open(keeper);
  close(keeper, false, now, false, true);
}

// The squares round the eight home cities are always known.
const HOME = FOG.near.map((_runs, i) => {
  const cx = ((i % FOG.cols) + 0.5) * FOG.cell, cy = (Math.floor(i / FOG.cols) + 0.5) * FOG.cell;
  return PLACES.some((p) => p.home && Math.hypot(p.x - cx, p.y - cy) < 70);
});
const gain = (r) => (r < 36 ? 1 : Math.max(0.1, 0.45 - ((r - 36) / 100) * 0.35));

// How clearly square i of the map is known, 0 to 1. Chang'an is home and always known.
export function charted(fog, i, now) {
  if (HOME[i]) return 1;
  const c = fog[i];
  if (!c) return 0;
  return c[0] * Math.max(0, Math.min(1, (FADE[1] - (now - c[1] * MIN)) / (FADE[1] - FADE[0])));
}

export function chartedShare(fog, now) {
  let sum = 0;
  for (let i = 0; i < FOG.near.length; i++) sum += charted(fog, i, now);
  return sum / FOG.near.length;
}

// The squares of the map each road runs by: road index -> [square, km along the road, how near].
const BY_ROAD = new Map();
FOG.near.forEach((near, i) => {
  for (const [edge, k, r] of near) {
    if (!BY_ROAD.has(edge)) BY_ROAD.set(edge, []);
    BY_ROAD.get(edge).push([i, k, r]);
  }
});

// A caravan riding a route from km a to km b clears the squares that stretch runs by: fully beside the road, less further off.
function paint(fog, route, a, b, now) {
  let hit = false;
  for (const [edge, k0, k1] of stretches(route, a, b)) {
    for (const [i, k, r] of BY_ROAD.get(edge) ?? []) {
      if (k < k0 - 1 || k > k1 + 1) continue;
      fog[i] = [Math.round(Math.min(1, charted(fog, i, now) + gain(r)) * 100) / 100, Math.round(now / MIN)];
      hit = true;
    }
  }
  return hit;
}

// Deletes the starts and stops told of agents before they were told by where their party is. True if there were any to
// look at: it happens once for a record.
export function wipe(road) {
  if (road.byParty) return false;
  const keep = (kind) => kind === "trade" || kind === "famous" || kind === "feast" || kind === "letter";
  for (const t of Object.values(road.trips)) t.log = (t.log ?? []).filter((e) => keep(e.kind));
  road.events = road.events.filter((e) => keep(e.status));
  return road.byParty = true;
}

// Moves every agent's journey on to now. Working time only ever adds up, so a caravan that stops camps where
// it stands and rides on from there. Returns the journeys, the chronicle, the map's paint, and any alerts to raise.
// `partyOf(agent)` gives the party an agent rides with, as { trip, others }: its trip, and whether another member works.
// What is told is then told of that trip, and the party charts the map and passes places itself.
export function advance(keeper, list, now, partyOf = () => null) {
  open(keeper);
  const { trips, fog, events } = road, alerts = [];
  let dirty = false, painted = false;
  const note = (at, place, text, status) => {
    events.unshift({ at, place, text, status });
    events.length = Math.min(events.length, 8);
    dirty = true;
  };
  for (const a of list) {
    const known = a.address in trips, party = partyOf(a);
    const t = trips[a.address] ?? (trips[a.address] = { worked: 0, from: null, last: null, u: null, waited: 0, log: [] });
    t.log ??= [];
    const name = nameOf(a), start = a.since ?? now, changed = a.status !== t.last;
    const moving = t.from != null ? [t.from, t.worked] : null, halted = t.halt;
    const setOut = changed && a.status === "working" && t.worked === 0 && t.last !== "blocked";
    if (changed) {
      if (t.from != null) t.worked += Math.max(0, start - t.from);
      if (t.halt != null) t.waited = (t.waited ?? 0) + Math.max(0, start - t.halt);
      t.from = a.status === "working" ? start : null;
      t.halt = a.status === "blocked" ? start : null;
      t.trouble = 0;
    }
    t.home ??= homeOf(a.space);
    const home = PLACE[(party?.trip ?? t).home]?.name ?? "home";
    const total = (t.worked + (t.from != null ? now - t.from : 0)) * SPEED;
    const [from, worked] = moving ?? [t.from, t.worked];
    const whenAt = (k) => Math.round(Math.min(now, from != null ? from + k / SPEED - worked : start));
    const entries = [];
    if (t.lap == null || !t.path) Object.assign(t, { lap: 0, start: 0, path: plan(a.address, t.home, 0), km: 0 });
    // Ride on lap by lap: each stretch charts the map and is written in the journal; at a path's end the caravan turns.
    // Only the last few crossings of a long absence are replayed: the fog has closed over anything older.
    let k = Math.max(t.km ?? 0, t.start, total - 6 * KM_PER_HOUR);
    for (let guard = 0; guard < 200; guard++) {
      const r = routeOf(t.path), end = t.start + r.km, to = Math.min(total, end);
      if (to > k) {
        if (!party && paint(fog, r, k - t.start, to - t.start, now)) painted = true;
        if (!party && t.km != null && t.km > 0) {
          for (const p of r.stops.slice(1, -1)) {
            const at = t.start + p.d * r.km, mark = LANDMARK_AT[p.id];
            if (at <= k || at > to) continue;
            if (p.kind === "pass" && p.alt > 2000) entries.push({ at: whenAt(at), text: `Crossed the ${p.name} at ${thousands(p.alt)} m`, kind: "pass" });
            else if (mark || p.kind === "city") entries.push({ at: whenAt(at), text: `Passed ${mark?.name ?? p.name}`, kind: "pass" });
          }
        }
      }
      if (total < end) break;
      const there = r.stops[r.stops.length - 1].name, when = whenAt(end);
      if (!party && t.km != null && t.km > 0 && end > (t.km ?? 0)) {
        if (t.lap % 2) {
          note(when, there, `${name} is home in ${there} and sets out again`, "working");
          entries.push({ at: when, text: `Came home to ${there}. Trip ${Math.floor(t.lap / 2) + 2} begins`, kind: "turn" });
        } else {
          note(when, there, `${name} reaches ${there} and turns for home`, "working");
          entries.push({ at: when, text: `Reached ${there} and turned for ${home}`, kind: "turn" });
        }
      }
      k = end;
      t.lap++;
      t.start = end;
      t.path = plan(a.address, t.home, t.lap);
    }
    const r = routeOf(t.path);
    Object.assign(t, { km: total, back: t.lap % 2 === 1, d: Math.max(0, Math.min(1, (total - t.start) / r.km)) });
    // While others of the party work it rides on, with whoever stops in the wagon.
    const trip = party?.trip ?? t, onward = !!party?.others, near = stopAt(trip).near, inn = onward ? null : innAt(trip)?.name;
    if (changed && known) {
      if (a.status === "working" && t.last === "blocked") {
        note(start, near, `${name} rides on`, "working");
        entries.push({ at: start, text: `Rode on after waiting ${duration(start - (halted ?? start))} for your word`, kind: "working" });
      } else if (setOut && party && !fresh(trip)) {
        note(start, near, `${name} (${a.program?.name ?? "agent"}) joins the party near ${near}`, "working");
        entries.push({ at: start, text: `Joined the party near ${near}`, kind: "working" });
      } else if (setOut) {
        note(start, home, `${name} (${a.program?.name ?? "agent"}) sets out from ${home}`, "working");
        entries.push({ at: start, text: `Set out from ${home}, bound for ${routeFor(trip).stops.at(-1).name}`, kind: "working" });
      } else if (onward && a.status !== "blocked") {
        const [says, wrote] = { working: ["rides ahead", `Rode ahead near ${near}`], done: ["climbs into the wagon, its work done", `Climbed into the wagon near ${near}, the work done`],
          idle: ["rests in the wagon", `Rested in the wagon near ${near}`] }[a.status];
        if (a.status !== "idle" || t.last !== "done") {
          note(start, near, `${name} ${says}`, a.status);
          entries.push({ at: start, text: wrote, kind: a.status });
        }
      } else if (a.status === "working") {
        note(start, near, inn ? `${name} leaves the caravanserai and rides on` : `${name} breaks camp and rides on`, "working");
        entries.push({ at: start, text: inn ? `Left the caravanserai in ${inn} and rode on` : `Broke camp near ${near} and rode on`, kind: "working" });
      } else if (a.status === "blocked") {
        note(start, near, `${name} needs your word`, "blocked");
        entries.push({ at: start, text: `Halted near ${near} with a broken wheel, waiting for your word`, kind: "blocked" });
      } else if (a.status === "done") {
        note(start, near, inn ? `${name} takes a room at the caravanserai, its work done` : `${name} makes camp, its work done`, "done");
        entries.push({ at: start, text: inn ? `Took a room at the caravanserai in ${inn}, the work done` : `Made camp near ${near}, the work done`, kind: "done" });
      } else if (t.last !== "done") {
        note(start, near, inn ? `${name} rests at the caravanserai` : `${name} rests by the campfire`, "idle");
        entries.push({ at: start, text: inn ? `Rested at the caravanserai in ${inn}` : `Rested by the fire near ${near}`, kind: "idle" });
      }
    }
    const stage = troubleOf(a, now);
    if (stage > (t.trouble ?? 0)) {
      if (known && stage >= 2 && (t.trouble ?? 0) >= 1) {
        const storm = stormAt(trip) === "snow" ? "snowstorm" : "sandstorm", when = start + TROUBLE[stage - 1] * MIN;
        const text = stage === 2 ? `Vultures gather over ${name}` : `A ${storm} closes in on ${name}`;
        note(when, near, text, "blocked");
        entries.push({ at: when, text: stage === 2 ? "Vultures began to circle overhead" : `A ${storm} closed in`, kind: "blocked" });
        if (stage === 3) alerts.push({ id: `storm:${a.address}:${start}`, agent: a, name, near, storm, waited: now - start });
      }
      t.trouble = stage;
      dirty = true;
    }
    if (entries.length) {
      t.log.push(...entries.sort((x, y) => x.at - y.at));
      if (t.log.length > 60) t.log.splice(0, t.log.length - 60);
      dirty = true;
    }
    if (changed) {
      t.last = a.status;
      dirty = true;
    }
  }
  if (list.length) {
    const live = new Set(list.map((a) => a.address));
    for (const k of Object.keys(trips)) if (!live.has(k)) { delete trips[k]; dirty = true; }
  }
  close(keeper, dirty || painted, now, dirty);
  return { trips, events, fog, alerts };
}

// Writes a chronicle line for a famous traveller setting out, once, whichever copy hears of it first. Departures are told
// in order, so a slot no later than the last told is old news. True if this call wrote it.
export function heraldOnce(keeper, slot, now, place, text) {
  open(keeper);
  if (road.famousOut != null && slot <= road.famousOut) return false;
  road.famousOut = slot;
  road.events.unshift({ at: now, place, text, status: "famous" });
  road.events.length = Math.min(road.events.length, 8);
  close(keeper, true, now);
  return true;
}

// Writes a chronicle line for a feast or a doing on the road, once, whichever copy hears of it first.
export function noteOnce(keeper, id, now, place, text) {
  open(keeper);
  road.noted ??= [];
  if (road.noted.includes(id)) return;
  road.noted.unshift(id);
  road.noted.length = Math.min(road.noted.length, 40);
  road.events.unshift({ at: now, place, text, status: "feast" });
  road.events.length = Math.min(road.events.length, 8);
  close(keeper, true, now);
}

// Lets another module change the shared record, for every copy at once. change(road) says whether it changed anything:
// true, false, or "routine" for a change that can wait to be written.
export function amend(keeper, now, change) {
  open(keeper);
  const changed = change(road);
  close(keeper, !!changed, now, changed !== "routine");
  return road;
}

// Clears the map along stretches of road ridden: [path, km from, km to] for each. Only the last `reach` km are
// painted: the fog closes over anything older before long anyway.
export function chart(keeper, now, stretches, reach = 3 * KM_PER_HOUR) {
  let left = reach;
  amend(keeper, now, () => {
    let hit = false;
    for (const [path, a, b] of [...stretches].reverse()) {
      if (left <= 0) break;
      const from = Math.max(a, b - left);
      left -= b - from;
      if (b > from && paint(road.fog, routeOf(path), from, b, now)) hit = true;
    }
    return hit ? "routine" : false;
  });
}

// Writes a line in the chronicle, once for each id.
export function chronicleOnce(keeper, id, at, place, text, status) {
  amend(keeper, at, (r) => {
    r.noted ??= [];
    if (r.noted.includes(id)) return false;
    r.noted.unshift(id);
    r.noted.length = Math.min(r.noted.length, 40);
    r.events.unshift({ at, place, text, status });
    r.events.length = Math.min(r.events.length, 8);
    return true;
  });
}
