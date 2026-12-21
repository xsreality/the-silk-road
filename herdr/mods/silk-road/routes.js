// The network of roads, and the path each caravan takes through it. Every space lives in one of the eight home
// cities; its caravans ride from home to another of them and back, often by another way. A path is laid out as one
// line, so a caravan's place on it is a single number d, from 0 where it set out to 1 where it is bound.
import { PLACES, EDGES, HOMES, CLASSIC, LEGS } from "./scene.js";

export const PLACE = Object.fromEntries(PLACES.map((p) => [p.id, p]));
const LINKS = new Map();
EDGES.forEach((e, i) => {
  for (const [from, to] of [[e.a, e.b], [e.b, e.a]]) {
    if (!LINKS.has(from)) LINKS.set(from, []);
    LINKS.get(from).push({ to, edge: i, rev: from === e.b });
  }
});

export function hash(s) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}

// The home city of a space, the same for every copy of the mod.
export const homeOf = (space) => HOMES[hash(String(space ?? "")) % HOMES.length];

// The cheapest ways out of a, by weight(edge index, km), as far as b when it is given. to(p) is the path to p, or null
// when no road leads there; km(p) its length. Leaves of the map's edge are never passed through.
export function reach(a, weight, b = null) {
  const best = new Map([[a, 0]]), from = new Map(), done = new Set(), todo = [[0, a]];
  while (todo.length) {
    let k = 0;
    for (let i = 1; i < todo.length; i++) if (todo[i][0] < todo[k][0]) k = i;
    const [cost, n] = todo.splice(k, 1)[0];
    if (done.has(n)) continue;
    done.add(n);
    if (n === b) break;
    if (n !== a && PLACE[n]?.kind === "edge") continue;
    for (const l of LINKS.get(n) ?? []) {
      const c = cost + weight(l.edge, EDGES[l.edge].km);
      if (c < (best.get(l.to) ?? Infinity)) {
        best.set(l.to, c);
        from.set(l.to, [n, l.edge]);
        todo.push([c, l.to]);
      }
    }
  }
  const to = (p) => {
    if (p === a) return [a];
    if (!from.has(p)) return null;
    const path = [p];
    while (path[0] !== a) path.unshift(from.get(path[0])[0]);
    return path;
  };
  const km = (p) => {
    let sum = 0;
    for (let n = p; n !== a && from.has(n); n = from.get(n)[0]) sum += EDGES[from.get(n)[1]].km;
    return sum;
  };
  return { to, km };
}

const shortest = (a, b, weight) => reach(a, weight, b).to(b) ?? [a, b];

// The cheapest way between two places by distance.
const journeys = new Map();
export function journey(a, b) {
  const key = `${a}>${b}`;
  if (!journeys.has(key)) journeys.set(key, shortest(a, b, (_edge, km) => km));
  return journeys.get(key);
}

// How far along a path each of its places lies, in km: a quick measure that lays out no route.
export function kmAlong(path) {
  const out = [0];
  for (let i = 1; i < path.length; i++) {
    const { edge } = link(path[i - 1], path[i]);
    out.push(out[i - 1] + (edge < 0 ? 0 : EDGES[edge].km));
  }
  return out;
}

// The road between two neighbouring places, and whether it is walked backwards.
function link(a, b) {
  const l = (LINKS.get(a) ?? []).find((x) => x.to === b);
  return l ?? { edge: -1, rev: false };
}

// Where a caravan goes on its lap-th trip: out to another home city on even laps, home again on odd ones. Each caravan
// weighs the roads a little differently, so caravans spread over the network, and the way home shuns the way out.
const plans = new Map();
export function plan(address, home, lap) {
  const key = `${address}>${home}>${lap}`;
  if (plans.has(key)) return plans.get(key);
  const pair = Math.floor(lap / 2), others = HOMES.filter((h) => h !== home);
  const dest = others[hash(`${address}#${pair}`) % others.length];
  const jitter = (edge, salt) => 1 + 0.35 * ((hash(`${address}/${pair}/${salt}/${edge}`) % 1000) / 1000);
  const out = shortest(home, dest, (edge, km) => km * jitter(edge, "out"));
  let path = out;
  if (lap % 2) {
    const used = new Set(out.slice(1).map((n, i) => link(out[i], n).edge));
    path = shortest(dest, home, (edge, km) => km * jitter(edge, "home") * (used.has(edge) ? 1.6 : 1));
  }
  if (plans.size > 400) plans.clear();
  plans.set(key, path);
  return path;
}

// A path laid out as one line: its points (x, y, height, km from the start, hidden behind a ridge), its length, the
// places on it and how far along each lies, where it crosses rivers, the roads it is made of and the colour of the land
// beside it in each season. A route takes about 0.2 MB of the 256 MB all of Herdr's mods share, so only the ones last
// used are kept; a draw needs about one per agent.
export const ROUTES_KEPT = 40;
const routes = new Map();
export function routeOf(path) {
  const key = path.join(">");
  const kept = routes.get(key);
  if (kept) {
    routes.delete(key);
    routes.set(key, kept);
    return kept;
  }
  const pts = [], stops = [], cross = [], segs = [], tints = [];
  let km = 0;
  stops.push({ id: path[0], km: 0 });
  for (let i = 1; i < path.length; i++) {
    const { edge, rev } = link(path[i - 1], path[i]);
    if (edge < 0) continue;
    const e = EDGES[edge], line = rev ? [...e.pts].reverse() : e.pts, len = e.km;
    for (const [x, y, z, k, hid] of line.slice(pts.length ? 1 : 0)) pts.push([x, y, z, km + (rev ? len - k : k), hid]);
    for (const [k, river, ice] of e.cross ?? []) cross.push({ km: km + (rev ? len - k : k), river, ice });
    for (const [k, ...colours] of rev ? [...(e.tint ?? [])].reverse() : e.tint ?? []) tints.push([km + (rev ? len - k : k), colours]);
    segs.push({ edge, rev, k0: km, k1: km + len });
    km += len;
    stops.push({ id: path[i], km });
  }
  const r = { key, path, km: Math.max(km, 1), pts, segs, tints };
  r.stops = stops.map((s) => ({ ...PLACE[s.id], d: s.km / r.km, leg: LEGS[s.id] }));
  r.cross = cross.map((c) => ({ ...c, d: c.km / r.km }));
  const high = r.stops.filter((s) => s.kind === "pass").sort((a, b) => b.alt - a.alt)[0];
  r.pass = high && high.alt > 2000 ? high : null;
  routes.set(key, r);
  if (routes.size > ROUTES_KEPT) routes.delete(routes.keys().next().value);
  return r;
}

export const CLASSIC_ROUTE = routeOf(CLASSIC);

// The point d of the way along a route, which way the road runs there, and whether a ridge hides it.
export function along(route, d) {
  const pts = route.pts, k = Math.max(0, Math.min(1, d)) * route.km;
  if (pts.length < 2) {
    const p = PLACE[route.path[0]];
    return { x: p.x, y: p.y, east: false, nx: 0, ny: 1, hid: false, alt: p.alt };
  }
  let lo = 0, hi = pts.length - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (pts[mid][3] <= k) lo = mid; else hi = mid;
  }
  const [x0, y0, z0, k0, h0] = pts[lo], [x1, y1, z1, k1, h1] = pts[hi];
  const t = k1 > k0 ? Math.min(1, Math.max(0, (k - k0) / (k1 - k0))) : 0;
  const len = Math.hypot(x1 - x0, y1 - y0) || 1;
  return { x: x0 + (x1 - x0) * t, y: y0 + (y1 - y0) * t, east: x1 > x0, nx: -(y1 - y0) / len, ny: (x1 - x0) / len,
    hid: !!(h0 && h1), alt: z0 + (z1 - z0) * t };
}

// How far along the classic road the point of it nearest to p lies: where the status bar's small road shows a caravan.
export function classicD(p) {
  let best = Infinity, d = 0;
  for (const [x, y, , k] of CLASSIC_ROUTE.pts) {
    const dist = (x - p.x) ** 2 + (y - p.y) ** 2;
    if (dist < best) { best = dist; d = k / CLASSIC_ROUTE.km; }
  }
  return d;
}

// The places around d: the one nearest, the next one ahead, and the stretch of road being ridden.
export function stopAt(route, d) {
  const s = route.stops;
  let i = 0;
  while (i < s.length - 1 && s[i + 1].d <= d) i++;
  const next = s[Math.min(i + 1, s.length - 1)];
  const near = next.d - d < d - s[i].d ? next : s[i];
  return { near: near.name, place: near, next, prev: s[i], leg: s[i].leg ?? `On the road to ${next.name}` };
}

// The squares of the map a stretch of a route, from km a to km b, runs by: [edge, km0, km1] for each road in it.
export function stretches(route, a, b) {
  const out = [];
  for (const g of route.segs) {
    const lo = Math.max(a, g.k0), hi = Math.min(b, g.k1);
    if (hi < lo) continue;
    const e0 = lo - g.k0, e1 = hi - g.k0, len = g.k1 - g.k0;
    out.push(g.rev ? [g.edge, len - e1, len - e0] : [g.edge, e0, e1]);
  }
  return out;
}
