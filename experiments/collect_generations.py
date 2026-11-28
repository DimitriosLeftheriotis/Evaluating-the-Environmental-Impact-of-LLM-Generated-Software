"""Collect the new LLM generations for control experiments (d) and (e) of Section 3.8.

The generations are obtained by hand in the public web interfaces (as the original code was).
This helper removes the bookkeeping: it puts the next prompt on the clipboard, reads the answer's
code back from the clipboard, saves it to the right path unchanged, and logs the conversation in
generated_code/generation_log.csv. The protocol is in experiments/GENERATION_PROTOCOL.md.

    python experiments/collect_generations.py init                 # create the log (78 pending rows)
    python experiments/collect_generations.py init --with-efficiency --force   # also the 63 efficiency rows
    python experiments/collect_generations.py status               # progress per model and experiment
    python experiments/collect_generations.py next --model claude  # collect pending rows one by one

Rows:  (d) original prompts, 6 algorithms x generations g2..g5 (g1 = the measured code) -> <model>_g<k>/
       (e) efficiency prompts, all 21 algorithms (only with --with-efficiency)       -> <model>_eff/
       (e) compatible prompts, Dinic (float output) and determinant (sign, logabsdet) -> <model>_compat/
"""
import argparse, ast, csv, datetime, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
LOG = ROOT / "generated_code" / "generation_log.csv"
MODELS = ["chatgpt", "claude", "gemini"]
UI_NAMES = {"chatgpt": "GPT-4o", "claude": "Claude Sonnet 5", "gemini": "Gemini 3.6 Flash"}   # as in Section 3.2
D_ALGOS = ["dinic", "knapsack_01", "naive_matrix_multiplication", "optimal_bst", "lcs", "bubble_sort"]
GENERATIONS = ["g2", "g3", "g4", "g5"]
FIELDS = ["experiment", "model", "generation", "algorithm", "prompt_file", "target_file", "status",
          "model_shown_in_ui", "date_time", "conversation_link", "notes"]


def families():
    fam = {}
    for p in sorted((ROOT / "prompts").glob("*/*.txt")):
        fam[p.stem] = p.parent.name
    return fam


def planned_rows(with_efficiency=False):
    fam = families()
    rows = []
    for model in MODELS:
        for algo in D_ALGOS:
            for g in GENERATIONS:
                rows.append(dict(experiment="d", model=model, generation=g, algorithm=algo,
                                 prompt_file=f"prompts/{fam[algo]}/{algo}.txt",
                                 target_file=f"generated_code/{model}_{g}/{fam[algo]}/{algo}.py"))
        for algo in (fam if with_efficiency else []):
            rows.append(dict(experiment="e", model=model, generation="eff", algorithm=algo,
                             prompt_file=f"experiments/prompts_efficiency/{fam[algo]}/{algo}.txt",
                             target_file=f"generated_code/{model}_eff/{fam[algo]}/{algo}.py"))
        for algo in ("dinic", "matrix_determinant"):
            rows.append(dict(experiment="e-compat", model=model, generation="compat", algorithm=algo,
                             prompt_file=f"experiments/prompts_compatible/{algo}.txt",
                             target_file=f"generated_code/{model}_compat/{fam[algo]}/{algo}.py"))
    for r in rows:
        r.update(status="pending", model_shown_in_ui="", date_time="", conversation_link="", notes="")
        assert (ROOT / r["prompt_file"]).exists(), r["prompt_file"]
    return rows


def read_log():
    with open(LOG, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_log(rows):
    tmp = LOG.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    os.replace(tmp, LOG)


# ------------------------------------------------------------------ clipboard (Windows PowerShell)
def _ps(cmd, **kw):
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd], **kw)


def clip_set(text):
    fd, p = tempfile.mkstemp(suffix=".txt"); os.close(fd)
    Path(p).write_text(text, encoding="utf-8")
    try:
        _ps(f"Get-Content -Raw -Encoding UTF8 '{p}' | Set-Clipboard", check=True)
    finally:
        os.remove(p)


def clip_get():
    r = _ps("[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-Clipboard -Raw", capture_output=True, check=True)
    return r.stdout.decode("utf-8").replace("\r\n", "\n")


def extract_code(text, algo):
    """The clipboard holds either the code block (copy button) or a whole answer with ``` fences."""
    blocks = re.findall(r"```[a-zA-Z0-9_+-]*\n(.*?)```", text, flags=re.S)
    if blocks:
        hits = [b for b in blocks if re.search(rf"^\s*def {algo}\s*\(", b, flags=re.M)]
        return (hits or blocks)[0], len(blocks)
    return text, 1


def cmd_init(a):
    if LOG.exists() and not a.force:
        sys.exit(f"{LOG} already exists (use --force to overwrite it; that discards what is logged).")
    rows = planned_rows(a.with_efficiency); write_log(rows)
    print(f"wrote {LOG.relative_to(ROOT)} with {len(rows)} pending rows")


def cmd_status(a):
    rows = read_log()
    print(f"{'model':8s} {'exp':9s} {'done':>5s} {'total':>6s}")
    for model in MODELS:
        for exp in ("d", "e", "e-compat"):
            sel = [r for r in rows if r["model"] == model and r["experiment"] == exp]
            if not sel:
                continue
            print(f"{model:8s} {exp:9s} {sum(r['status'] == 'done' for r in sel):5d} {len(sel):6d}")
    print(f"total done: {sum(r['status'] == 'done' for r in rows)} / {len(rows)}")


def cmd_next(a):
    rows = read_log()
    ui = a.ui or UI_NAMES[a.model]
    print(f"Model shown in the interface will be logged as: {ui!r}  (change with --ui if it differs)\n")
    for r in rows:
        if r["model"] != a.model or r["status"] != "pending" or (a.experiment and r["experiment"] != a.experiment):
            continue
        prompt = (ROOT / r["prompt_file"]).read_text(encoding="utf-8")
        clip_set(prompt)
        left = sum(x["model"] == a.model and x["status"] == "pending" for x in rows)
        print("=" * 78)
        print(f"[{left} left for {a.model}]  experiment {r['experiment']}  {r['generation']}  {r['algorithm']}")
        print(f"1. Open a NEW conversation (temporary/incognito, memory off) with {ui}.")
        print(f"2. The prompt ({r['prompt_file']}) is on the clipboard: paste it, send, add nothing.")
        print("3. Copy the code block of the FIRST answer (copy button). No follow-ups, no regenerate.")
        cmdin = input("   Then press Enter to save it  (s = skip, q = quit): ").strip().lower()
        if cmdin == "q":
            break
        if cmdin == "s":
            continue
        text = clip_get()
        if text.strip() == prompt.strip():
            input("   The clipboard still holds the prompt. Copy the code, then press Enter: ")
            text = clip_get()
        code, nblocks = extract_code(text, r["algorithm"])
        problems = []
        if not re.search(rf"^\s*def {r['algorithm']}\s*\(", code, flags=re.M):
            problems.append(f"no 'def {r['algorithm']}(' found")
        try:
            ast.parse(code)
        except SyntaxError as e:
            problems.append(f"syntax error: {e}")
        if problems:
            print("   WARNING: " + "; ".join(problems))
            print("   If you copied the wrong thing, answer n and copy again. If this IS the model's answer, save it:")
            print("   failures are results and must be kept (do not ask the model to fix it).")
            if input("   Save anyway? [y/N]: ").strip().lower() != "y":
                print("   not saved; the row stays pending"); continue
        target = ROOT / r["target_file"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(code if code.endswith("\n") else code + "\n", encoding="utf-8")
        link = input("   Conversation link (optional, Enter to skip): ").strip()
        note = input("   Note (optional, e.g. 'answer had 2 code blocks'): ").strip()
        if nblocks > 1 and not note:
            note = f"answer had {nblocks} code blocks; kept the one defining {r['algorithm']}"
        if problems:
            note = "; ".join(filter(None, [note, "saved with warning: " + "; ".join(problems)]))
        r.update(status="done", model_shown_in_ui=ui, conversation_link=link, notes=note,
                 date_time=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
        write_log(rows)
        print(f"   saved {r['target_file']}")
    cmd_status(a)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["init", "status", "next"])
    ap.add_argument("--model", choices=MODELS)
    ap.add_argument("--experiment", choices=["d", "e", "e-compat"], help="restrict 'next' to one experiment")
    ap.add_argument("--ui", help="model name exactly as shown in the interface, if not the original one")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--with-efficiency", action="store_true", help="init: include the 21 efficiency prompts per model")
    a = ap.parse_args()
    if a.command == "next" and not a.model:
        ap.error("next needs --model")
    if a.command != "init" and not LOG.exists():
        sys.exit("no log yet: run 'init' first")
    {"init": cmd_init, "status": cmd_status, "next": cmd_next}[a.command](a)


if __name__ == "__main__":
    main()
