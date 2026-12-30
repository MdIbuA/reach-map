"""Where would ten new clinics help the most people?

Greedy search over the hexagons in site/data/hexes.json. Each step picks the
hexagon that brings the most people within an estimated 15-minute walk who are
not within one already.

    python pipeline/next_clinics.py

Treat the result as a list of places to check, not places to build:
- It uses the straight-line walking model. On real streets the same ten spots
  reach about half as many people (next_clinics_street_check.json).
- Overture misses some clinics, so a gap here can be a gap in the data.
- Greedy is a good approximation, not the proven best set of ten.
"""
from __future__ import annotations

import json

import h3
import numpy as np
from scipy.spatial import cKDTree

from build_layers import REACH_M, SITE, to_xy


def pick(n: int = 10) -> list[dict]:
    hexes = json.loads((SITE / "hexes.json").read_text(encoding="utf-8"))
    cells, areas = hexes["cells"], hexes["areas"]
    pop = np.array([c[1] for c in cells], dtype=float)
    ll = np.array([h3.cell_to_latlng(c[0]) for c in cells])
    xy = to_xy(ll[:, 1], ll[:, 0])
    reach = cKDTree(xy).query_ball_point(xy, REACH_M)
    waiting = np.array([c[2] for c in cells]) > REACH_M  # beyond 15 min today

    out = []
    for _ in range(n):
        gain = [pop[[j for j in near if waiting[j]]].sum() for near in reach]
        best = int(np.argmax(gain))
        waiting[reach[best]] = False
        out.append({"cell": cells[best][0], "area": areas[cells[best][8]][0],
                    "lat": round(ll[best][0], 5), "lon": round(ll[best][1], 5),
                    "people_model": int(gain[best])})
    return out


if __name__ == "__main__":
    total = 0
    for i, s in enumerate(pick(), 1):
        total += s["people_model"]
        print(f'{i:2d}  {s["area"]:20s} {s["lat"]:.5f},{s["lon"]:.5f}  '
              f'+{s["people_model"]:6,d}  total {total:7,d}')
