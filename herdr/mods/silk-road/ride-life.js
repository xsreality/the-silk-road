// The life along the road: animals, the people of the land, and now and then something rare.
import { hash } from "./encounters.js";
import { EDGES, KM_PER_HOUR } from "./scene.js";
import { routeFor } from "./journey.js";
import { landscape, WATERSIDE, POSE_MS } from "./ride.js";
import { LIFE } from "./ride-life-art.js";
import { WALK, FRAMES, CAMP } from "./ride-walk.js";

const has = (l, lands) => lands.includes(l.next.land) || lands.includes(l.prev.land);
const persian = (t) => t.startsWith("persia-");
const GAZELLE = ["persia", "sogdiana", "gobi", "tarim", "bactria", "syria", "mesopotamia"];
const HERDS = ["china", "gobi", "tarim", "sogdiana", "pamir", "tibet", "bactria"];
const FARMS = ["persia", "china", "india", "gandhara", "anatolia", "rome", "syria", "mesopotamia", "bactria", "sogdiana"];
const WHEELS = ["china", "persia", "syria", "mesopotamia"];
const FALCONS = ["sogdiana", "persia", "bactria", "gobi", "tarim"];
const PILGRIMS = ["tibet", "india", "gandhara", "bactria", "tarim", "china"];
const SANDS = ["tarim", "gobi", "persia", "syria", "sogdiana", "mesopotamia"];

// What lives where. l is a landscape() result and t the ground drawn there, which dries in steps toward the dunes.
const high = (l) => l.biome === "alpine" || l.biome === "snow" || l.valley.endsWith("zagros") && l.altitude > 1500;
export const FITS = {
  gazelle: (l, t) => ["steppe", "dust", "barren", "sand"].includes(t) || persian(t) && !l.valley.endsWith("zagros") ? has(l, GAZELLE) : false,
  horses: (l, t) => t === "steppe" && has(l, HERDS),
  ibex: (l) => high(l),
  farmers: (l, t, season) => season !== "winter" && (t === "fields" || persian(t)) && has(l, FARMS),
  shepherd: (l, t) => ["steppe", "alpine", "dust"].includes(t) || persian(t),
  wheel: (l, t) => (t === "fields" || persian(t)) && has(l, WHEELS),
  cranes: (l, t, season) => (season === "spring" || season === "autumn") && (["fields", "steppe"].includes(t) || persian(t)),
  birds: (l, t) => !["sea", "snow", "dunes"].includes(t),
};

const settled = (l, t) => ["fields", "steppe"].includes(t) || persian(t);
// Rare things met on the road, each with how often it is chosen where several fit its country. The eclipse fits
// anywhere but comes far more seldom.
export const RARE = {
  wedding: [3, (l, t) => settled(l, t) && !has(l, ["gobi", "pamir"])],
  falconer: [3, (l, t) => (settled(l, t) || t === "dust") && has(l, FALCONS)],
  cargo: [2, (l, t) => !["sea", "dunes", "snow"].includes(t)],
  musician: [2, (l, t) => !["sea", "dunes", "snow"].includes(t)],
  stampede: [4, (l, t) => FITS.horses(l, t)],
  ruin: [4, (l, t) => ["dunes", "sand"].includes(t) && has(l, SANDS)],
  army: [1, (l, t) => t !== "snow" && !WATERSIDE.has(t)],
  pilgrims: [2, (l, t) => t !== "sea" && has(l, PILGRIMS)],
  wreck: [5, (l, t, coast) => coast],
};
// A caravan at Caravan pace rides KM_PER_HOUR in four hours. One encounter at most every GAP km, about twenty minutes,
// from slots SLOT km apart; the odds put one about every half hour. Each is seen for REACH km either side.
const MINUTE = KM_PER_HOUR / 4 / 60, GAP = 20 * MINUTE, SLOT = 100, CHANCE = .3, ECLIPSE = 60, REACH = 45, DARK = 25;
const schedules = new Map();
// Where a route's sea legs begin and end, in km along it.
const shores = (route) => route.segs.filter((g) => EDGES[g.edge].sea).map((g) => [g.k0, g.k1]);

// Every encounter along a route in a season, in order: { kind, at } with at in km along the route.
export function encountersOn(route, season) {
  const key = `${route.key}|${season}`;
  if (schedules.has(key)) return schedules.get(key);
  const list = [], sea = shores(route);
  let last = -Infinity;
  for (let k = 0; k * SLOT < route.km; k++) {
    const roll = hash(`rare:${route.key}:${k}`), at = k * SLOT + (roll >>> 8) % SLOT;
    if (roll % 1000 >= CHANCE * 1000 || at - last < GAP || at < GAP/2 || at > route.km - GAP/2) continue;
    let kind = "eclipse";
    if ((roll >>> 20) % ECLIPSE) {
      const l = landscape({ path: route.path, d: at / route.km }, season);
      const coast = l.terrain === "coast" || sea.some(([a, b]) => at > a - 80 && at < b + 80);
      const fit = Object.keys(RARE).filter((name) => RARE[name][1](l, l.terrain, coast)).flatMap((name) => Array(RARE[name][0]).fill(name));
      if (!fit.length) continue;
      kind = fit[(roll >>> 12) % fit.length];
    }
    list.push({ kind, at });
    last = at;
  }
  if (schedules.size > 200) schedules.clear();
  schedules.set(key, list);
  return list;
}

// The encounter a trip is passing, if any: { kind, at, from, to } in km along its route.
export function encounterAt(trip, season) {
  const route = routeFor(trip), km = Math.max(0, Math.min(1, trip.d ?? 0)) * route.km;
  const e = encountersOn(route, season).find((e) => Math.abs(e.at - km) <= (e.kind === "eclipse" ? DARK : REACH));
  return e ? { ...e, from: e.at - (e.kind === "eclipse" ? DARK : REACH), to: e.at + (e.kind === "eclipse" ? DARK : REACH) } : null;
}

const smooth = (x) => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2*x); };

// Everything to draw this frame is worked out here, and each depth draws its share.
export function prepare(scene) {
  const out = scene.life = { sky: [], far: [], field: [], verge: [], lights: [], front: [], air: [] };
  if (scene.hide.has("life")) return;
  const { span, unit, lead, unitsPerKm, km, route, groundX, roadX, partyAt: party, groundAt, landAt, season, sky, clock, sea, working, here } = scene;
  const g0 = groundX(0), way = route.key, day = sky.night < .5;
  const from = km + (-100 - g0) / unitsPerKm, to = km + (span + 100 - g0) / unitsPerKm;
  const site = here.site, crossing = here.crossing, { fieldKm, mapPerKm } = scene;
  const clear = (d, room = scene.room) => !(site && Math.abs(d - site.delta) < room) && !(crossing && Math.abs(d - crossing.delta) < fieldKm(12));
  // A piece of art at x, standing on foot, size times its own size, facing left if west.
  const put = (depth, name, frame, x, foot, size = 1, west = false, opacity = 1) => {
    const L = LIFE[name], w = L.w*unit*size, h = L.h*unit*size, file = `ride/${name}${L.n > 1 ? `-${frame % L.n}` : ""}${west ? "-l" : ""}`;
    out[depth].push([file, x - (west ? L.w - L.ox : L.ox)*unit*size, foot - h, w, h, opacity, foot]);
    return { x, top: foot - h, w, h };
  };
  // A torch or lantern burning in the dark, its flame at x, y.
  const glow = (name, x, y, night) => {
    const L = LIFE[name], s = 1.4*unit, w = L.w*s;
    out.lights.push(["glow.svg", x - 40*unit, y - 40*unit, 80*unit, 80*unit, night]);
    out.lights.push(["glow.svg", x - 10*unit, y - 10*unit, 20*unit, 20*unit, 1]);
    out.lights.push([`ride/${name}-${Math.floor(scene.clock*2 + Math.abs(x)) % 2}`, x - w/2, y - (name === "life-torch" ? 3 : 1)*s, w, L.h*s, 1]);
  };
  // Farther is smaller: the far edge of the plain at 106, the verge at 127. What stands in the fields keeps above
  // MEET in ride.js, where the ground takes up the road's pace.
  const depth = (foot) => .72 + (foot - 106) / 40;
  const slots = (name, every, draw, lo = from, hi = to) => {
    for (let k = Math.floor(lo / every); k * every <= hi; k++) {
      const roll = hash(`${name}:${way}:${k}`), at = k*every + (roll >>> 8) % 1000 / 1000 * every;
      if (at >= lo && at <= hi && !(name !== "skein" && scene.overRiver(at - km))) draw(at - km, roll);
    }
  };
  // How far the party has come past a point on the ground, in units: below zero while it is still ahead.
  const past = (x, reach) => lead + reach*unit - x;

  if (sea) {
    dolphins(scene, out, put);
    return rare(scene, out, put, glow);
  }

  // A herd grazing; some take fright as the party comes up and run off ahead, into the distance.
  const herd = (kind, d, roll) => {
    const n = kind === "ibex" ? 1 + roll % 2 : 3 + roll % 3, west = (roll >>> 3) & 1, bolts = kind !== "ibex" && (roll >>> 5) % 3 > 0;
    const base = (kind === "ibex" ? 111 : 110) + (roll >>> 7) % 5;
    for (let i = 0; i < n; i++) {
      const j = hash(`${roll}:${i}`), foot = base + (j % 5) - 2, x0 = groundX(d) + i*(kind === "ibex" ? 26 : 13)*unit + (j >>> 4) % 7;
      const s = depth(foot), run = bolts ? past(x0, 140) : -1;
      if (kind === "ibex") { put("field", "life-ibex", Math.floor(clock/2.5 + i*.6), x0, foot, s, !!west); continue; }
      if (run <= 0) { put("field", `life-${kind}-graze`, Math.floor(clock/1.7 + i*.55), x0, foot, s, !!((j >>> 9) & 1) !== !!west); continue; }
      const x = x0 + run*1.5, y = Math.max(107, foot - run*.03);
      if (x < span + 30) put("field", `life-${kind}-${working ? "run" : "graze"}`, Math.floor(clock*8 + i*1.3), x, y, depth(y), false);
    }
  };
  // Each stretch of the plain holds a herd, the people of the land at work, or nothing. Cranes go over in skeins in
  // spring and autumn, high up and slower across the view than the ground.
  const folk = (kind, d, roll) => {
    const foot = 110 + (roll >>> 5) % 6, s = depth(foot), x = groundX(d);
    if (kind === "farmers") {
      const task = { spring: "sow", summer: "hoe", autumn: "reap" }[season];
      if (task === "reap") put("field", "life-sheaves", 0, x + 20*unit, foot - 1, s*.8);
      for (let i = 0; i < 2 + roll % 2; i++)
        put("field", `life-farmer-${task}`, Math.floor(clock*.7 + i*.5), x + i*15*unit*s, foot + (i % 2), s, !!((roll >>> (16 + i)) & 1));
    } else if (kind === "shepherd") {
      put("field", "life-flock", Math.floor(clock/2.2), x + 26*unit*s, foot - 1, s*.9, !!((roll >>> 16) & 1));
      put("field", "life-shepherd", Math.floor(clock/2.6), x, foot, s);
    } else put("field", "life-wheel", Math.floor(clock), x, foot + 2, s*.85);
  };
  slots("land", fieldKm(17), (d, roll) => {
    if (roll % 100 >= 55 || !clear(d)) return;
    const l = landAt(d), t = groundAt(d), people = day && !scene.hide.has("hamlets");
    const kinds = ["gazelle", "horses", "ibex", ...people ? ["farmers", "shepherd"] : [], ...people && roll % 3 === 0 ? ["wheel"] : []]
      .filter((k) => FITS[k](l, t, season));
    const kind = kinds[(roll >>> 13) % kinds.length];
    if (["gazelle", "horses", "ibex"].includes(kind)) herd(kind.replace("horses", "horse"), d, roll);
    else if (kind) folk(kind, d, roll);
  });
  if (day) slots("skein", 70, (d, roll) => {
    if (roll % 100 >= 40 || !FITS.cranes(landAt(d), groundAt(d), season)) return;
    const west = (roll >>> 4) & 1, x = scene.farX(d - party, .5);
    put("far", "life-cranes-fly", Math.floor(clock*1.5), x, 46 + (roll >>> 9) % 24, 1.15, !!west);
  }, km - 2*span/mapPerKm, km + 2*span/mapPerKm);
  // At a crossing, animals come down to drink; a noria turns where the land is watered, cranes wade in spring and
  // autumn, and a halted party's own animal goes to the water.
  if (crossing && !scene.river) {
    const cx = groundX(crossing.delta), roll = hash(`drink:${way}:${Math.round(crossing.km)}`), l = landAt(crossing.delta), t = groundAt(crossing.delta);
    if (FITS.wheel(l, t)) put("field", "life-wheel", Math.floor(clock), cx + 18, 116, .85);
    if (FITS.cranes(l, t, season) && day) put("field", "life-cranes", Math.floor(clock/2), cx - 40, 115, 1);
    const kinds = ["gazelle", "horses"].filter((k) => FITS[k](l, t, season));
    if (kinds.length && roll % 2) for (let i = 0; i < 2 + roll % 2; i++)
      put("field", `life-${kinds[(roll >>> 3) % kinds.length].replace("horses", "horse")}-graze`, Math.floor(clock/1.7 + i*.5), cx + 52 + i*14, 115 + i % 2, .95);
    else if (day && FITS.shepherd(l, t)) put("field", "life-flock", Math.floor(clock/2.2), cx + 56, 116, .9);
    if (!working && Math.abs(crossing.delta - party) < 15) {
      const own = scene.kind === "horse" ? "life-drink-horse" : "life-drink-camel";
      put("verge", own, 0, cx - 46, 126, .9, true);
    }
  }
  // Small birds feed on the verge and scatter as the party comes close.
  if (day) slots("birds", 11, (d, roll) => {
    if (roll % 100 >= 35 || !FITS.birds(landAt(d), groundAt(d))) return;
    const x0 = roadX(d), run = past(x0, 110);
    if (run <= 0) return void put("verge", "life-birds", Math.floor(clock), x0, 133, 1.4, !!(roll & 1));
    for (let i = 0; i < 3; i++) {
      const x = x0 + i*6*unit + run*1.2, y = 130 - run*.5 - i*4;
      if (y > -10 && x < span) out.air.push([`${Math.floor(clock*4 + i) % 2 ? "bird-a" : "bird-b"}.svg`, x, y, 9*unit, 6*unit, 1]);
    }
  });
  // Children come out of a hamlet to wave at the party, or run along beside it for a while.
  if (day && !scene.hide.has("hamlets")) {
    const EVERY = fieldKm(18), path = (scene.trip.path ?? []).join(">");
    for (let k = Math.floor((km - fieldKm(30)) / EVERY); k * EVERY < km + fieldKm(30); k++) {
      const roll = hash(`hamlet:${path}:${k}`), d = k*EVERY + fieldKm((roll >>> 4) % 10) - km, kid = hash(`child:${way}:${k}`);
      if (roll % 10 < 4 || kid % 100 >= 28 || !clear(d) || ["dunes", "sand"].includes(groundAt(d)) || WATERSIDE.has(groundAt(d)) || scene.overRiver(d)) continue;
      const x0 = roadX(d) + 24*unit, run = past(x0, 50), runs = (kid >>> 8) & 1, R = 300*unit;
      if (!runs || run <= 0) {
        const close = Math.abs(x0 - lead) < 260*unit;
        put("verge", "life-child-wave", close ? Math.floor(clock*1.5) : 0, x0, 133, .6, x0 > lead + 40*unit);
        continue;
      }
      const y = 133 + Math.min(1, run / (60*unit)) * 29, x = run < R ? x0 + run*.7 : x0 + R*.7;
      const pose = run < R && working ? ["life-child-run", Math.floor(clock*9)] : ["life-child-wave", Math.floor(clock*1.5)];
      put(y < 148 ? "verge" : "front", pose[0], pose[1], x, y, .6 + (y - 133) / 29 * .3);
    }
  }
  rare(scene, out, put, glow);
}

// Dolphins keep pace with the ship, leaping now and then off the bow and farther out.
function dolphins(scene, out, put) {
  const { lead, unit, km, route, clock } = scene, roll = hash(`dolphins:${route.key}:${Math.floor(km / 30)}`);
  if (roll % 100 >= 60) return;
  const pods = [[lead + 165*unit, 172, 1.6, "front"], [lead + 250*unit, 174, 1.4, "front"], [lead + 340*unit, 138, .8, "verge"], [lead - 250*unit, 142, .85, "verge"]];
  pods.slice(0, 2 + roll % 3).forEach(([x, water, size, depth], i) => {
    const period = 4 + i*1.1, t = (clock + (roll >>> (i*4)) % 16 * .3) % period, leap = 1.8;
    if (t >= leap) return;
    const p = t / leap, s = size*unit;
    put(depth, "life-dolphin", p < .38 ? 0 : p < .62 ? 1 : 2, x + (p - .5)*44*s, water - Math.sin(Math.PI*p)*18*s + 8*s, size);
    if (p < .2 || p > .8) put(depth, "life-splash", Math.floor(clock*4), x + (p < .5 ? -18 : 18)*s, water + 2*s, size);
  });
}

// The rare encounter in view, if any. Those met on the road itself pass with it, the rest with the fields.
const ON_ROAD = new Set(["wedding", "pilgrims", "falconer", "cargo", "musician"]);
function rare(scene, out, put, glow) {
  const { lead, unit, span, km, route, groundX, groundAt, season, sky, clock, sea, working, night } = scene;
  const day = sky.night < .5;
  for (const e of encountersOn(route, season)) {
    const d = e.at - km;
    if (e.kind === "eclipse") {
      if (Math.abs(d) > DARK || !day) continue;
      const dark = smooth(1.6 - Math.abs(d) / DARK * 1.6), sunX = span * (sky.hour < 12 ? .28 : .72), glowing = Math.max(sky.dawn, sky.dusk);
      out.sky.push(["veil", "#0c1430", dark*.7]);
      out.sky.push(["ride/life-eclipse", sunX - 48, 35 + glowing*32 - 48, 96, 96, dark]);
      out.air.push(["veil", "#0a1039", dark*.42]);
      continue;
    }
    const x = ON_ROAD.has(e.kind) ? scene.roadX(d) : groundX(d);
    if (Math.abs(d) > 2*REACH || scene.overRiver(d)) continue;
    const roll = hash(`rare:${route.key}:${e.at}`), lit = night > .3;
    if (e.kind === "wedding" || e.kind === "pilgrims") {
      // Walking toward the party along the verge, a little faster than the ground goes by.
      const go = x - (km - e.at) * scene.roadPerKm * .3, f = working ? Math.floor(clock*5) : 0;
      if (e.kind === "wedding") {
        const file = [["life-drummer", 0], ["life-guest", 34], ["life-bride", 76], ["life-guest", 122]];
        for (const [i, [name, off]] of file.entries()) {
          const p = put("verge", name, f + i, go + off*unit, 134, 1, true);
          if (lit && name === "life-guest") glow("life-torch", p.x - 9*unit, p.top + 2*unit, night);
        }
      } else for (let i = 0; i < 4; i++) {
        const k = WALK.monk, s = .5*unit, fx = go + i*24*unit, frame = working ? (Math.floor(clock*1000 / POSE_MS) + i*3) % FRAMES : "still";
        out.verge.push([`ride/walk-monk-${frame}-l`, fx - (k.w - k.ox)*s, 135 - k.oy*s, k.w*s, k.h*s, 1, 135]);
        const [hx, hy] = [fx - (k.pole[0] - k.ox)*s, 135 - k.oy*s + k.pole[1]*s];
        if (lit) glow("life-lantern", hx, hy + 2*unit, night);
      }
    } else if (e.kind === "falconer") {
      put("verge", "life-falconer", 0, x, 134, 1, (roll & 1) === 1);
      const a = clock * .5;
      out.air.push([`${Math.floor(clock*3) % 2 ? "bird-a" : "bird-b"}.svg`, x + Math.cos(a)*40*unit, 62 + Math.sin(a)*10, 10*unit, 6*unit, 1]);
    } else if (e.kind === "cargo") {
      put("verge", "life-guard", Math.floor(clock/2), x - 44*unit, 133, 1, false);
      put("verge", "life-cart", 0, x, 134, 1, true);
      const g = put("verge", "life-guard", Math.floor(clock/2 + .5), x + 54*unit, 133, 1, true);
      if (lit) glow("life-torch", g.x - 8*unit, g.top + 4*unit, night);
    } else if (e.kind === "musician") {
      const [w, h] = CAMP["camp-sitter-lute"], s = .9*unit;
      out.verge.push(["ride/camp-rug", x - 32*s, 133 - 6*s, 70*s, 6.5*s, 1, 133]);
      out.verge.push(["ride/camp-sitter-lute", x - w*s/2, 134 - h*s, w*s, h*s, 1, 134]);
    } else if (e.kind === "stampede") {
      // A band of wild horses galloping past ahead of the party, faster than the ground goes by.
      const go = x + (km - e.at) * scene.unitsPerKm * 1.7;
      for (let i = 0; i < 6; i++) {
        const j = hash(`${roll}:${i}`), foot = 112 + j % 12;
        put("field", "life-horse-run", Math.floor(clock*8 + i*1.7), go + i*20*unit + (j >>> 5) % 9, foot, .72 + (foot - 106)/40);
      }
    } else if (e.kind === "ruin") {
      put("field", "life-ruin", 0, x, groundAt(d) === "dunes" ? 113 : 116, .8);
    } else if (e.kind === "army") {
      const ground = groundAt(d), base = ground === "dunes" ? 84 : ground.startsWith("persia-") ? 103 : 107;
      put("field", "life-army", Math.floor(clock), x, base + 1, .9, (roll & 1) === 1);
      put("field", "life-army", Math.floor(clock) + 1, x + 70*unit, base + 2, .75, (roll & 1) === 1);
    } else if (e.kind === "wreck") {
      if (sea) put("verge", "life-wreck-rocks", 0, x, 132, .9);
      else put("field", "life-wreck", 0, x, 117, 1.1);
    }
  }
}

const draw = (scene, list, put = scene.tile) => {
  for (const [src, ...a] of list) {
    if (src === "veil") scene.veil(a[0], a[1]);
    else put(src, a[0], a[1], a[2], a[3], a[4] ?? 1);
  }
};
export const sky = (scene) => draw(scene, scene.life.sky);
export const far = (scene) => draw(scene, scene.life.far);
export const field = (scene) => draw(scene, scene.life.field.sort((a, b) => a[6] - b[6]));
export const verge = (scene) => {
  draw(scene, scene.life.verge.sort((a, b) => a[6] - b[6]));
  draw(scene, scene.life.lights, scene.light);
};
export const front = (scene) => draw(scene, scene.life.front);
export const air = (scene) => draw(scene, scene.life.air);
