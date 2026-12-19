// Each space's expedition: one caravan that every agent of the space rides with, moving while any of them works.
// Distance is anchored: each stretch of work is added at the pace in force while it was done, so changing the pace
// never moves a caravan back or on. The places it passes become discoveries, for good.
import { PLACE, plan, routeOf, journey, homeOf } from "./routes.js";
import { ITINERARIES, LETTERS } from "./itineraries.js";
import { rateOf } from "./ledger.js";

const JOURNAL = 400;

// A path through each place in turn, by the roads between them.
export function joined(places) {
  const out = [places[0]];
  for (let i = 1; i < places.length; i++) out.push(...journey(places[i - 1], places[i]).slice(1));
  return out;
}

const endOf = (e) => e.path[e.path.length - 1];
const ride = (from, places) => joined(from === places[0] ? places : [from, ...places]);

export function note(l, id, at, e, kind, place, text) {
  if (l.journal.some((j) => j.id === id)) return false;
  l.journal.push({ id, at, expedition: e.id, space: e.space, kind, place, text });
  if (l.journal.length > JOURNAL) l.journal.splice(0, l.journal.length - JOURNAL);
  return true;
}

// The stage of a chapter being ridden, and the places on it whose arrival means something.
function riding(e) {
  const it = e.itinerary && ITINERARIES[e.itinerary.id];
  const stage = it?.stages[e.itinerary.riding ?? -1];
  if (!stage) return null;
  const places = stage.to ?? stage.via ?? it.forks[stage.fork].options[e.itinerary.took ?? it.forks[stage.fork].default].via;
  return { it, stage, places: new Set(places) };
}

// The path an expedition takes once it reaches the end of its leg.
function nextPath(l, e, events, at) {
  const here = endOf(e), it = e.itinerary && ITINERARIES[e.itinerary.id];
  if (!it && e.next) {
    e.itinerary = { id: e.next, version: ITINERARIES[e.next].version, stage: 0, riding: null };
    e.next = null;
    return nextPath(l, e, events, at);
  }
  if (it) {
    const i = e.itinerary.stage, stage = it.stages[i];
    if (!stage) {
      // The chapter is over: home by the shortest road, then out and back again as before.
      e.itinerary = null;
      e.lap = -1;
      return here === e.home ? nextPath(l, e, events, at) : journey(here, e.home);
    }
    e.itinerary.stage = i + 1;
    e.itinerary.riding = i;
    if (stage.to) return ride(here, stage.to);
    if (stage.via) return ride(here, stage.via);
    const fork = it.forks[stage.fork], letter = Object.values(l.letters).find((x) => x.expedition === e.id && LETTERS[x.letter]?.fork === stage.fork);
    const took = letter?.choice && fork.options[letter.choice] ? letter.choice : fork.default;
    e.itinerary.took = took;
    if (letter) letter.decided = { choice: took, at, defaulted: !letter.choice };
    events.push({ id: `${e.id}:fork:${stage.fork}`, kind: "fork", at, place: fork.at, choice: took, defaulted: !letter?.choice });
    note(l, `${e.id}:fork:${stage.fork}`, at, e, "fork", fork.at, `Took the road ${fork.options[took].label.replace(/^By /, "by ").replace(/^Over /, "over ")}${letter?.choice ? "" : ", as no word came"}`);
    return ride(here, fork.options[took].via);
  }
  // Out to another home city and back, as a caravan of the classic road does, from wherever the last leg ended.
  e.lap = (e.lap ?? -1) + 1;
  const path = plan(e.seed, e.home, e.lap);
  return path[0] === here ? path : journey(here, e.home);
}

// A stop passed: a discovery the first time, and whatever the chapter being ridden makes of it.
function visit(l, e, stop, at, events) {
  if (PLACE[stop.id]?.kind === "edge") return;
  const d = l.discoveries[stop.id] ??= { first: at, last: at, count: 0, expeditions: [] };
  const first = d.count === 0;
  d.last = at;
  d.count++;
  if (!d.expeditions.includes(e.id)) d.expeditions.push(e.id);
  const id = `${e.id}:${e.legs}:${stop.id}`;
  events.push({ id, kind: first ? "discovery" : "visit", at, place: stop.id });
  if (first) note(l, `found:${stop.id}`, at, e, "discovery", stop.id, `Found ${stop.name}`);
  const ch = riding(e), arrival = ch?.places.has(stop.id) && ch.it.arrivals[stop.id];
  if (!arrival || (e.arrived ??= []).includes(stop.id)) return;
  e.arrived.push(stop.id);
  const key = `${e.id}:${ch.it.id}@${e.itinerary.version}:${stop.id}`;
  events.push({ id: key, kind: "arrival", at, place: stop.id, chapter: ch.it.id, ...arrival });
  if (arrival.stamp) note(l, `${key}:stamp`, at, e, "stamp", stop.id, `Stamped at ${stop.name}`);
  if (arrival.cargo) {
    l.cargo[`${e.id}:${arrival.cargo}`] ??= { item: arrival.cargo, expedition: e.id, origin: stop.id, at, handoffs: [] };
    note(l, `${key}:cargo`, at, e, "cargo", stop.id, `Loaded ${arrival.cargo.replace("-", " ")} at ${stop.name}`);
  }
  if (arrival.letter) {
    l.letters[`${e.id}:${arrival.letter}`] ??= { id: `${e.id}:${arrival.letter}`, letter: arrival.letter, expedition: e.id, space: e.space,
      at, place: stop.id, read: false, choice: null, decided: null };
  }
  if (arrival.fact) (l.learned ??= {})[arrival.fact] ??= { at, expedition: e.id };
  if (arrival.ends) {
    (e.chapters ??= []).push({ id: ch.it.id, version: e.itinerary.version, at, took: e.itinerary.took ?? null, route: [...(e.route ?? [])] });
    note(l, `${key}:done`, at, e, "chapter", stop.id, `Finished ${ch.it.title} at ${stop.name}`);
  }
}

// Moves an expedition along its road to time `to`, at its rate, stop by stop. Returns the stretches ridden, for the
// fog: [path, km from, km to] along each leg.
function ride_(l, e, to, events) {
  const dt = to - e.at;
  if (!(dt > 0)) return [];
  const k1 = e.km + dt * e.rate, t0 = e.at, k0 = e.km, rate = e.rate, stretches = [];
  const timeAt = (k) => Math.round(t0 + (k - k0) / rate);
  let from = e.km;
  for (let guard = 0; guard < 500; guard++) {
    const r = routeOf(e.path), end = e.start + r.km;
    for (const s of r.stops.slice(1)) {
      const p = e.start + s.d * r.km;
      if (p > from && p <= Math.min(k1, end)) visit(l, e, s, timeAt(p), events);
    }
    stretches.push([e.path, from - e.start, Math.min(k1, end) - e.start]);
    if (k1 < end) break;
    e.legs++;
    e.start = end;
    from = end;
    e.route = [...(e.route ?? []), ...e.path.slice(e.route?.length ? 1 : 0)].slice(-400);
    const next = nextPath(l, e, events, timeAt(end));
    if (next.length < 2) { e.path = [endOf(e)]; e.km = end; e.worked += dt; e.at = to; return stretches; }
    e.path = next;
  }
  e.km = k1;
  e.worked += dt;
  e.at = to;
  return stretches;
}

// A new expedition for a space, from its home city. With `legacy`, it carries on an older caravan's trip exactly
// where it was, on the same roads that caravan would have taken.
export function found(l, space, now, { legacy = null, n = 0 } = {}) {
  const id = legacy ? `x:${space}:${legacy.address}` : `x:${space}:${n}`;
  const home = legacy?.home ?? homeOf(space);
  const e = legacy
    ? { id, space, seed: legacy.address, home, lap: legacy.lap, legs: legacy.lap, path: [...legacy.path], start: legacy.start, km: legacy.km,
      itinerary: null, legacy: legacy.address }
    : { id, space, seed: id, home, lap: 0, legs: 0, path: plan(id, home, 0), start: 0, km: 0,
      itinerary: { id: "jade", version: ITINERARIES.jade.version, stage: 0, riding: null }, legacy: null };
  if (!legacy) {
    e.path = ride(home, ITINERARIES.jade.stages[0].to);
    e.itinerary.stage = 1;
    e.itinerary.riding = 0;
  }
  Object.assign(e, { created: now, at: now, rate: rateOf(l.settings.pace), runFrom: null, worked: legacy?.worked ?? 0, arrived: [], chapters: [], route: [] });
  l.expeditions[id] = e;
  return e;
}

// The space record for a space seen now, with an expedition: an older caravan of the space carries on if there is
// one (the furthest travelled; the rest are kept to choose from), else a new one sets out from home.
export function spaceFor(l, sp, members, now) {
  const s = l.spaces[sp.id] ??= { id: sp.id, name: sp.name, home: homeOf(sp.id), expedition: null, archived: [] };
  if (sp.name) s.name = sp.name;
  if (s.expedition && l.expeditions[s.expedition]) return s;
  // A caravan that never left home has no journey to carry on: the space sets out afresh, on the Jade Road.
  const old = members.map((a) => l.legacy[a.address]).filter((t) => t && !t.invalid && !t.attached && t.km > 0).sort((a, b) => b.km - a.km);
  if (old.length) {
    for (const t of old) {
      const e = found(l, sp.id, now, { legacy: t });
      t.attached = e.id;
      if (!s.expedition) s.expedition = e.id; else s.archived.push(e.id);
    }
  } else {
    s.expedition = found(l, sp.id, now, { n: s.archived.length + Object.values(l.expeditions).filter((x) => x.space === sp.id).length }).id;
  }
  return s;
}

// Sets a new pace for every expedition: each first settles the work done so far at the pace it was done at.
export function setPace(l, pace, now, events = []) {
  for (const e of Object.values(l.expeditions)) {
    if (e.runFrom != null) ride_(l, e, now, events);
    e.rate = rateOf(pace);
  }
  l.settings.pace = pace;
  return events;
}

// Moves one expedition to now, from what its members (the space's live agents) report. Work counts once however
// many agents do it; the caravan halts when the last of them stops, at the moment it stopped. Work before the last
// time the expedition was looked at is never counted twice, and work nobody saw is not counted at all.
export function step(l, e, members, now, events = []) {
  const was = e.seen ?? {}, working = members.filter((a) => a.status === "working");
  e.seen = Object.fromEntries(members.map((a) => [a.address, [a.status, a.since]]));
  // A member was working all along only if it still reports the start it reported at the last look.
  const still = (a) => was[a.address]?.[0] === "working" && was[a.address][1] === a.since && a.status === "working";
  // When the members working at the last look stopped: the time each reported its change. One that changed in
  // some other way, or is gone, stopped no later than that look as far as anyone knows.
  const stopped = () => Math.max(e.at, ...members.filter((a) => was[a.address]?.[0] === "working" && a.status !== "working"
    && a.since != null && a.since <= now).map((a) => a.since));
  const out = [];
  // A stopped member keeps a snapshot of its own leg, even after the company
  // rounds a fork. Split the work interval at observed stops in chronological
  // order so late redraws cannot give the camp extra distance.
  const rests = members.filter(a => a.status !== "working");
  const parked = e.camps ?? {};
  const newStops = rests.filter(a => !Object.hasOwn(parked, a.address));
  if (members.length && (newStops.length || rests.length !== Object.keys(parked).length)) {
    const previous = e.at;
    const stopTime = a => was[a.address]?.[0] === "working" && a.since != null && a.since <= now
      ? Math.max(previous, a.since) : previous;
    const camps = new Map(rests.map(a => [a.address, parked[a.address]]));
    for (const a of newStops.sort((a, b) => stopTime(a) - stopTime(b))) {
      if (e.runFrom != null) out.push(...ride_(l, e, stopTime(a), events));
      camps.set(a.address, tripOf(e));
    }
    e.camps = Object.fromEntries(camps);
  }
  if (e.runFrom != null) {
    if (working.some(still)) return [...out, ...ride_(l, e, now, events)];
    // Everyone who was working has stopped; anyone working now began after.
    const end = Math.min(now, stopped());
    out.push(...ride_(l, e, end, events));
    e.runFrom = null;
    e.at = Math.max(e.at, end);
    if (!working.length) return out;
  }
  if (!working.length) { e.at = Math.max(e.at, now); return out; }
  e.runFrom = e.at = Math.min(now, Math.max(e.at, Math.min(...working.map((a) => a.since ?? now))));
  return [...out, ...ride_(l, e, now, events)];
}

// Where an expedition stands, shaped like a caravan's trip so the map draws it as it draws any other.
export function tripOf(e) {
  const r = routeOf(e.path);
  return { home: e.home, path: e.path, start: e.start, km: e.km, lap: e.legs, d: Math.max(0, Math.min(1, (e.km - e.start) / r.km)),
    back: endOf(e) === e.home && e.path[0] !== e.home };
}
