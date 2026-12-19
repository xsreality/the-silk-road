// What a working day on the road leaves behind: positions, journals, chronicle, trades and alerts. Recorded from the
// code before The Long Journey's changes, so reorganising the bookkeeping cannot change a classic journey.
import { test } from "node:test";
import assert from "node:assert/strict";
import { advance, amend } from "../../journey.js";
import { meetings } from "../../encounters.js";
import { replay, summary, T0 } from "./timeline.mjs";
import { matches } from "./snapshot.mjs";

test("a classic day replays to the recorded journeys, chronicle and alerts", () => {
  const keeper = {};
  const alerts = replay((list, now) => {
    const { alerts } = advance(keeper, list, now);
    meetings(keeper, list, now);
    return alerts;
  });
  const road = amend(keeper, T0, () => false);
  matches("classic-day", { alerts, ...summary(road) });
  assert.deepEqual(alerts.map((a) => a.name), ["caravan t2", "caravan t5"], "one storm warning for each agent blocked over 30 minutes");
});
