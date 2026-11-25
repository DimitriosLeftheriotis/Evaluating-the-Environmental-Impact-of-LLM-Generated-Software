#!/usr/bin/env python3
"""
Average the Monte Carlo runs of every experiment per LLM, add the standard
deviation next to each metric, and merge the LLMs into one CSV per case.

Input:
    ROOT/<llm>/<category>/<algorithm>/<algorithm>_<size>.csv   (10 runs each)
Output:
    OUT/<category>/<algorithm>/<algorithm>_<size>-ALL.csv       (1 row per LLM)
    OUT/ALL_cases_combined.csv                                  (everything in one file)

Columns kept (each metric is followed by <metric>_std):
    category, algorithm, input_size, llm, n_runs,
    duration, duration_std, emissions, emissions_std, ...

Mean = average of the runs; std = sample standard deviation (ddof=1).
"""
import argparse
import re
from pathlib import Path

import pandas as pd

ROOT = Path(r"C:\Users\user\My Drive\MDPI - EnG\Paper-Final\Data"
            r"\Evaluating-the-Environmental-Impact-of-LLM-Generated-Software-PAPER\results")
EXPECTED_RUNS = 10

ID_COLS = ["category", "algorithm", "input_size", "llm", "n_runs"]
METRICS = [
    "duration", "emissions", "emissions_rate",
    "cpu_power", "gpu_power",
    "cpu_energy", "gpu_energy", "ram_energy", "energy_consumed",
    "cpu_utilization_percent", "gpu_utilization_percent",
    "ram_utilization_percent", "ram_used_gb",
]
# Output column order: metric, metric_std, next metric, next metric_std, ...
METRIC_COLS = [c for m in METRICS for c in (m, f"{m}_std")]

SIZE_RE = re.compile(r"_(\d+)$")


def average_runs(csv_path: Path, llm: str, category: str,
                 algorithm: str, size: int) -> dict:
    """Collapse one CSV (N runs) into one row with mean and std per metric."""
    df = pd.read_csv(csv_path)
    row = {"category": category, "algorithm": algorithm, "input_size": size,
           "llm": llm, "n_runs": len(df)}
    for m in METRICS:
        if m in df.columns:
            s = pd.to_numeric(df[m], errors="coerce")
            row[m] = s.mean()
            row[f"{m}_std"] = s.std(ddof=1)
        else:
            print(f"[warn] {csv_path.name}: column '{m}' not found")
            row[m] = row[f"{m}_std"] = float("nan")
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=ROOT, help="results folder")
    ap.add_argument("--out", type=Path, default=None, help="output folder")
    args = ap.parse_args()
    root = args.root
    out = args.out or root.parent / "results_ALL"

    llms = sorted(d.name for d in root.iterdir() if d.is_dir())
    print(f"LLM folders found: {', '.join(llms)}")

    # (category, algorithm, file stem) -> list of rows, one per LLM
    cases: dict[tuple, list] = {}
    for llm in llms:
        for csv in sorted((root / llm).glob("*/*/*.csv")):
            category, algorithm = csv.parts[-3], csv.parts[-2]
            m = SIZE_RE.search(csv.stem)
            if not m:
                print(f"[skip] no input size in filename: {csv}")
                continue
            try:
                row = average_runs(csv, llm, category, algorithm, int(m.group(1)))
            except Exception as e:
                print(f"[skip] could not read {csv}: {e}")
                continue
            if row["n_runs"] != EXPECTED_RUNS:
                print(f"[warn] {csv}: {row['n_runs']} runs (expected {EXPECTED_RUNS})")
            cases.setdefault((category, algorithm, csv.stem), []).append(row)

    combined = []
    for (category, algorithm, stem), rows in sorted(cases.items()):
        missing = set(llms) - {r["llm"] for r in rows}
        if missing:
            print(f"[warn] {category}/{algorithm}/{stem}: missing {', '.join(sorted(missing))}")

        df = pd.DataFrame(rows)[ID_COLS + METRIC_COLS]
        target_dir = out / category / algorithm
        target_dir.mkdir(parents=True, exist_ok=True)
        df.to_csv(target_dir / f"{stem}-ALL.csv", index=False)
        combined.append(df)

    all_df = (pd.concat(combined, ignore_index=True)
                .sort_values(["category", "algorithm", "input_size", "llm"])
                .reset_index(drop=True))
    all_df.to_csv(out / "ALL_cases_combined.csv", index=False)

    print(f"\nWrote {len(cases)} '-ALL' files to {out}")
    print(f"Wrote combined file: {out / 'ALL_cases_combined.csv'} "
          f"({len(all_df)} rows, {len(all_df.columns)} columns)")


if __name__ == "__main__":
    main()