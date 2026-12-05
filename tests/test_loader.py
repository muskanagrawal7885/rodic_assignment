import logging

import pandas as pd
import pytest

from src.loader import load_state, pick_columns


def test_only_requested_state_kept(cfg):
    df = load_state(cfg, use_cache=False)
    assert set(df["State"].astype(str)) == {"CA"}
    assert len(df) == 11  # all CA rows, nothing cleaned yet


def test_types(cfg):
    df = load_state(cfg, use_cache=False)
    assert df["Junction"].dtype == bool
    assert df["Junction"].sum() == 3
    assert pd.api.types.is_datetime64_any_dtype(df["Start_Time"])
    # nanosecond-style timestamp parsed, garbage becomes NaT instead of crashing
    assert df.loc[df["ID"] == "A-5", "Start_Time"].iloc[0] == pd.Timestamp("2020-05-05 12:00")
    assert df.loc[df["ID"] == "A-10", "Start_Time"].isna().all()


def test_missing_columns_warn_not_fail(cfg, caplog):
    with caplog.at_level(logging.WARNING):
        df = load_state(cfg, use_cache=False)
    assert "Weather_Condition" not in df
    assert "skipping" in caplog.text


def test_cache_is_written_and_reused(cfg):
    first = load_state(cfg)
    cache = cfg["paths"]["processed"] / "CA_raw.parquet"
    assert cache.exists()
    cfg["paths"]["raw_csv"].unlink()  # cache must be enough on its own now
    second = load_state(cfg)
    pd.testing.assert_frame_equal(first, second)


def test_cache_not_reused_after_column_change(cfg):
    load_state(cfg)
    cfg["paths"]["raw_csv"].unlink()
    cfg["columns"] = cfg["columns"] + ["Description"]
    # cache no longer matches the config, so it must try the (now missing) CSV
    with pytest.raises(FileNotFoundError):
        load_state(cfg)


def test_sample_mode_is_reproducible(cfg):
    cfg["loading"]["sample_frac"] = 0.5
    a = load_state(cfg, use_cache=False)
    b = load_state(cfg, use_cache=False)
    assert len(a) == 6
    assert a["ID"].tolist() == b["ID"].tolist()


def test_missing_csv_gives_clear_error(cfg):
    cfg["paths"]["raw_csv"].unlink()
    with pytest.raises(FileNotFoundError, match="download_data"):
        load_state(cfg, use_cache=False)


def test_pick_columns_rejects_wrong_file():
    with pytest.raises(ValueError, match="State"):
        pick_columns(["ID"], ["ID", "Something"])


def test_unknown_state(cfg):
    cfg["state"] = "ZZ"
    with pytest.raises(ValueError, match="no rows"):
        load_state(cfg, use_cache=False)
