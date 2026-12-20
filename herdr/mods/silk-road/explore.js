// Journeys picked for what they pass: places never found first, then the ones longest unseen, away from where the
// other caravans ride. Worked out once, when a journey begins; the path it gives is kept.
import { PLACES, EDGES } from "./scene.js";
import { PLACE, reach, routeOf, hash } from "./routes.js";

const DAY = 86400000, SHORTEST = 500;
const TOWNS = PLACES.filter((p) => p.kind !== "edge");

// What passing a place is worth: a new one most, a known one more the longer it has gone unseen.
function worth(found, id, at) {
  const d = found[id];
  if (!d) return 10;
  if (d.last == null) return 2;
  const age = Math.max(0, at - d.last);
  return (2 * age) / (age + 14 * DAY);
}

// Roads to new places cost less and roads just ridden more; each caravan weighs them a little differently.
const weigh = (found, seed, avoid) => (edge, km) => {
  const e = EDGES[edge], fresh = !found[e.a] || !found[e.b];
  return km * (fresh ? 0.7 : 1) * (avoid?.has(edge) ? 1.6 : 1) * (1 + (0.15 * (hash(`${seed}/${edge}`) % 1000)) / 1000);
};

export const edgesOf = (path) => new Set(routeOf(path).segs.map((g) => g.edge));

// The way from a to b by the roads most worth riding, or null when none leads there.
export const wayTo = (a, b, { found, seed, avoid = null }) => reach(a, weigh(found, seed, avoid), b).to(b);

// What a path would show: the places on it never found, and the regions with nothing found yet.
export function newOn(found, path) {
  const places = path.slice(1).filter((id) => PLACE[id]?.kind !== "edge" && !found[id]);
  const known = new Set(Object.keys(found).map((id) => PLACE[id]?.land));
  return { places, regions: [...new Set(places.map((id) => PLACE[id].land))].filter((r) => !known.has(r)) };
}

// The journey out of `from` most worth riding, as { to, path, km }. A place another caravan is bound for (`taken`),
// or one in a region where another rides (`crowd`), counts for less. Worth is weighed against length, so the longest
// road does not always win; among the best few, the seed picks.
export function explore(from, { found, at, seed, crowd = new Set(), taken = new Set() }) {
  const r = reach(from, weigh(found, seed, null)), known = new Set(Object.keys(found).map((id) => PLACE[id]?.land)), scored = [];
  for (const p of TOWNS) {
    if (p.id === from) continue;
    const path = r.to(p.id), km = path && r.km(p.id);
    if (!path || km < SHORTEST) continue;
    let value = 0;
    const lands = new Set();
    for (const id of path.slice(1)) {
      const q = PLACE[id];
      if (q.kind === "edge") continue;
      value += worth(found, id, at);
      if (!known.has(q.land)) lands.add(q.land);
    }
    value += 25 * lands.size - (taken.has(p.id) ? 15 : 0) - (crowd.has(p.land) ? 20 : 0);
    scored.push({ to: p.id, path, km, score: value / (km / 1000 + 1) });
  }
  scored.sort((a, b) => b.score - a.score || (a.to < b.to ? -1 : 1));
  const best = scored.slice(0, 3);
  return best.length ? best[hash(seed) % best.length] : null;
}
