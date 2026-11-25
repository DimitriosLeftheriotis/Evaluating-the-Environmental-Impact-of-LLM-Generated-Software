#!/usr/bin/env python3
"""
Average the Monte Carlo runs of every experiment per LLM and merge the LLMs
into one CSV per case.

Input:
    ROOT/<llm>/<category>/<algorithm>/<algorithm>_<size>.csv   (10 runs each)
Output:
    OUT/<category>/<algorithm>/<algorithm>_<size>-ALL.csv       (1 row per LLM)
    OUT/ALL_cases_combined.csv                                  (everything in one file)

Numeric columns are averaged over the runs; text columns (timestamp, os,
cpu_model, country_name, ...) keep the value from the first run.
"""
import argparse
import re
from pathlib import Path

import pandas as pd

ROOT = Path(r"C:\Users\user\My Drive\MDPI - EnG\Paper-Final\Data"
            r"\Evaluating-the-Environmental-Impact-of-LLM-Generated-Software-PAPER\results")
OUT = ROOT.parent / "results_ALL"      # sibling folder, keeps results\ untouched
EXPECTED_RUNS = 10

SIZE_RE = re.compile(r"_(\d+)$")


def average_runs(csv_path: Path, llm: str) -> dict:
    """Collapse one CSV (N runs) into a single averaged row."""
    df = pd.read_csv(csv_path)
    row = {"llm": llm, "n_runs": len(df)}
    for c in df.columns:
        s = df[c]
        if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
            row[c] = s.mean()
        else:
            row[c] = s.iloc[0] if len(s) else None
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

    # (category, algorithm, file stem) -> list of averaged rows, one per LLM
    cases: dict[tuple, list] = {}
    for llm in llms:
        for csv in sorted((root / llm).glob("*/*/*.csv")):
            category, algorithm = csv.parts[-3], csv.parts[-2]
            if not SIZE_RE.search(csv.stem):
                print(f"[skip] no input size in filename: {csv}")
                continue
            try:
                row = average_runs(csv, llm)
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

        df = pd.DataFrame(rows)
        target_dir = out / category / algorithm
        target_dir.mkdir(parents=True, exist_ok=True)
        df.to_csv(target_dir / f"{stem}-ALL.csv", index=False)

        size = int(SIZE_RE.search(stem).group(1))
        combined.append(df.assign(category=category, algorithm=algorithm, input_size=size))

    all_df = pd.concat(combined, ignore_index=True)
    front = ["category", "algorithm", "input_size", "llm", "n_runs"]
    all_df = all_df[front + [c for c in all_df.columns if c not in front]]
    all_df.to_csv(out / "ALL_cases_combined.csv", index=False)

    print(f"\nWrote {len(cases)} '-ALL' files to {out}")
    print(f"Wrote combined file: {out / 'ALL_cases_combined.csv'}")


if __name__ == "__main__":
    main()