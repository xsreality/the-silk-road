// The regions of the passport, east to west: each is a land of the map (place.land) and the places found in it.
import { PLACES } from "./scene.js";

export const REGIONS = [
  ["china", "China"], ["gobi", "Hexi and the Gobi"], ["tibet", "Tibet"], ["tarim", "Tarim Basin"], ["pamir", "The Pamirs"],
  ["gandhara", "Gandhara"], ["india", "India"], ["bactria", "Bactria"], ["sogdiana", "Sogdiana"], ["persia", "Persia"],
  ["mesopotamia", "Mesopotamia"], ["syria", "Syria and the Levant"], ["anatolia", "Anatolia"], ["rome", "Eastern Rome"],
].map(([id, name]) => ({ id, name, places: PLACES.filter((p) => p.land === id && p.kind !== "edge").map((p) => p.id) }));

export const REGION = Object.fromEntries(REGIONS.map((r) => [r.id, r]));
