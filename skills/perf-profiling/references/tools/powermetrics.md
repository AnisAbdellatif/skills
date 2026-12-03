# powermetrics
Built-in macOS tool (`/usr/bin/powermetrics`, `man powermetrics`) that samples CPU/GPU/ANE power and frequency, per-process CPU time and energy impact, wakeups, interrupts, disk, network, battery and thermal pressure at a fixed interval. Mac only (Intel and Apple silicon, output differs); needs root. No iOS: use Instruments Power Profiler there.
Checked against: macOS 27.2.1 (Apple M5), December 2026. Flags from `man powermetrics` and `powermetrics -h` (both read locally). I could not run a sampling session here (it requires `sudo`, which I did not use), so output samples below are not from this machine; plist key names come from the Green Metrics Tool docs. Sources: `man powermetrics`, `powermetrics -h`, https://docs.green-coding.io/docs/measuring/metric-providers/powermetrics/, https://github.com/tlkh/asitop.

## How it works
- Each interval it reads kernel and SoC counters and prints one sample: per-task CPU time (user/kernel), timer and interrupt wakeups, "package idle exits", then the enabled samplers.
- Power figures are model estimates from SoC energy counters/ledgers, not a wall-socket measurement. The man page: do not use them to compare devices; use them to compare app variants on one device.
- `energy impact` is an Apple-internal composite score (CPU, GPU, disk, network; weights platform-specific), dimensionless and not documented as a physical unit.
- Overhead is low but not zero; at very short intervals it cannot keep up (the Green Metrics Tool recommends not going below about 199 ms).

## Use it for / not for
- Use: which process burns energy or causes wakeups, CPU frequency/residency during a workload, GPU and ANE power, thermal pressure over a run, DEAD_TASKS (short-lived process churn), A/B energy comparisons on one Mac.
- Not for: stack-level "which function" (use Instruments Time Profiler / CPU Profiler), iOS devices, absolute watts for reporting, field data.

## Setup and permissions
- Root required: `sudo powermetrics ...` (ask the user first; never self-escalate). Without root it prints "powermetrics must be invoked as the superuser" (verified).
- Only one instance at a time is safe: concurrent runs interfere; stop it with Ctrl-C (SIGINT/SIGTERM/SIGHUP stop cleanly). Running under sudo from a script means you need sudo to signal it too.
- Warm up, plug in consistent power state, fix display brightness, close other apps; note the thermal state at start.

## Core usage
- `sudo powermetrics --samplers cpu_power,gpu_power,ane_power -i 1000 -n 10`: SoC power and frequency, 1 s, 10 samples.
- `sudo powermetrics --samplers tasks --show-process-energy -i 5000 -n 6 -o /tmp/pm.txt`: per-process energy impact table, ordered by the composite score.
- `sudo powermetrics -f plist -b 0 -i 1000 --samplers cpu_power,gpu_power,ane_power > /tmp/pm.plist`: machine-readable stream.
- `sudo powermetrics --samplers thermal -i 2000`: thermal pressure over time during a stress run.
- `sudo powermetrics --samplers tasks --show-process-coalition -i 2000 -n 5`: group by coalition (app plus its helpers, XPC services).
- `-n` count: 0 or -1 means infinite (man says default 0, `-h` says -1); always give `-n` or a timeout in scripts.

## Lesser-known features
**Samplers and groups** (`-s`, comma separated; `default` and `all` are groups)
- Samplers (from `-h`): `tasks`, `battery`, `network`, `disk`, `interrupts`, `cpu_power`, `thermal`, `sfi`, `gpu_power`, `ane_power`.
- `default` = tasks, battery, network, disk, interrupts, cpu_power, gpu_power, ane_power (no thermal, no sfi). `all` adds thermal and sfi. Ask for only what you need: fewer samplers means less overhead and shorter output.
- `thermal`: current thermal pressure at the end of each window (instantaneous, not the window's worst); `sfi`: selective forced idle (OS throttling of thread classes); `smc` (described in the man page, absent from the `-h` sampler list on this OS): fans and temperatures on supported platforms (instantaneous).

**Per-process detail flags**
- `--show-process-energy` turns on every per-process stat and adds the energy-impact column (rough proxy for CPU+GPU+disk+network).
- Individual switches: `--show-process-io`, `--show-process-gpu`, `--show-process-netstats`, `--show-process-qos` (QoS times aggregated per process), `--show-process-qos-tiers`, `--show-process-wait-times` (SFI wait), `--show-process-ipc` (instructions and cycles on ARM; pair with `--show-process-amp` for cluster stats).
- `--show-process-coalition`: bills processes that exited during the window to their coalition, which disambiguates the DEAD_TASKS row.
- `--show-process-samp-norm`: CPU time normalized to the sample window instead of process lifetime (a process started 1 s before the end of a 5 s window running flat out shows 200 ms/s here, 1000 ms/s in the normal column). Use it for processes that launched mid-run.
- `--show-responsible-pid`: shows responsible pid for XPC services and the parent pid: attribute helper cost to the app.
- `-r cputime|wakeups|pid|composite` (aliases `-C`, `-W`, `-O`) orders the task list; `-t <us>` sets assumed wakeup cost for the hybrid orders.

**Output control**
- `-f plist`: one XML plist per sample, separated by NUL bytes; `-f text` default. Use `-b 0` (no buffering) when piping, `-b 1` line buffered; `-o file`.
- `--show-initial-usage` prints a first sample covering all of uptime; `--show-usage-summary` prints a final summary on exit.
- `-a N`/`--poweravg N`: prints the average power every N samples (default 10); set `-a 0` to disable if you post-process yourself.
- `--hide-cpu-duty-cycle` (shorter output), `--show-pstates` and `--show-plimits` (only certain hardware), `--show-cpu-qos`, `--show-cpu-scalability`, `--show-hwp-capability` (HWP; listed in `-h` only), `--show-all` (all samplers and details).
- `--handle-invalid-values`: prints `invalid=true` instead of aborting on bad counter values (useful for unattended runs). `--show-extra-power-info` is labelled unsupported and may change.
- The Green Metrics Tool avoids `--show-all` because it sometimes writes to stderr and treats stderr as a failure; request explicit samplers instead.

**Signals for automation**
- `SIGINFO` takes an immediate sample, `SIGIO` flushes buffered output, `SIGINT/SIGTERM/SIGHUP` stop. `-i 0` is documented as "disabled", which suggests signal-driven sampling, but I did not verify that combination.
- To mark workload phases: send SIGINFO (via `sudo kill -INFO <pid>`) at phase boundaries to get a sample aligned to the event rather than the timer. Not verified here.

**Plist fields used by tooling** (per the Green Metrics Tool docs; confirm on your OS)
- Per document: `timestamp`, `elapsed_ns`; `processor` dict with `cpu_power`, `gpu_power`, `ane_power` (mW) and `package_joules`; a `coalitions` array whose entries carry `name`, `cputime_ns`, `diskio_bytesread`, `diskio_byteswritten`, `energy_impact`.
- Energy of a component over a sample in microjoules = mW x `elapsed_ns` / 1e6 (mW x ms = uJ). Reconstruct time from the first `timestamp` plus accumulated `elapsed_ns`, because achieved intervals drift from the requested ones.
- asitop (Monterey-era) reports Apple silicon CPU E-cluster/P-cluster frequency and active residency and states package power was removed from powermetrics; check what keys your macOS emits before depending on one.

## Reading the output
- Text samples start with the running-tasks table (CPU ms/s, wakeups per s, energy impact; ordered by the composite energy number by default), then one block per sampler.
- CPU time rows: user vs kernel split; wakeups: "interrupt wakeups per second" and "package idle exits per second"; idle exits cost more energy than ordinary wakeups and are the best idle-power indicator. Lower is better for CPU time, deadlines, interrupts; higher is better for C-state residency (Intel).
- `DEAD_TASKS` row: processes that appeared and vanished within the window. A large value means process churn; find it with coalition mode or `execsnoop`-style tracing.
- Apple silicon power lines are instantaneous averages over the window, in mW; compare ratios between runs, not absolute watts.
- Battery sampler: discharge rate can be out of phase with powermetrics samples (aliasing at short intervals), is not filtered for AC connect/disconnect or sleep, and is not comparable across models.
- Disk/network samplers report deltas for the interval.

## Headless and agent use
```
sudo powermetrics --samplers cpu_power,gpu_power,ane_power -f plist -b 0 -i 1000 -n 30 > /tmp/pm.plist
python3 -I - <<'E'
import plistlib
docs = [plistlib.loads(c) for c in open('/tmp/pm.plist','rb').read().split(b'\0') if c.strip()]
for d in docs[:3]: print(d.get('elapsed_ns'), {k: d['processor'].get(k) for k in ('cpu_power','gpu_power','ane_power')})
E
```
Run an idle baseline of the same length first and subtract it. Report mean and spread over at least 3 runs, with the sample interval and samplers used.

## Gotchas
- Per-process energy impact is a score; do not convert it to joules.
- A single short sample after launch includes startup noise; drop the first sample.
- `-n` default and some flags differ between the man page and `-h` (`-n`'s default, Intel-only flags); trust `-h` on your OS.
- Intel-specific sections of the man page (P-states, Intel energy model) do not apply to Apple silicon.
- If a sudo-launched powermetrics is stopped abruptly the final plist chunk may be truncated; drop the last chunk when parsing.
- Concurrent powermetrics instances (including other monitors like asitop) distort each other.
- For a battery-life claim, powermetrics is a proxy; confirm with a drain test or Instruments Power Profiler on iOS.

## Related
instruments.md (Power Profiler for iOS, Activity Monitor), macos-cli-profilers.md (`time -l`, `footprint`), xctrace.md (Time Profiler for the code behind a hot process).
