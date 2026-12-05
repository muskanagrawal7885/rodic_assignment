"""Shared fixtures: a tiny hand-written CSV in the US Accidents format.

These rows are test inputs only, made up to hit specific edge cases.
"""
import copy

import matplotlib
import pandas as pd
import pytest

from src.config import load_config

matplotlib.use("Agg")

FEATURES = ["Junction", "Traffic_Signal", "Crossing", "Stop"]

ROWS = [
    # ID,  Source,    Sev, Start_Time,                      lat,     lng,       Street,            State, Junction, Signal, Crossing, Stop
    ("A-1", "Source1", 2, "2016-03-01 08:00:00",           34.05, -118.25, "Main Street",       "CA", "True",  "False", "False", "False"),
    ("A-2", "Source2", 2, "2016-03-01 08:00:30",           34.05, -118.25, "Main St",           "CA", "True",  "False", "False", "False"),  # same crash, other source
    ("A-3", "Source1", 3, "2017-07-04 17:15:00",           37.77, -122.42, "market  street",    "CA", "False", "True",  "True",  "False"),
    ("A-4", "Source1", 4, "2019-12-31 23:59:00",           32.72, -117.16, "Harbor Drive",      "CA", "False", "False", "False", "True"),
    ("A-5", "Source2", 2, "2020-05-05 12:00:00.000000000", 38.58, -121.49, "I-5 N",             "CA", "False", "False", "False", "False"),  # nanosecond timestamp
    ("A-6", "Source2", 1, "2021-01-10 06:30:00",           36.74, -119.79, "Blackstone Avenue", "CA", "True",  "True",  "False", "False"),
    ("A-7", "Source2", 2, "2022-02-02 02:02:00",           34.10, -118.30, "Sunset Boulevard",  "CA", "False", "False", "False", "False"),  # outside both periods
    ("A-8", "Source1", 2, "2018-06-01 10:00:00",           None,  -118.00, "No Coords Rd",      "CA", "False", "False", "False", "False"),  # missing lat
    ("A-9", "Source1", 2, "2018-06-01 10:00:00",           40.71, -74.00,  "Broadway",          "CA", "False", "False", "False", "False"),  # NYC coords tagged CA
    ("A-3", "Source1", 3, "2017-07-04 17:15:00",           37.77, -122.42, "market  street",    "CA", "False", "True",  "True",  "False"),  # duplicate ID
    ("A-10", "Source1", 2, "not a date",                   34.00, -118.00, "Bad Time St",       "CA", "False", "False", "False", "False"),
    ("T-1", "Source1", 3, "2018-01-01 09:00:00",           29.76, -95.37,  "Main St",           "TX", "True",  "False", "False", "False"),  # other state
    ("T-2", "Source2", 2, "2020-01-01 09:00:00",           29.76, -95.37,  "Main St",           "TX", "False", "False", "False", "False"),
]
COLUMNS = ["ID", "Source", "Severity", "Start_Time", "Start_Lat", "Start_Lng", "Street", "State"] + FEATURES


@pytest.fixture
def raw_csv(tmp_path):
    path = tmp_path / "raw" / "accidents.csv"
    path.parent.mkdir()
    pd.DataFrame(ROWS, columns=COLUMNS).to_csv(path, index=False)
    return path


@pytest.fixture
def cfg(tmp_path, raw_csv):
    c = copy.deepcopy(load_config())
    c["paths"]["raw_csv"] = raw_csv
    c["paths"]["processed"] = tmp_path / "processed"
    c["paths"]["figures"] = tmp_path / "figures"
    c["loading"]["chunksize"] = 4  # force several chunks on a 13-row file
    c["loading"]["sample_frac"] = None
    # the fixture CSV has a reduced column set; the loader should warn and carry on
    c["road_features"] = FEATURES
    return c
