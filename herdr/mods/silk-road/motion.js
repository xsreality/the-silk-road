// What may move on the map right now. Travel never depends on it: a still map covers the same road as a lively one.
//
// Modes, for how often a copy redraws and which of its layers animate:
//   work     the band while you work: caravans step at each redraw, nothing loops
//   observe  the camera rides with a caravan: it and what is near it move
//   explore  the dialog, or the band just after you touched it: everything moves
//   panel    the caravanserai: nothing moves, it redraws for its clocks and when agents change
//   inactive the window is not in front, and the layout does not keep playing there
//   hidden   the window cannot be seen, or the dialog covers the band
export const PACE = { explore: 400, observe: 600, work: 3000, camp: 20000, panel: 15000, inactive: 30000, hidden: Infinity };
// How long the band stays lively after it was last touched.
export const TOUCH = 60000;
// A native loop keeps Herdr repainting the whole window about 30 times a second, so one loop costs nearly as much
// as hundreds: a calm mode runs none. A caravan that has just come to need you pulses for this long, then holds still.
export const BURST = 20000;
// The layers that animate in each mode. In calm modes a working caravan steps between its poses at each redraw.
export const MOVES = {
  explore: null,
  observe: new Set(["bodies", "tags", "life", "fete", "night"]),
  work: new Set(),
  panel: new Set(),
};

// `step`: a sprite being drawn steps rather than loops; `pose`: which of its two poses this redraw shows.
export const state = { still: false, paused: false, hidden: false, hush: false, drawing: false, step: false, pose: 0 };

// A linear native pulse takes half a period to go from high to low. Opacity
// clamps at 0 and 1, so a range of 3 blends a 520 ms stride for 87 ms (~3
// paints at 30 Hz). Cap slower swaps at 100 ms. The two poses overlap a
// little at the midpoint to keep the body opaque against the scenery.
export function poseBlend(period, second) {
  const half = Math.max(1.5, period / 400);
  const from = second ? .75 - half : .75 + half;
  return { from, to: 1.5 - from, period, easing: "linear" };
}

// True while this mod draws something that must hold still: loops and transitions are left out.
export const quiet = () => state.drawing && (state.still || state.paused || state.hidden || state.hush);

// Builds with animation on or off, whatever the layer around it said. `step`: two-pose sprites alternate by redraw.
export function hush(on, make, step = false) {
  const was = [state.hush, state.step];
  state.hush = on;
  state.step = step;
  try { return make(); } finally { [state.hush, state.step] = was; }
}

// The mode a copy is in. `role`: "map" for the band, "caravanserai", or null for the dialog.
export function modeOf({ role, overlay, visible, active, covered, follow, touched, lively, now }) {
  if (!visible || (role === "map" && covered)) return "hidden";
  if (!active) return "inactive";
  if (role === "caravanserai") return "panel";
  if (overlay || lively) return "explore";
  if (follow) return "observe";
  return now - (touched ?? -Infinity) < TOUCH ? "explore" : "work";
}

// How long until a copy in this mode redraws. `moving`: some caravan is on the road, or a traveller of history rides.
export function paceOf(mode, moving) {
  if (mode === "work") return moving ? PACE.work : PACE.camp;
  return PACE[mode];
}
