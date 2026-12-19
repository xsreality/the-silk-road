// A side view of the selected agent's actual road. Geographic layers use distance;
// the gait and repeating roadside use a local animation clock and never advance a trip.
import { div, image } from "gpui-kit";
import { h_flex } from "gpui-base";
import { EDGES, LANDMARKS, SPRITES } from "./scene.js";
import { LIT_SITES } from "./ride-sites.js";
import { along, stopAt } from "./routes.js";
import { routeFor } from "./journey.js";
import { SERIF, BRONZE, GOLD, PARCH, button } from "./palette.js";

const ART = "mods/silk-road/art";
const marks = new Map(LANDMARKS.map((m) => [m.place, m]));
const seasons = ["spring", "summer", "autumn", "winter"];
const clamp = (x) => Math.min(1, Math.max(0, x));
const nearest = (items, distance) => items.reduce((best, item) =>
  !best || distance(item) < distance(best) ? item : best, null);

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
    : ["gobi", "tarim"].includes(place.land) || red > 185 && red > green*1.17 ? "dunes" : "steppe";
  // Include the approach from the Mesopotamian plain before Kermanshah
  // becomes the nearest stop. Keep the same landscape on the return journey.
  const persian = place.land === "persia" || (edge && [edge.a, edge.b].includes("kermanshah")
    && [edge.a, edge.b].includes("baghdad"));
  const persianGrass = persian && (biome === "steppe" || biome === "fields");
  const terrain = persianGrass ? `persia-${season}` : biome;
  const valley = persianGrass ? `${terrain}-${altitude >= 650 ? "zagros" : "plain"}` : biome;
  return { edge, fraction, prev, next, biome, terrain, valley, altitude, distance: (trip.start ?? 0) + km, remaining: Math.max(0, offset(next)),
    crossing: river && Math.abs(offset(river)) < 22 ? { ...river, delta: offset(river) } : null,
    site: stop && Math.abs(offset(stop)) < 55 ? { ...stop, delta: offset(stop), mark: marks.get(stop.id) } : null };
}

// One tick draws one scene. No native loops or transitions survive between ticks.
export const FRAME = 200;
export function rideAlong({ trip, agent, name, kind, season, sky, width, height, elapsed, leave }) {
  const { edge, fraction, prev, next, biome, terrain, valley, altitude, distance, remaining, crossing, site } = landscape(trip, season);
  const sea = biome === "sea", working = agent.status === "working", blocked = agent.status === "blocked";
  const phase = working ? elapsed / 1000 : 0;
  const scale = height / 180, span = width / scale, layers = [];
  const tile = (src, x, y, w, h, opacity = 1) => {
    if (opacity <= 0 || x >= span || x+w <= 0) return;
    layers.push(image(`${ART}/${src}.png`).absolute().left(Math.round(x*scale)).top(Math.round(y*scale))
      .w(Math.ceil(w*scale)).h(Math.ceil(h*scale)).opacity(opacity));
  };
  // Trees, crossings and buildings share one ground coordinate. A landmark's
  // offset from its grove is constant through the approach, stop and departure.
  const unitsPerKm = span*.017 + 2;
  const scroll = Math.round(distance * unitsPerKm * scale) / scale;
  const groundX = delta => span*.68 + (distance + delta)*unitsPerKm - scroll;
  const plane = (layer, offset) => {
    for (let x = -(offset % 768); x < span; x += 768)
      tile(`ride/${layer}-${layer === "valley" ? valley : terrain}`, x, 0, 768, 180);
  };
  const veil = (color, opacity) => {
    if (opacity > .01) layers.push(div().absolute().left(0).top(0).w(width).h(height).bg(color).opacity(opacity));
  };
  const glow = Math.max(sky.dawn, sky.dusk), night = sky.night * (1 - glow*.76);
  const skyWidth = Math.max(768, span);
  for (const [light, alpha] of [["day", 1], ["dusk", glow], ["night", night]]) {
    tile(`ride/sky-${light}`, (span-skyWidth)/2, 0, skyWidth, 180, alpha);
  }
  const sunX = span * (sky.hour < 12 ? .28 : .72);
  tile("ride/sun", sunX-48, 35+glow*32-48, 96, 96, 1-night);
  if (night > .5) layers.push(div().absolute().left(width*.72).top(height*.18).w(10*scale).h(10*scale)
    .rounded(100).bg("#ffedc8").opacity(night*(.3+.7*sky.moonlight)));
  if (edge && !sea) {
    const travel = Math.min(1500, Math.max(120, Math.round(edge.km)));
    // Sand haze pushes the true skyline into the distance behind the moving dunes.
    const sand = biome === "dunes";
    tile(`ride/ridge-${edge.a}-${edge.b}`, (span-skyWidth)/2 - fraction*travel, sand ? 45 : 0,
      skyWidth+travel, sand ? 56 : 112, sand ? .28 : terrain !== biome ? .64 : 1);
  }
  // The valley hides the foot of the site. Its lowest horizon is at row
  // 83 in dunes, 102 in Persia and 106 elsewhere (180-unit canvas).
  const landmark = site?.mark;
  if (landmark && !sea) {
    const file = `ride/site-${landmark.key}`;
    const cliff = landmark.key === "bisotun";
    const w = cliff ? 230 : 128, h = cliff ? 80 : 64;
    const base = biome === "dunes" ? 84 : valley.startsWith("persia-") ? 103 : 107;
    const x = groundX(site.delta) - w/2;
    tile(file + (biome === "snow" ? "-snow" : ""), x, base-h, w, h);
    if (LIT_SITES.has(landmark.key)) tile(file+"-lit", x, base-h, w, h, sky.night);
  }
  plane("valley", scroll);
  if (crossing && !sea) tile("ride/river", groundX(crossing.delta)-130, 98, 260, 34,
    clamp((22-Math.abs(crossing.delta))/4));
  if (site && !landmark && !sea && ["city", "town", "port"].includes(site.kind)) {
    tile(site.land === "china" ? "ride/village-tile" : "ride/village-adobe", groundX(site.delta)-90, 62, 180, 60);
  }
  plane("road", Math.floor(phase*14));
  const unit = Math.min(1, span/445);
  const sprite = (id, x, size, index) => {
    const pose = Math.floor(phase*2.5+index*.5) % 2;
    const frame = !working && !sea ? "still" : pose ? "b" : "a";
    const h = size*unit, w = h * SPRITES[id].w/SPRITES[id].h;
    const ground = 148 + index%2*3;
    if (!sea) layers.push(div().absolute().left((x-w*.6)*scale).top((ground-3)*scale)
      .w(w*scale).h(4*scale).rounded(100).bg("#42263575"));
    tile(`${id}-${frame}-r`, x-w/2, ground-h-pose, w, h);
  };
  const lead = span*.46;
  if (sea) sprite("felucca", lead, 84, 0);
  else {
    const pack = kind === "horse" ? "packhorse" : "packcamel";
    const beat = Math.floor(phase*2.5) % 2;
    if (kind === "horse") {
      // The pole runs behind the saddle. Only the cloth changes pose.
      tile("ride/pennant-"+beat, lead-78*unit, 148-121*unit, 65*unit, 76*unit);
    } else if (working) {
      if (kind !== "monk") tile("ride/pennant-"+beat, lead-85*unit, 148-120*unit, 62*unit, 70*unit);
      tile("ride/rein", lead-140*unit, 148-41*unit, 41*unit, 12*unit);
      tile("ride/rein", lead-58*unit, 148-41*unit, (kind === "monk" ? 56 : 40)*unit, 12*unit);
    }
    if (working && biome !== "snow" && biome !== "fields") {
      for (const x of [-166, -84, 0]) tile("ride/dust", lead+(x-72-beat*4)*unit, 133, 52*unit, 16*unit);
    }
    sprite(pack, lead-166*unit, 69, 2);
    sprite(pack, lead-84*unit, 74, 1);
    sprite(kind === "monk" ? "monk" : "hero-"+kind, lead, kind === "monk" ? 61 : 87, 0);
    if (kind === "horse") {
      // From each pack horse's bit to the baggage ring on the horse in front.
      tile("ride/horse-rope", lead-142*unit, 148-50*unit, 42*unit, 17*unit);
      tile("ride/horse-rope", lead-58*unit, 148-50*unit, 43*unit, 17*unit);
    }
    if (working && kind !== "monk") sprite("monk", lead+68*unit, 53, 3);
    if (!working && !blocked) tile("tent", lead+49*unit, 147-48*unit, 66*unit, 48*unit);
  }
  plane("near", Math.floor(phase*23));
  veil("#e87931", glow*.12);
  veil("#0a1039", night*.57);
  if (!working && !sea) {
    const prop = blocked ? "brokenwheel" : "bonfire";
    layers.push(image(`${ART}/${prop}.svg`).absolute().left((lead+32*unit)*scale).top((151-23*unit)*scale)
      .w(23*unit*scale).h(23*unit*scale));
  }
  const detail = sea ? "At sea" : crossing ? crossing.river : landmark ? landmark.what : `${Math.round(altitude)} m`;
  const status = blocked ? "Needs you" : working ? "On the road" : sea ? "At anchor" : "At camp";
  return div().id("ride-along").relative().w(width).h(height).overflow_hidden().bg("#202a46")
    .children(layers)
    .child(div().absolute().left(12).top(10).max_w(Math.max(80, width-158)).px(12).py(6).rounded(3)
      .border(1).border_color(BRONZE).bg("#15192ee8").font_family(SERIF)
      .child(div().truncate().font_weight(700).text_color(GOLD).text_size(15).child(prev === next ? next.name : `${prev.name}  →  ${next.name}`))
      .child(div().truncate().text_color(PARCH).text_size(12).child(`${Math.ceil(remaining)} km to ${next.name}  ·  ${detail}`)))
    .child(h_flex().absolute().right(12).top(10).child(button("ride-return", "Return to map", leave)))
    .child(div().absolute().left(12).top(height-31).max_w(width-24).truncate().px(9).py(3).rounded(3).bg("#171929dd")
      .font_family(SERIF).text_size(12).text_color(blocked ? "#ffae85" : PARCH).child(`${name}  ·  ${status}`));
}
