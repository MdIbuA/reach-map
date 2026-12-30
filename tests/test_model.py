"""Checks on the pipeline's classification rules and walking model."""
import json
import math
import statistics
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))

import build_layers as bl  # noqa: E402


@pytest.mark.parametrize("basic, category, expected", [
    ("hospital", None, "hospital"),
    ("pharmacy_and_drug_store", None, "pharmacy"),
    ("high_school", None, "school"),
    (None, "supermarket", "grocery"),
    ("park", None, "park"),
    (None, "metro_station", "transit"),
    ("restaurant", "indian_restaurant", None),
    (None, None, None),
])
def test_classify(basic, category, expected):
    k = bl.classify({"basic_category": basic, "category": category})
    assert (None if k is None else bl.ESSENTIALS[k][0]) == expected


def test_clean_name():
    assert bl.clean_name("  Apollo \n Clinic ") == "Apollo Clinic"
    assert bl.clean_name(None) == "Unnamed"
    assert len(bl.clean_name("x" * 200)) == 80


def test_projection_matches_haversine():
    """The flat projection should be within 0.2% of great-circle distance."""
    a, b = (80.15, 12.90), (80.30, 13.20)
    p = bl.to_xy(np.array([a[0], b[0]]), np.array([a[1], b[1]]))
    flat = np.hypot(*(p[0] - p[1]))
    la, lb = math.radians(a[1]), math.radians(b[1])
    h = (math.sin((lb - la) / 2) ** 2
         + math.cos(la) * math.cos(lb) * math.sin(math.radians(b[0] - a[0]) / 2) ** 2)
    assert flat == pytest.approx(2 * 6371000 * math.asin(math.sqrt(h)), rel=2e-3)


def test_constants_match_saved_calibration_routes():
    """The detour and pace must be the medians of the routes in the repo."""
    routes = json.loads((ROOT / "pipeline/calibration_routes.json").read_text())
    assert len(routes) == 35
    detour = statistics.median(r["street_m"] / r["crow_m"] for r in routes)
    pace = statistics.median(r["street_m"] / r["seconds"] * 60 for r in routes)
    assert round(detour, 2) == bl.DETOUR
    assert round(pace, 1) == bl.WALK_M_PER_MIN
