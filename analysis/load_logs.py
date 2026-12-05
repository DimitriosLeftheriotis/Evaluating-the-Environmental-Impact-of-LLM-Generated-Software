"""Load all raw CodeCarbon logs into one tidy per-run table.

determinant="original"   : the submitted data (1890 runs, the first-generation determinants).
determinant="compatible" : the same data with the three determinant implementations replaced, at
                           every size, by the compatible-prompt implementations measured with the
                           same protocol on 5 Dec 2026 (results/<llm>_compat/matrix/matrix_determinant/).
"""
from pathlib import Path
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
LLMS = ("chatgpt", "claude", "gemini")
DET = "matrix_determinant"


def _read(files, root, llm_of=lambda part: part):
    rows = []
    for f in sorted(files):
        llm, family, algo = f.relative_to(root).parts[:3]
        df = pd.read_csv(f)
        df["llm"], df["family"], df["algorithm"] = llm_of(llm), family, algo
        df["size"] = int(f.stem.rsplit("_", 1)[1])
        df["run"] = range(1, len(df) + 1)
        rows.append(df)
    return rows


def load_runs(repo=REPO, determinant="original"):
    if determinant not in ("original", "compatible"):
        raise ValueError(determinant)
    res = Path(repo) / "results"
    # Only the raw CodeCarbon logs under results/<llm>/<family>/<algo>/; results/ also
    # holds validation CSVs, the control experiments and the stats/ output of reanalysis.py.
    rows = _read([f for llm in LLMS for f in (res / llm).rglob("*.csv")], res)
    d = pd.concat(rows, ignore_index=True)
    d["prompt"] = "original"
    if determinant == "compatible":
        files = [f for llm in LLMS for f in (res / f"{llm}_compat" / "matrix" / DET).glob("*.csv")]
        if len(files) != 9:
            raise FileNotFoundError(f"expected 9 compatible-determinant logs, found {len(files)}")
        comp = pd.concat(_read(files, res, lambda p: p.removesuffix("_compat")), ignore_index=True)
        comp["prompt"] = "compatible"
        d = pd.concat([d[d.algorithm != DET], comp], ignore_index=True)
    d["timestamp"] = pd.to_datetime(d["timestamp"])
    d["E_mWh"] = d["energy_consumed"] * 1e6
    d["E_J"] = d["energy_consumed"] * 3.6e6
    d["P_model_W"] = d["cpu_power"] + d["gpu_power"] + d["ram_power"]
    return d


if __name__ == "__main__":
    for mode in ("original", "compatible"):
        d = load_runs(determinant=mode)
        print(mode, d.shape)
        print(d[d.algorithm == DET].groupby(["llm", "size"]).timestamp.agg(["min", "max"]))
