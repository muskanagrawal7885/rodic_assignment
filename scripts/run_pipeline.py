"""Run the whole project, phase by phase.

Usage:
  python scripts/run_pipeline.py                  everything (downloads the data if it is missing)
  python scripts/run_pipeline.py --from model     start at a step (earlier outputs must exist)
  python scripts/run_pipeline.py --only rank      one step
  python scripts/run_pipeline.py --list           show the steps

Each step runs as its own process, so memory is released between steps
(the full CA run peaks at a few GB) and a failing step stops the run with
its own error message. The config comes from config/config.yaml, or the
file named in BLACKSPOT_CONFIG.

Full CA run: about 20 minutes, mostly the first read of the CSV (cached
afterwards) and the model fits.
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import load_config  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent
STEPS = [
    ("download", "download_data.py", "get the Kaggle CSV (skipped if it is already there)"),
    ("eda", "run_eda.py", "Phase 2: load, clean, EDA"),
    ("sites", "build_sites.py", "Phase 3: group crashes into sites"),
    ("model", "fit_model.py", "Phase 4: Poisson vs NB, alpha check, severity share"),
    ("rank", "rank_sites.py", "Phase 5: EB ranking"),
    ("evaluate", "evaluate.py", "Phase 6: test on 2020-2021"),
    ("maps", "make_maps.py", "Phase 7: top-50 map"),
    ("reports", "site_reports.py", "Phase 8: top-3 site sheets"),
]
NAMES = [s[0] for s in STEPS]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from", dest="start", choices=NAMES, help="first step to run")
    parser.add_argument("--only", choices=NAMES, help="run just this step")
    parser.add_argument("--list", action="store_true", help="list the steps and exit")
    args = parser.parse_args()

    if args.list:
        for name, script, what in STEPS:
            print(f"{name:9s} {script:18s} {what}")
        return

    cfg = load_config()
    for key in ["processed", "outputs", "figures", "maps", "rankings", "site_reports"]:
        cfg["paths"][key].mkdir(parents=True, exist_ok=True)

    if args.only:
        todo = [s for s in STEPS if s[0] == args.only]
    else:
        todo = STEPS[NAMES.index(args.start):] if args.start else STEPS
    if todo[0][0] == "download" and Path(cfg["paths"]["raw_csv"]).exists():
        print(f"[download] {Path(cfg['paths']['raw_csv']).name} already there, skipping")
        todo = todo[1:]

    t_all = time.time()
    for name, script, what in todo:
        print(f"\n=== [{name}] {what} ===", flush=True)
        t0 = time.time()
        result = subprocess.run([sys.executable, str(SCRIPTS / script)])
        if result.returncode != 0:
            sys.exit(f"\n[{name}] failed (exit code {result.returncode}); fix it, then rerun with --from {name}")
        print(f"=== [{name}] done in {time.time() - t0:.0f} s ===", flush=True)
    print(f"\nAll steps finished in {(time.time() - t_all) / 60:.1f} min.")


if __name__ == "__main__":
    main()
