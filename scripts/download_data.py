"""Download the US Accidents CSV from Kaggle into data/raw/.

Needs Kaggle credentials: run `kaggle auth login` once (kaggle>=2), or set
KAGGLE_API_TOKEN. Nothing is downloaded if the CSV is already there.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import load_config  # noqa: E402

DATASET = "sobhanmoosavi/us-accidents"


def main():
    cfg = load_config()
    csv_path = cfg["paths"]["raw_csv"]
    if csv_path.exists():
        print(f"already have {csv_path.name} ({csv_path.stat().st_size / 1e9:.1f} GB)")
        return

    try:
        from kaggle.api.kaggle_api_extended import KaggleApi
        api = KaggleApi()
        api.authenticate()
    except (Exception, SystemExit) as e:
        # kaggle prints its own login help and calls sys.exit when not logged in
        sys.exit(
            f"Kaggle authentication failed ({e}).\n"
            "Run `kaggle auth login`, or download the zip by hand from\n"
            f"https://www.kaggle.com/datasets/{DATASET} and extract it into {csv_path.parent}"
        )

    print(f"downloading {DATASET} (~650 MB zip, ~3 GB unzipped)...")
    api.dataset_download_files(DATASET, path=str(csv_path.parent), unzip=True, quiet=False)

    if not csv_path.exists():
        found = [p.name for p in csv_path.parent.glob("*.csv")]
        sys.exit(f"download finished but {csv_path.name} not found; got {found}. Update paths.raw_csv in config.yaml.")
    print("done")


if __name__ == "__main__":
    main()
