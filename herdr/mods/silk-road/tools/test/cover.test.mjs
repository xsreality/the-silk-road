// The band under the map dialog: it hides its layers while the dialog is open, however rarely the dialog draws,
// comes back as soon as the dialog closes, and keeps raising its alerts throughout.
import { test } from "node:test";
import assert from "node:assert/strict";
import { host } from "herdr";
import { stage, count, Cx, observe, fire } from "./scene.mjs";

const clock = globalThis.__clock;

test("a quiet dialog keeps the band covered, and closing it uncovers the band", async () => {
  const { view: band, cx, scene } = await stage("five", "band");
  const full = count(band.render()).nodes;
  const { default: SilkRoad } = await import("../../main.js");
  const props = host.props;
  host.props = { overlay: "ov1" };
  const dialog = new SilkRoad(), dcx = new Cx();
  dialog.init(host.props, dcx);
  host.props = props;
  const tick = (c) => fire(c);
  const beat = () => { host.props = { overlay: "ov1" }; tick(dcx); host.props = props; };

  // The dialog never draws: only its heartbeat runs, for half a minute.
  for (let i = 0; i < 30; i++) {
    clock.t += 1000;
    observe(scene, clock.t);
    beat();
    tick(cx);
  }
  const covered = count(band.render()).nodes;
  assert.ok(covered < full / 10, `covered band keeps only its ground: ${covered} of ${full} elements`);

  host.props = { overlay: "ov1" };
  await dialog.close();
  host.props = props;
  clock.t += 1000;
  tick(cx);
  const back = count(band.render()).nodes;
  assert.ok(Math.abs(back - full) < full * 0.05, `the band is whole again a second after the dialog closes: ${back} of ${full}`);
});

test("a covered band still warns once of a storm", async () => {
  const { view: band, cx, scene } = await stage("five", "band");
  const { default: SilkRoad } = await import("../../main.js");
  const props = host.props;
  host.props = { overlay: "ov1" };
  const dialog = new SilkRoad(), dcx = new Cx();
  dialog.init(host.props, dcx);
  fire(dcx);
  host.props = props;
  fire(cx);
  host.notes.length = 0;
  // Agent t2 has been blocked 15 minutes: carry on until it has waited past half an hour.
  for (let m = 0; m < 20; m++) {
    clock.t += 60000;
    observe(scene, clock.t);
    band.render();
    band.render();
  }
  const storms = host.notes.filter((n) => /has waited/.test(n.title));
  assert.equal(storms.length, 1);
  assert.deepEqual(storms[0].action, { name: "agent.focus", args: { terminal: "t2" } });
});
