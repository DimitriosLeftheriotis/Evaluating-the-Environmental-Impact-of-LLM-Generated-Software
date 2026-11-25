"""Load all raw CodeCarbon logs into one tidy per-run table."""
from pathlib import Path
import pandas as pd

REPO = Path(__file__).resolve().parents[1]

def load_runs(repo=REPO):
    rows = []
    for f in sorted((repo / "results").rglob("*.csv")):
        llm, family, algo = f.relative_to(repo / "results").parts[:3]
        size = int(f.stem.rsplit("_", 1)[1])
        df = pd.read_csv(f)
        df["llm"], df["family"], df["algorithm"], df["size"] = llm, family, algo, size
        df["run"] = range(1, len(df) + 1)
        rows.append(df)
    d = pd.concat(rows, ignore_index=True)
    d["timestamp"] = pd.to_datetime(d["timestamp"])
    d["E_mWh"] = d["energy_consumed"] * 1e6
    d["E_J"] = d["energy_consumed"] * 3.6e6
    d["P_model_W"] = d["cpu_power"] + d["gpu_power"] + d["ram_power"]
    return d

if __name__ == "__main__":
    d = load_runs()
    print(d.shape)
    print(d.groupby(["family","llm"]).timestamp.agg(["min","max"]))
