import { test } from "node:test";
import assert from "node:assert/strict";
import { plan, routeOf, ROUTES_KEPT } from "../../routes.js";
import { HOMES, KM_PER_HOUR, PLACES, EDGES, LANDMARKS } from "../../scene.js";

// The routing sample from plans/the-long-journey.md: 100 addresses per home, out and back. Kept to compare
// against after any change to routing.
test("route sample matches the review's fixture", () => {
  const outbound = [], gaps = [], round = [], places = new Set(), edges = new Set();
  for (const home of HOMES) for (let i = 0; i < 100; i++) {
    let total = 0;
    for (const lap of [0, 1]) {
      const path = plan(`agent-${i}`, home, lap), r = routeOf(path), minutes = (60 * r.km) / KM_PER_HOUR;
      total += minutes;
      if (!lap) {
        outbound.push(minutes);
        for (let j = 1; j < r.stops.length; j++) gaps.push(minutes * (r.stops[j].d - r.stops[j - 1].d));
      }
      path.forEach((id, j) => { places.add(id); if (j) edges.add([path[j - 1], id].sort().join("/")); });
    }
    round.push(total);
  }
  const median = (a) => a.sort((x, y) => x - y)[Math.floor(a.length / 2)];
  assert.equal(median(outbound).toFixed(4), "23.7588");
  assert.equal((median(gaps) * 60).toFixed(2), "78.05");
  assert.equal(median(round).toFixed(4), "51.7517");
  assert.equal(places.size, 131);
  assert.equal(edges.size, 152);
});

test("only the routes last used are kept", () => {
  const paths = Array.from({ length: ROUTES_KEPT + 1 }, (_, i) => PLACES.slice(i, i + 2).map((p) => p.id));
  const [used, idle] = paths.slice(0, 2).map(routeOf);
  for (const path of paths.slice(2)) {
    routeOf(path);
    assert.equal(routeOf(paths[0]), used);
  }
  assert.notEqual(routeOf(paths[1]), idle);
});

test("the world has the size the review measured", () => {
  assert.equal(PLACES.length, 156);
  assert.equal(EDGES.length, 187);
  assert.equal(HOMES.length, 8);
  assert.equal(LANDMARKS.length, 53);
  assert.equal(KM_PER_HOUR, 11285.9);
});
