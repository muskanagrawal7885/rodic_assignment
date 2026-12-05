"""Read config/config.yaml and resolve paths against the project root."""
import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "config.yaml"


def load_config(path=None):
    path = Path(path or os.environ.get("BLACKSPOT_CONFIG", DEFAULT_CONFIG))
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    # quick way to switch state from the shell: STATE=TX python ...
    if os.environ.get("STATE"):
        cfg["state"] = os.environ["STATE"].strip().upper()

    cfg["paths"] = {name: ROOT / p for name, p in cfg["paths"].items()}

    _check(cfg)
    return cfg


def _check(cfg):
    b_start, b_end = cfg["periods"]["before"]
    a_start, a_end = cfg["periods"]["after"]
    if not (b_start <= b_end < a_start <= a_end):
        raise ValueError(
            f"before period {b_start}-{b_end} must end before after period {a_start}-{a_end}"
        )

    sev = cfg["severity"]
    levels = sorted(level for group in sev["groups"].values() for level in group)
    if levels != [1, 2, 3, 4]:
        raise ValueError("severity.groups must cover levels 1-4, each exactly once")
    if sev["major_weight"] <= 0 or any(w <= 0 for w in sev["sensitivity_weights"]):
        raise ValueError("severity weights must be positive")
