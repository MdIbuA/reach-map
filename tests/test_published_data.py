"""The numbers people quote must follow from the data in the repo.

These recompute the headline results from site/data/hexes.json, so a stale
summary or an out-of-date README fails the build.
"""
import json
import re
from pathlib import Path

import h3
import pytest

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "site" / "data"
KINDS = ["hospital", "pharmacy", "school", "grocery", "park", "transit"]


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


summary, hexes, essentials = load("summary.json"), load("hexes.json"), load("essentials.json")
cells = hexes["cells"]
total = sum(c[1] for c in cells)
reach = summary["reach_minutes"] * summary["walk_m_per_min"] / summary["detour"]


def test_files_agree():
    assert hexes["fields"] == ["h3", "pop", *KINDS, "area"]
    assert essentials["kinds"] == KINDS == [e["key"] for e in summary["essentials"]]
    assert summary["cells"] == len(cells) == len({c[0] for c in cells})
    assert summary["population"] == total
    for i, e in enumerate(summary["essentials"]):
        assert e["count"] == sum(p[2] == i for p in essentials["places"])


def test_cells_are_valid():
    for c in cells:
        assert h3.is_valid_cell(c[0]) and h3.get_resolution(c[0]) == summary["h3_resolution"]
        assert c[1] >= 1 and min(c[2:8]) >= 0 and 0 <= c[8] < len(hexes["areas"])


# Distances are saved to the nearest metre, so a few cells on the 15-minute
# line can fall the other way when recomputed: allow 0.1 percentage points.
@pytest.mark.parametrize("i, kind", list(enumerate(KINDS)))
def test_share_within_reach(i, kind):
    share = sum(c[1] for c in cells if c[2 + i] <= reach) / total
    assert share == pytest.approx(summary["share_within_reach"][kind], abs=1e-3)


def test_headlines():
    beyond = sum(c[1] for c in cells if c[2] > reach)
    assert beyond == pytest.approx(summary["people_no_hospital"], abs=total * 1e-3)
    all_six = sum(c[1] for c in cells if max(c[2:8]) <= reach) / total
    assert all_six == pytest.approx(summary["share_all_six"], abs=1e-3)


def test_readme_matches_data():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    rows = {**{e["label"]: summary["share_within_reach"][e["key"]] for e in summary["essentials"]},
            "All six": summary["share_all_six"]}
    for label, share in rows.items():
        m = re.search(rf"^\|\s*\**{re.escape(label)}\**\s*\|\s*\**(\d+)%", readme, re.M)
        assert m, f"README has no row for {label}"
        assert int(m[1]) == round(share * 100), label
    assert f'{summary["people_no_hospital"] / 1e6:.1f} million people' in readme
