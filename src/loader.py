"""Read one state's rows from the US Accidents CSV.

The full file is ~3 GB and 7.7M rows, which does not fit comfortably in 8 GB
of RAM. We read it in chunks, keep only the columns listed in the config and
drop other states inside each chunk, so memory only ever holds one chunk
plus the rows we keep.
"""
import json
import logging
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)

FLOAT_COLS = {"Start_Lat", "Start_Lng", "Visibility(mi)"}
CATEGORY_COLS = ["Source", "State", "County", "City", "Weather_Condition", "Sunrise_Sunset"]


def read_header(csv_path):
    return pd.read_csv(csv_path, nrows=0).columns.tolist()


def pick_columns(wanted, header):
    if "State" not in header:
        raise ValueError("CSV has no 'State' column - is this the US Accidents file?")
    missing = [c for c in wanted if c not in header]
    if missing:
        log.warning("not in CSV, skipping: %s", missing)
    return [c for c in wanted if c in header]


def _read_filtered(csv_path, state, columns, bool_columns, chunksize):
    header = read_header(csv_path)
    columns = pick_columns(columns, header)
    bool_columns = pick_columns(bool_columns, header)
    usecols = columns + bool_columns

    # everything that is not a float is read as text first; booleans are
    # converted per chunk because "True"/"False" strings take far more memory
    dtypes = {c: ("float64" if c in FLOAT_COLS else "object") for c in usecols}
    dtypes["Severity"] = "Int8"

    parts = []
    total = 0
    reader = pd.read_csv(csv_path, usecols=usecols, dtype=dtypes, chunksize=chunksize)
    for i, chunk in enumerate(reader):
        total += len(chunk)
        chunk = chunk[chunk["State"] == state].copy()
        if chunk.empty:
            continue
        for c in bool_columns:
            chunk[c] = chunk[c].eq("True")
        # timestamps come in mixed precision ("...:00" and "...:00.000000000")
        chunk["Start_Time"] = pd.to_datetime(chunk["Start_Time"], format="ISO8601", errors="coerce")
        parts.append(chunk)
        log.info("chunk %d: %d rows read, %d kept so far", i, total, sum(map(len, parts)))

    if not parts:
        raise ValueError(f"no rows found for state {state!r}")

    df = pd.concat(parts, ignore_index=True)
    for c in CATEGORY_COLS:
        if c in df:
            df[c] = df[c].astype("category")
    log.info("%s: %d of %d rows (%.1f%%)", state, len(df), total, 100 * len(df) / total)
    return df


def load_state(cfg, use_cache=True):
    """Return the raw (uncleaned) rows for cfg['state'].

    The first run writes data/processed/<STATE>_raw.parquet; later runs read
    that instead of the CSV (seconds instead of minutes). A sidecar .json
    records the state and columns; if the config changes, the CSV is re-read.
    """
    csv_path = Path(cfg["paths"]["raw_csv"])
    state = cfg["state"]
    cache = Path(cfg["paths"]["processed"]) / f"{state}_raw.parquet"
    # what the cache was built with; if the config asks for something else
    # we must re-read the CSV instead of silently using old columns
    meta_file = cache.with_suffix(".json")
    meta = {"state": state, "columns": cfg["columns"], "road_features": cfg["road_features"]}

    cache_ok = (
        cache.exists()
        and meta_file.exists()
        and json.loads(meta_file.read_text()) == meta
        and (not csv_path.exists() or cache.stat().st_mtime > csv_path.stat().st_mtime)
    )
    if use_cache and cache_ok:
        log.info("reading cached %s", cache.name)
        df = pd.read_parquet(cache)
    else:
        if not csv_path.exists():
            raise FileNotFoundError(
                f"{csv_path} not found. Run scripts/download_data.py or see README."
            )
        df = _read_filtered(
            csv_path,
            state,
            cfg["columns"],
            cfg["road_features"],
            cfg["loading"]["chunksize"],
        )
        cache.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(cache, index=False)
        meta_file.write_text(json.dumps(meta, indent=2))

    frac = cfg["loading"].get("sample_frac")
    if frac:
        df = df.sample(frac=frac, random_state=cfg["random_seed"]).reset_index(drop=True)
        log.warning("SAMPLE MODE: using %.0f%% of rows (%d). Not for final results.", 100 * frac, len(df))
    return df
