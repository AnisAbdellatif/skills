#!/usr/bin/env python3
"""Coverage manifests for repo-audit.

plan    <repo> <audit>  [--budget N]  risk-score files, pack shards, record a sha1 per file
check   <repo> <audit> <shard> [--round N]  report what is not yet proven reviewed; exit 1 until complete
summary <repo> <audit>                whole-audit coverage table; exit 1 while anything is incomplete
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
       ".vue", ".svelte", ".gradle", ".toml", ".yml", ".yaml", ".xml", ".plist", ".entitlements"}
SKIP = re.compile(r"(^|/)(vendor|third_party|node_modules|target|build|dist|out|\.git|graphify-out|"
                  r"generated|gen|Pods|\.gradle)(/|$)|\.lock$|-lock\.|\.min\.|\.pb\.|_generated\.")
# shortcut: path/content heuristics, not a call graph; upgrade if triage misranks shards in practice.
RISK_PATH = re.compile(r"auth|crypt|secur|token|session|passw|secret|updat|install|privil|elevat|sudo|"
                       r"ipc|ffi|jni|bridge|unsafe|lock|vpn|firewall|divert|driver|kernel|proxy|socket|"
                       r"relay|backup|import|persist|store|migrat|parse|enforce|daemon|service", re.I)
RISK_TEXT = re.compile(r"unsafe\s*\{|extern\s+\"C\"|JNIEnv|Command::new|subprocess|exec[lv]?p?\(|"
                       r"fs::write|rename\(|flock|O_EXCL|Mutex|RwLock|spawn|thread::|DispatchQueue|"
                       r"@Volatile|synchronized|from_raw_fd|libc::|setuid|chmod|signature|verify|"
                       r"deserializ|serde_json::from|JSON\.parse|pickle|eval\(")
TEST = re.compile(r"(^|/)(tests?|__tests__|androidTest|spec|fixtures?)(/|$)|_test\.|\.test\.|Tests?\.\w+$")
RANK = {"high": 3, "med": 2, "low": 1}


def sha(path):
    try:
        return hashlib.sha1(open(path, "rb").read()).hexdigest()
    except OSError:
        return "missing"


def risk(rel, text):
    if TEST.search(rel):
        return "low"
    score = 2 * bool(RISK_PATH.search(rel)) + min(len(set(RISK_TEXT.findall(text))), 4)
    return "high" if score >= 4 else "med" if score >= 2 else "low"


def files(repo):
    out = subprocess.run(["git", "-C", repo, "ls-files"], capture_output=True, text=True, check=True).stdout
    for p in sorted(out.splitlines()):
        if os.path.splitext(p)[1] in SRC and not SKIP.search(p):
            full = os.path.join(repo, p)
            try:
                text = open(full, errors="replace").read()
            except OSError:
                continue
            yield p, len(text.splitlines()), sha(full), risk(p, text)


def plan(repo, audit, budget=2500):
    # Pack whole directories in path order so neighbours share a shard; split only oversize dirs.
    shards, cur, size = [], [], 0
    for f in files(repo):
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


def selftest():
    with tempfile.TemporaryDirectory() as d:
        repo, audit = os.path.join(d, "repo"), os.path.join(d, "audit")
        os.makedirs(repo)
        run = lambda *a: subprocess.run(["git", "-C", repo, *a], capture_output=True, check=True)
        run("init", "-q")
        src = {"a/x.rs": "fn alpha() {}\n" * 10, "a/y.rs": "fn beta() {}\n",
               "src/lock.rs": "unsafe { libc::flock(0, 0) }\nlet m = Mutex::new(0);\nstd::fs::write(p, b)\n",
               "Cargo.lock": "x\n", "README.md": "doc\n"}
        for p, body in src.items():
            os.makedirs(os.path.join(repo, os.path.dirname(p)), exist_ok=True)
            open(os.path.join(repo, p), "w").write(body)
        run("add", "-A")
        shards = plan(repo, audit, budget=11)
        assert [f[0] for s in shards for f in s] == ["a/x.rs", "a/y.rs", "src/lock.rs"], shards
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
    print("selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, dflt: int(a[a.index(k) + 1]) if k in a else dflt
    if a[:1] == ["plan"] and len(a) >= 3:
        plan(a[1], a[2], opt("--budget", 2500))
    elif a[:1] == ["check"] and len(a) >= 4:
        done, n = check(a[1], a[2], a[3], opt("--round", None))
        sys.exit(0 if done == n else 1)
    elif a[:1] == ["summary"] and len(a) >= 3:
        sys.exit(0 if summary(a[1], a[2]) else 1)
    elif a[:1] == ["selftest"]:
        selftest()
    else:
        sys.exit(__doc__)
