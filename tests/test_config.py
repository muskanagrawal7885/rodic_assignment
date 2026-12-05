import pytest
import yaml

from src.config import ROOT, load_config


def test_default_config_loads():
    cfg = load_config()
    assert cfg["state"] == "CA"
    assert cfg["periods"]["before"] == [2016, 2019]
    assert cfg["periods"]["after"] == [2020, 2021]
    assert cfg["paths"]["raw_csv"].is_absolute()
    assert cfg["paths"]["raw_csv"].is_relative_to(ROOT)


def test_state_override_from_env(monkeypatch):
    monkeypatch.setenv("STATE", "tx")
    assert load_config()["state"] == "TX"


def _write_modified(tmp_path, **changes):
    with open(ROOT / "config" / "config.yaml", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg.update(changes)
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    return path


def test_overlapping_periods_rejected(tmp_path):
    path = _write_modified(tmp_path, periods={"before": [2016, 2020], "after": [2020, 2021]})
    with pytest.raises(ValueError, match="must end before"):
        load_config(path)


@pytest.mark.parametrize("groups", [
    {"minor": [1, 2], "major": [3]},        # level 4 missing
    {"minor": [1, 2, 3], "major": [3, 4]},  # level 3 in both groups
])
def test_bad_severity_groups_rejected(tmp_path, groups):
    sev = {"groups": groups, "major_weight": 3.0, "sensitivity_weights": [1, 2]}
    with pytest.raises(ValueError, match="each exactly once"):
        load_config(_write_modified(tmp_path, severity=sev))


def test_nonpositive_weight_rejected(tmp_path):
    sev = {"groups": {"minor": [1, 2], "major": [3, 4]}, "major_weight": 0, "sensitivity_weights": [1]}
    with pytest.raises(ValueError, match="positive"):
        load_config(_write_modified(tmp_path, severity=sev))
