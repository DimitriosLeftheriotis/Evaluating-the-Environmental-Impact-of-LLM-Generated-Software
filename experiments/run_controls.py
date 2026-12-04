"""Control experiments requested in the review, to be run on the original measurement platform.

Sub-commands
  calibrate  : empty / busy-wait / sleep workloads of known duration (online vs offline tracker,
               measure_power_secs 15 vs 1), and amplification of class A/B cases with k calls per
               tracked region; function run time is also measured without any tracker.
  blocks     : randomised complete blocks. Every block runs in a fresh Python process and executes
               all arms of all cases once in random order. Arms = the three generated implementations
               plus an identical-code control (a second, separately loaded copy of ChatGPT's code).
  ablations  : the same block design, with the single-change variants of experiments/variants.py.
  analyze    : block-level relative effects with 95% CIs (t-interval over blocks) and identical-code
               control intervals, for duration and energy.

Platform controls (recorded in every row): process affinity (--affinity, e.g. a P-core index on the
i9-13900F), Windows power plan, CPU frequency before/after, session id, block, position.
Optional hardware cross-check: --lhm samples CPU package power from LibreHardwareMonitor (WMI, Windows,
run LHM as administrator; WMI was removed from LHM in v0.9.5), --rapl reads the cumulative CPU package energy
(Intel RAPL) from Windows' built-in "Energy Meter" performance counters (no driver, no administrator rights),
--marker-file writes wall-clock start/end markers for alignment with an
external wall-power meter log; --idle-s measures an idle baseline at the start of every block.

Examples (run from the repository root):
  python experiments/run_controls.py calibrate --out results/controls/calibration.csv
  python experiments/run_controls.py blocks --blocks 10 --affinity 0 --out results/controls/blocks.csv
  python experiments/run_controls.py blocks --blocks 5 --cases strassen_algorithm:1024 --out results/controls/blocks_strassen1024.csv
  python experiments/run_controls.py ablations --blocks 10 --affinity 0 --out results/controls/ablations.csv
  python experiments/run_controls.py blocks --blocks 10 --cases "bubble_sort:10000:n10000_sorted,bubble_sort:10000:n10000_reversed,dinic:1000:V1000_sparse_connected_seed21" --out results/controls/blocks_inputs.csv
  python experiments/run_controls.py blocks --blocks 10 --arms chatgpt,chatgpt_eff,claude,claude_eff,gemini,gemini_eff --cases dinic:1000,bubble_sort:100000 --out results/controls/efficiency.csv
  python experiments/run_controls.py analyze --inp results/controls/blocks.csv
"""
import argparse, copy, csv, importlib.util, json, math, os, platform, random, subprocess, sys, threading, time, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "experiments")]
from validate_all import load_benchmark_input, extended_inputs, FAMILY  # noqa: E402

QUALIFIED = [("edit_distance", 10000), ("knapsack_01", 1000), ("lcs", 10000), ("optimal_bst", 1000),
             ("dinic", 1000), ("lu_decomposition", 1024), ("naive_matrix_multiplication", 1024),
             ("strassen_algorithm", 128), ("bubble_sort", 10000), ("bubble_sort", 100000)]
LONG = [("strassen_algorithm", 1024)]          # ~10 min per run: schedule separately
AMPLIFY = [("dijkstra", 1000), ("prim", 1000), ("kruskal", 1000), ("counting_sort", 1000), ("merge_sort", 100000),
           ("heap_sort", 100000), ("lcs", 1000), ("edit_distance", 1000), ("matrix_transpose", 1024),
           ("naive_matrix_multiplication", 128), ("fibonacci_memoized", 100000)]
FIELDS = ["session", "experiment", "block", "position", "case", "size", "arm", "k_calls", "tracker", "mps",
          "wall_start", "wall_end", "duration", "fn_time", "energy_kWh", "cpu_kWh", "gpu_kWh", "ram_kWh",
          "cpu_W", "gpu_W", "ram_W", "hw_pkg_J", "hw_idle_W", "freq_before", "freq_after", "affinity", "power_plan",
          "python", "codecarbon", "error"]


# ------------------------------------------------------------------ platform helpers
def power_plan():
    if platform.system() != "Windows":
        return ""
    try:
        return subprocess.run(["powercfg", "/getactivescheme"], capture_output=True, text=True, encoding="oem", errors="replace", timeout=10).stdout.strip()
    except Exception as e:
        return f"unavailable: {e}"


def set_affinity(cores):
    if cores is None:
        return ""
    import psutil
    psutil.Process().cpu_affinity(cores)
    return ",".join(map(str, psutil.Process().cpu_affinity()))


def cpu_freq():
    try:
        import psutil
        return round(psutil.cpu_freq().current, 1)
    except Exception:
        return ""


class PkgPowerSampler:
    """Samples CPU package power (W) from LibreHardwareMonitor's WMI provider in a background thread."""
    def __init__(self, hz=10):
        import wmi  # pip install wmi ; LibreHardwareMonitor must be running
        self.w = wmi.WMI(namespace="root\\LibreHardwareMonitor"); self.dt = 1.0 / hz
        self.samples = []; self._stop = False
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while not self._stop:
            try:
                p = [s.Value for s in self.w.Sensor() if s.SensorType == "Power" and "Package" in s.Name]
                if p:
                    self.samples.append((time.time(), float(p[0])))
            except Exception:
                pass
            time.sleep(self.dt)

    def energy(self, t0, t1):
        pts = [(t, p) for t, p in self.samples if t0 <= t <= t1]
        if len(pts) < 2:
            return float("nan")
        return sum((pts[i + 1][0] - pts[i][0]) * (pts[i][1] + pts[i + 1][1]) / 2 for i in range(len(pts) - 1))

    def mean_power(self, t0, t1):
        pts = [p for t, p in self.samples if t0 <= t <= t1]
        return sum(pts) / len(pts) if pts else float("nan")


class RaplCounterSampler:
    """CPU package energy (J) from Windows' built-in Energy Meter counters (Intel RAPL, cumulative, in pWh).

    A background thread records (wall time, cumulative energy) at `hz`; energy(t0, t1) interpolates the
    cumulative counter linearly at t0 and t1, waiting (up to 2 s) for a sample after t1."""
    COUNTER = r"\Energy Meter(RAPL_Package0_PKG)\Energy"

    def __init__(self, hz=20):
        self.dt = 1.0 / hz; self.samples = []; self._stop = False; self._err = None
        threading.Thread(target=self._run, daemon=True).start()
        t = time.time()
        while len(self.samples) < 2 and time.time() - t < 5:
            time.sleep(0.05)
        if len(self.samples) < 2:
            raise RuntimeError(f"Energy Meter counter unavailable: {self._err}")

    def _run(self):
        import win32pdh   # pywin32; the PDH query is created and used in this thread only
        try:
            q = win32pdh.OpenQuery(); h = win32pdh.AddEnglishCounter(q, self.COUNTER)
        except Exception as e:
            self._err = e; return
        fmt = win32pdh.PDH_FMT_LARGE | win32pdh.PDH_FMT_NOCAP100
        while not self._stop:
            try:
                win32pdh.CollectQueryData(q)
                self.samples.append((time.time(), win32pdh.GetFormattedCounterValue(h, fmt)[1] * 3.6e-9))  # pWh -> J
            except Exception as e:
                self._err = e
            time.sleep(self.dt)

    def _at(self, t):
        s = self.samples
        for i in range(len(s) - 1):
            if s[i][0] <= t <= s[i + 1][0]:
                (ta, ea), (tb, eb) = s[i], s[i + 1]
                return ea + (eb - ea) * (t - ta) / (tb - ta) if tb > ta else ea
        return float("nan")

    def energy(self, t0, t1):
        w = time.time()
        while (not self.samples or self.samples[-1][0] < t1) and time.time() - w < 2:
            time.sleep(0.01)
        return self._at(t1) - self._at(t0)

    def mean_power(self, t0, t1):
        return self.energy(t0, t1) / (t1 - t0) if t1 > t0 else float("nan")


# ------------------------------------------------------------------ measurement primitive
def load_impl(llm, algo, tag):
    path = ROOT / "generated_code" / llm / FAMILY[algo] / f"{algo}.py"
    spec = importlib.util.spec_from_file_location(f"{algo}__{tag}", path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return getattr(m, algo)


def make_tracker(kind, mps):
    from codecarbon import EmissionsTracker, OfflineEmissionsTracker
    common = dict(measure_power_secs=mps, save_to_file=False, log_level="error", tracking_mode="machine")
    if kind == "offline":
        return OfflineEmissionsTracker(country_iso_code="GRC", **common)
    return EmissionsTracker(**common)


def measure(fn, args, k=1, tracker="online", mps=15, sampler=None, marker=None):
    """Run fn k times on fresh copies (copies made before the tracker starts)."""
    copies = [copy.deepcopy(args) for _ in range(k)]
    row = dict(k_calls=k, tracker=tracker, mps=mps, freq_before=cpu_freq(), error="")
    tr = make_tracker(tracker, mps) if tracker != "none" else None
    try:
        if tr:
            tr.start()
        w0 = time.time(); f0 = time.perf_counter()
        for c in copies:
            fn(*c)
        f1 = time.perf_counter(); w1 = time.time()
        if tr:
            tr.stop(); e = tr.final_emissions_data
            row.update(duration=e.duration, energy_kWh=e.energy_consumed, cpu_kWh=e.cpu_energy, gpu_kWh=e.gpu_energy,
                       ram_kWh=e.ram_energy, cpu_W=e.cpu_power, gpu_W=e.gpu_power, ram_W=e.ram_power)
    except Exception as ex:
        row["error"] = f"{type(ex).__name__}: {ex}"[:200]; w0 = w1 = time.time(); f0 = f1 = 0
    row.update(wall_start=w0, wall_end=w1, fn_time=f1 - f0, freq_after=cpu_freq())
    if sampler:
        row["hw_pkg_J"] = sampler.energy(w0, w1)
    if marker:
        with open(marker, "a") as f:
            f.write(f"{w0:.3f},{w1:.3f}\n")
    return row


def writer(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    new = not os.path.exists(path)
    f = open(path, "a", newline=""); w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
    if new:
        w.writeheader()
    return f, w


def meta(a):
    import codecarbon
    return dict(session=a.session, affinity=set_affinity(a.affinity), power_plan=power_plan(),
                python=platform.python_version(), codecarbon=codecarbon.__version__)


# ------------------------------------------------------------------ calibrate
def busy(seconds):
    t = time.perf_counter()
    while time.perf_counter() - t < seconds:
        pass


def cmd_calibrate(a):
    f, w = writer(a.out); m = meta(a)
    durations = [0.0, 0.01, 0.025, 0.04, 0.05, 0.06, 0.1, 0.25, 0.5, 1, 2, 5, 10, 30]
    plan = [(kind, mps, wl, s) for kind in ("online", "offline") for mps in (15, 1)
            for wl in ("busy", "sleep") for s in durations]
    for rep in range(a.reps):
        random.Random(rep).shuffle(plan)
        for pos, (kind, mps, wl, s) in enumerate(plan):
            fn = (lambda s=s: busy(s)) if wl == "busy" else (lambda s=s: time.sleep(s))
            r = measure(fn, (), 1, kind, mps)
            r.update(m, experiment="calibration", block=rep, position=pos, case=f"{wl}_{s}s", size=0, arm=wl)
            w.writerow(r); f.flush()
    # amplification of class A/B cases: k calls per tracked region so that the region lasts >= target
    for algo, n in AMPLIFY:
        args = load_benchmark_input(ROOT, algo, n)
        for llm in ("chatgpt", "claude", "gemini"):
            fn = load_impl(llm, algo, "amp")
            ts = [measure(fn, args, 1, "none")["fn_time"] for _ in range(5)]
            per_call = sorted(ts)[2]
            k = max(1, math.ceil(a.target_s / max(per_call, 1e-4)))
            for rep in range(a.reps):
                r = measure(fn, args, k, "offline", 15)
                r.update(m, experiment="amplification", block=rep, position=0, case=algo, size=n, arm=llm)
                w.writerow(r); f.flush()
                r = measure(fn, args, 1, "none")
                r.update(m, experiment="untracked_runtime", block=rep, position=0, case=algo, size=n, arm=llm)
                w.writerow(r); f.flush()
    f.close()


# ------------------------------------------------------------------ randomised blocks
def arms_generated(arms):
    """Arms are directories under generated_code/ (e.g. chatgpt, claude_g2, gemini_eff).
    'control' adds a second, separately loaded copy of the first arm (identical-code control)."""
    out = {}
    for arm in arms:
        if arm == "control":
            out[f"control_{arms[0]}_copy"] = (arms[0], "b")
        else:
            out[arm] = (arm, "a")
    return out


def run_block(a, block, experiment):
    """Executed in a fresh child process (see cmd_blocks)."""
    import variants as V
    m = meta(a); sampler = RaplCounterSampler() if a.rapl else (PkgPowerSampler() if a.lhm else None)
    idle_w = ""
    if a.idle_s and sampler:
        t0 = time.time(); time.sleep(a.idle_s); idle_w = sampler.mean_power(t0, time.time())
    units = []
    if experiment == "blocks":
        for algo, n, iid in a.case_list:
            for arm, (llm, tag) in arms_generated(a.arm_list).items():
                units.append(((algo, iid), n, arm, lambda llm=llm, tag=tag, algo=algo: load_impl(llm, algo, f"{tag}{block}")))
    else:
        for name in a.ablation_list:
            algo, n, arms = V.ABLATIONS[name]
            for arm, impl in arms.items():
                get = (lambda impl=impl, algo=algo: load_impl(impl[1], algo, f"abl{block}")) if isinstance(impl, tuple) else (lambda impl=impl: impl)
                units.append(((algo, None), n, f"{name}:{arm}", get))
    random.Random(f"{a.session}-{block}").shuffle(units)
    f, w = writer(a.out)
    cache = {}
    for pos, ((algo, iid), n, arm, get) in enumerate(units):
        if (algo, n, iid) not in cache:
            if iid:   # additional input instance / structural regime (validation/validate_all.py, extended suite)
                v = dict(extended_inputs(algo))[iid]; cache[(algo, n, iid)] = v() if callable(v) else v
            else:
                cache[(algo, n, iid)] = load_benchmark_input(ROOT, algo, n)
        r = measure(get(), cache[(algo, n, iid)], 1, a.tracker, a.mps, sampler, a.marker_file)
        r.update(m, experiment=experiment, block=block, position=pos, case=algo + (f"[{iid}]" if iid else ""),
                 size=n, arm=arm, hw_idle_W=idle_w)
        w.writerow(r); f.flush()
        if a.pause_s:
            time.sleep(a.pause_s)
    f.close()


def cmd_blocks(a, experiment="blocks"):
    for b in range(a.first_block, a.first_block + a.blocks):
        cmd = [sys.executable, __file__, "_block", "--experiment", experiment, "--block", str(b)] + a.passthrough
        print("block", b, flush=True)
        subprocess.run(cmd, check=False)
        if a.between_s:
            time.sleep(a.between_s)


# ------------------------------------------------------------------ analysis
def cmd_analyze(a):
    import numpy as np, pandas as pd
    from scipy import stats
    d = pd.read_csv(a.inp); d = d[d.error.isna() | (d.error == "")]
    out = []
    for (case, n), g in d.groupby(["case", "size"]):
        arms = sorted(g.arm.unique())
        ref = a.ref if a.ref in arms else arms[0]
        for metric in ("duration", "energy_kWh", "fn_time", "hw_pkg_J"):
            if metric not in g or g[metric].isna().all():
                continue
            piv = g.pivot_table(index="block", columns="arm", values=metric, aggfunc="mean").dropna()
            for arm in arms:
                if arm == ref or arm not in piv:
                    continue
                lr = np.log(piv[arm] / piv[ref]); k = len(lr)
                if k < 2:
                    continue
                se = lr.std(ddof=1) / math.sqrt(k); tq = stats.t.ppf(0.975, k - 1)
                out.append(dict(case=case, size=n, metric=metric, arm=arm, ref=ref, blocks=k,
                                ratio=math.exp(lr.mean()), lo=math.exp(lr.mean() - tq * se), hi=math.exp(lr.mean() + tq * se)))
    r = pd.DataFrame(out)
    print(r.round(4).to_string(index=False))
    if a.save:
        r.to_csv(a.save, index=False)


# ------------------------------------------------------------------ CLI
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["calibrate", "blocks", "ablations", "analyze", "_block"])
    ap.add_argument("--out", default="results/controls/controls.csv")
    ap.add_argument("--inp"); ap.add_argument("--save"); ap.add_argument("--ref", default="chatgpt")
    ap.add_argument("--session", default=time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6])
    ap.add_argument("--reps", type=int, default=10); ap.add_argument("--target-s", type=float, default=10.0)
    ap.add_argument("--blocks", type=int, default=10); ap.add_argument("--first-block", type=int, default=1)
    ap.add_argument("--block", type=int); ap.add_argument("--experiment", default="blocks")
    ap.add_argument("--cases", default=",".join(f"{c}:{n}" for c, n in QUALIFIED))
    ap.add_argument("--arms", default="chatgpt,claude,gemini,control",
                    help="generated_code/ subdirectories to compare; e.g. chatgpt,chatgpt_eff,chatgpt_compat; 'control' = identical-code copy")
    ap.add_argument("--ablations", default="naive_accumulator,knapsack_hoist,dinic_representation,optimal_bst_knuth")
    ap.add_argument("--tracker", choices=["online", "offline", "none"], default="offline")
    ap.add_argument("--mps", type=float, default=15)
    ap.add_argument("--affinity", type=lambda s: [int(x) for x in s.split(",")], default=None)
    ap.add_argument("--lhm", action="store_true"); ap.add_argument("--rapl", action="store_true"); ap.add_argument("--marker-file")
    ap.add_argument("--idle-s", type=float, default=0); ap.add_argument("--pause-s", type=float, default=2)
    ap.add_argument("--between-s", type=float, default=30)
    a = ap.parse_args()
    a.case_list = [(p[0], int(p[1]), p[2] if len(p) > 2 else None) for p in (c.split(":") for c in a.cases.split(",") if c)]
    a.ablation_list = [x for x in a.ablations.split(",") if x]
    a.arm_list = [x for x in a.arms.split(",") if x]
    keep = ["--out", a.out, "--session", a.session, "--cases", a.cases, "--ablations", a.ablations, "--arms", a.arms,
            "--tracker", a.tracker, "--mps", str(a.mps), "--idle-s", str(a.idle_s), "--pause-s", str(a.pause_s)]
    if a.affinity is not None:
        keep += ["--affinity", ",".join(map(str, a.affinity))]
    if a.lhm:
        keep += ["--lhm"]
    if a.rapl:
        keep += ["--rapl"]
    if a.marker_file:
        keep += ["--marker-file", a.marker_file]
    a.passthrough = keep
    sys.setrecursionlimit(200000)
    if a.command == "calibrate":
        cmd_calibrate(a)
    elif a.command in ("blocks", "ablations"):
        cmd_blocks(a, a.command)
    elif a.command == "_block":
        run_block(a, a.block, a.experiment)
    else:
        cmd_analyze(a)


if __name__ == "__main__":
    main()
