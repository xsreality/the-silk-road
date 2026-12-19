// Measures one case of the matrix in measure.mjs, in a process of its own, and prints the result as JSON.
// A case: { scene, role, camera?, bench?, covered?, still?, dump? }. `dump` writes the visible tree to that file.
import { writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { host } from "herdr";
import { stage, measureRenders, simulate, visible, observe, Cx, fire } from "./scene.mjs";

const spec = JSON.parse(process.argv[2]);
const { view, cx, scene } = await stage(spec.scene, spec.role, { camera: spec.camera, bench: spec.bench });

let others = [];
if (spec.covered) {
  // The map opened as a dialog over the band: the dialog draws, then the band's one-second check sees it.
  const { default: SilkRoad } = await import("../../main.js");
  const band = host.props;
  host.props = { overlay: "ov1" };
  const dialog = new SilkRoad();
  dialog.cx = new Cx();
  dialog.init(host.props, dialog.cx);
  dialog.size = { width: 1624, height: 997 };
  dialog.measured = true;
  observe(scene, Date.now());
  dialog.render();
  others = [[dialog, dialog.cx ?? new Cx(), { overlay: "ov1" }]];
  host.props = band;
  fire(cx);
}

const m = measureRenders(view, scene, spec.renders ?? 5);
const text = visible(m.tree);
if (spec.dump) writeFileSync(spec.dump, text);
const sim = spec.seconds ? simulate(view, cx, scene, spec.seconds, others) : null;
delete m.tree;
console.log(JSON.stringify({ ...m, visible: createHash("sha1").update(text).digest("hex").slice(0, 12),
  ...(sim ? { wakeups: sim.perMinute.wakeups, renders: sim.perMinute.renders } : {}) }));
