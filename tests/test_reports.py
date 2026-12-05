"""Site-sheet helpers: the profile shares and the rules behind the notes."""
import pandas as pd
import pytest

from src import reports

GROWTH = pd.Series({"Source1": 2.9, "Source2": 0.5})


def crashes():
    return pd.DataFrame({
        "Severity": [2, 3, 4, 2],
        "Source": ["Source2", "Source2", "Source1", "Source2"],
        "Weather_Condition": ["Light Rain", "Fair", None, "Fog"],
        "Sunrise_Sunset": ["Night", "Day", "Day", "Night"],
        "DayOfWeek": [0, 2, 5, 6],          # Mon, Wed, Sat, Sun
        "Hour": [7, 13, 7, 22],
    })


def test_profile_shares():
    p = reports.profile(crashes(), [3, 4])
    assert p["major (severity 3-4)"] == 0.5
    assert p["at night"] == 0.5
    assert p["wet weather"] == 0.25 and p["fog / haze / smoke"] == 0.25
    assert p["weekday peak hours"] == 0.25      # only the Monday 7:00 crash
    assert p["weekend"] == 0.5
    assert p["reported by Source2"] == 0.75


def site(**kw):
    base = {"before_per_year": 100.0, "after_per_year": 80.0, "share_stop": 0.0,
            "site_type": "street_segment"}
    return pd.Series({**base, **kw})


def notes(s=None, prof=None, ref=None, flagged=False, ratio=1.0):
    prof = prof if prof is not None else reports.profile(crashes(), [3, 4])
    ref = ref if ref is not None else prof
    return reports.site_notes(s if s is not None else site(), prof, ref, flagged, ratio, GROWTH)


def test_flag_and_last_year_drop():
    assert notes(flagged=True)[0].startswith("DATA WARNING")
    assert "only 40% of the earlier" in notes(ratio=0.4)[0]
    assert not any("earlier yearly rate" in n for n in notes(ratio=0.8))


def test_condition_note_only_when_clearly_higher():
    prof = reports.profile(crashes(), [3, 4])
    ref = prof.copy()
    ref["at night"] = 0.2                       # site 50% vs 20%: flagged, with its own advice
    text = " ".join(notes(prof=prof, ref=ref))
    assert "More crashes at night" in text and "lighting" in text
    assert "More crashes at night" not in " ".join(notes(prof=prof, ref=prof))


def test_stop_and_interchange_notes():
    text = " ".join(notes(s=site(share_stop=0.72, site_type="interchange")))
    assert "72% of crashes are tagged 'Stop'" in text
    assert "aliases" in text
    assert "aliases" not in " ".join(notes())


def test_wrap_keeps_every_word():
    text = "word " * 60
    wrapped = reports._wrap(text, 40)
    assert wrapped.split() == text.split()
    assert all(len(line.strip()) <= 40 for line in wrapped.split("\n"))
