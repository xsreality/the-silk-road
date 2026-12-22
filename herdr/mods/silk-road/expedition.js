// Each space's expedition: one caravan that every agent of the space rides with, moving while any of them works.
// Distance is anchored: each stretch of work is added at the pace in force while it was done, so changing the pace
// never moves a caravan back or on. The places it passes become discoveries, for good.
import { PLACE, plan, routeOf, journey, homeOf } from "./routes.js";
import { HOMES } from "./scene.js";
import { ITINERARIES, LETTERS } from "./itineraries.js";
import { rateOf } from "./ledger.js";
import { explore, wayTo, edgesOf } from "./explore.js";

const JOURNAL = 400;
// A space whose caravan has not been looked at for this long is taken as closed: others may ride where it rode.
const ACTIVE = 3 * 86400000;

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

// The caravans of the other spaces still open.
const company = (l, e, at) => Object.values(l.spaces).filter((s) => s.id !== e.space).map((s) => l.expeditions[s.expedition])
  .filter((x) => x && at - x.at < ACTIVE);

// The home of a new space: its own by the hash when no open space lives there, else the next one free, else the one
// fewest open spaces share.
function homeFor(l, space, at) {
  const used = new Map();
  for (const s of Object.values(l.spaces)) {
    const x = l.expeditions[s.expedition];
    if (s.id !== space && x && at - x.at < ACTIVE) used.set(x.home, (used.get(x.home) ?? 0) + 1);
  }
  const start = HOMES.indexOf(homeOf(space));
  let best = null;
  for (let k = 0; k < HOMES.length; k++) {
    const h = HOMES[(start + k) % HOMES.length];
    if (best == null || (used.get(h) ?? 0) < (used.get(best) ?? 0)) best = h;
  }
  return best;
}

// Sets out from `here` on a journey ({ mode: "discover" | "wander" | "place", to }) and returns its path, or null
// when it leads nowhere. Somewhere new is worked out now, from the passport and where the other caravans are.
function begin(l, e, choice, here, at) {
  if (choice.mode === "wander") {
    e.journey = { mode: "wander" };
    if (here !== e.home) return journey(here, e.home);
    e.lap = (e.lap ?? -1) + 1;
    if (e.lap % 2) e.lap++;
    return plan(e.seed, e.home, e.lap);
  }
  const ways = { found: l.discoveries, at, seed: `${e.seed}#${e.legs}` };
  if (choice.mode === "place" && PLACE[choice.to] && choice.to !== here) {
    const path = wayTo(here, choice.to, ways);
    if (path) { e.journey = { mode: "place", to: choice.to }; return path; }
  }
  const others = company(l, e, at);
  const pick = explore(here, { ...ways, crowd: new Set(others.flatMap((x) => [PLACE[x.path[0]]?.land, PLACE[endOf(x)]?.land])),
    taken: new Set(others.map(endOf)) });
  if (!pick) return null;
  e.journey = { mode: "discover", to: pick.to };
  return pick.path;
}

// Home at the end of a journey: a wanderer by its own road back, anyone else by the roads most worth riding, shunning
// the way out.
function homeward(l, e, here, at) {
  if (!e.journey || e.journey.mode === "wander") {
    e.lap = (e.lap ?? -1) + 1;
    const path = plan(e.seed, e.home, e.lap);
    return path[0] === here ? path : journey(here, e.home);
  }
  e.journey = { ...e.journey, home: true };
  return wayTo(here, e.home, { found: l.discoveries, at, seed: `${e.seed}#${e.legs}`, avoid: edgesOf(e.path) }) ?? journey(here, e.home);
}

// The path an expedition takes once it reaches the end of its leg: the chapter being ridden, then what was chosen
// next, then home; from home, a journey chosen for it unless one was chosen by hand.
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
      e.itinerary = null;
      e.lap = -1;
      e.journey = { mode: "chapter" };
      return nextPath(l, e, events, at);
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
  if (e.nextJourney) {
    const choice = e.nextJourney;
    e.nextJourney = null;
    const path = begin(l, e, choice, here, at);
    if (path) return path;
  }
  if (here !== e.home) return homeward(l, e, here, at);
  return begin(l, e, { mode: e.way ?? "discover" }, here, at) ?? [here];
}

// A new start for an expedition still at home: "jade", "discover" or "wander".
export function setOut(l, e, way, at) {
  const here = e.path[0];
  Object.assign(e, { next: null, nextJourney: null, journey: null, itinerary: null, lap: -1 });
  if (way === "jade") {
    e.itinerary = { id: "jade", version: ITINERARIES.jade.version, stage: 1, riding: 0 };
    e.path = ride(here, ITINERARIES.jade.stages[0].to);
    return;
  }
  e.way = way === "wander" ? "wander" : null;
  e.path = begin(l, e, { mode: way }, here, at) ?? [here];
}

// What an expedition does once its present journey is over: "auto" leaves it to be chosen then (somewhere new), "jade"
// rides the chapter, "wander" goes out to the home cities and back from then on, and a place id goes there.
export function queue(e, choice) {
  if (choice === "jade") {
    if (e.itinerary?.id === "jade") return false;
    e.next = "jade";
    e.nextJourney = null;
    return true;
  }
  if (choice !== "auto" && choice !== "wander" && !(PLACE[choice] && PLACE[choice].kind !== "edge")) return false;
  e.next = null;
  if (PLACE[choice]) { e.nextJourney = { mode: "place", to: choice }; return true; }
  e.way = choice === "wander" ? "wander" : null;
  e.nextJourney = e.way ? { mode: "wander" } : null;
  return true;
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
export function found(l, space, now, { legacy = null, n = 0, home = null } = {}) {
  const id = legacy ? `x:${space}:${legacy.address}` : `x:${space}:${n}`;
  home = legacy?.home ?? home ?? homeOf(space);
  const e = legacy
    ? { id, space, seed: legacy.address, home, lap: legacy.lap, legs: legacy.lap, path: [...legacy.path], start: legacy.start, km: legacy.km,
      itinerary: null, legacy: legacy.address }
    : { id, space, seed: id, home, lap: 0, legs: 0, path: [home], start: 0, km: 0, itinerary: null, legacy: null };
  Object.assign(e, { created: now, at: now, halt: now, rate: rateOf(l.settings.pace), runFrom: null, worked: legacy?.worked ?? 0, arrived: [], chapters: [], route: [] });
  // The first sets out on the Jade Road; while another open space rides it, a new one goes somewhere new instead.
  if (!legacy) setOut(l, e, company(l, e, now).some((x) => x.itinerary?.id === "jade") ? "discover" : "jade", now);
  l.expeditions[id] = e;
  return e;
}

// The space record for a space seen now, with an expedition: an older caravan of the space carries on if there is
// one (the furthest travelled; the rest are kept to choose from), else a new one sets out from home.
export function spaceFor(l, sp, members, now) {
  const s = l.spaces[sp.id] ??= { id: sp.id, name: sp.name, home: null, expedition: null, archived: [] };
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
    s.home ??= homeFor(l, sp.id, now);
    s.expedition = found(l, sp.id, now, { home: s.home, n: s.archived.length + Object.values(l.expeditions).filter((x) => x.space === sp.id).length }).id;
  }
  s.home ??= l.expeditions[s.expedition].home;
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
  // Everyone rides with the expedition: older saves kept a stopped member behind at a camp of its own.
  delete e.camps;
  if (e.runFrom != null) {
    if (working.some(still)) return [...out, ...ride_(l, e, now, events)];
    // Everyone who was working has stopped; anyone working now began after.
    const end = Math.min(now, stopped());
    out.push(...ride_(l, e, end, events));
    e.runFrom = null;
    e.at = Math.max(e.at, end);
    e.halt = end;
    if (!working.length) return out;
  }
  if (!working.length) { e.halt ??= e.at; e.at = Math.max(e.at, now); return out; }
  e.runFrom = e.at = Math.min(now, Math.max(e.at, Math.min(...working.map((a) => a.since ?? now))));
  e.halt = null;
  return [...out, ...ride_(l, e, now, events)];
}

// When the expedition last came to a halt, or null while it moves.
export const haltOf = (e) => e.runFrom != null ? null : e.halt ?? e.at;

// Where an expedition stands, shaped like a caravan's trip so the map draws it as it draws any other.
export function tripOf(e) {
  const r = routeOf(e.path);
  return { home: e.home, path: e.path, start: e.start, km: e.km, rate: e.rate, lap: e.legs, d: Math.max(0, Math.min(1, (e.km - e.start) / r.km)),
    back: endOf(e) === e.home && e.path[0] !== e.home };
}
