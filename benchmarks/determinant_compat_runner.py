"""Measure the compatible-prompt determinants with the original protocol (R1, option B).

Same procedure as benchmarks/matrix_runner.py for matrix_determinant: the same input
files (data/matrix/matrix_<n>_A.csv), the same sizes (8, 128, 1024), ten runs per case,
one default (online) CodeCarbon EmissionsTracker per run with project_name="paper",
models run in blocks (ChatGPT, then Claude, then Gemini).

The implementations come from generated_code/<model>_compat/matrix/, and the logs are
written to results/<model>_compat/matrix/matrix_determinant/, so the logs of the
original determinants in results/<model>/ are untouched. CodeCarbon appends to
existing logs, so the script refuses to start if any target log already exists.

Run from the repository root:
    python benchmarks/determinant_compat_runner.py
"""
import csv
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from utils import load_algorithm  # noqa: E402
from codecarbon import EmissionsTracker  # noqa: E402

LLMs = ["chatgpt_compat", "claude_compat", "gemini_compat"]
PROBLEM = "matrix"
ALGO = "matrix_determinant"
SCALES = [8, 128, 1024]
RUNS = 10


def load_matrix(filepath):
    matrix = []
    with open(filepath, "r") as f:
        reader = csv.reader(f)
        for row in reader:
            matrix.append([float(x) for x in row])
    return matrix


def output_dir(llm):
    return os.path.join("results", llm, PROBLEM, ALGO)


existing = [os.path.join(output_dir(llm), f"{ALGO}_{s}.csv")
            for llm in LLMs for s in SCALES
            if os.path.exists(os.path.join(output_dir(llm), f"{ALGO}_{s}.csv"))]
if existing:
    sys.exit("[-] Logs already exist (CodeCarbon would append to them); move them first:\n  "
             + "\n  ".join(existing))

for llm in LLMs:
    func = load_algorithm(llm, PROBLEM, ALGO)
    out = output_dir(llm)
    os.makedirs(out, exist_ok=True)
    for scale in SCALES:
        mat_A = load_matrix(os.path.join("data", PROBLEM, f"matrix_{scale}_A.csv"))
        for i in range(1, RUNS + 1):
            with EmissionsTracker(project_name="paper", output_file=f"{ALGO}_{scale}.csv",
                                  output_dir=out) as tracker:
                result = func(mat_A)
        print(f"[+] {llm} n={scale}: {RUNS} runs done")

print("[+] Compatible-determinant benchmarking completed.")
