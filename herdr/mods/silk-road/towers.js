// The beacon towers of other machines on the map: where each stands, and the small ones and the dots along the road from
// it to a party with helpers there. The pictures and the sites are made by tools/beacon.py.
import { EDGES, LMS, PLACES, SITES } from "./scene.js";
import { SNOW_GRID, TOWERS, TOWER_SITES } from "./beacons.js";
import { along, journey, routeOf } from "./routes.js";

export const siteOf = (town) => { const [x, y] = TOWER_SITES[town]; return { x, y }; };

export const snowyAt = (x, y) => SNOW_GRID.rows[Math.floor(y / SNOW_GRID.cell)]?.[Math.floor(x / SNOW_GRID.cell)] === "1";

// The gap between two relay towers in km, and how far the last keeps from the party.
const GAP = 150, CLEAR = 45;
// A landmark's picture is mostly air in its upper corners.
const GROUNDS = Object.entries(LMS).map(([k, m]) => { const x = SITES[k][0] - m.ax, y = SITES[k][1] - m.ay; return [x + m.w * 0.06, y + m.h * 0.3, x + m.w * 0.94, y + m.h + 4]; });
const covers = (kind, t, p) => { const m = TOWERS[kind]; return p.x > t.x - m.ax && p.x < t.x - m.ax + m.w && p.y > t.y - m.ay && p.y < t.y - m.ay + m.h; };

// The real road from a machine's town to a party at d on its route: its length, and the route and km on it that lie k km
// from the town. What stands at a fixed k does not move as the party rides.
function wayTo(town, route, d) {
  let i = 0;
  while (i < route.stops.length - 2 && route.stops[i + 1].d <= d) i++;
  // The party is between two places: the way leads through whichever is nearer by road.
  const [way] = route.stops.slice(i, i + 2).map((stop) => {
    const road = stop.id === town ? null : routeOf(journey(town, stop.id)), km = road?.km ?? 0;
    return { stop, road, km, all: km + Math.abs(stop.d - d) * route.km };
  }).sort((a, b) => a.all - b.all);
  return { all: way.all, on: way.stop.d > d, at: (k) => k <= way.km ? [way.road, k] : [route, way.stop.d * route.km + Math.sign(d - way.stop.d) * (k - way.km)] };
}

// Whether that road goes on ahead of the party, rather than back the way it came.
export const leadsOn = (town, route, d) => wayTo(town, route, d).on;

// The dots that join a machine to a party, as far apart as those of a caravan's trail.
export function thread(town, route, d) {
  const way = wayTo(town, route, d), out = [];
  for (let k = 22; k < way.all; k += 22) {
    const [r, at] = way.at(k), { x, y } = along(r, at / r.km);
    out.push({ x, y, k });
  }
  return out;
}

// The small towers along the way.
export function relay(town, route, d) {
  const way = wayTo(town, route, d), out = [];
  for (let k = GAP; k < way.all - CLEAR; k += GAP) {
    const [r, at] = way.at(k);
    const seg = r.segs.find((g) => at >= g.k0 && at <= g.k1);
    if (!seg || EDGES[seg.edge].sea) continue;
    // Behind the road, so that whoever rides by passes in front.
    const p = along(r, at / r.km), back = p.ny > 0 ? -5 : 5, spot = { x: p.x + p.nx * back, y: p.y + p.ny * back, k, id: `${town}-${k}` };
    if (p.hid || covers("station", siteOf(town), spot) || PLACES.some((q) => covers("relay", spot, q))
      || GROUNDS.some(([x0, y0, x1, y1]) => spot.x > x0 && spot.x < x1 && spot.y > y0 && spot.y < y1)) continue;
    out.push(spot);
  }
  return out;
}
