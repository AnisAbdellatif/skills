#!/usr/bin/env python3
"""List the stacks in a repo, the profiling tools that fit them, and which are installed.

usage: detect.py <repo>   |   detect.py selftest
Read-only: walks the tree (skipping vendored/build dirs) and checks PATH. Installs nothing.
"""
import os, platform, shutil, sys

SKIP = {".git", "node_modules", "target", "build", "dist", ".gradle", "Pods", "DerivedData", "venv", ".venv", "__pycache__"}

# stack -> (marker file names or suffixes, [(tool, binary or None, reference)])
STACKS = {
    "rust": (["Cargo.toml"], [("hyperfine", "hyperfine", "native"), ("samply", "samply", "native"),
             ("cargo flamegraph", "cargo-flamegraph", "native"), ("criterion via cargo bench", "cargo", "native"),
             ("cargo bloat", "cargo-bloat", "native"), ("tokio-console", "tokio-console", "native")]),
    "go": (["go.mod"], [("go tool pprof", "go", "native"), ("benchstat", "benchstat", "native")]),
    "python": (["pyproject.toml", "setup.py", "requirements.txt"], [("py-spy", "py-spy", "native"),
               ("scalene", "scalene", "native"), ("memray", "memray", "native")]),
    "jvm": (["pom.xml", "build.gradle", "build.gradle.kts"], [("JFR (jcmd)", "jcmd", "native"), ("async-profiler", "asprof", "native")]),
    "android": (["AndroidManifest.xml"], [("adb (am start -W, gfxinfo, meminfo)", "adb", "android"),
                ("Perfetto trace_processor", "trace_processor", "android"), ("simpleperf", "simpleperf", "android")]),
    "apple": ([".xcodeproj", "Package.swift", ".xcworkspace"], [("xctrace", "xcrun", "apple"), ("sample", "sample", "apple"),
              ("leaks", "leaks", "apple")]),
    "dotnet": ([".csproj", ".sln", ".fsproj"], [("dotnet-trace", "dotnet-trace", "native"), ("dotnet-counters", "dotnet-counters", "native")]),
    "web/node": (["package.json"], [("Chrome DevTools MCP", None, "web"), ("lighthouse", "lighthouse", "web"),
                 ("0x", "0x", "web"), ("clinic", "clinic", "web")]),
    "c/c++": (["CMakeLists.txt", "meson.build"], [("samply", "samply", "native"), ("valgrind", "valgrind", "native"),
              ("heaptrack", "heaptrack", "native")]),
    "server": (["Dockerfile", "docker-compose.yml", "compose.yaml"], [("oha", "oha", "server"), ("wrk", "wrk", "server"), ("k6", "k6", "server")]),
}
HOST = {"Linux": [("perf", "perf", "native"), ("bpftrace", "bpftrace", "native"), ("strace", "strace", "native")],
        "Darwin": [("xctrace", "xcrun", "apple"), ("sample", "sample", "apple"), ("powermetrics", "powermetrics", "apple")],
        "Windows": [("wpr", "wpr", "windows"), ("PerfView", "PerfView", "windows")]}


def scan(repo):
    found = {}
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP]
        names = files + dirs  # .xcodeproj is a directory
        for stack, (markers, _) in STACKS.items():
            for n in names:
                if any(n == m or (m.startswith(".") and n.endswith(m)) for m in markers):
                    found.setdefault(stack, os.path.relpath(os.path.join(root, n), repo))
    return found


def main(repo):
    found = scan(repo)
    if "android" in found:  # Android Gradle files aren't a server JVM
        found.pop("jvm", None)
    rows = [(s, f"(found {p})", STACKS[s][1]) for s, p in sorted(found.items())]
    rows.append((f"host {platform.system()}", "", HOST.get(platform.system(), [])))
    for stack, where, tools in rows:
        print(f"{stack} {where}".rstrip())
        for name, binary, ref in tools:
            state = "n/a" if binary is None else ("installed" if shutil.which(binary) else "missing")
            print(f"  {state:9} {name:40} references/{ref}.md")
    if not found:
        print("no known stack markers found; read SKILL.md's symptom table")


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "app.xcodeproj"))
        os.makedirs(os.path.join(d, "node_modules", "x"))
        open(os.path.join(d, "node_modules", "x", "package.json"), "w").close()
        os.makedirs(os.path.join(d, "a", "src", "main"))
        for p in ("Cargo.toml", "a/src/main/AndroidManifest.xml"):
            open(os.path.join(d, p), "w").close()
        f = scan(d)
        assert set(f) == {"rust", "android", "apple"}, f
    print("selftest ok")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    selftest() if sys.argv[1] == "selftest" else main(sys.argv[1])
