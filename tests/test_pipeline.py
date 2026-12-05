"""End to end: run_pipeline.py on a small synthetic dataset.

Checks that the README's single command works from a raw CSV to the
site sheets, and that a run with another config never touches the real
outputs. Takes about a minute.
"""
import os
import subprocess
import sys

import pandas as pd
import pytest
import yaml

from src.config import DEFAULT_CONFIG, ROOT
from tests.synthetic import make_csv

pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("pipeline")
    (tmp / "raw").mkdir()
    crashes = make_csv(tmp / "raw" / "accidents.csv")

    cfg = yaml.safe_load(DEFAULT_CONFIG.read_text(encoding="utf-8"))
    cfg["paths"] = {
        "raw_csv": str(tmp / "raw" / "accidents.csv"),
        "processed": str(tmp / "processed"),
        "sample": str(tmp / "sample"),
        "outputs": str(tmp / "outputs"),
        "figures": str(tmp / "outputs" / "figures"),
        "maps": str(tmp / "outputs" / "maps"),
        "rankings": str(tmp / "outputs" / "rankings"),
        "site_reports": str(tmp / "outputs" / "site_reports"),
    }
    cfg["sites"]["demo_area"] = {"lat": [34.0, 34.36], "lng": [-118.32, -117.8]}
    cfg["evaluation"]["top_n"] = 10
    cfg["evaluation"]["bootstrap_reps"] = 50
    config_path = tmp / "config.yaml"
    config_path.write_text(yaml.safe_dump(cfg), encoding="utf-8")

    real = ROOT / "outputs" / "model" / "summary.md"
    real_mtime = real.stat().st_mtime if real.exists() else None

    env = {**os.environ, "BLACKSPOT_CONFIG": str(config_path)}
    env.pop("STATE", None)
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "run_pipeline.py")],
                            env=env, capture_output=True, text=True, timeout=900)
    return {"tmp": tmp, "result": result, "crashes": crashes, "real": real, "real_mtime": real_mtime}


def test_pipeline_runs_to_the_end(run):
    r = run["result"]
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    assert "All steps finished" in r.stdout


def test_every_phase_wrote_its_outputs(run):
    tmp = run["tmp"]
    for path in ["processed/CA_clean.parquet", "processed/CA_sites.parquet",
                 "processed/CA_site_expected.parquet", "processed/CA_ranking.parquet",
                 "outputs/model/summary.md", "outputs/rankings/summary.md",
                 "outputs/evaluation/summary.md", "outputs/maps/top50_map.html",
                 "outputs/figures/15_top50_map.png", "outputs/site_reports/top_sites.pdf"]:
        assert (tmp / path).exists(), path


def test_results_make_sense(run):
    tmp = run["tmp"]
    sites = pd.read_parquet(tmp / "processed" / "CA_sites.parquet")
    assert set(sites["site_type"]) == {"interchange", "intersection", "freeway_segment", "street_segment"}
    top = pd.read_csv(tmp / "outputs" / "rankings" / "top50_final.csv")
    assert len(top) == 10 and top["rank_eb"].tolist() == list(range(1, 11))
    # the busiest synthetic sites are interchanges (mean 25 a year vs 1.5-5)
    assert (top["site_type"] == "interchange").sum() >= 5
    comp = pd.read_csv(tmp / "outputs" / "model" / "comparison.csv")
    nb = comp[(comp["family"] == "negative_binomial") & ~comp["truncated"]]
    assert (nb["alpha"] > 0).all()                   # the data are overdispersed by construction


def test_real_outputs_untouched(run):
    if run["real_mtime"] is not None:
        assert run["real"].stat().st_mtime == run["real_mtime"]
