// The one way the road moves on. Every copy of the mod (band, caravanserai, dialog, status bar) asks step() for the
// road as it is now: the first copy to ask in a moment moves it and delivers its news, the others are given the same
// answer. So which copy draws first changes nothing.
import { agents, spaces, notify, window, terminalRows } from "herdr";
import { advance, amend, duration, mapIsOpen, chart, chronicleOnce, flush, stopAt, wipe } from "./journey.js";
import { meetings } from "./encounters.js";
import { listen, option } from "./sounds.js";
import { herald, visitsAt, FAMOUS } from "./famous.js";
import { accompany } from "./companions.js";
import { heraldFeasts } from "./festivals.js";
import { placeName } from "./fete.js";
import { PLACE } from "./routes.js";
import { book, open as openBook, touched, save } from "./book.js";
import { spaceFor, step as moveExpedition, tripOf, setPace, setOut, queue } from "./expedition.js";
import { ITINERARIES, LETTERS } from "./itineraries.js";
import { PACES } from "./ledger.js";

// Copies that draw within this many ms of each other, with no change in what the agents report, share one step.
const MOMENT = 100;
let last = null;
// Storm warnings waiting for the window to be seen, by id, and the ids already delivered.
const waiting = new Map(), told = new Set();

const revisionOf = (list) => list.map((a) => `${a.address}:${a.status}:${a.since}`).join("|");

// The last lines on an agent's screen, read only to guess what kind of work it was just given. Null when it has no view.
export function screenOf(address) {
  const total = terminalRows(address, 0, 0)?.total;
  if (!total) return null;
  return terminalRows(address, Math.max(0, total - 14), 14)?.rows.map((r) => r.cells.map((c) => c.text).join("")).join("\n") ?? null;
}

// A storm warning goes out once, when the window can be seen, and only while its agent still waits.
function deliver(alerts, list, now) {
  for (const al of alerts) if (!told.has(al.id)) waiting.set(al.id, al);
  if (!waiting.size || !window()?.visible) return;
  for (const [id, al] of waiting) {
    waiting.delete(id);
    const still = list.find((a) => a.address === al.agent.address && a.status === "blocked" && a.since === al.agent.since);
    if (!still || told.has(id)) continue;
    told.add(id);
    notify({ title: `${al.name} has waited ${duration(now - (still.since ?? now))}`,
      body: `A ${al.storm} is closing in near ${al.near}. It still needs your word.`,
      level: "warning", action: { name: "agent.focus", args: { terminal: still.address } } });
  }
  if (told.size > 200) told.delete(told.values().next().value);
}

// An agent's trip as the map draws it: its own record, at the place of its expedition.
const OVERLAY = new Set(["home", "path", "start", "km", "rate", "lap", "d", "back"]);
function riding(trip, at) {
  if (!trip) return trip;
  return new Proxy(trip, {
    get: (t, k) => (OVERLAY.has(k) ? at[k] : t[k]),
    set: (t, k, v) => { if (!OVERLAY.has(k)) t[k] = v; return true; },
  });
}

const nameOfPlace = (id) => PLACE[id]?.name ?? id;

// What an expedition's news says in the chronicle.
function tell(keeper, ev, space) {
  const who = space?.name ?? "The expedition", where = nameOfPlace(ev.place);
  if (ev.kind === "discovery") chronicleOnce(keeper, `found:${ev.place}`, ev.at, where, `${who} comes to ${where} for the first time`, "working");
  else if (ev.kind === "arrival" && ev.letter) chronicleOnce(keeper, ev.id, ev.at, where, `A letter waits for ${who} at ${where}`, "letter");
  else if (ev.kind === "arrival" && ev.ends) chronicleOnce(keeper, ev.id, ev.at, where, `${who} completes ${ITINERARIES[ev.chapter].title} at ${where}`, "letter");
  else if (ev.kind === "fork") chronicleOnce(keeper, ev.id, ev.at, where, `${who} leaves ${where} ${ev.defaulted ? "by the usual road" : "by the road you chose"}`, "working");
}

// What the chronicle says when a traveller of history falls in with an expedition, gives it something, or parts from
// it. A keepsake also goes to each of the party's caravans, so it joins the collection their cards keep.
function company_(keeper, n, space, e, members, now) {
  const who = FAMOUS.find((f) => f.key === n.key)?.name ?? n.key, us = space?.name ?? "the expedition", where = nameOfPlace(n.place);
  const id = `${e.id}:${n.key}:${e.companion?.slot ?? e.parted?.slot}:${n.kind}`;
  if (n.kind === "joined") chronicleOnce(keeper, id, now, where, n.again ? `${who} meets ${us} again near ${where}` : `${who} falls in with ${us} near ${where}`, "famous");
  else if (n.kind === "parted") chronicleOnce(keeper, id, now, where, `${who} parts from ${us} at ${where}${n.km >= 20 ? `, after ${n.km} km together` : ""}`, "famous");
  else if (n.kind === "gift") {
    chronicleOnce(keeper, id, now, where, `${who} gives ${us} ${n.item}`, "famous");
    amend(keeper, now, (road) => {
      for (const a of members) {
        const t = road.trips[a.address];
        if (t && !(t.keepsakes ??= {})[n.key]) t.keepsakes[n.key] = { at: now, place: where };
      }
      return true;
    });
  }
}

// Each space's expedition moved to now, or null in the Classic style.
function ride(list, now) {
  const l = book.ledger;
  if (!l || book.readOnly || l.settings.style !== "expedition") return null;
  const bySpace = new Map(), known = new Map(spaces().map((sp) => [sp.id, sp]));
  for (const a of list) bySpace.set(a.space, [...(bySpace.get(a.space) ?? []), a]);
  const events = [], stretches = [], parties = [];
  let changed = false, halted = false;
  for (const [id, members] of bySpace) {
    const s = spaceFor(l, known.get(id) ?? { id, name: members[0].space_name }, members, now);
    const e = l.expeditions[s.expedition], before = e.km, halt = e.halt, ev = [];
    stretches.push(...moveExpedition(l, e, members, now, ev));
    events.push(...ev);
    if (e.km !== before) changed = true;
    if (e.halt !== halt) halted = true;
    parties.push({ s, e, members, ev });
  }
  // An expedition whose agents have all gone halts where its work stopped.
  for (const e of Object.values(l.expeditions)) {
    if (e.runFrom != null && !bySpace.has(e.space)) { moveExpedition(l, e, [], now, events); changed = true; }
  }
  return { l, parties, events, stretches, changed, halted };
}

// Tells the news of the expeditions as moved. Returns the agents' trips as drawn, and who rides together.
function expeditions(keeper, list, trips, moved, now) {
  if (!moved) return { view: trips, company: null };
  const { l, parties, events, stretches, changed } = moved, visits = visitsAt(now);
  let { halted } = moved;
  for (const { s, e, members, ev } of parties) {
    for (const x of ev) tell(keeper, x, s);
    const trip = tripOf(e), news = accompany(l, e, trip, visits, now, stopAt(trip).place?.id ?? e.path[0]);
    for (const n of news) company_(keeper, n, s, e, members, now);
    if (news.length) halted = true;
  }
  if (stretches.length) chart(keeper, now, stretches);
  const news = halted || events.some((x) => x.kind !== "visit");
  if (news || changed) touched(news);
  const view = { ...trips }, company = new Map();
  for (const a of list) {
    const e = l.expeditions[l.spaces[a.space]?.expedition];
    if (!e) continue;
    view[a.address] = riding(trips[a.address], tripOf(e));
    company.set(a.address, e.id);
  }
  return { view, company };
}

// The layout's Pace option sets the pace for every expedition. Work already done keeps the pace it was done at.
function followPace(now) {
  const wanted = option("pace"), l = book.ledger;
  if (!l || book.readOnly || !PACES[wanted] || l.settings.pace === wanted) return;
  setPace(l, wanted, now);
  touched(true);
}

// The road now: every agent's trip, the chronicle, the charted map, the talk on the road and the book of the
// expeditions. `keeper` is the calling copy, whose own storage is kept up to date.
export function step(keeper, now = Date.now()) {
  const list = agents(), rev = revisionOf(list);
  if (last && last.rev === rev && now >= last.now && now - last.now < MOMENT) {
    openBook(keeper, now);
    amend(keeper, now, () => false);
    save(keeper, now);
    return last.road;
  }
  openBook(keeper, now);
  // The expeditions move first, so that what is told of an agent is told of where its party is.
  const moved = ride(list, now), rides = new Map(moved?.parties.flatMap(({ e, members }) => members.map((a) =>
    [a.address, { trip: tripOf(e), others: members.some((b) => b !== a && b.status === "working") }])));
  if (moved) amend(keeper, now, wipe);
  const { trips, events, fog, alerts } = advance(keeper, list, now, (a) => rides.get(a.address) ?? null);
  const { view, company } = expeditions(keeper, list, trips, moved, now);
  // Reconcile stops and absences at the previous rate before applying a new layout
  // default. Otherwise a saved running trip can gain a weekend on the first draw.
  followPace(now);
  const talks = meetings(keeper, list, now, screenOf, company ? {
    tripOf: (address) => view[address],
    together: (a, b) => company.has(a.address) && company.get(a.address) === company.get(b.address),
  } : {});
  listen(events, now);
  deliver(alerts, list, now);
  const visit = herald(keeper, now).at(-1);
  heraldFeasts(keeper, now, placeName);
  if (visit && !mapIsOpen(now) && window()?.visible) {
    notify({ title: `${visit.who.name} is on the Silk Road`, timeout: 15000, body: `Click to hear the tale · ${visit.who.role}`,
      action: { name: "mod.open", args: { name: "silk-road" } } });
  }
  save(keeper, now);
  last = { rev, now, road: { list, trips: view, events, fog, talks, book } };
  return last.road;
}

// Everything a copy has not yet saved, written as it closes.
export function close(keeper, now = Date.now()) {
  flush(keeper, now);
  save(keeper, now, true);
}

const change = (keeper, now, edit) => {
  if (!book.ledger || book.readOnly || edit(book.ledger) === false) return;
  touched(true);
  last = null;
  save(keeper, now);
};

// Choices made in the book: each changes the ledger, is saved at once, and is seen by every copy at the next step.
export const choose = {
  pace: (keeper, pace, now = Date.now()) => change(keeper, now, (l) => { setPace(l, pace, now); }),
  style: (keeper, style, now = Date.now()) => change(keeper, now, (l) => { l.settings.style = style; }),
  letter: (keeper, id, { read, choice }, now = Date.now()) => change(keeper, now, (l) => {
    const letter = l.letters[id];
    if (!letter) return false;
    if (read) letter.read = true;
    // A choice counts only until the fork is reached.
    if (choice && !letter.decided) letter.choice = choice;
  }),
  // Before it sets out, an expedition can take another journey: "jade", "discover" or "wander".
  departure: (keeper, id, { cargo, itinerary }, now = Date.now()) => change(keeper, now, (l) => {
    const e = l.expeditions[id];
    if (!e || e.km > e.start) return false;
    if (cargo) e.goods = cargo;
    if (itinerary) setOut(l, e, itinerary, now);
  }),
  // What comes after the present journey: "auto", "jade", "wander" or a place id (expedition.js queue).
  next: (keeper, id, choice, now = Date.now()) => change(keeper, now, (l) => {
    const e = l.expeditions[id];
    return !!e && queue(e, choice);
  }),
  continueWith: (keeper, spaceId, id, now = Date.now()) => change(keeper, now, (l) => {
    const s = l.spaces[spaceId];
    if (!s?.archived.includes(id)) return false;
    s.archived = [...s.archived.filter((x) => x !== id), s.expedition];
    s.expedition = id;
    Object.assign(l.expeditions[id], { at: now, runFrom: null, seen: {} });
  }),
};

export const letterText = (letter) => LETTERS[letter.letter];
