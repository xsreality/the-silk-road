// A side view of the selected agent's actual road. Geographic layers use distance;
// the gait and repeating roadside use a local animation clock and never advance a trip.
import { div, image, svg, PathBuilder } from "gpui-kit";
import { h_flex } from "gpui-base";
import { EDGES, LANDMARKS, SPRITES } from "./scene.js";
import { LIT_SITES } from "./ride-sites.js";
import { WALK, FRAMES, CAMP } from "./ride-walk.js";
import { along, stopAt, CLASSIC_ROUTE } from "./routes.js";
import { NPCS, hash } from "./encounters.js";
import { routeFor } from "./journey.js";
import { SERIF, BRONZE, GOLD, PARCH, INK, button } from "./palette.js";

const ART = "mods/silk-road/art";
const marks = new Map(LANDMARKS.map((m) => [m.place, m]));
const seasons = ["spring", "summer", "autumn", "winter"];
const clamp = (x) => Math.min(1, Math.max(0, x));
const nearest = (items, distance) => items.reduce((best, item) =>
  !best || distance(item) < distance(best) ? item : best, null);
// Their land label follows who lived there, for the talk heard on the road. The ground is grass or mountain valley.
const GRASSLAND = new Set(["suyab", "karakol", "naryn", "xining"]);
// How each land builds its farms and hamlets; the herders of the grasslands, the Gobi and the Pamir live in yurts.
const HOUSES = { china: "tile", tibet: "tibet", india: "india", syria: "stone", anatolia: "terracotta", rome: "terracotta",
  gobi: "yurts", pamir: "yurts" };
const housing = (l) => GRASSLAND.has(l.next.id) || GRASSLAND.has(l.prev.id) ? "yurts" : HOUSES[l.next.land] ?? "adobe";

export function landscape(trip, season) {
  const route = routeFor(trip), d = trip.d ?? 0, km = d * route.km;
  const seg = route.segs.find((s) => km < s.k1) ?? route.segs.at(-1);
  const edge = seg && EDGES[seg.edge];
  const progress = seg ? clamp((km - seg.k0) / (seg.k1 - seg.k0)) : 0;
  const fraction = seg?.rev ? 1 - progress : progress;
  const { place, prev, next } = stopAt(route, d);
  const altitude = along(route, d).alt;
  const offset = (p) => p.d * route.km - km;
  const river = nearest(route.cross, (p) => Math.abs(offset(p)));
  const stop = nearest(route.stops, (p) => Math.abs(offset(p)));
  const tint = nearest(edge?.tint ?? [], (t) => Math.abs(t[0] - fraction * edge.km));
  const rgb = tint?.[seasons.indexOf(season) + 1]?.match(/[a-f0-9]{2}/gi)?.map((x) => parseInt(x, 16));
  const [red, green, blue] = rgb ?? [160, 130, 80];
  const snow = altitude > 4250 || (season === "winter" && altitude > 1900) || (blue > 155 && green > 165 && red > 165);
  const biome = edge?.sea ? "sea" : snow ? "snow" : altitude > 2650 ? "alpine"
    : green > red * 1.03 || place.land === "india" ? "fields"
    : ["gobi", "tarim"].includes(place.land) && !GRASSLAND.has(place.id)
      || red > 185 && red > green*1.17 && place.land !== "anatolia" ? "dunes" : "steppe";
  // Include the approach from the Mesopotamian plain before Kermanshah
  // becomes the nearest stop. Keep the same landscape on the return journey.
  const persian = place.land === "persia" || (edge && [edge.a, edge.b].includes("kermanshah")
    && [edge.a, edge.b].includes("baghdad"));
  const persianGrass = persian && (biome === "steppe" || biome === "fields");
  const terrain = persianGrass ? `persia-${season}` : biome;
  const valley = persianGrass ? `${terrain}-${altitude >= 650 ? "zagros" : "plain"}` : biome;
  return { edge, rev: !!seg?.rev, fraction, prev, next, biome, terrain, valley, altitude, distance: (trip.start ?? 0) + km, remaining: Math.max(0, offset(next)),
    crossing: river && Math.abs(offset(river)) < 40 ? { ...river, delta: offset(river) } : null,
    site: stop && Math.abs(offset(stop)) < 55 ? { ...stop, delta: offset(stop), mark: marks.get(stop.id) } : null };
}

// Each kind of land holds a stretch of the road. Stretches within REACH km either side are found on a fixed km grid
// and their ends refined by halving, so they hold still as the trip moves. from and to are km from the traveller.
// REACH is wide enough that a short strip's far end, which sizes the drying steps, is found before they come into view.
const REACH = 75, GRID = 3;
const kindOf = (l) => `${l.edge?.a}>${l.edge?.b}|${l.biome}|${l.terrain}|${l.valley}`;
export function lands(trip, season) {
  const route = routeFor(trip), total = route.km, k0 = clamp(trip.d ?? 0) * total;
  const at = (k) => landscape({ ...trip, d: clamp(k / total) }, season);
  if (!total) return [{ land: at(0), from: -Infinity, to: Infinity }];
  const lo = Math.max(0, k0 - REACH), hi = Math.min(total, k0 + REACH);
  const marks = [lo];
  for (let k = Math.ceil(lo / GRID) * GRID; k < hi; k += GRID) if (k > lo) marks.push(k);
  marks.push(hi);
  // A strip narrower than the grid can fall between marks. It is then skipped at every position, not just some.
  const runs = [{ from: lo, land: at(lo) }];
  for (let i = 1; i < marks.length; i++) {
    const land = at(marks[i]), was = kindOf(runs.at(-1).land);
    if (kindOf(land) === was) continue;
    let a = marks[i-1], b = marks[i];
    for (let j = 0; j < 12; j++) { const m = (a+b)/2; if (kindOf(at(m)) === was) a = m; else b = m; }
    runs.push({ from: b, land });
  }
  return runs.map((r, i) => ({ land: r.land, from: i ? r.from - k0 : -Infinity, to: i + 1 < runs.length ? runs[i+1].from - k0 : Infinity }));
}

// Between green land and the dunes the ground dries in steps a few km wide, centred where the land changes.
// Steps take at most a third of the land either side, so a short strip between two changes keeps its own middle.
const DRY = ["fields", "steppe", "dust", "barren", "sand", "dunes"], STEP = 6;
const dryness = (l) => l.terrain.startsWith("persia-") ? 1 : DRY.indexOf(l.terrain);
export function drying(mix) {
  const extent = (i, dir) => {
    let j = i;
    while (mix[j + dir] && mix[j + dir].land.terrain === mix[i].land.terrain) j += dir;
    return dir < 0 ? mix[i].to - mix[j].from : mix[j].to - mix[i].from;
  };
  const steps = [];
  for (let i = 1; i < mix.length; i++) {
    const a = dryness(mix[i-1].land), b = dryness(mix[i].land);
    if (a < 0 || b < 0 || Math.abs(a - b) < 2) continue;
    const names = a < b ? DRY.slice(a + 1, b) : DRY.slice(b + 1, a).reverse();
    const at = mix[i].from, half = Math.min(names.length*STEP/2, extent(i-1, -1)/3, extent(i, 1)/3), w = 2*half/names.length;
    names.forEach((step, k) => steps.push({ step, from: at - half + k*w, to: at - half + (k+1)*w }));
  }
  const pieces = [...steps];
  for (const m of mix) {
    let { from, to } = m;
    for (const s of steps) if (s.from < to && s.to > from) {
      if (s.from <= from) from = Math.max(from, s.to); else to = Math.min(to, s.from);
    }
    if (to > from) pieces.push({ land: m.land, from, to });
  }
  pieces.sort((p, q) => p.from - q.from);
  return pieces.map((p, i) => ({ ...p, land: p.land ?? (mix.find((m) => p.from < m.to) ?? mix.at(-1)).land,
    from: i ? p.from : -Infinity, to: i + 1 < pieces.length ? p.to : Infinity }));
}

// The map's sprite names for the side-view walkers drawn here.
const LOOKS = { camel: "camel-rider", horse: "horse-rider", packcamel: "camel-pack", packhorse: "horse-pack",
  "hero-camel": "camel-lead", "hero-horse": "horse-lead", monk: "monk" };

// One tick draws one scene. No native loops or transitions survive between ticks.
export const FRAME = 160;
// Seconds per stride: one frame of the walk per redraw.
const CYCLE = FRAME * FRAMES / 1000;
export function rideAlong({ trip, agent, name, kind, season, sky, width, height, elapsed, leave,
  now = 0, still = false, company = [], said = new Map(), talks = [], visit = null }) {
  const mix = lands(trip, season);
  const here = landscape(trip, season);
  const { edge, fraction, prev, next, biome, altitude, distance, remaining, crossing, site } = here;
  const sea = biome === "sea", working = agent.status === "working", blocked = agent.status === "blocked";
  const phase = working ? elapsed / 1000 : 0;
  // One frame of the walk is a twelfth of a stride. The road moves the same distance a frame, so planted feet hold.
  const step = Math.floor(phase / CYCLE * FRAMES);
  const scale = height / 180, span = width / scale, layers = [];
  // Trees, crossings and buildings share one ground coordinate. A landmark's
  // offset from its grove is constant through the approach, stop and departure.
  const unitsPerKm = span*.017 + 2, lead = span*.46;
  const scroll = Math.round(distance * unitsPerKm * scale) / scale;
  const groundX = delta => span*.68 + (distance + delta)*unitsPerKm - scroll;
  // Where one land meets the next, the next comes in from ahead and moves with the ground, as on a real road.
  // The meeting edge winds across the rows in thin bands, the same at every redraw, and leans so that the
  // near ground changes first and the far ground after it.
  const BAND = 4;
  const wave = (id, y) => {
    const h = hash(String(id));
    const tongue = (k) => hash(`${id}:${k}`) % 1000/1000 - .5, band = Math.floor(y/BAND);
    return 16*Math.sin(y*.07 + h % 628/100) + 6*Math.sin(y*.23 + (h >> 10) % 628/100) + (180 - y)*.6
      + 30*tongue(band) + 16*tongue(band >> 1) * (band & 1 ? 1 : -1);
  };
  const clipped = (l, r, y0, y1, draw) => {
    l = Math.max(0, l); r = Math.min(span, r);
    if (r <= l) return;
    const box = { l, y0, r, children: [] };
    draw(box);
    const [L, T] = [Math.round(l*scale), Math.round(y0*scale)], w = Math.round(r*scale) - L;
    if (box.children.length && w > 0) layers.push(div().absolute().left(L).top(T).w(w).h(Math.round(y1*scale) - T)
      .overflow_hidden().children(box.children));
  };
  const stretch = (start, end, [top, bottom], draw) => {
    if (!start && !end) return draw(null);
    for (let y = top; y < bottom; y += BAND)
      clipped(start ? start.x + wave(start.id, y) : 0, end ? end.x + wave(end.id, y) : span, y, Math.min(bottom, y + BAND), draw);
  };
  const tile = (src, x, y, w, h, opacity = 1, box = null) => {
    if (opacity <= 0 || x >= span || x+w <= 0 || box && (x >= box.r || x+w <= box.l)) return;
    const el = image(`${ART}/${src}.png`).absolute().left(Math.round(x*scale) - (box ? Math.round(box.l*scale) : 0))
      .top(Math.round(y*scale) - (box ? Math.round(box.y0*scale) : 0)).w(Math.ceil(w*scale)).h(Math.ceil(h*scale)).opacity(opacity);
    (box ? box.children : layers).push(el);
  };
  // A plane of the ground in stretches of land; its edges move with the trees, at the distance the stretch begins.
  // rows is the band of the picture the plane draws in: the dune crests rise to row 53 and the dunes road to 116.
  const edgeAt = (km) => ({ x: lead + km*unitsPerKm, id: Math.round((distance + km)*100) });
  const pieces = drying(mix);
  const plane = (layer, offset, rows) => {
    const look = (p) => p.step ?? (layer === "valley" ? p.land.valley : p.land.terrain), runs = [];
    for (const p of pieces) {
      if (runs.length && look(runs.at(-1)) === look(p)) runs.at(-1).to = p.to;
      else runs.push({ ...p });
    }
    for (const run of runs) stretch(run.from > -Infinity && edgeAt(run.from), run.to < Infinity && edgeAt(run.to), rows, (box) => {
      for (let x = -(offset % 767); x < span; x += 767) tile(`ride/${layer}-${look(run)}`, x, 0, 768, 180, 1, box);
    });
  };
  const landAt = (km) => (mix.find((m) => km < m.to) ?? mix.at(-1)).land;
  const groundAt = (km) => { const p = pieces.find((p) => km < p.to) ?? pieces.at(-1); return p.step ?? p.land.terrain; };
  const veil = (color, opacity) => {
    if (opacity > .01) layers.push(div().absolute().left(0).top(0).w(width).h(height).bg(color).opacity(opacity));
  };
  const glow = Math.max(sky.dawn, sky.dusk), night = sky.night * (1 - glow*.76);
  // Images keep their proportions in their box, so wide views repeat the sky and scale the ridge evenly.
  // Repeats overlap by a unit: a scaled picture's outermost pixels blend with the clear space beyond it.
  const skies = Math.ceil(span / 768) + 1, grow = Math.max(1, span / 768);
  for (const [light, alpha] of [["day", 1], ["dusk", glow], ["night", night]])
    for (let i = 0; i < skies; i++) tile(`ride/sky-${light}`, (span - skies*767)/2 + i*767, 0, 768, 180, alpha);
  const sunX = span * (sky.hour < 12 ? .28 : .72);
  tile("ride/sun", sunX-48, 35+glow*32-48, 96, 96, 1-night);
  if (night > .5) layers.push(div().absolute().left(width*.72).top(height*.18).w(10*scale).h(10*scale)
    .rounded(100).bg("#ffedc8").opacity(night*(.3+.7*sky.moonlight)));
  // Each road's mountains sink to the plain past its towns, where the next road's rise; the two overlap there,
  // so one range gives way to the next. TAPER matches tools/ride_scenery.py.
  if (!sea) {
    const TAPER = 80, route = routeFor(trip), km = clamp(trip.d ?? 0) * route.km;
    route.segs.forEach((g, j) => {
      const e = EDGES[g.edge], travel = Math.min(1500, Math.max(120, Math.round(e.km))), progress = (km - g.k0) / (g.k1 - g.k0);
      const left = (span - 768*grow)/2 - progress*travel*grow, from = left + (384 - TAPER)*grow, to = left + (384 + travel + TAPER)*grow;
      if (e.sea || to < 0 || from > span) return;
      clipped(j ? from : -Infinity, j < route.segs.length - 1 ? to : Infinity, 0, 112, (box) =>
        tile(`ride/ridge-${e.a}-${e.b}`, left, 112 - 112*grow, (768+travel)*grow, 112*grow, 1, box));
    });
  }
  // The valley hides the foot of the site. Its lowest horizon is at row
  // 83 in dunes, 102 in Persia and 106 elsewhere (180-unit canvas).
  const landmark = site?.mark;
  if (landmark && !sea) {
    const file = `ride/site-${landmark.key}`;
    const cliff = landmark.key === "bisotun";
    const w = cliff ? 230 : 128, h = cliff ? 80 : 64;
    const ground = landAt(site.delta), shown = groundAt(site.delta);
    const base = shown === "dunes" ? 84 : shown.startsWith("persia-") ? 103 : 107;
    const x = groundX(site.delta) - w/2;
    tile(ground.biome === "snow" ? file+"-snow" : file, x, base-h, w, h);
    if (LIT_SITES.has(landmark.key)) tile(file+"-lit", x, base-h, w, h, sky.night);
  }
  plane("valley", scroll, [52, 180]);
  if (crossing && !sea) tile("ride/river", groundX(crossing.delta)-130, 98, 260, 34);
  // Away from the towns a farm or hamlet stands back from the road every so often, a little farther or nearer.
  if (!sea) {
    const EVERY = 18, route = routeFor(trip), km = clamp(trip.d ?? 0) * route.km, way = (trip.path ?? []).join(">");
    for (let k = Math.floor((km - 30) / EVERY); k * EVERY < km + 30; k++) {
      const roll = hash(`hamlet:${way}:${k}`), delta = k*EVERY + (roll >>> 4) % 10 - km;
      if (roll % 10 < 4 || site && Math.abs(delta - site.delta) < 30 || crossing && Math.abs(delta - crossing.delta) < 8) continue;
      const land = landAt(delta);
      if (["dunes", "sand", "sea"].includes(groundAt(delta))) continue;
      const far = (roll >>> 8) % 3, size = [.7, .85, 1][far], foot = [110, 114, 119][far];
      tile(`ride/hamlet-${housing(land)}-${(roll >>> 12) % 3}`, groundX(delta) - 50*size, foot - 44*size, 100*size, 44*size);
    }
  }
  if (site && !landmark && !sea && ["city", "town", "port"].includes(site.kind)) {
    tile(site.land === "china" ? "ride/village-tile" : "ride/village-adobe", groundX(site.delta)-90, 62, 180, 60);
  }
  const unit = Math.min(1, span/445);
  // The road moves by the lead's stride, so its planted feet stay put.
  const leader = WALK[kind === "monk" ? "monk" : `${kind}-lead`] ?? WALK["camel-lead"], pace = leader.stride/FRAMES * unit;
  plane("road", Math.floor(step * pace), [112, 180]);
  const sprite = (id, x, size, index) => {
    const pose = Math.floor(phase*2.5+index*.5) % 2;
    const frame = pose ? "b" : "a";
    const h = size*unit, w = h * SPRITES[id].w/SPRITES[id].h;
    const ground = 148 + index%2*3;
    if (!sea) layers.push(div().absolute().left((x-w*.6)*scale).top((ground-3)*scale)
      .w(w*scale).h(4*scale).rounded(100).bg("#42263575"));
    tile(`${id}-${frame}-r`, x-w/2, ground-h-pose, w, h);
  };
  // A walking animal or person from its frame of the stride, standing on the ground line; its rope and banner points.
  const beast = (look, x, ground, f, size = 1, east = true) => {
    const k = WALK[look], u = unit*size, w = k.w*u, h = k.h*u;
    const left = x - (east ? k.ox : k.w - k.ox)*u, top = ground - k.oy*u;
    if (size === 1) layers.push(div().absolute().left((x - w*.3)*scale).top((ground - 2)*scale)
      .w(w*.6*scale).h(4*scale).rounded(100).bg("#42263555"));
    tile(`ride/walk-${look}-${f === FRAMES ? "still" : f}${east ? "" : "-l"}`, left, top, w, h);
    const at = (name) => [left + (east ? k[name][0] : k.w - k[name][0])*u, top + k[name][1]*u];
    return { head: at("head"), tail: at("tail"), pole: at("pole"), top: at("top") };
  };
  // A lead rope hangs from the follower's head to the back of the animal it follows, whichever way they face.
  const rope = (a, b, braided, size = 1) => {
    const [[ax, ay], [bx, by]] = a[0] <= b[0] ? [a, b] : [b, a];
    if (bx - ax <= 3) return;
    const u = unit*size, sag = 5*u, left = ax - 2, top = Math.min(ay, by) - 2, w = bx - ax + 4, h = Math.abs(by - ay) + sag + 4;
    const pts = Array.from({ length: 9 }, (_, i) => {
      const t = i/8;
      return [(ax + (bx - ax)*t - left)*scale, (ay + (by - ay)*t + sag*4*t*(1 - t) - top)*scale];
    });
    for (const [width, color] of braided ? [[2.6, "#391e22"], [1.2, "#e7ac59"]] : [[1.6, "#583425"]])
      layers.push(globalThis.window.paint_path(PathBuilder.stroke(width*u*scale/2).add_polygon(pts, false).build(), color)
        .absolute().left(left*scale).top(top*scale).w(w*scale).h(h*scale));
  };
  // Others on this stretch walk the far lane. Agents stand at their real distance. The road's caravans and the
  // traveller of history move too fast for a walk at this scale, so they pass at walking pace when the map has them pass.
  const clock = still ? 0 : now / 1000;
  const walker = (look, x, east, moving, ground = 137) => {
    const f = moving ? Math.floor(clock / CYCLE * FRAMES) % FRAMES : FRAMES;
    return beast(look, x, ground, f, .7, east);
  };
  // A caravan of animals roped head to tail, led on foot by a guide or a monk holding the first one's rope.
  const caravan = (who, x, east, count, moving) => {
    const back = east ? -1 : 1, horse = who.endsWith("horse"), gap = (horse ? 80 : 92)*.7*unit;
    const train = [];
    for (let i = count-1; i > 0; i--) train.push(walker(LOOKS[horse ? "packhorse" : "packcamel"], x + back*i*gap, east, moving));
    const head = walker(LOOKS[who], x, east, moving);
    [...train, head].forEach((b, i, all) => { if (i) rope(all[i-1].head, b.tail, horse, .7); });
    if (who === "monk") return head.top[1];
    const guide = walker("guide", head.head[0] - back*26*.7*unit, east, moving, 139);
    rope(head.head, guide.head, horse, .7);
    return head.top[1];
  };
  const passing = (since, east) => {
    const speed = 10 + (east ? -4 : 14);
    return lead + (east ? 1 : -1) * since * Math.max(6, speed);
  };
  const roadfolk = () => {
    if (!edge) return;
    const x0 = fraction*edge.km, ahead = here.rev ? -1 : 1, seen = (x) => x > -120 && x < span+120;
    let behind = 0;
    for (const o of company) {
      const l = o.trip && landscape(o.trip, season);
      if (!l || l.edge !== edge) continue;
      const delta = (l.fraction*edge.km - x0) * ahead;
      const x = Math.abs(delta) < 1 ? lead - (250 + 130*behind++)*unit : groundX(delta);
      if (!seen(x)) continue;
      const moving = o.status === "working", top = caravan(o.kind === "monk" ? "monk" : `hero-${o.kind}`, x, l.rev === here.rev,
        o.kind === "monk" ? 1 : 2, moving && !still);
      if (!moving && o.status !== "blocked") tile("tent", x+30*unit, 137-34*unit, 46*unit, 34*unit);
      if (said.has(o.address)) talk.push({ id: `ride-say-${o.address}`, text: said.get(o.address), x, y: top - 3 });
    }
    // A camp redraws every few seconds, too seldom for anyone to walk past it.
    if (still || !working) return;
    // The seconds since the mover's line along its route crossed this point, nearest of three laps or rides.
    const onRoute = (route) => {
      const g = route.segs.find((q) => EDGES[q.edge] === edge);
      return g && { d: (g.k0 + (g.rev ? edge.km - x0 : x0)) / route.km, dir: ahead * (g.rev ? -1 : 1) };
    };
    const classic = onRoute(CLASSIC_ROUTE);
    if (classic) NPCS.forEach((n, i) => {
      const t = (n.dir > 0 ? classic.d - n.from : n.to - classic.d) / (n.to - n.from);
      if (t < 0 || t > 1) return;
      const lap = Math.floor(now / n.period + n.phase);
      const since = [lap-1, lap, lap+1].map((L) => (now - (L + t - n.phase) * n.period) / 1000)
        .reduce((a, b) => Math.abs(b) < Math.abs(a) ? b : a);
      const east = n.dir === classic.dir, x = passing(since, east);
      if (!seen(x)) return;
      const top = caravan(n.kind, x, east, n.train, true);
      if (said.has(`npc:${i}`)) talk.push({ id: `ride-say-npc-${i}`, text: said.get(`npc:${i}`), x, y: top - 3 });
    });
    const famous = visit && onRoute(visit.route);
    if (famous && visit.t < 1) {
      const since = (visit.t - famous.d) * visit.left / (1 - visit.t) / 1000, east = famous.dir > 0;
      const x = passing(since, east);
      if (seen(x)) {
        const top = walker(LOOKS[visit.who.kind], x, east, true).top[1];
        if (said.has("famous")) talk.push({ id: "ride-say-famous", text: said.get("famous"), x, y: top - 3, gold: true });
      }
    }
    // Townsfolk, innkeepers, herders and ferrymen speaking with this traveller come to the roadside.
    for (const t of talks) {
      if (!t.lines.some(([who]) => who === agent.address)) continue;
      for (const [who] of t.lines) {
        if (!said.has(who) || !/^(stop|inn|herd|bridge):/.test(who)) continue;
        const spot = who.startsWith("bridge:") && crossing ? groundX(crossing.delta) : site ? groundX(site.delta) - 40 : lead + 170*unit;
        const x = Math.max(lead + 90*unit, Math.min(span - 20, spot)), look = `folk-${hash(who) % 3}`;
        const h = SPRITES[look].h * 3.2 * unit, w = h * SPRITES[look].w / SPRITES[look].h;
        tile(`${look}-${Math.floor(clock*1.4) % 2 ? "b" : "a"}`, x-w/2, 139-h, w, h);
        talk.push({ id: `ride-say-${who}`, text: said.get(who), x, y: 139-h-3 });
      }
    }
  };
  const talk = [];
  if (!sea) roadfolk();
  const camped = !working && !blocked && !sea;
  // A night's camp: the animals couched or grazing unsaddled, the goods off their backs, the traveller at the fire.
  // The camp spans about 560 units, so a narrow view draws it smaller rather than cutting it off.
  const cu = Math.min(unit, span/560), fireX = lead + 100*cu, seat = { x: lead + 50*cu, y: 148 - 30*cu };
  // A camp piece at its own size, its left edge at x and its foot on the ground; facing pieces end in -r when facing right.
  const piece = (name, x, foot = 148) => {
    const [w, h] = CAMP[name.replace(/-r$|-\d$/, "")];
    tile(`ride/${name}`, x, foot - h*cu, w*cu, h*cu);
    return w*cu;
  };
  const pitch = () => {
    const roll = hash(`${agent.address}:${Math.round(distance)}`), u = cu, g = 148;
    const felt = ["tarim", "gobi", "sogdiana", "pamir", "tibet"].includes(next.land);
    const home = piece(felt ? "camp-yurt" : "camp-tent", lead + 140*u, g - 4);
    if (kind !== "monk") tile("ride/pennant-0", lead + 140*u + home + 4*u, g - 74*u, 62*u, 70*u);
    piece("camp-lantern", lead + 126*u);
    const beast = kind === "horse" ? "camp-horse" : "camp-camel";
    piece(`${beast}-r`, lead - 255*u);
    piece(`${beast}${roll % 2 ? "" : "-r"}`, lead - 170*u, g + 3);
    if (kind !== "monk") piece(`${beast}-lead`, lead - 90*u, g + 1);
    piece("camp-bags", lead - 8*u, g + 2);
    piece("camp-rug", lead + 30*u, g + 5);
    piece(kind === "monk" ? "camp-sitter-monk-r" : "camp-sitter-r", seat.x - 14*u, g + 2);
    const friends = ["camp-sitter-lute", "camp-sitter-tea", ...(kind === "monk" ? [] : ["camp-sitter-monk"])];
    piece(friends[roll % friends.length], lead + 124*u, g + 2);
    piece("camp-pot", fireX - 13.5*u, g + 2);
    if (sky.night < .5 && biome !== "snow") for (let i = 0; i < 3; i++) {
      const drift = (clock*3 + i*9) % 27;
      layers.push(svg(`${ART}/smoke.svg`).absolute().left((fireX - 4*u + drift*.6*u)*scale).top((g - (34 + drift*1.6)*u)*scale)
        .w((7 + drift*.3)*u*scale).h((7 + drift*.3)*u*scale).opacity(.55 - drift/60));
    }
    if (sky.night < .5) for (let i = 0; i < 3; i++) {
      const x = span*(.15 + ((roll >>> (i*4)) % 60)/100), y = 26 + ((roll >>> (i*5)) % 30);
      layers.push(svg(`${ART}/${biome === "dunes" ? "vulture" : "bird"}-${(Math.floor(clock*2) + i) % 2 ? "a" : "b"}.svg`)
        .absolute().left(x*scale).top(y*scale).w(9*u*scale).h(6*u*scale));
    }
  };
  // Firelight, the lantern and fireflies are drawn over the night veil.
  const lights = () => {
    const u = cu, g = 148, warm = Math.max(night, glow*.5);
    if (warm > .05) {
      for (const [size, alpha] of [[300, .7], [150, 1]])
        layers.push(svg(`${ART}/glow.svg`).absolute().left((fireX - size/2*u)*scale).top((g - 12 - size/2*u)*scale)
          .w(size*u*scale).h(size*u*scale).opacity(warm*alpha));
      layers.push(svg(`${ART}/glow.svg`).absolute().left((lead + 110*u)*scale).top((g - 85*u)*scale).w(64*u*scale).h(64*u*scale).opacity(warm));
    }
    piece(`camp-fire-${Math.floor(clock*3) % 2}`, fireX - 14*u, g + 3);
    if (night > .5 && ["fields", "steppe"].includes(biome) && season !== "winter") for (let i = 0; i < 7; i++) {
      const roll = hash(`fly${i}:${Math.floor(clock/3)}`);
      layers.push(svg(`${ART}/firefly.svg`).absolute().left((lead - 300*u + (roll % 560)*u)*scale)
        .top((96 + (roll >>> 10) % 44)*scale).w(10*scale).h(10*scale).opacity(.5 + (roll % 5)/10));
    }
  };
  let leadTop = 144 - 84*unit;
  if (sea) sprite("felucca", lead, 84, 0);
  else if (camped) pitch();
  else {
    const horse = kind === "horse", pack = horse ? "horse-pack" : "camel-pack", gap = (horse ? 80 : 92)*unit;
    // Walkers with a shorter or longer stride than the lead step faster or slower to keep its pace.
    const frame = (i, look) => working ? Math.floor((step + i*3) * (leader.stride / WALK[look].stride) + 1e-6) % FRAMES : FRAMES;
    const train = [];
    for (let i = 2; i >= 1; i--) train.push(beast(pack, lead - (kind === "monk" ? 30*unit : 0) - gap*i, 148 + i%2*2, frame(i, pack)));
    const look = kind === "monk" ? "monk" : `${kind}-lead`;
    const head = beast(look, lead, 148, frame(0, look));
    if (kind !== "monk") {
      const [px, py] = head.pole;
      tile("ride/pennant-"+(Math.floor(step/2) % 2), px - 45.6*unit, py - 53.2*unit, 48*unit, 54*unit);
    }
    rope(train[0].head, train[1].tail, horse);
    rope(train[1].head, head.tail, horse);
    if (working && biome !== "snow" && biome !== "fields") for (const b of [...train, head])
      tile("ride/dust", b.tail[0] - 36*unit - step%2*4, 135, 44*unit, 14*unit);
    if (kind !== "monk") {
      const guide = beast("guide", head.head[0] + 26*unit, 151, frame(3, "guide"));
      rope(head.head, guide.head, horse);
    }
    leadTop = head.top[1];
  }
  plane("near", Math.floor(step * pace * 1.4), [130, 180]);
  if (said.has(agent.address)) talk.unshift({ id: "ride-say", text: said.get(agent.address),
    ...(camped ? { x: seat.x, y: seat.y - 3 } : { x: lead, y: leadTop - 3 }) });
  veil("#e87931", glow*.12);
  veil("#0a1039", night*.57);
  if (camped) lights();
  if (blocked && !sea) layers.push(image(`${ART}/brokenwheel.svg`).absolute().left((lead+32*unit)*scale).top((151-23*unit)*scale)
    .w(23*unit*scale).h(23*unit*scale));
  const detail = sea ? "At sea" : crossing ? crossing.river : landmark ? landmark.what : `${Math.round(altitude)} m`;
  const status = blocked ? "Needs you" : working ? "On the road" : sea ? "At anchor" : "At camp";
  // Bubbles stay out of the night veil and below the title plate.
  // A bubble that would cover another rises above it, and is left out when that would reach the title plate.
  const placed = [];
  const bubbles = talk.flatMap(({ id, text, x, y, gold }) => {
    const w = Math.min(200, 20 + text.length*6), h = Math.ceil(text.length*6 / (w-20))*15 + 22;
    const tip = x*scale, fill = gold ? "#fff0c4" : PARCH, fit = (l) => Math.max(8, Math.min(width-w-8, l));
    const clear = (l, f) => placed.every((p) => l >= p.left + p.w + 6 || p.left >= l + w + 6 || f <= p.foot - p.h || f - h >= p.foot);
    let left = fit(tip-w/2), foot = Math.max(54 + h, y*scale);
    const beside = placed.flatMap((p) => [p.left - w - 8, p.left + p.w + 8]).map(fit)
      .filter((l) => clear(l, foot) && Math.abs(l + w/2 - tip) < w*1.3).sort((a, b) => Math.abs(a + w/2 - tip) - Math.abs(b + w/2 - tip))[0];
    if (!clear(left, foot) && beside != null) left = beside;
    for (const p of [...placed].sort((a, b) => b.foot - a.foot))
      if (!clear(left, foot)) foot = Math.min(foot, p.foot - p.h - 4);
    if (foot - h < 54 || !clear(left, foot)) return [];
    placed.push({ left, w, h, foot });
    return [div().id(id).absolute().left(left).bottom(height - foot).w(w)
      .child(div().px(10).py(6).rounded(10).border(1).border_color(gold ? GOLD : BRONZE).bg(fill)
        .font_family(SERIF).italic().text_size(11.5).text_color(INK).text_center().child(text))
      .child(svg(`${ART}/tail-down.svg`).ml(Math.max(10, Math.min(w-22, tip-left-6))).mt(-1).w(12).h(10).text_color(fill))];
  });
  return div().id("ride-along").relative().w(width).h(height).overflow_hidden().bg("#202a46")
    .children(layers)
    .children(bubbles)
    .child(div().absolute().left(12).top(10).max_w(Math.max(80, width-158)).px(12).py(6).rounded(3)
      .border(1).border_color(BRONZE).bg("#15192ee8").font_family(SERIF)
      .child(div().truncate().font_weight(700).text_color(GOLD).text_size(15).child(prev === next ? next.name : `${prev.name}  →  ${next.name}`))
      .child(div().truncate().text_color(PARCH).text_size(12).child(`${Math.ceil(remaining)} km to ${next.name}  ·  ${detail}`)))
    .child(h_flex().absolute().right(12).top(10).child(button("ride-return", "Return to map", leave)))
    .child(div().absolute().left(12).top(height-31).max_w(width-24).truncate().px(9).py(3).rounded(3).bg("#171929dd")
      .font_family(SERIF).text_size(12).text_color(blocked ? "#ffae85" : PARCH).child(`${name}  ·  ${status}`));
}
