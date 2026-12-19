#!/usr/bin/env python3
"""Installs this working copy of the mod beside the real one under another name, with a layout of its own, so it can
be tried and measured without touching the installed silk-road mod or its saved journeys.

  python3 tools/install_preview.py               # installs mods/silk-next and layouts/silk-next.json
  python3 tools/install_preview.py --as silk-try

The copy keeps its own storage (data/<name>/). Its asset paths, its overlay name and the layout's blocks point at
<name>. Open its map with `herdr-app do mod.open '{"name":"silk-next"}'`; show its layout with
`herdr-app do layout.switch '{"name":"silk-next"}'`."""
import argparse
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOD = HERE.parent
REPO_HERDR = MOD.parent.parent
APP = Path.home() / ".config/herdr-app"
SKIP = {"tools", ".DS_Store", "jsconfig.json", "gpui-kit.d.ts"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--as", dest="name", default="silk-next")
    name = ap.parse_args().name
    if name == "silk-road":
        raise SystemExit("The preview must not replace the installed silk-road mod.")
    dest = APP / "mods" / name
    dest.mkdir(parents=True, exist_ok=True)
    for src in MOD.iterdir():
        if src.name in SKIP:
            continue
        target = dest / src.name
        if src.is_dir():
            shutil.copytree(src, target, dirs_exist_ok=True)
        elif src.suffix == ".js":
            text = src.read_text()
            text = text.replace("mods/silk-road/", f"mods/{name}/").replace('"silk-road.', f'"{name}.')
            text = re.sub(r'(name:\s*)"silk-road"', rf'\1"{name}"', text)
            target.write_text(text)
        elif src.name == "mod.json":
            spec = json.loads(src.read_text())
            spec["title"] = f"{spec['title']} ({name})"
            for entry in spec.get("palette", []):
                entry["args"]["name"] = name
                entry["title"] = spec["title"]
            target.write_text(json.dumps(spec, indent=2) + "\n")
        else:
            shutil.copy2(src, target)
    layout = json.loads((REPO_HERDR / "layouts/silk-road.json").read_text())
    layout["title"] = f"{layout['title']} ({name})"
    layout.pop("preview", None)

    def point(node):
        if isinstance(node, dict):
            if node.get("mod") == "silk-road":
                node["mod"] = name
            for v in node.values():
                point(v)
        elif isinstance(node, list):
            for v in node:
                point(v)

    point(layout["children"])
    (APP / "layouts" / f"{name}.json").write_text(json.dumps(layout, indent=2) + "\n")
    print(f"Installed {dest} and layouts/{name}.json")


if __name__ == "__main__":
    main()
