#!/usr/bin/env python3
"""Coverage manifests for repo-audit.

plan   <repo> <outdir> [--budget N]   split tracked source files into shards (shard-XX.txt)
check  <repo> <shard.txt> <manifest.tsv>...  report files not yet reviewed; exit 1 until complete
selftest                              run the built-in checks

Manifest: one line per file, tab-separated: <path> <status> <note>
status: reviewed | partial | not-reviewed. A `reviewed` note must cite at least one
`backticked` identifier that occurs in that file (cheap guard against rubber-stamping).
Later manifests override earlier ones, so pass every round's manifest in order.
"""
import os, re, subprocess, sys, tempfile

SRC = {".rs", ".kt", ".kts", ".java", ".swift", ".m", ".mm", ".c", ".h", ".cc", ".cpp", ".hpp",
       ".go", ".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".rb", ".php", ".cs", ".fs", ".scala",
       ".ex", ".exs", ".erl", ".dart", ".lua", ".sh", ".bash", ".zsh", ".ps1", ".sql", ".zig",
       ".vue", ".svelte", ".gradle", ".toml", ".yml", ".yaml", ".xml", ".plist", ".entitlements"}
SKIP = re.compile(r"(^|/)(vendor|third_party|node_modules|target|build|dist|out|\.git|graphify-out|"
                  r"generated|gen|Pods|\.gradle)(/|$)|\.lock$|-lock\.|\.min\.|\.pb\.|_generated\.")


def files(repo):
    out = subprocess.run(["git", "-C", repo, "ls-files"], capture_output=True, text=True, check=True).stdout
    for p in out.splitlines():
        if os.path.splitext(p)[1] in SRC and not SKIP.search(p):
            try:
                with open(os.path.join(repo, p), errors="replace") as f:
                    yield p, sum(1 for _ in f)
            except OSError:
                pass


def plan(repo, outdir, budget=2500):
    # Pack whole directories in path order so neighbours share a shard; split only oversize dirs.
    dirs = {}
    for p, n in sorted(files(repo)):
        dirs.setdefault(os.path.dirname(p), []).append((p, n))
    shards, cur, size = [], [], 0
    for d in sorted(dirs):
        for p, n in dirs[d]:
            if cur and size + n > budget and (size >= budget // 2 or n > budget):
                shards.append(cur); cur, size = [], 0
            cur.append(p); size += n
    if cur:
        shards.append(cur)
    os.makedirs(outdir, exist_ok=True)
    for i, s in enumerate(shards, 1):
        with open(os.path.join(outdir, f"shard-{i:02d}.txt"), "w") as f:
            f.write("\n".join(s) + "\n")
        print(f"shard-{i:02d}\t{len(s)} files\t{s[0]} .. {s[-1]}")
    return shards


def check(repo, shard, manifests):
    want = [l.strip() for l in open(shard) if l.strip()]
    status = {}
    for m in manifests:
        for line in open(m):
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 2 and not line.startswith("#"):
                status[parts[0].strip()] = (parts[1].strip().lower(), parts[2] if len(parts) > 2 else "")
    missing, weak = [], []
    for p in want:
        st, note = status.get(p, ("absent", ""))
        if st != "reviewed":
            missing.append((p, st))
            continue
        idents = re.findall(r"`([^`\s]{3,})`", note)
        try:
            text = open(os.path.join(repo, p), errors="replace").read()
        except OSError:
            text = ""
        if not any(i in text for i in idents):
            weak.append(p)
    extra = sorted(set(status) - set(want))
    done = len(want) - len(missing) - len(weak)
    print(f"coverage {done}/{len(want)}")
    for p, st in missing:
        print(f"MISSING\t{p}\t{st}")
    for p in weak:
        print(f"UNPROVEN\t{p}\tnote cites no `identifier` from the file")
    for p in extra:
        print(f"EXTRA\t{p}\tnot in this shard (ignored)")
    return not missing and not weak


def selftest():
    with tempfile.TemporaryDirectory() as d:
        run = lambda *a: subprocess.run(["git", "-C", d, *a], capture_output=True, check=True)
        run("init", "-q")
        for p, body in {"a/x.rs": "fn alpha() {}\n" * 10, "a/y.rs": "fn beta() {}\n", "b/z.py": "def gamma(): pass\n",
                        "Cargo.lock": "x\n", "README.md": "doc\n"}.items():
            os.makedirs(os.path.join(d, os.path.dirname(p)), exist_ok=True)
            open(os.path.join(d, p), "w").write(body)
        run("add", "-A")
        shards = plan(d, os.path.join(d, ".shards"), budget=11)
        assert [p for s in shards for p in s] == ["a/x.rs", "a/y.rs", "b/z.py"], shards
        assert len(shards) == 2, shards
        shard = os.path.join(d, ".shards", "shard-01.txt")
        m1, m2 = os.path.join(d, "m1.tsv"), os.path.join(d, "m2.tsv")
        open(m1, "w").write("a/x.rs\treviewed\tchecked `alpha`\na/y.rs\treviewed\tlooks fine\n")
        assert not check(d, shard, [m1])  # y.rs note cites nothing real
        open(m2, "w").write("a/y.rs\treviewed\t`beta` is a no-op\n")
        assert check(d, shard, [m1, m2])
        open(m2, "w").write("a/y.rs\tnot-reviewed\tran out of budget\n")
        assert not check(d, shard, [m1, m2])
    print("selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["plan"] and len(a) >= 3:
        b = int(a[a.index("--budget") + 1]) if "--budget" in a else 2500
        plan(a[1], a[2], b)
    elif a[:1] == ["check"] and len(a) >= 4:
        sys.exit(0 if check(a[1], a[2], a[3:]) else 1)
    elif a[:1] == ["selftest"]:
        selftest()
    else:
        sys.exit(__doc__)
