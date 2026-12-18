// The road's bookkeeping, shared by the map and the status bar: where every agent is, what it has
// passed, how long it has waited, and how much of the map its travels have painted.
import { STOPS, LANDMARKS, TOTAL_KM, ELEV, ALT_TOP, PROFILE, FOG } from "./scene.js";

const MIN = 60000, HOUR = 3600000;
// Working time for one crossing of the road. At either end a caravan turns round.
export const CROSSING = 60 * MIN;
// Minutes a blocked agent waits before its trouble grows: a broken wheel, then vultures, then a storm.
const TROUBLE = [0, 10, 30];
// The map stays clear this long after a caravan passes, then the dark closes back in by the second time.
const FADE = [20 * HOUR, 60 * HOUR];
// How near a town a caravan must stop to lodge at its caravanserai, as a share of the road.
const INN_REACH = 0.007;

export const thousands = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
export const km = (d) => `${thousands(Math.round((d * TOTAL_KM) / 10) * 10)} km`;
export const clock = (t) => new Date(t).toTimeString().slice(0, 5);
export const altAt = (d) => ELEV[Math.max(0, Math.min(ELEV.length - 1, Math.round(d * (ELEV.length - 1))))];
export const metres = (d) => `${thousands(Math.round(altAt(d) / 10) * 10)} m`;
export const camped = (a) => a.status === "done" || a.status === "idle";
export const fresh = (trip) => !trip?.d && !trip?.lap;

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

// The town whose caravanserai takes in a caravan stopped at d, if one is near enough.
export function innAt(d) {
  const town = STOPS.reduce((best, x) => (Math.abs(x.d - d) < Math.abs(best.d - d) ? x : best));
  return Math.abs(town.d - d) <= INN_REACH ? town : null;
}

export const lodging = (a, trip) => (camped(a) && !fresh(trip) ? innAt(trip.d) : null);

// The stops around d. The next one lies west on the way out and east on the way home.
export function stopAt(d, back = false) {
  let i = 0;
  while (i < STOPS.length - 1 && STOPS[i + 1].d <= d) i++;
  const west = STOPS[Math.min(i + 1, STOPS.length - 1)];
  const east = STOPS[i].d < d || i === 0 ? STOPS[i] : STOPS[i - 1];
  const near = west.d - d < d - STOPS[i].d ? west : STOPS[i];
  return { leg: STOPS[i].leg, near: near.name, next: back ? east : west };
}

export const dOf = (stop) => STOPS.find((s) => s.name === stop)?.d ?? 0;

// How far the road's cross-section rises above its foot, for a picture plotH tall, and where the ground lies at d.
export function riseOf(m, plotH) {
  const span = PROFILE.h - PROFILE.base - PROFILE.top;
  return (plotH * (PROFILE.base + span * (Math.max(0, m) / ALT_TOP) ** 0.8)) / PROFILE.h;
}

export function groundY(d, plotH) {
  const f = Math.max(0, Math.min(1, d)) * (ELEV.length - 1), i = Math.min(ELEV.length - 2, Math.floor(f)), k = f - i;
  return plotH - riseOf(ELEV[i] + (ELEV[i + 1] - ELEV[i]) * k * k * (3 - 2 * k), plotH);
}

export const PEAK = { d: ELEV.indexOf(Math.max(...ELEV)) / (ELEV.length - 1), m: Math.round(Math.max(...ELEV) / 10) * 10 };

// 0 for an agent that is not blocked, then 1 to 3 as its wait grows.
export function troubleOf(a, now) {
  if (a.status !== "blocked") return 0;
  const waited = (now - (a.since ?? now)) / MIN;
  return waited >= TROUBLE[2] ? 3 : waited >= TROUBLE[1] ? 2 : 1;
}

export const stormAt = (d) => (altAt(d) > 2800 ? "snow" : "sand");

// The map says so each time it draws, so the status bar knows when the map is open to say things itself.
let mapDrawn = 0;
export const mapDraws = (now) => { mapDrawn = now; };
export const mapIsOpen = (now) => now - mapDrawn < 12000;

// One record for every copy of the mod, so the map and the status bar read and change the same journeys.
// Copies do not share localStorage: each keeps its own copy of the record up to date, and the newest one wins at start.
const road = { trips: {}, events: [], fog: {}, heralded: null, noted: [], stamp: 0 };
let version = 0;

function open(keeper) {
  if (keeper.roadVersion != null) return;
  keeper.roadVersion = -1;
  try {
    const mine = JSON.parse(localStorage.getItem("road") ?? "null");
    if (mine && mine.stamp > road.stamp) Object.assign(road, mine);
  } catch { /* a damaged record starts again */ }
}

function close(keeper, dirty, now) {
  if (dirty) {
    version++;
    road.stamp = now;
  }
  if (keeper.roadVersion === version) return;
  keeper.roadVersion = version;
  localStorage.setItem("road", JSON.stringify(road));
}

const HOME = FOG.near.map((runs) => runs.some(([d, r]) => d < 0.015 && r < 70));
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

// A caravan passing between lo and hi clears the squares that stretch of road runs by: fully beside the road, less further off.
function paint(fog, lo, hi, now) {
  let hit = false;
  FOG.near.forEach((runs, i) => {
    for (const [d, r] of runs) {
      if (d < lo || d > hi) continue;
      fog[i] = [Math.round(Math.min(1, charted(fog, i, now) + gain(r)) * 100) / 100, Math.round(now / MIN)];
      hit = true;
    }
  });
  return hit;
}

// The stretches of road covered between two points of a journey counted in crossings, turn by turn.
function legs(u0, u1) {
  const out = [];
  for (let lap = Math.floor(Math.max(u0, u1 - 6)); lap < u1; lap++) {
    const f0 = Math.max(u0, lap) - lap, f1 = Math.min(u1, lap + 1) - lap, back = lap % 2 === 1;
    if (f1 > f0) out.push({ lap, back, lo: back ? 1 - f1 : f0, hi: back ? 1 - f0 : f1, turned: u1 >= lap + 1 });
  }
  return out;
}

// Moves every agent's journey on to now. Working time only ever adds up, so a caravan that stops camps where
// it stands and rides on from there. Returns the journeys, the chronicle, the map's paint, and any alerts to raise.
export function advance(keeper, list, now) {
  open(keeper);
  const { trips, fog, events } = road, alerts = [];
  let dirty = false;
  const note = (at, place, text, status) => {
    events.unshift({ at, place, text, status });
    events.length = Math.min(events.length, 8);
    dirty = true;
  };
  for (const a of list) {
    const known = a.address in trips;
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
    const u = (t.worked + (t.from != null ? now - t.from : 0)) / CROSSING;
    const [from, worked] = moving ?? [t.from, t.worked];
    const whenAt = (uu) => Math.round(Math.min(now, from != null ? from + uu * CROSSING - worked : start));
    const entries = [];
    if (t.u == null) {
      for (const leg of legs(0, u)) paint(fog, leg.lo, leg.hi, now);
      dirty = true;
    } else if (u > t.u) {
      for (const leg of legs(t.u, u)) {
        if (paint(fog, leg.lo, leg.hi, now)) dirty = true;
        const at = (d) => whenAt(leg.lap + (leg.back ? 1 - d : d));
        for (const m of LANDMARKS) {
          if (m.d > 0 && m.d < 1 && m.d > leg.lo && m.d <= leg.hi) entries.push({ at: at(m.d), text: `Passed ${m.name}`, kind: "pass" });
        }
        if (PEAK.d > leg.lo && PEAK.d <= leg.hi) {
          entries.push({ at: at(PEAK.d), text: `Crossed the Khunjerab Pass at ${thousands(PEAK.m)} m`, kind: "pass" });
        }
        if (!leg.turned) continue;
        const when = whenAt(leg.lap + 1);
        if (leg.back) {
          note(when, "Chang'an", `${name} is home in Chang'an and sets out again`, "working");
          entries.push({ at: when, text: `Came home to Chang'an. Crossing ${leg.lap + 2} begins`, kind: "turn" });
        } else {
          note(when, "Constantinople", `${name} reaches Constantinople and turns for home`, "working");
          entries.push({ at: when, text: "Reached Constantinople and turned for home", kind: "turn" });
        }
      }
    }
    const lap = Math.floor(u);
    Object.assign(t, { u, lap, back: lap % 2 === 1, d: lap % 2 === 1 ? 1 - (u - lap) : u - lap });
    const near = stopAt(t.d).near, inn = innAt(t.d)?.name;
    if (changed && known) {
      if (a.status === "working" && t.last === "blocked") {
        note(start, near, `${name} rides on`, "working");
        entries.push({ at: start, text: `Rode on after waiting ${duration(start - (halted ?? start))} for your word`, kind: "working" });
      } else if (setOut) {
        note(start, "Chang'an", `${name} (${a.program?.name ?? "agent"}) sets out on the road`, "working");
        entries.push({ at: start, text: "Set out from Chang'an", kind: "working" });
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
        const storm = stormAt(t.d) === "snow" ? "snowstorm" : "sandstorm", when = start + TROUBLE[stage - 1] * MIN;
        const text = stage === 2 ? `Vultures gather over ${name}` : `A ${storm} closes in on ${name}`;
        note(when, near, text, "blocked");
        entries.push({ at: when, text: stage === 2 ? "Vultures began to circle overhead" : `A ${storm} closed in`, kind: "blocked" });
        if (stage === 3) alerts.push({ agent: a, name, near, storm, waited: now - start });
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
  close(keeper, dirty, now);
  return { trips, events, fog, alerts };
}

// Writes a chronicle line for a famous traveller's visit, once, whichever copy hears of it first. True if this call wrote it.
export function heraldOnce(keeper, slot, now, place, text) {
  open(keeper);
  if (road.heralded === slot) return false;
  road.heralded = slot;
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

// Lets another module change the shared record, for every copy at once. change(road) says whether it changed anything.
export function amend(keeper, now, change) {
  open(keeper);
  close(keeper, change(road), now);
  return road;
}
