#!/usr/bin/env python3
"""Copy the portable part of T3 Code's provider settings between machines.

  sync.py extract [--settings P] [--instances a,b]   > payload.json
  sync.py apply   [--settings P] [--dry-run]         < payload.json

Only keys on the allowlists below ever leave a machine. Secrets (sensitive
environment entries, secrets/, logins) are never read into a payload.
Standard library only, Python 3.8+.
"""
import argparse
import datetime
import glob
import json
import os
import sys
import tempfile

TOP_KEYS = ("providerModelPreferences", "favorites", "defaultModelSelection",
            "fallbackModelSelection", "textGenerationModelSelection")
INSTANCE_KEYS = ("driver", "displayName", "accentColor", "enabled")
CONFIG_KEYS = ("customModels", "autoCompactWindow")
# Known machine-specific keys: kept on each machine, never reported as unknown.
LOCAL_INSTANCE_KEYS = ("environment", "config", "usageAccess")
LOCAL_CONFIG_KEYS = ("homePath", "binaryPath")
SELECTION_KEYS = ("defaultModelSelection", "fallbackModelSelection", "textGenerationModelSelection")
FORMAT = 1
KEEP_BACKUPS = 10


def default_settings():
    home = os.environ.get("T3CODE_HOME") or os.path.join(os.path.expanduser("~"), ".t3")
    return os.path.join(home, "userdata", "settings.json")


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def portable_env(entries):
    # Only entries explicitly marked non-sensitive; anything unmarked or redacted stays home.
    return [{"name": e["name"], "value": e.get("value", ""), "sensitive": False}
            for e in entries or []
            if isinstance(e, dict) and e.get("sensitive") is False
            and not e.get("valueRedacted") and "name" in e]


def warn_unknown(iid, inst):
    for k in inst:
        if k not in INSTANCE_KEYS and k not in LOCAL_INSTANCE_KEYS:
            print("unsynced key: providerInstances.%s.%s" % (iid, k), file=sys.stderr)
    for k in inst.get("config") or {}:
        if k not in CONFIG_KEYS and k not in LOCAL_CONFIG_KEYS:
            print("unsynced key: providerInstances.%s.config.%s" % (iid, k), file=sys.stderr)


def extract(settings, only=None):
    instances = {}
    for iid, inst in (settings.get("providerInstances") or {}).items():
        if only is not None and iid not in only:
            continue
        warn_unknown(iid, inst)
        out = {k: inst[k] for k in INSTANCE_KEYS if k in inst}
        cfg = {k: v for k, v in (inst.get("config") or {}).items() if k in CONFIG_KEYS}
        if cfg:
            out["config"] = cfg
        env = portable_env(inst.get("environment"))
        if env:
            out["environment"] = env
        instances[iid] = out
    top = {}
    for k in TOP_KEYS:
        if settings.get(k) is None:
            continue
        v = settings[k]
        if k == "providerModelPreferences":
            v = {i: p for i, p in v.items() if i in instances}
        elif k in SELECTION_KEYS and v.get("instanceId") not in instances:
            continue
        top[k] = v
    return {"t3ProviderSync": FORMAT, "top": top, "instances": instances}


def merge(target, payload):
    if payload.get("t3ProviderSync") != FORMAT:
        raise SystemExit("payload format %r, expected %d" % (payload.get("t3ProviderSync"), FORMAT))
    out = json.loads(json.dumps(target))
    for k, v in payload["top"].items():
        if k not in TOP_KEYS:
            raise SystemExit("payload carries non-allowlisted key %r" % k)
        if k == "providerModelPreferences":
            prefs = out.get(k) or {}
            out[k] = dict(prefs, **{i: merge_prefs(prefs.get(i), p) for i, p in v.items()})
        else:
            out[k] = v
    insts = out.setdefault("providerInstances", {})
    for iid, src in payload["instances"].items():
        dst = insts.setdefault(iid, {})
        dst.update({k: src[k] for k in INSTANCE_KEYS if k in src})
        if "config" in src:
            cfg = dst.setdefault("config", {})
            cfg.update({k: v for k, v in src["config"].items() if k in CONFIG_KEYS})
        if "environment" in src:
            new = {e["name"]: e for e in portable_env(src["environment"])}
            kept = [e for e in dst.get("environment") or [] if e.get("name") not in new]
            dst["environment"] = kept + list(new.values())
    return out


def merge_prefs(dst, src):
    """Source wins for models it knows; models only the target lists keep their hidden state and place."""
    dst = dst or {}
    known = set(src.get("modelOrder") or []) | set(src.get("hiddenModels") or [])
    hidden = list(src.get("hiddenModels") or [])
    hidden += [m for m in dst.get("hiddenModels") or [] if m not in known]
    order = list(src.get("modelOrder") or [])
    prev = None
    for m in dst.get("modelOrder") or []:
        if m not in known and m not in order:
            order.insert(order.index(prev) + 1 if prev in order else 0, m)
        prev = m
    out = dict(dst, **src)
    out.update(hiddenModels=hidden, modelOrder=order)
    return out


def changes(old, new, path=""):
    if isinstance(old, dict) and isinstance(new, dict):
        for k in sorted(set(old) | set(new)):
            p = "%s.%s" % (path, k) if path else k
            if k not in old:
                yield "+ %s = %s" % (p, short(new[k]))
            elif k not in new:
                yield "- %s" % p
            else:
                yield from changes(old[k], new[k], p)
    elif old != new and path.endswith(".environment"):  # a value may be a secret nobody marked as one
        a, b = ({str(e.get("name")): e for e in v or []} for v in (old, new))
        yield "~ %s: %s" % (path, ", ".join(sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))) or "order")
    elif old != new:
        yield "~ %s: %s -> %s" % (path, short(old), short(new))


def short(v):
    s = json.dumps(v, ensure_ascii=False)
    return s if len(s) <= 120 else s[:117] + "..."


def write_atomic(path, data):
    mode = os.stat(path).st_mode & 0o777
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".settings.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def backup(path):
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    dst = "%s.bak.t3ps.%s" % (path, stamp)
    with open(path, "rb") as a, open(dst, "wb", opener=lambda p, flags: os.open(p, flags, 0o600)) as b:
        b.write(a.read())
    for old in sorted(glob.glob(path + ".bak.t3ps.*"))[:-KEEP_BACKUPS]:
        os.unlink(old)
    return dst


def apply(path, payload, dry_run):
    for _ in range(3):
        before = os.stat(path).st_mtime_ns
        target = read(path)
        merged = merge(target, payload)
        diff = list(changes(target, merged))
        print("\n".join(diff) if diff else "no changes")
        if dry_run or not diff:
            return 0
        if os.stat(path).st_mtime_ns != before:
            print("settings changed while merging, retrying", file=sys.stderr)
            continue
        print("backup: %s" % backup(path))
        write_atomic(path, merged)
        print("written: %s" % path)
        return 0
    print("settings kept changing; nothing written", file=sys.stderr)
    return 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["extract", "apply"])
    ap.add_argument("--settings", default=default_settings())
    ap.add_argument("--instances", help="comma-separated provider instance ids (extract; default all)")
    ap.add_argument("--dry-run", action="store_true", help="apply: print the changes, write nothing")
    a = ap.parse_args(argv)
    if not os.path.isfile(a.settings):
        print("no T3 settings at %s (open T3 once, or pass --settings)" % a.settings, file=sys.stderr)
        return 2
    if a.command == "extract":
        only = set(a.instances.split(",")) if a.instances else None
        json.dump(extract(read(a.settings), only), sys.stdout, indent=2, ensure_ascii=False)
        print()
        return 0
    return apply(a.settings, json.load(sys.stdin), a.dry_run)


if __name__ == "__main__":
    sys.exit(main())
