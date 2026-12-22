#!/usr/bin/env python3
"""List techs+pinned versions in a project and whether references/<tech>/changes is fresh."""
import json, re, sys, tomllib
import changes  # sibling module
from datetime import date
from pathlib import Path

REF = changes.REF
STALE_DAYS = 45
root = Path(sys.argv[1] if len(sys.argv) > 1 and "=" not in sys.argv[1] else ".")
found = {}

ALIAS = {"next": "nextjs", "node": "nodejs"}  # package name -> reference file

def add(tech, ver):
    tech = tech.lower().replace(".", "")
    found[ALIAS.get(tech, tech)] = re.sub(r"^[\^~>=<v\s]+", "", str(ver)).strip() or "?"

pj = root / "package.json"
if pj.exists():
    d = json.loads(pj.read_text())
    deps = {**d.get("dependencies", {}), **d.get("devDependencies", {})}
    for k in ("next", "react", "vue", "svelte", "typescript", "vite", "tailwindcss", "astro", "nuxt", "express"):
        if k in deps: add(k, deps[k])
    if "engines" in d and "node" in d["engines"]: add("node", d["engines"]["node"])
pp = root / "pyproject.toml"
if pp.exists():
    d = tomllib.loads(pp.read_text())
    if rp := d.get("project", {}).get("requires-python"): add("python", rp)
    for dep in d.get("project", {}).get("dependencies", []):
        m = re.match(r"([A-Za-z0-9_.-]+)\s*[=<>~!]*\s*([\d.]*)", dep)
        if m and m[1].lower() in ("django", "fastapi", "flask", "pydantic", "sqlalchemy"): add(m[1], m[2] or "?")
ct = root / "Cargo.toml"
if ct.exists():
    d = tomllib.loads(ct.read_text())
    # edition (2021/2024) is not a toolchain version; use rustc itself
    import subprocess
    try: add("rust", subprocess.run(["rustc", "--version"], capture_output=True, text=True).stdout.split()[1])
    except (OSError, IndexError): add("rust", "?")
gm = root / "go.mod"
if gm.exists():
    if m := re.search(r"^go\s+([\d.]+)", gm.read_text(), re.M): add("go", m[1])
ps = root / "pubspec.yaml"
if ps.exists():
    txt = ps.read_text()
    if re.search(r"^\s*sdk:\s*flutter\b", txt, re.M):
        if m := re.search(r"^\s*flutter:\s*['\"]?([^\s'\"#]*\d[^\s'\"#]*)", txt, re.M):
            add("flutter", m[1])
        else:
            import subprocess
            try:
                out = subprocess.run(["flutter", "--version"], capture_output=True, text=True).stdout
                add("flutter", re.search(r"Flutter\s+([\d.]+)", out)[1])
            except (OSError, TypeError):
                add("flutter", "?")
if (root / "typst.toml").exists() or next(root.glob("*.typ"), None):
    import subprocess
    try: add("typst", subprocess.run(["typst", "--version"], capture_output=True, text=True).stdout.split()[1])
    except (OSError, IndexError): add("typst", "?")
if next(root.glob("**/*.d2"), None):
    import subprocess
    try: add("d2", subprocess.run(["d2", "--version"], capture_output=True, text=True).stdout.strip().lstrip("v") or "?")
    except OSError: add("d2", "?")
for a in sys.argv[1:]:  # manual overrides: tech=version
    if "=" in a: add(*a.split("=", 1))

print(f"{'tech':<12}{'pinned':<12}{'covers':<14}{'verified':<12}status")
for tech, pinned in sorted(found.items()):
    ch = changes.load(tech) if (REF / tech / "changes").is_dir() else []
    if not ch:
        print(f"{tech:<12}{pinned:<12}{'-':<14}{'-':<12}missing"); continue
    fl = REF / tech / "coverage"
    floor = fl.read_text().strip() if fl.exists() else None
    top = max((c["since"] for c in ch), key=changes.ver)
    von = max(c["verified_on"] for c in ch)
    age = (date.today() - date.fromisoformat(von)).days
    known = bool(re.search(r"\d", pinned))  # not "?", "latest" or "*"
    if known and floor and changes.ver(pinned) < changes.ver(floor): st = f"below-floor (notes start at {floor}; extend history backwards)"
    elif age > STALE_DAYS or (known and changes.ver(pinned)[0] > changes.ver(top)[0]): st = "stale"
    else: st = "ok"
    print(f"{tech:<12}{pinned:<12}{(floor or '?')+'-'+top:<14}{von:<12}{st}")
