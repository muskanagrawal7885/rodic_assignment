"""A small made-up dataset in the US Accidents CSV format, for the end-to-end test.

Not real data. Sites are placed on a 3 km lattice in the Los Angeles area so
they never merge, and each gets a true yearly rate drawn from a Gamma
distribution (so the counts are overdispersed, as in the real data):

  interchanges     freeway crashes flagged Junction, within ~40 m
  intersections    two named streets, flagged Traffic_Signal, within ~30 m
  freeway stretch  unflagged freeway crashes along ~300 m
  street stretch   unflagged street crashes along ~300 m
"""
import numpy as np
import pandas as pd

from src.config import load_config
from src.sites import make_projection, to_latlng, to_xy

SITE_TYPES = [  # kind, number of sites, mean crashes per year
    ("interchange", 25, 25.0),
    ("intersection", 40, 4.0),
    ("freeway_segment", 40, 5.0),
    ("street_segment", 80, 1.5),
]
FREEWAYS = ["I-5", "I-10", "I-405", "US-101", "CA-60"]
STREETS = ["OAK ST", "MAIN ST", "PINE AVE", "ELM BLVD", "LAKE DR", "HILL RD", "PARK LN"]
COLUMNS = ["ID", "Source", "Severity", "Start_Time", "Start_Lat", "Start_Lng", "Street", "City",
           "County", "State", "Weather_Condition", "Visibility(mi)", "Sunrise_Sunset", "Junction",
           "Traffic_Signal", "Crossing", "Stop", "Railway", "Roundabout", "Give_Way", "Amenity",
           "Station", "Bump", "Traffic_Calming", "No_Exit"]


def make_csv(path, seed=0):
    rng = np.random.default_rng(seed)
    proj = make_projection(load_config()["state_bbox"]["CA"])
    # lattice of site centres, 3 km apart, starting in central LA
    x0, y0 = to_xy(pd.DataFrame({"Start_Lat": [34.0], "Start_Lng": [-118.3]}), proj)
    n_sites = sum(n for _, n, _ in SITE_TYPES)
    grid = [(x0[0] + 3000 * (i % 15), y0[0] + 3000 * (i // 15)) for i in range(n_sites)]

    rows, k = [], 0
    years = range(2016, 2022)
    for kind, n, mean in SITE_TYPES:
        for _ in range(n):
            cx, cy = grid[k]
            k += 1
            rate = rng.gamma(1.0, mean)                 # true crashes per year at this site
            street = rng.choice(FREEWAYS if "freeway" in kind or kind == "interchange" else STREETS)
            cross = rng.choice(STREETS)
            for year in years:
                start = pd.Timestamp("2016-03-22") if year == 2016 else pd.Timestamp(year, 1, 1)
                span = (pd.Timestamp(year + 1, 1, 1) - start).total_seconds()
                for _ in range(rng.poisson(rate * span / (365.25 * 86400))):
                    if kind in ("interchange", "intersection"):
                        dx, dy = rng.normal(0, 15, 2)
                    else:
                        dx, dy = rng.uniform(-150, 150), rng.normal(0, 5)
                    name = cross if kind == "intersection" and rng.random() < 0.5 else street
                    rows.append(_row(rng, cx + dx, cy + dy, name, kind, start, span, proj))
    df = pd.DataFrame(rows, columns=COLUMNS[1:])
    df.insert(0, "ID", [f"S-{i}" for i in range(len(df))])
    df.to_csv(path, index=False)
    return df


def _row(rng, x, y, street, kind, start, span, proj):
    lat, lng = to_latlng(np.array([x]), np.array([y]), proj)
    t = start + pd.Timedelta(seconds=float(rng.uniform(0, span)))
    flags = {f: "False" for f in COLUMNS[13:]}
    if kind == "interchange":
        flags["Junction"] = "True"
    if kind == "intersection":
        flags["Traffic_Signal"] = "True"
    return [rng.choice(["Source1", "Source2"]), int(rng.choice([2, 2, 2, 3, 4])),
            t.strftime("%Y-%m-%d %H:%M:%S"), round(float(lat[0]), 6), round(float(lng[0]), 6),
            street, "Testville", "Test", "CA", rng.choice(["Fair", "Light Rain", "Fog"]), 10.0,
            rng.choice(["Day", "Night"]), *flags.values()]
