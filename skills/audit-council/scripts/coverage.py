#!/usr/bin/env python3
"""Coverage manifests for audit-council.

plan    <repo> <audit>  [--budget N] [--aim a,b] [--only listfile]  risk-score files (only those listed, if given), pack shards, record a sha1 per file
check   <repo> <audit> <shard> [--round N]  report what is not yet proven reviewed; exit 1 until complete
summary <repo> <audit>                whole-audit coverage table; exit 1 while anything is incomplete
items   <lenses.md> <findings.md> <set>[,<set>...]  every lens item (e.g. L1, S3) closed with evidence? exit 1 if not
selftest

Layout under <audit>:
  shards/<shard>.txt            path \t sha1 \t risk      (baseline, written by plan)
  shards/index.tsv              shard \t risk \t files \t lines \t first..last
  manifest-<shard>-r<N>.tsv     path \t reviewed|partial|not-reviewed \t note   (written by reviewers)
  coverage.log                  shard \t round \t covered/total \t outcome      (keep|discard|crash)

A `reviewed` note must cite at least one `backticked` identifier occurring in that file.
A file whose current sha1 differs from the baseline is STALE: the review no longer matches the code.
"""
import glob, hashlib, math, os, re, subprocess, sys, tempfile

SRC = {".rs", ".kt", ".kts", ".java", ".swift", ".m", ".mm", ".c", ".h", ".cc", ".cpp", ".hpp",
       ".go", ".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".rb", ".php", ".cs", ".fs", ".scala",
       ".ex", ".exs", ".erl", ".dart", ".lua", ".sh", ".bash", ".zsh", ".ps1", ".sql", ".zig",
       ".vue", ".svelte", ".html", ".css", ".scss", ".less", ".xib", ".storyboard", ".strings", ".gradle", ".toml", ".yml", ".yaml", ".xml", ".plist", ".entitlements"}
SKIP = re.compile(r"(^|/)(vendor|third_party|node_modules|target|build|dist|out|\.git|graphify-out|"
                  r"generated|gen|Pods|\.gradle)(/|$)|\.lock$|-lock\.|\.min\.|\.pb\.|_generated\.")
# shortcut: path/content heuristics per aim, not a call graph; upgrade if triage misranks shards in practice.
AIMS = {
    "correctness": (r"lock|ipc|ffi|jni|bridge|unsafe|vpn|firewall|divert|driver|kernel|proxy|socket|relay|backup|"
                    r"import|persist|store|migrat|parse|enforce|daemon|service|engine|state",
                    r"unsafe\s*\{|extern\s+\"C\"|JNIEnv|Command::new|subprocess|exec[lv]?p?\(|fs::write|rename\(|"
                    r"flock|O_EXCL|Mutex|RwLock|spawn|thread::|DispatchQueue|@Volatile|synchronized|from_raw_fd|"
                    r"libc::|select!|serde_json::from|JSON\.parse"),
    "security": (r"auth|crypt|secur|token|session|passw|secret|updat|install|privil|elevat|sudo|ipc|socket|"
                 r"import|backup|parse|permission|manifest|entitle|workflow|\.github",
                 r"unsafe\s*\{|Command::new|subprocess|exec[lv]?p?\(|setuid|chmod|signature|verify|cert|"
                 r"deserializ|serde_json::from|JSON\.parse|pickle|eval\(|innerHTML|exported|tmp|temp_dir|"
                 r"pkexec|runas|SecCode|rand::|Random\("),
    "performance": (r"engine|loop|poll|shaper|meter|render|draw|view|stream|relay|queue|cache|index|scan",
                    r"\.clone\(\)|collect::<|sleep|interval|Duration::from_millis|Command::new|read_dir|/proc|"
                    r"request_repaint|LaunchedEffect|recompos|\.lock\(\)|block_on|fsync|sync_all|Regex::new"),
    "ui": (r"ui|view|screen|activity|fragment|compose|widget|layout|res/|strings|theme|dialog|\.xib|storyboard",
           r"@Composable|Modifier\.|contentDescription|accessibility|Text\(|Button\(|egui::|ui\.(label|button)|"
           r"SwiftUI|NSView|UIView|onClick|setText|R\.string"),
    "maintainability": (r"engine|lib|mod|util|common|core|manager",
                        r"TODO|FIXME|HACK|XXX|#\[allow|@Suppress|unwrap\(\)|expect\(|deprecated"),
}
RANK = {"high": 3, "med": 2, "low": 1}


def risk(rel, text, aims=("correctness",)):
    if TEST.search(rel):
        return "low"
    best = "low"
    for a in aims:
        pat, txt = AIMS[a]
        score = 2 * bool(re.search(pat, rel, re.I)) + min(len({m.group(0) for m in re.finditer(txt, text)}), 4)
        r = "high" if score >= 4 else "med" if score >= 2 else "low"
        best = max(best, r, key=RANK.get)
    return best


TEST = re.compile(r"(^|/)(tests?|__tests__|androidTest|spec|fixtures?)(/|$)|_test\.|\.test\.|Tests?\.\w+$")

def sha(path):
    try:
        return hashlib.sha1(open(path, "rb").read()).hexdigest()
    except OSError:
        return "missing"


def files(repo, aims=("correctness",), only=None):
    out = subprocess.run(["git", "-C", repo, "-c", "core.quotepath=off", "ls-files"], capture_output=True, text=True, check=True).stdout
    for p in sorted(out.splitlines()):
        if only is not None and p not in only:
            continue
        if os.path.splitext(p)[1] in SRC and not SKIP.search(p):
            full = os.path.join(repo, p)
            try:
                text = open(full, errors="replace").read()
            except OSError:
                continue
            yield p, len(text.splitlines()), sha(full), risk(p, text, aims)


def plan(repo, audit, budget=2500, aims=("correctness",), only=None):
    # Pack whole directories in path order so neighbours share a shard; split only oversize dirs.
    shards, cur, size = [], [], 0
    for f in files(repo, aims, only):
        if cur and size + f[1] > budget and (size >= budget // 2 or f[1] > budget):
            shards.append(cur); cur, size = [], 0
        cur.append(f); size += f[1]
    if cur:
        shards.append(cur)
    d = os.path.join(audit, "shards")
    os.makedirs(d, exist_ok=True)
    rows = []
    for i, s in enumerate(shards, 1):
        sid = f"shard-{i:02d}"
        with open(os.path.join(d, sid + ".txt"), "w") as fh:
            fh.writelines(f"{p}\t{h}\t{r}\n" for p, _, h, r in s)
        r = max((f[3] for f in s), key=RANK.get)
        rows.append((sid, r, len(s), sum(f[1] for f in s), f"{s[0][0]} .. {s[-1][0]}"))
    rows.sort(key=lambda x: (-RANK[x[1]], x[0]))  # review order: riskiest first
    with open(os.path.join(d, "index.tsv"), "w") as fh:
        for row in rows:
            line = "\t".join(map(str, row))
            fh.write(line + "\n"); print(line)
    return shards


def max_rounds(n_files):
    # Scale with shard size: small shards get 3 rounds, big ones up to 6.
    return max(3, min(6, 2 + math.ceil(n_files / 10)))


def check(repo, audit, sid, rnd=None, quiet=False):
    base = [l.rstrip("\n").split("\t") for l in open(os.path.join(audit, "shards", sid + ".txt")) if l.strip()]
    mans = sorted(glob.glob(os.path.join(audit, f"manifest-{sid}-r*.tsv")),
                  key=lambda m: int(re.search(r"-r(\d+)\.tsv$", m).group(1)))
    status = {}
    for m in mans:  # later rounds override earlier ones
        for line in open(m, errors="replace"):
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 2 and not line.startswith("#"):
                status[parts[0].strip()] = (parts[1].strip().lower(), parts[2] if len(parts) > 2 else "")
    missing, weak, stale = [], [], []
    for p, h, _ in base:
        full = os.path.join(repo, p)
        if sha(full) != h:
            stale.append(p); continue
        st, note = status.get(p, ("absent", ""))
        if st != "reviewed":
            missing.append((p, st)); continue
        text = open(full, errors="replace").read()
        if not any(i in text for i in re.findall(r"`([^`\s]{3,})`", note)):
            weak.append(p)
    done = len(base) - len(missing) - len(weak) - len(stale)
    if rnd is not None:
        log = os.path.join(audit, "coverage.log")
        prev = [l.split("\t") for l in open(log)] if os.path.exists(log) else []
        prev = [int(r[2].split("/")[0]) for r in prev if r[0] == sid]
        expected = os.path.join(audit, f"manifest-{sid}-r{rnd}.tsv")
        outcome = "crash" if not os.path.exists(expected) else "keep" if done > (prev[-1] if prev else 0) else "discard"
        with open(log, "a") as fh:
            fh.write(f"{sid}\t{rnd}\t{done}/{len(base)}\t{outcome}\n")
        cap = max_rounds(len(base))
        if not quiet:
            print(f"round {rnd}/{cap} {outcome}" + ("  -> CAP REACHED: report the rest as unreviewed" if rnd >= cap and done < len(base) else ""))
    if not quiet:
        print(f"coverage {sid} {done}/{len(base)}")
        for p, st in missing:
            print(f"MISSING\t{p}\t{st}")
        for p in weak:
            print(f"UNPROVEN\t{p}\tnote cites no `identifier` from the file")
        for p in stale:
            print(f"STALE\t{p}\tfile changed since plan; re-review it (or re-plan if the change is intended)")
    return done, len(base)


def summary(repo, audit):
    total = covered = 0
    for row in open(os.path.join(audit, "shards", "index.tsv")):
        sid, r = row.split("\t")[:2]
        done, n = check(repo, audit, sid, quiet=True)
        covered += done; total += n
        print(f"{sid}\t{r}\t{done}/{n}" + ("" if done == n else "\tINCOMPLETE"))
    print(f"TOTAL\t{covered}/{total}\t" + ("complete" if covered == total else "Audit incomplete"))
    return covered == total


def items(lenses, findings, sets):
    # Every item ID in the chosen lens sets must appear in the findings file with a status;
    # CLEARED needs evidence: a file:line or an explicit `search:` statement.
    want, sec = [], None
    for line in open(lenses):
        m = re.match(r"## ([A-Z]\d+)\.", line)
        if m:
            sec = m.group(1)
        m = re.search(r"\*\*([A-Z]\d+\.\d+)", line)
        if m and sec and any(sec == s or (s.isalpha() and sec.startswith(s) and sec[len(s):].isdigit()) for s in sets):
            want.append(m.group(1))
    text = open(findings, errors="replace").read().splitlines()
    open_items = []
    for i in want:
        rows = [l for l in text if re.search(rf"(?<![\w.]){re.escape(i)}(?![\d])", l)]
        st = next((m.group(1) for l in rows for m in [re.search(r"\b(FOUND|CLEARED|UNPROVEN|N/A)\b", l)] if m), None)
        if st is None:
            open_items.append((i, "no status"))
        elif st == "CLEARED" and not any(re.search(r"[\w./-]+\.\w+:\d+|search:", l) for l in rows):
            open_items.append((i, "CLEARED without file:line or search: evidence"))
        elif st == "UNPROVEN":
            open_items.append((i, "UNPROVEN"))
    print(f"items {len(want) - len(open_items)}/{len(want)} closed")
    for i, why in open_items:
        print(f"OPEN\t{i}\t{why}")
    return not open_items


def selftest():
    with tempfile.TemporaryDirectory() as d:
        repo, audit = os.path.join(d, "repo"), os.path.join(d, "audit")
        os.makedirs(repo)
        run = lambda *a: subprocess.run(["git", "-C", repo, *a], capture_output=True, check=True)
        run("init", "-q")
        src = {"a/x.rs": "fn alpha() {}\n" * 10, "a/y.rs": "fn beta() {}\n",
               "src/lock.rs": "unsafe { libc::flock(0, 0) }\nlet m = Mutex::new(0);\nstd::fs::write(p, b)\n",
               "Cargo.lock": "x\n", "README.md": "doc\n", "z/prüfung.py": "x = 1\n"}
        for p, body in src.items():
            os.makedirs(os.path.join(repo, os.path.dirname(p)), exist_ok=True)
            open(os.path.join(repo, p), "w").write(body)
        run("add", "-A")
        shards = plan(repo, audit, budget=11)
        assert [f[0] for s in shards for f in s] == ["a/x.rs", "a/y.rs", "src/lock.rs", "z/prüfung.py"], shards
        assert [f[0] for f in files(repo, only={"a/y.rs"})] == ["a/y.rs"]
        assert open(os.path.join(audit, "shards", "index.tsv")).readline().startswith("shard-02\thigh")
        m = lambda n, body: open(os.path.join(audit, f"manifest-shard-01-r{n}.tsv"), "w").write(body)
        m(1, "a/x.rs\treviewed\tchecked `alpha`\na/y.rs\treviewed\tlooks fine\n")
        assert check(repo, audit, "shard-01", 1, quiet=True) == (1, 2)  # y.rs unproven
        m(2, "a/y.rs\treviewed\t`beta` is a no-op\n")
        assert check(repo, audit, "shard-01", 2, quiet=True) == (2, 2)
        assert check(repo, audit, "shard-01", 3, quiet=True) == (2, 2)  # r3 manifest absent -> crash
        log = [l.split("\t")[3].strip() for l in open(os.path.join(audit, "coverage.log"))]
        assert log == ["keep", "keep", "crash"], log
        open(os.path.join(repo, "a/y.rs"), "a").write("// edited\n")
        assert check(repo, audit, "shard-01", quiet=True) == (1, 2)  # stale
        assert not summary(repo, audit)
        assert max_rounds(5) == 3 and max_rounds(200) == 6
        assert risk("src/ui/screen.kt", "@Composable fun A() { Text(x); Button(y) }", ("ui",)) == "high"
        assert risk("src/ui/screen.kt", "@Composable fun A() { Text(x); Button(y) }", ("security",)) == "low"
        lz, fd = os.path.join(d, "lenses.md"), os.path.join(d, "f.md")
        open(lz, "w").write("## L1. x\n- **L1.1 a**\n- **L1.2 b**\n## S1. y\n- **S1.1 c**\n")
        open(fd, "w").write("| L1.1 | FOUND | L1-1 |\n| L1.2 | CLEARED | looked |\n")
        assert not items(lz, fd, ["L"])  # L1.2 has no evidence
        open(fd, "a").write("| L1.2 | CLEARED | guard at src/a.rs:12 |\n")
        assert items(lz, fd, ["L1"]) and not items(lz, fd, ["L", "S"])
    print("selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, dflt: int(a[a.index(k) + 1]) if k in a else dflt
    if a[:1] == ["plan"] and len(a) >= 3:
        aims = tuple(a[a.index("--aim") + 1].split(",")) if "--aim" in a else ("correctness",)
        bad = [x for x in aims if x not in AIMS]
        if bad:
            sys.exit(f"unknown aim {bad}; choose from {sorted(AIMS)}")
        only = set(open(a[a.index("--only") + 1]).read().split("\n")) - {""} if "--only" in a else None
        plan(a[1], a[2], opt("--budget", 2500), aims, only)
    elif a[:1] == ["check"] and len(a) >= 4:
        done, n = check(a[1], a[2], a[3], opt("--round", None))
        sys.exit(0 if done == n else 1)
    elif a[:1] == ["summary"] and len(a) >= 3:
        sys.exit(0 if summary(a[1], a[2]) else 1)
    elif a[:1] == ["items"] and len(a) >= 4:
        sys.exit(0 if items(a[1], a[2], a[3].split(",")) else 1)
    elif a[:1] == ["selftest"]:
        selftest()
    else:
        sys.exit(__doc__)
