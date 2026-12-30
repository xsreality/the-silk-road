// The sky and the weather over the road.
import { hash } from "./encounters.js";
import { landscape, WATERSIDE } from "./ride.js";

const MIN = 60000, HOUR = 3600000;
// Each stretch of road keeps its weather for blocks of BLOCK ± JITTER/2 minutes, eased over EASE.
const CELL = 160, BLOCK = 65*MIN, JITTER = 25*MIN, EASE = 12*MIN;
const KINDS = ["cloud", "mist", "rain", "storm", "snow", "sand"];
const DRY = new Set(["dunes", "sand", "dust", "barren"]), DESERT = new Set(["gobi", "tarim"]);
const WEST = new Set(["persia", "anatolia", "syria", "mesopotamia", "rome", "bactria"]);
const HIGH = new Set(["tibet", "pamir", "gandhara"]);
const clamp = (x) => Math.min(1, Math.max(0, x));
const smooth = (x) => { x = clamp(x); return x*x*(3 - 2*x); };
// FNV alone gives near keys near values; a finalizer spreads them.
const mix = (key) => {
  let h = hash(key);
  h = Math.imul(h ^ h >>> 16, 0x85ebca6b); h = Math.imul(h ^ h >>> 13, 0xc2b2ae35);
  return (h ^ h >>> 16) >>> 0;
};
const roll = (key) => mix(key) / 4294967296;
const wrap = (x, n) => ((x % n) + n) % n;
// How far the wind has carried something at `speed` units a second. Only its direction counts: the wind's strength
// changes along the road, and any change multiplied by the epoch clock would throw the layer across the sky.
const blown = (scene, speed) => scene.clock * speed * (scene.weather.wind < 0 ? -1 : 1);

// How often each kind of weather comes to a land in a season; clear takes what is left.
function climate(l, season, hour, rise) {
  const w = { cloud: .22, mist: 0, rain: 0, storm: 0, snow: 0, sand: 0 }, land = l.next.land, b = l.biome;
  const morning = hour > rise - 1.5 && hour < rise + 3;
  if (b === "sea") return { ...w, cloud: .28, storm: season === "winter" || season === "autumn" ? .07 : .04, mist: morning ? .16 : .03 };
  const summer = season === "summer";
  if (land === "india") Object.assign(w, summer ? { cloud: .25, rain: .36, storm: .14 }
    : { rain: season === "autumn" ? .1 : .03, storm: season === "spring" ? .05 : 0, mist: season === "winter" && morning ? .2 : 0 });
  else if (land === "china") Object.assign(w, { rain: { spring: .17, summer: .15, autumn: .12, winter: .05 }[season], storm: summer ? .06 : 0 });
  else if (WEST.has(land)) w.rain = { spring: .16, summer: .02, autumn: .12, winter: .12 }[season];
  else if (HIGH.has(land)) w.rain = summer ? .08 : .05;
  else w.rain = summer ? .04 : .07;
  if (summer && (b === "steppe" || b === "alpine" || l.terrain.startsWith("persia-"))) w.storm += .08;
  if (morning) w.mist += (l.crossing ? .18 : 0) + (b === "fields" || land === "china" ? .07 : .03);
  if (DRY.has(b) || DESERT.has(land) && b !== "fields") {
    Object.assign(w, { cloud: .12, rain: w.rain*.2, storm: w.storm*.5, mist: 0 });
    w.sand = { spring: .16, summer: .12, autumn: .05, winter: .02 }[season];
  }
  const cold = b === "snow" || l.altitude > 4200 || season === "winter" && l.altitude > 900 || !summer && l.altitude > 3200;
  if (cold) Object.assign(w, { snow: w.rain + w.storm*.5 + (season === "winter" ? .1 : .04), rain: 0, storm: w.storm*.5, sand: 0 });
  return w;
}

// The road is cut into stretches of about CELL km, each with its own weather. The land at a stretch's middle sets
// its climate, so the weather there never changes as the party rides through it.
const lands = new Map();
function stretches(scene) {
  const { trip, route, season } = scene, way = (trip.path ?? [trip.home]).join(">"), n = Math.max(1, Math.round(route.km / CELL));
  const at = (i) => {
    const key = `${way}|${season}|${i}`;
    if (!lands.has(key)) {
      if (lands.size > 64) lands.clear();
      lands.set(key, landscape({ ...trip, d: (i + .5) / n }, season));
    }
    return { id: `${way}:${i}`, land: lands.get(key) };
  };
  return { n, size: route.km / n, at };
}

const start = (id, k) => k*BLOCK + (roll(`wxt:${id}:${k}`) - .5)*JITTER;
const GUST = { clear: [.05, .3], cloud: [.15, .45], mist: [0, .1], rain: [.25, .55], storm: [.7, 1], snow: [.15, .5], sand: [.65, 1] };
// One block's weather on one stretch: a kind drawn by the climate of the land, how strong, and the wind.
function block(scene, { id, land }, k) {
  const { sky } = scene, w = climate(land, scene.season, wrap((sky.hour ?? 12) - (scene.now - start(id, k))/HOUR, 24), sky.rise ?? 6);
  let u = roll(`wx:${id}:${k}`), kind = "clear";
  for (const name of KINDS) { if (u < w[name]) { kind = name; break; } u -= w[name]; }
  const a = roll(`wxa:${id}:${k}`), [lo, hi] = GUST[kind];
  const amount = kind === "clear" ? 0 : kind === "cloud" ? .25 + .75*a : .45 + .55*a;
  return { kind, amount, wind: (roll(`wxw:${id}:${k}`) < .72 ? 1 : -1) * (lo + (hi - lo)*a) };
}

// Weather eases from a to b as w goes 0 to 1. Each weighs its amount by w; of two kinds the heavier shows by the
// difference, so a change of kind passes through calm and nothing pops.
function blend(a, b, w) {
  const wind = a.wind + (b.wind - a.wind)*w, A = a.amount*(1 - w), B = b.amount*w;
  if (a.kind === b.kind) return { kind: a.kind, amount: A + B, wind };
  return A >= B ? { kind: a.kind, amount: A - B, wind } : { kind: b.kind, amount: B - A, wind };
}

function current(scene, stretch) {
  const t = scene.now;
  let k = Math.floor(t / BLOCK);
  if (t < start(stretch.id, k)) k--;
  else if (t >= start(stretch.id, k + 1)) k++;
  return blend(block(scene, stretch, k - 1), block(scene, stretch, k), smooth((t - start(stretch.id, k)) / EASE));
}

// The weather where the scene is: kind is clear, cloud, rain, storm, snow, sand or mist; amount 0 to 1; wind -1
// (blowing west) to 1 (blowing east).
export function weatherAt(scene) {
  const { n, size, at } = stretches(scene), f = Math.min(n - 1, Math.max(0, scene.km / (size || 1) - .5)), i = Math.floor(f);
  const w = blend(current(scene, at(i)), current(scene, at(Math.min(n - 1, i + 1))), smooth((f - i - .3) / .4));
  if (scene.sea && ["rain", "snow", "sand"].includes(w.kind)) w.kind = "cloud";
  if (w.kind === "clear" || w.amount < .01) w.kind = "clear", w.amount = 0;
  return w;
}

// What the weather and the hour make of the picture, worked out once per scene.
const looks = new WeakMap();
function look(scene) {
  if (looks.has(scene)) return looks.get(scene);
  const { weather: { kind, amount }, sky, night, glow, season } = scene, hour = sky.hour ?? 12, rise = sky.rise ?? 6;
  const wet = ["rain", "storm", "snow"].includes(kind) ? amount : 0;
  const cover = kind === "cloud" ? amount : wet ? clamp(amount*1.6) : kind === "mist" ? amount*.5 : 0;
  const ground = scene.groundAt(0), morning = smooth((hour - rise + 1.5) / 1) * smooth((rise + 3.5 - hour) / 1.5);
  const river = scene.here.crossing ? Math.max(0, 1 - Math.abs(scene.here.crossing.delta) / 40) : 0;
  const mist = scene.sea ? 0 : Math.max(kind === "mist" ? amount : 0, morning * (1 - wet) * (.25*river + (ground === "fields" ? .2 : 0)));
  const heat = ["dunes", "sand", "barren"].includes(ground) && season === "summer" && !wet
    ? (1 - night) * (1 - cover) * smooth((hour - 10.5) / 1.5) * smooth((16.5 - hour) / 1.5) : 0;
  const dark = { rain: .3, storm: .5, snow: .15 }[kind] * amount || 0;
  const v = { kind, amount, wet, cover, mist, heat, dark, sand: kind === "sand" ? amount : 0,
    stars: night * (1 - glow) * (1 - cover)**2, frequent: scene.working && !scene.still };
  looks.set(scene, v);
  return v;
}

// The moon is drawn under the night's veil, and shines through it again before the ridges rise in front of it.
const moons = new WeakMap();

// A picture repeated across the view from x, wrapping every w units.
function band(scene, src, x, y, w, h, opacity) {
  if (opacity < .01) return;
  for (let left = wrap(x, w) - w; left < scene.span; left += w) scene.tile(src, left, y, w, h, opacity, null, 1);
}

export function sky(scene) {
  const { sky, span, clock, distance, unitsPerKm, weather, night, glow } = scene, v = look(scene);
  if (v.stars > .03) {
    band(scene, "ride/sky-fx-stars", -distance*unitsPerKm*.01, 0, 768, 112, v.stars*(1 - .55*(sky.moonlight ?? 0)));
    band(scene, "ride/sky-fx-milkyway", -distance*unitsPerKm*.01 + 200, 0, 768, 112, v.stars*(1 - (sky.moonlight ?? 0))**2*.9);
  }
  // The moon trails the sun by its phase: new with the sun, full across the night from it. It rises at the left.
  const phase = sky.moon ?? 0, m = wrap((sky.hour ?? 12) - phase*3, 24), up = clamp((night + glow*.5)*1.4);
  if (phase && m > 6 && m < 18 && up > .02) {
    const arc = (m - 6) / 12, x = span*(.08 + .84*arc), y = 66 - 50*Math.sin(Math.PI*arc);
    scene.tile(`ride/sky-fx-moon-${phase}`, x - 16, y - 16, 32, 32, up*(1 - .8*v.cover)*(1 - v.sand));
    moons.set(scene, { phase, x, y, shine: up*(1 - .8*v.cover)*(1 - v.sand) });
  }
  if (v.stars > .5 && v.frequent) {
    const n = Math.floor(clock / 9), t = clock - n*9, r = mix(`meteor:${n}`);
    if (r % 100 < 12 && t < .7) scene.tile("ride/wx-meteor", span*(.1 + (r >>> 8) % 70/100) + t*40, 8 + (r >>> 16) % 40 + t*11, 40, 12, 1 - t/.7);
  }
  const drift = blown(scene, .5) - distance*unitsPerKm*.01;
  band(scene, "ride/sky-fx-clouds", drift, 4, 768, 84, smooth(v.cover*1.6) * (1 - .4*smooth((v.cover - .6) / .4)));
  band(scene, "ride/sky-fx-overcast", drift*.6 + 300, 0, 768, 128, smooth((v.cover - .35) / .6) * (.55 + v.dark));
  if (weather.kind === "storm" && v.frequent) {
    const n = Math.floor(clock / 4), t = clock - n*4, r = mix(`bolt:${n}`);
    if (r % 100 < 22*weather.amount && t < .45) scene.tile(`ride/wx-bolt-${r % 2}`, span*(.1 + (r >>> 8) % 80/100), 30, 42, 108, 1 - t/.6);
  }
}

export function moon(scene) {
  const m = moons.get(scene);
  if (m?.shine > .02) scene.light(`ride/sky-fx-moon-${m.phase}`, m.x - 16, m.y - 16, 32, 32, m.shine*.6);
}

export function far(scene) {
  const { night, glow } = scene, v = look(scene);
  band(scene, "ride/sky-fx-haze", 0, 0, 768, 112, (1 - night)*(1 - glow*.5)*(.12 + .3*v.cover + .4*v.mist));
  band(scene, "ride/sky-fx-dust", 0, 0, 768, 132, v.sand);
}

export function field(scene) {
  const { clock, weather, distance, unitsPerKm, night } = scene, v = look(scene);
  if (v.mist > .02) band(scene, "ride/wx-mist", blown(scene, .3) - distance*unitsPerKm*.3, 90, 768, 44, v.mist*(1 - night*.4));
  if (v.heat > .02) {
    const top = scene.groundAt(0) === "dunes" ? 80 : 101;
    band(scene, `ride/wx-shimmer-${Math.floor(clock*.8) % 2}`, 0, top, 768, 8, v.heat*.8);
  }
  campfires(scene, v);
}

// Thick mist lies over the road too. Cloud shadows slide over the valley and the road with the wind, and across
// them as the party rides on.
export function verge(scene) {
  const { span, clock, weather, distance, unitsPerKm, night } = scene, v = look(scene);
  if (v.mist > .3) band(scene, "ride/wx-mist", 300 - blown(scene, .4) - distance*unitsPerKm*.35, 110, 768, 44, (v.mist - .3)*1.3*(1 - night*.4));
  const shade = (1 - night) * smooth(v.cover*2.5) * smooth((1 - v.cover)*3);
  if (shade < .02) return;
  for (let i = 0; i < 3; i++) {
    const x = wrap(i*331 + blown(scene, .5) - distance*unitsPerKm*.25, span + 420) - 300;
    scene.tile(`ride/wx-shadow-${i}`, x, 100 + i*20, 240 - i*30, 40 - i*4, shade);
  }
}

export function air(scene) {
  const { clock, weather, veil } = scene, v = look(scene), wind = weather.wind;
  if (weather.kind === "rain" || weather.kind === "storm") {
    const s = Math.max(-2, Math.min(2, Math.round(wind*2))), fall = clock*170;
    for (const [dx, dy] of weather.kind === "storm" ? [[0, 0], [384, 90]] : [[0, 0]])
      for (const y of [wrap(fall + dy, 180) - 180, wrap(fall + dy, 180)])
        band(scene, `ride/wx-rain-${s + 2}`, fall*s*.25 + dx, y, 768, 180, .35 + .55*v.wet);
  }
  if (weather.kind === "snow") {
    const fall = clock*16;
    for (const y of [wrap(fall, 180) - 180, wrap(fall, 180)]) band(scene, "ride/wx-snow", blown(scene, 4), y, 768, 180, .3 + .7*v.wet);
  }
  if (v.sand > .01) band(scene, "ride/wx-sand", blown(scene, 60), 0, 768, 180, v.sand);
  veil("#262c3c", v.dark);
  veil("#c4925a", v.sand*.45);
  veil("#e4e6ec", v.mist*.25 + (weather.kind === "snow" ? v.wet*.12 : 0));
}

// The flash of a storm's lightning.
export function night(scene) {
  const { clock, weather, veil } = scene, v = look(scene);
  if (weather.kind === "storm" && v.frequent) {
    const n = Math.floor(clock / 4), t = clock - n*4, r = mix(`bolt:${n}`);
    if (r % 100 < 22*weather.amount && t < .2) veil("#c8d6ff", .14*(1 - t/.2));
  }
}

// At night, herders' fires far off in open country.
function campfires(scene, v) {
  const { clock, here, km, trip, lead, unit, groundX, groundAt, sea, fieldKm } = scene;
  const dim = clamp((scene.night - .3) / .4) * (1 - clamp(v.wet*2.5));
  if (sea || dim < .02) return;
  const EVERY = fieldKm(7), way = (trip.path ?? []).join(">"), site = here.site;
  for (let k = Math.floor((km - fieldKm(45)) / EVERY); k*EVERY < km + fieldKm(45); k++) {
    const r = mix(`campfire:${way}:${k}`), delta = k*EVERY + (r >>> 4) % 7 / 7 * EVERY - km;
    if (r % 10 >= 4 || site && ["city", "town", "port"].includes(site.kind) && Math.abs(delta - site.delta) < 25) continue;
    const ground = groundAt(delta);
    if (["fields", "snow"].includes(ground) || WATERSIDE.has(ground)) continue;
    // A fire seen just behind the party would pass for a lantern on its wagon, so it fades there.
    const x = groundX(delta), y = (ground === "dunes" ? 84 : ground.startsWith("persia-") ? 101 : 105) + (r >>> 8) % 7;
    const clear = smooth((Math.abs(x - (lead - 60*unit)) - 190*unit) / 40);
    scene.light(`ride/wx-campfire-${Math.floor(clock*1.2 + (r >>> 12) % 2) % 2}`, x - 8, y - 9, 16, 16, dim*clear);
  }
}
