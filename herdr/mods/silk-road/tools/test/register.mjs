import { registerHooks } from "node:module";
import "./stubs/globals.mjs";

const STUBS = { herdr: "herdr.mjs", "gpui-kit": "gpui-kit.mjs", "gpui-base": "gpui-base.mjs" };

// The host's modules resolve to the stubs beside this file, so the mod's own code runs unchanged under Node.
registerHooks({
  resolve(specifier, context, next) {
    if (STUBS[specifier]) return { url: new URL(`./stubs/${STUBS[specifier]}`, import.meta.url).href, shortCircuit: true };
    if (specifier === "./bench.js" && !context.parentURL?.includes("/tools/")) {
      return { url: new URL("./stubs/bench.mjs", import.meta.url).href, shortCircuit: true };
    }
    return next(specifier, context);
  },
});
