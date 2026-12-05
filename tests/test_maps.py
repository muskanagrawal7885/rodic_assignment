"""Site shapes on the top-50 map come back to where the site really is."""
import numpy as np
import pandas as pd
import pytest

from src import maps, sites
from src.config import load_config

CFG = load_config()
PROJ = sites.make_projection(CFG["state_bbox"]["CA"])
RADIUS = {"intersection": 76, "interchange": 150}


def xy(lats, lngs):
    return sites.to_xy(pd.DataFrame({"Start_Lat": lats, "Start_Lng": lngs}), PROJ)


def test_node_site_is_a_circle_at_its_centre():
    kind, (lat, lng), r = maps.site_shape("INT:1000:2000", RADIUS, 500, PROJ)
    x, y = xy([lat], [lng])
    assert kind == "circle" and r == 76
    assert x[0] == pytest.approx(1000, abs=0.5) and y[0] == pytest.approx(2000, abs=0.5)
    assert maps.site_shape("IC:-5:7", RADIUS, 500, PROJ)[2] == 150


def test_stretch_is_its_500m_cell():
    # street names can contain spaces; the cell is always the last two parts
    kind, (sw, ne) = maps.site_shape("SS:S AZUSA AVE:2:-3", RADIUS, 500, PROJ)
    assert kind == "rect"
    x, y = xy([sw[0], ne[0]], [sw[1], ne[1]])
    assert np.allclose(x, [1000, 1500], atol=1) and np.allclose(y, [-1500, -1000], atol=1)
    assert maps.site_shape("FS:2:-3", RADIUS, 500, PROJ)[1] == [sw, ne]
