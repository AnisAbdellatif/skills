#!/usr/bin/env python3
"""List the stacks in a repo, the profiling tools that fit them, and which are installed.

usage: detect.py <repo>   |   detect.py selftest
Read-only: walks the tree (skipping vendored/build dirs) and checks PATH. Installs nothing.
Each tool line points at its deep dive in references/tools/.
"""
import os, platform, shutil, sys

SKIP = {".git", "node_modules", "target", "build", "dist", ".gradle", "Pods", "DerivedData", "venv", ".venv", "__pycache__"}

# stack -> (marker file names or suffixes, [(tool, binary or None, deep-dive slug)])
STACKS = {
    "rust": (["Cargo.toml"], [("criterion/divan via cargo bench", "cargo", "rust-bench"), ("cargo flamegraph", "cargo-flamegraph", "flamegraphs"),
             ("cargo bloat", "cargo-bloat", "rust-size-build"), ("tokio-console", "tokio-console", "tokio-console")]),
    "go": (["go.mod"], [("go tool pprof", "go", "go-pprof"), ("benchstat", "benchstat", "go-pprof")]),
    "python": (["pyproject.toml", "setup.py", "requirements.txt"], [("py-spy", "py-spy", "py-spy"),
               ("scalene", "scalene", "scalene"), ("memray", "memray", "memray")]),
    "jvm": (["pom.xml", "build.gradle", "build.gradle.kts"], [("JFR (jcmd)", "jcmd", "jfr"), ("async-profiler", "asprof", "async-profiler")]),
    "android": (["AndroidManifest.xml"], [("adb (am start -W, gfxinfo, meminfo)", "adb", "android-dumpsys"),
                ("Perfetto trace_processor", "trace_processor", "trace-processor"), ("simpleperf", "simpleperf", "simpleperf"),
                ("Macrobenchmark", None, "android-benchmark")]),
    "apple": ([".xcodeproj", "Package.swift", ".xcworkspace"], [("xctrace", "xcrun", "xctrace"), ("sample/leaks/vmmap", "sample", "macos-cli-profilers")]),
    "dotnet": ([".csproj", ".sln", ".fsproj"], [("dotnet-trace", "dotnet-trace", "dotnet-diagnostics"), ("dotnet-counters", "dotnet-counters", "dotnet-diagnostics")]),
    "web/node": (["package.json"], [("Chrome DevTools MCP", None, "chrome-devtools-mcp"), ("lighthouse", "lighthouse", "lighthouse"),
                 ("node --cpu-prof", "node", "node-profiling")]),
    "c/c++": (["CMakeLists.txt", "meson.build"], [("valgrind", "valgrind", "valgrind"), ("heaptrack", "heaptrack", "heaptrack"),
              ("Tracy", "tracy-capture", "tracy")]),
    "flutter": (["pubspec.yaml"], [("flutter DevTools (flutter run --profile)", "flutter", "flutter-devtools")]),
    "tauri": (["tauri.conf.json", "tauri.conf.json5", "Tauri.toml"], [("webview devtools + samply", None, "electron-tauri")]),
    "server": (["Dockerfile", "docker-compose.yml", "compose.yaml"], [("oha", "oha", "load-generators"), ("k6", "k6", "load-generators")]),
}
# package.json dependency -> stack (checked by content, not file name)
NPM = {"react-native": ("react-native", [("React Native DevTools / Hermes profiler", None, "react-native-profiling")]),
       "electron": ("electron", [("Electron contentTracing + DevTools", None, "electron-tauri")])}
# shown on every host: profile shared code the same way on all platforms (references/cross-platform.md)
PORTABLE = [("samply", "samply", "samply"), ("hyperfine", "hyperfine", "hyperfine"),
            ("inferno (flamegraphs)", "inferno-flamegraph", "flamegraphs"), ("Firefox Profiler (viewer)", None, "firefox-profiler")]
HOST = {"Linux": [("perf", "perf", "perf"), ("bpftrace", "bpftrace", "bpf-tools"), ("valgrind", "valgrind", "valgrind")],
        "Darwin": [("xctrace", "xcrun", "xctrace"), ("sample", "sample", "macos-cli-profilers"), ("powermetrics", "powermetrics", "powermetrics")],
        "Windows": [("wpr", "wpr", "wpr"), ("PerfView", "PerfView", "perfview")]}


def scan(repo):
    found = {}
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP]
        names = files + dirs  # .xcodeproj is a directory
        for stack, (markers, _) in STACKS.items():
            for n in names:
                if any(n == m or (m.startswith(".") and n.endswith(m)) for m in markers):
                    found.setdefault(stack, os.path.relpath(os.path.join(root, n), repo))
        if "package.json" in files:
            try:
                text = open(os.path.join(root, "package.json"), encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            for stack, (dep, _) in NPM.items():
                if f'"{dep}"' in text:
                    found.setdefault(stack, os.path.relpath(os.path.join(root, "package.json"), repo))
    return found


def tools_for(stack):
    return STACKS[stack][1] if stack in STACKS else NPM[stack][1]


def main(repo):
    found = scan(repo)
    if "android" in found:  # Android Gradle files aren't a server JVM
        found.pop("jvm", None)
    rows = [(s, f"(found {p})", tools_for(s)) for s, p in sorted(found.items())]
    rows.append(("portable (any host)", "", PORTABLE))
    rows.append((f"host {platform.system()}", "", HOST.get(platform.system(), [])))
    for stack, where, tools in rows:
        print(f"{stack} {where}".rstrip())
        for name, binary, slug in tools:
            state = "n/a" if binary is None else ("installed" if shutil.which(binary) else "missing")
            print(f"  {state:9} {name:42} references/tools/{slug}.md")
    if not found:
        print("no known stack markers found; read SKILL.md's symptom table")
    if len(found) > 1:
        print("several stacks: see references/cross-platform.md for one method across them")


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "app.xcodeproj"))
        os.makedirs(os.path.join(d, "node_modules", "x"))
        open(os.path.join(d, "node_modules", "x", "package.json"), "w").close()
        os.makedirs(os.path.join(d, "a", "src", "main"))
        for p in ("Cargo.toml", "a/src/main/AndroidManifest.xml"):
            open(os.path.join(d, p), "w").close()
        with open(os.path.join(d, "package.json"), "w") as f:
            f.write('{"dependencies": {"react-native": "0.80.0"}}')
        f = scan(d)
        assert set(f) == {"rust", "android", "apple", "web/node", "react-native"}, f
    here = os.path.dirname(os.path.abspath(__file__))
    slugs = {t[2] for _, ts in STACKS.values() for t in ts} | {t[2] for _, ts in NPM.values() for t in ts} \
        | {t[2] for t in PORTABLE} | {t[2] for ts in HOST.values() for t in ts}
    missing = [s for s in slugs if not os.path.exists(os.path.join(here, "..", "references", "tools", s + ".md"))]
    print("selftest ok" if not missing else f"selftest ok; deep dives not written yet: {sorted(missing)}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    selftest() if sys.argv[1] == "selftest" else main(sys.argv[1])
