// The book that outlives the agents: each space's expedition, the places it has found, its letters and its cargo.
// Kept under its own storage key beside the road's older record ("road", RECORD 2 in journey.js), which it never
// changes, so an older version of the mod still finds its journeys if this one is rolled back.
import { PLACES, EDGES, KM_PER_HOUR } from "./scene.js";
import { PLACE, plan, routeOf } from "./routes.js";

export const SCHEMA = 3;
export const KEY = "ledger";
const HOUR = 3600000;
// The places and roads the saved routes refer to. A save from another world is read, its unknown places set aside.
export const DATASET = `${PLACES.length}p${EDGES.length}e`;
// Working hours a caravan takes to ride the reference crossing, Chang'an to Constantinople, at each pace.
export const PACES = { express: 1, caravan: 4, traveller: 8, expedition: 40, pilgrimage: 160 };
export const rateOf = (pace) => KM_PER_HOUR / ((PACES[pace] ?? PACES.express) * HOUR);
// Routine progress is saved at most this often; discoveries, letters and choices at once.
export const SAVE_EVERY = 30000;

const finite = (x) => typeof x === "number" && Number.isFinite(x);
const knownPath = (path) => Array.isArray(path) && path.length > 0 && path.every((id) => PLACE[id]);

export function empty(now, { pace = "expedition", origin = null } = {}) {
  return { schema: SCHEMA, revision: 0, savedAt: now, dataset: DATASET, origin, settings: { pace, style: "expedition" },
    spaces: {}, expeditions: {}, discoveries: {}, letters: {}, cargo: {}, journal: [], legacy: {}, seen: [] };
}

// What is wrong with a ledger, as sentences; empty when it can be trusted.
export function problems(l) {
  const out = [];
  if (!l || typeof l !== "object") return ["not a record"];
  if (l.schema !== SCHEMA) out.push(`schema ${l.schema}, expected ${SCHEMA}`);
  if (!finite(l.revision) || l.revision < 0) out.push("revision is not a count");
  if (!PACES[l.settings?.pace]) out.push(`unknown pace ${l.settings?.pace}`);
  for (const key of ["spaces", "expeditions", "discoveries", "letters", "cargo", "legacy"]) {
    if (!l[key] || typeof l[key] !== "object" || Array.isArray(l[key])) out.push(`${key} is missing`);
  }
  if (!Array.isArray(l.journal)) out.push("journal is missing");
  for (const e of Object.values(l.expeditions ?? {})) {
    for (const f of ["km", "start", "at", "rate", "worked", "lap"]) if (!finite(e[f])) out.push(`expedition ${e.id}: ${f} is not a number`);
    if (!knownPath(e.path)) out.push(`expedition ${e.id}: unknown places on its path`);
    if (finite(e.km) && finite(e.start) && e.km < e.start - 1e-6) out.push(`expedition ${e.id}: behind the start of its leg`);
    if (e.runFrom != null && !finite(e.runFrom)) out.push(`expedition ${e.id}: runFrom is not a time`);
  }
  for (const [id, d] of Object.entries(l.discoveries ?? {})) {
    if (!PLACE[id]) out.push(`discovery of an unknown place ${id}`);
    if (!finite(d.count) || d.count < 1) out.push(`discovery ${id}: count`);
  }
  return out;
}

// Why a trip of the older record cannot be carried over, or null when it can.
function flaw(t) {
  if (!t || typeof t !== "object") return "not a trip";
  for (const f of ["worked", "km", "start", "lap"]) if (!finite(t[f])) return `${f} is not a number`;
  if (!Number.isInteger(t.lap) || t.lap < 0) return "lap is not a count";
  if (!PLACE[t.home]) return "unknown home";
  if (!knownPath(t.path)) return "unknown places on its path";
  if (t.km < t.start - 1e-6) return "behind the start of its leg";
  return null;
}

// The places a trip of the older record really rode past, worked out from its route and distance: every lap before
// this one, and this one as far as it has come. Its home at the very start is not a visit.
export function crossedBy(address, t) {
  const seen = new Map();
  let start = 0;
  for (let lap = 0; lap <= t.lap; lap++) {
    const path = lap === t.lap ? t.path : plan(address, t.home, lap), r = routeOf(path);
    const from = lap === t.lap ? t.start : start;
    for (const s of r.stops) {
      const at = from + s.d * r.km;
      if (at > 1e-6 && at <= t.km + 1e-6 && PLACE[s.id].kind !== "edge") seen.set(s.id, (seen.get(s.id) ?? 0) + 1);
    }
    start = from + r.km;
  }
  return seen;
}

// A new ledger from the road's older record, which is only read. Each trip is kept whole as a legacy journey, to
// continue as its space's expedition when its agent is seen again; a trip that cannot be trusted is kept as it was.
// The places those trips really passed are the first discoveries, with no date: nothing is guessed from the fog.
export function migrate(road, now) {
  const l = empty(now, { pace: "express", origin: { from: "road", record: road?.record ?? null, at: now } });
  for (const [address, t] of Object.entries(road?.trips ?? {})) {
    const why = flaw(t);
    if (why) { l.legacy[address] = { address, invalid: why, raw: JSON.stringify(t).slice(0, 20000) }; continue; }
    l.legacy[address] = { address, home: t.home, worked: t.worked, waited: t.waited ?? 0, km: t.km, lap: t.lap, start: t.start,
      path: [...t.path], back: !!t.back, keepsakes: Object.keys(t.keepsakes ?? {}), cargo: [...(t.cargo ?? [])], attached: null };
    for (const [id, n] of crossedBy(address, t)) {
      const d = l.discoveries[id] ??= { first: null, last: null, count: 0, expeditions: [], legacy: true };
      d.count += n;
    }
  }
  return l;
}

// Reads a copy's ledger. Returns { ledger, note }: a note says what went wrong in words a person can act on.
// A newer schema is left untouched and read only; a damaged one is kept aside under "ledger.damaged" before
// anything replaces it; with none, the older road record is carried over.
export function read(storage, now) {
  const raw = storage.getItem(KEY);
  if (raw != null) {
    let l = null;
    try { l = JSON.parse(raw); } catch { /* damaged: below */ }
    if (l && finite(l.schema) && l.schema > SCHEMA) {
      return { ledger: null, readOnly: true, note: `Your journeys were saved by a newer version of The Silk Roads (schema ${l.schema}). They are left as they are; update the mod to see them.` };
    }
    const bad = l ? problems(l) : ["not readable"];
    if (!bad.length) return { ledger: l, note: null };
    if (storage.getItem(`${KEY}.damaged`) == null) storage.setItem(`${KEY}.damaged`, raw);
    const fresh = fromRoad(storage, now);
    return { ledger: fresh, note: `Part of the saved journeys could not be read (${bad[0]}). A copy is kept as "${KEY}.damaged", and the journeys were rebuilt from the road's record.` };
  }
  return { ledger: fromRoad(storage, now), note: null };
}

function fromRoad(storage, now) {
  let road = null;
  try { road = JSON.parse(storage.getItem("road") ?? "null"); } catch { road = null; }
  if (!road || road.record !== 2) return empty(now);
  const l = migrate(road, now);
  l.origin.stamp = road.stamp ?? 0;
  return l;
}

// Writes the ledger, then reads it back and checks it before saying it is saved. A copy whose storage holds a newer
// revision than this one is not overwritten: the caller should read it instead. Returns "saved", "stale" or "failed".
export function write(storage, ledger, now) {
  const stored = Number(storage.getItem(`${KEY}.revision`) ?? -1);
  if (stored > ledger.revision) return "stale";
  const next = { ...ledger, revision: ledger.revision + 1, savedAt: now };
  try {
    // Checked under a scratch key first, so a write that goes wrong never replaces the last good save.
    const text = JSON.stringify(next);
    storage.setItem(`${KEY}.next`, text);
    const back = JSON.parse(storage.getItem(`${KEY}.next`));
    if (back.revision !== next.revision || problems(back).length) return "failed";
    storage.setItem(KEY, text);
    storage.setItem(`${KEY}.revision`, String(next.revision));
    storage.removeItem(`${KEY}.next`);
  } catch {
    return "failed";
  }
  ledger.revision = next.revision;
  ledger.savedAt = now;
  return "saved";
}
