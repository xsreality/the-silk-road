// Compares a value with a JSON file in fixtures/. SNAPSHOT=update writes the file instead.
import { readFileSync, writeFileSync, existsSync, mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";

const DIR = fileURLToPath(new URL("./fixtures/", import.meta.url));

export function matches(name, value) {
  const file = `${DIR}${name}.json`, json = JSON.parse(JSON.stringify(value));
  if (process.env.SNAPSHOT === "update" || !existsSync(file)) {
    mkdirSync(DIR, { recursive: true });
    writeFileSync(file, JSON.stringify(json, null, 1) + "\n");
    return;
  }
  assert.deepStrictEqual(json, JSON.parse(readFileSync(file, "utf8")));
}
