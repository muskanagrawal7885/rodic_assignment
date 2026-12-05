"""Group crashes into sites: intersections, interchanges and road stretches.

Sites are built from BEFORE-period crashes only (build_sites) and then frozen.
Any later crash is matched to the frozen sites with assign_sites, using the
same rules; crashes that land outside every site are left unmatched.

Site types
  intersection     surface-street node, radius sites.intersection_radius_m
  interchange      freeway node, radius sites.interchange_radius_m
  street_segment   one named street inside one grid cell
  freeway_segment  freeway crashes inside one grid cell (name ignored, see assign_sites)
"""
import logging

import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy.spatial import cKDTree

log = logging.getLogger(__name__)

# I-5, US-101, CA-99, SR-14 ... anything called a freeway/highway, and named
# bridges ("SAN FRANCISCO-OAKLAND BAY BRG E" is I-80). "BRIDGE ST" is not
# matched because the name must END in BRIDGE/BRG.
FREEWAY_RE = (r"^(?:I|US|SR|[A-Z]{2})-\d|\b(?:FWY|HWY|EXPY|TPKE|TOLLWAY)\b"
              r"|\b(?:BRG|BRIDGE)(?:\s+[NSEW])?$")
# Carriageway direction at the end of a freeway name: "I-5 N", "I-80 WB".
DIRECTION_RE = r"\s+(?:N|S|E|W|NB|SB|EB|WB)$"

GRID_M = 10  # locations are snapped to 10 m before clustering (speed only)


# ---------- coordinates and road names ----------

def make_projection(bbox):
    """Azimuthal equidistant projection centred on the state's box, in metres.

    Distortion is ~0.1% at 500 km from the centre, which is negligible next
    to a 76 m radius. The centre comes from the config, not the data, so the
    projection (and therefore site IDs) does not move between runs.
    """
    lat0 = (bbox["lat"][0] + bbox["lat"][1]) / 2
    lon0 = (bbox["lng"][0] + bbox["lng"][1]) / 2
    return Transformer.from_crs(
        "EPSG:4326",
        f"+proj=aeqd +lat_0={lat0} +lon_0={lon0} +units=m +datum=WGS84",
        always_xy=True,
    )


def to_xy(df, proj):
    x, y = proj.transform(df["Start_Lng"].to_numpy(), df["Start_Lat"].to_numpy())
    return np.asarray(x), np.asarray(y)


def to_latlng(x, y, proj):
    lng, lat = proj.transform(x, y, direction="INVERSE")
    return np.asarray(lat), np.asarray(lng)


def road_keys(street_norm):
    """Return (road_key, is_freeway) for a Series of normalised street names.

    Freeway direction suffixes are dropped so both carriageways form one
    road. Surface streets keep their name as is ("AVE N" in Lancaster is a
    real street name, not a direction).
    """
    names = pd.Series(street_norm.astype("string").dropna().unique())
    is_fwy = names.str.contains(FREEWAY_RE, regex=True)
    keys = names.where(~is_fwy, names.str.replace(DIRECTION_RE, "", regex=True))

    key_map = dict(zip(names, keys))
    fwy_map = dict(zip(names, is_fwy))
    s = street_norm.astype("string")
    return s.map(key_map), s.map(fwy_map).astype("boolean").fillna(False).astype(bool)


# ---------- intersections ----------

def leader_cluster(x, y, radius):
    """Greedy clustering without chaining.

    Take the location with the most candidate crashes within `radius`, make
    it a centre, remove everything within `radius` of it, repeat. Every
    cluster is at most a disc of fixed radius, so a busy road can never
    chain into one huge cluster (DBSCAN's main failure mode here). Order is
    fully deterministic.
    """
    if len(x) == 0:
        return np.empty((0, 2), dtype=np.int64)

    grid = pd.DataFrame({
        "gx": np.round(x / GRID_M).astype(np.int64),
        "gy": np.round(y / GRID_M).astype(np.int64),
    }).value_counts().rename("w").reset_index()
    xy = grid[["gx", "gy"]].to_numpy() * GRID_M
    w = grid["w"].to_numpy()

    neighbours = cKDTree(xy).query_ball_point(xy, radius)
    density = np.array([w[n].sum() for n in neighbours])

    # most dense first; ties broken by coordinates so the result never varies
    order = np.lexsort((grid["gy"], grid["gx"], -density))
    taken = np.zeros(len(xy), dtype=bool)
    centres = []
    for k in order:
        if taken[k]:
            continue
        members = [m for m in neighbours[k] if not taken[m]]
        taken[members] = True
        # centre = weighted mean of what this leader claimed; the leader
        # itself can sit at the edge of a junction when densities tie
        centres.append(np.round(np.average(xy[members], axis=0, weights=w[members])))
    return np.array(centres, dtype=np.int64)


# ---------- building and assigning ----------

def _prepare(df, proj):
    x, y = to_xy(df, proj)
    key, is_fwy = road_keys(df["Street_norm"])
    return x, y, key, is_fwy.to_numpy()


def build_sites(before, cfg, proj):
    """Define sites from before-period crashes. Returns a 'site model' dict.

    The model holds everything needed to place a future crash: the node
    centres, the radii and the cell size.
    """
    sc = cfg["sites"]
    if before["period"].dropna().ne("before").any():
        raise ValueError("build_sites must only see before-period crashes")

    x, y, _, is_fwy = _prepare(before, proj)
    flagged = before[sc["intersection_flags"]].any(axis=1).to_numpy()
    nodes = {}
    for kind, on_fwy, radius in [
        ("intersection", False, sc["intersection_radius_m"]),
        ("interchange", True, sc["interchange_radius_m"]),
    ]:
        m = flagged & (is_fwy == on_fwy)
        nodes[kind] = leader_cluster(x[m], y[m], radius)
        log.info("%s centres: %d (from %d flagged crashes)", kind, len(nodes[kind]), m.sum())

    return {
        "nodes": nodes,
        "radius": {"intersection": sc["intersection_radius_m"], "interchange": sc["interchange_radius_m"]},
        "cell_m": sc["segment_length_m"],
    }


def assign_sites(df, model, proj):
    """Site ID and site type for every crash, using a frozen site model.

    Freeway crashes can only join interchanges and street crashes only
    intersections, so a crash on a bridge is not counted at the junction
    underneath. Everything else becomes a (road, grid cell) stretch.
    """
    x, y, key, is_fwy = _prepare(df, proj)
    n = len(df)
    site_id = np.full(n, None, dtype=object)
    site_type = np.full(n, None, dtype=object)

    for kind, on_fwy in [("intersection", False), ("interchange", True)]:
        centres = model["nodes"][kind]
        m = np.flatnonzero(is_fwy == on_fwy)
        if len(centres) == 0 or len(m) == 0:
            continue
        dist, idx = cKDTree(centres).query(np.c_[x[m], y[m]], distance_upper_bound=model["radius"][kind])
        hit = np.isfinite(dist)
        prefix = "INT" if kind == "intersection" else "IC"
        c = centres[idx[hit]]
        site_id[m[hit]] = [f"{prefix}:{cx}:{cy}" for cx, cy in c]
        site_type[m[hit]] = kind

    rest = (site_id == None) & key.notna().to_numpy()  # noqa: E711 (object array)
    cx = np.floor(x[rest] / model["cell_m"]).astype(np.int64)
    cy = np.floor(y[rest] / model["cell_m"]).astype(np.int64)
    # Freeway stretches are keyed by cell only: one freeway often has several
    # names (I-5 / GOLDEN STATE FWY / SAN DIEGO FWY) and one name can cover
    # several routes, so names would split the same road into two sites.
    # Street stretches keep the name, so parallel streets stay separate.
    site_id[rest] = [
        f"FS:{a}:{b}" if f else f"SS:{k}:{a}:{b}"
        for f, k, a, b in zip(is_fwy[rest], key[rest], cx, cy)
    ]
    site_type[rest] = np.where(is_fwy[rest], "freeway_segment", "street_segment")

    return pd.DataFrame({"site_id": site_id, "site_type": site_type, "road": key.to_numpy()}, index=df.index)


def match_to_sites(df, model, proj, known_ids):
    """Assign crashes from another period to the frozen before-period sites.

    Same rules as assign_sites. A crash whose site did not exist in the
    before period (no before crash there) is left unmatched: we never create
    a site from after-period data.
    """
    a = assign_sites(df, model, proj)
    unknown = ~a["site_id"].isin(known_ids)
    a.loc[unknown, ["site_id", "site_type"]] = None
    return a


def _ranked_values(d, col):
    """(site_id, value) pairs, most frequent value first within each site."""
    counts = d.groupby(["site_id", col], observed=True).size().rename("n").reset_index()
    counts[col] = counts[col].astype(str)
    return counts.sort_values(["site_id", "n", col], ascending=[True, False, True])


def site_table(before, assigned, proj, cfg):
    """One row per site with before-period counts and site attributes.

    Attributes are shares over the site's before-period crashes (e.g. share
    of crashes with Traffic_Signal set). Counts by severity group and by
    source are kept for the EB model and the robustness checks.
    """
    d = before.join(assigned)
    d = d[d["site_id"].notna()]
    groups = cfg["severity"]["groups"]
    for name, levels in groups.items():
        d[f"n_{name}"] = d["Severity"].isin(levels).astype(int)
    d["n_source2"] = (d["Source"].astype(str) == "Source2").astype(int)

    flags = ["Junction", "Traffic_Signal", "Stop", "Crossing", "Railway"]
    agg = d.groupby("site_id").agg(
        site_type=("site_type", "first"),
        n_before=("ID", "size"),
        **{f"n_{g}": (f"n_{g}", "sum") for g in groups},
        n_source2=("n_source2", "sum"),
        n_roads=("road", "nunique"),
        lat=("Start_Lat", "median"),
        lng=("Start_Lng", "median"),
        **{f"share_{f.lower()}": (f, "mean") for f in flags},
    )

    # main road names, e.g. "MAIN ST & 1ST ST" for an intersection
    top2 = _ranked_values(d, "road").groupby("site_id").head(2)
    agg["roads"] = top2.groupby("site_id")["road"].agg(" & ".join)
    for col in ["City", "County"]:
        agg[col.lower()] = _ranked_values(d, col).drop_duplicates("site_id").set_index("site_id")[col]

    # node sites sit at their centre, not at the median crash
    is_node = agg.index.str.startswith(("INT:", "IC:"))
    xy = agg.index[is_node].str.split(":").str[1:].tolist()
    if xy:
        cx, cy = np.array(xy, dtype=float).T
        agg.loc[is_node, "lat"], agg.loc[is_node, "lng"] = to_latlng(cx, cy, proj)

    agg = agg.sort_values("n_before", ascending=False)
    agg.index.name = "site_id"
    return agg
