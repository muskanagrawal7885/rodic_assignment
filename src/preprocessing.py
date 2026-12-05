"""Cleaning steps between the raw state extract and the site analysis.

Every step records how many rows it removed, so the README and slides can
show the full funnel from raw rows to analysed crashes.
"""
import logging
import re

import pandas as pd

log = logging.getLogger(__name__)

# Applied to whole words only, e.g. "MAIN STREET" -> "MAIN ST",
# but "STREETSBORO RD" is left alone.
STREET_SUFFIXES = {
    "STREET": "ST",
    "AVENUE": "AVE",
    "ROAD": "RD",
    "BOULEVARD": "BLVD",
    "DRIVE": "DR",
    "HIGHWAY": "HWY",
    "FREEWAY": "FWY",
    "EXPRESSWAY": "EXPY",
    "PARKWAY": "PKWY",
    "LANE": "LN",
    "COURT": "CT",
    "PLACE": "PL",
    "NORTH": "N",
    "SOUTH": "S",
    "EAST": "E",
    "WEST": "W",
}
_SUFFIX_RE = re.compile(r"\b(" + "|".join(STREET_SUFFIXES) + r")\b")


def invalid_coords(df, bbox=None):
    """Mask of rows whose coordinates are missing, impossible or outside the state box."""
    lat, lng = df["Start_Lat"], df["Start_Lng"]
    bad = lat.isna() | lng.isna() | ~lat.between(-90, 90) | ~lng.between(-180, 180)
    if bbox:
        bad |= ~lat.between(*bbox["lat"]) | ~lng.between(*bbox["lng"])
    return bad


def near_duplicate_mask(df, decimals=4):
    """Rows that repeat an earlier row's minute and location (4 decimals ~ 11 m).

    Checked on CA: >98% of these groups come from a single source (mostly
    Source1 from 2020 on) and share the exact second, severity and street,
    i.e. one incident logged several times. Left in, they would inflate
    after-period counts unevenly. Cross-source double reporting turned out
    to be rare (~1% of Source1 rows in 2018), so it is not handled here.
    """
    key = pd.DataFrame({
        "t": df["Start_Time"].dt.floor("min"),
        "lat": df["Start_Lat"].round(decimals),
        "lng": df["Start_Lng"].round(decimals),
    })
    return key.duplicated(keep="first")


def normalise_street(streets):
    """Upper-case, squash spaces and shorten common suffixes.

    Done on the unique values only, which is much faster than on every row.
    """
    s = streets.astype("string")
    uniques = s.dropna().unique()
    cleaned = {}
    for name in uniques:
        x = " ".join(name.upper().split())
        x = _SUFFIX_RE.sub(lambda m: STREET_SUFFIXES[m.group(1)], x)
        cleaned[name] = x
    return s.map(cleaned).astype("category")


def assign_period(years, periods):
    b0, b1 = periods["before"]
    a0, a1 = periods["after"]
    out = pd.Series(pd.NA, index=years.index, dtype="string")
    out[years.between(b0, b1)] = "before"
    out[years.between(a0, a1)] = "after"
    return out


def clean(df, cfg):
    """Return (clean_df, funnel). funnel is a list of (step, rows_left, rows_removed)."""
    funnel = [("raw rows for state", len(df), 0)]

    def step(name, keep_mask):
        nonlocal df
        removed = int((~keep_mask).sum())
        df = df[keep_mask]
        funnel.append((name, len(df), removed))
        log.info("%-28s -%d rows", name, removed)

    step("unparseable Start_Time", df["Start_Time"].notna())
    step("missing Severity", df["Severity"].notna())

    bbox = cfg.get("state_bbox", {}).get(cfg["state"])
    if bbox is None:
        log.warning("no bounding box for %s, only checking for impossible coordinates", cfg["state"])
    step("invalid coordinates", ~invalid_coords(df, bbox))

    step("duplicate ID", ~df["ID"].duplicated(keep="first"))

    if cfg["cleaning"]["drop_near_duplicates"]:
        step("same minute + same point", ~near_duplicate_mask(df, cfg["cleaning"]["coord_decimals"]))

    df = df.copy()
    df["Severity"] = df["Severity"].astype("int8")
    df["Year"] = df["Start_Time"].dt.year.astype("int16")
    df["Month"] = df["Start_Time"].dt.month.astype("int8")
    df["Hour"] = df["Start_Time"].dt.hour.astype("int8")
    df["DayOfWeek"] = df["Start_Time"].dt.dayofweek.astype("int8")  # Monday = 0
    df["period"] = assign_period(df["Year"], cfg["periods"])
    if "Street" in df:
        df["Street_norm"] = normalise_street(df["Street"])

    return df.reset_index(drop=True), funnel


def missing_summary(df):
    """Share of missing values per column, largest first."""
    share = df.isna().mean().sort_values(ascending=False)
    return share[share > 0].rename("missing_share")
