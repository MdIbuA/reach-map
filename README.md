# How far is help?

[![tests](https://github.com/MdIbuA/reach-map/actions/workflows/tests.yml/badge.svg)](https://github.com/MdIbuA/reach-map/actions/workflows/tests.yml)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)

**About 1.6 million people in and around Chennai, roughly 1 in 5, live more than an estimated 15-minute walk from the nearest hospital or clinic.** This map shows where they live. Click any spot and Amazon Location Service draws the 15-minute walk along real streets.

> 🏆 **Winner, AWS Builder Center Weekend Challenge: Map it.** One of [five winning projects](https://builder.aws.com/build/hackathons/e7a301ea-4d84-3b9e-95be-7340a70f7781/weekend-challenge-map-it?tab=winners).

[![3D map of Chennai: tower height is population, colour is the estimated walk to the nearest hospital or clinic](docs/img/city-3d.png)](http://reachmapbucket.s3-website-us-east-1.amazonaws.com)

**[Open the live map](http://reachmapbucket.s3-website-us-east-1.amazonaws.com)** · [Project write-up](https://builder.aws.com/project/3LXqx4wXIKcxPOhmQIYUsXAETKb/how-far-is-help-i-mapped-every-15-minute-walk-in-chennai-with-amazon-location-service) · [How checking one number changed the result](https://ibrahimabdullah-dev.blogspot.com/2026/12/i-changed-one-number-and-600000-more.html)

## Same 15 minutes, two neighbourhoods

| Alinjivakkam: 0 of 6 essentials | Velachery: 6 of 6 essentials |
|---|---|
| ![Walking area from Alinjivakkam, with a 39-minute route to the hospital closest in a straight line](docs/img/walk-alinjivakkam.png) | ![Walking area from Velachery, with every essential in reach](docs/img/walk-velachery.png) |
| Quickest hospital or clinic to reach: **36 min** on foot | Quickest hospital or clinic to reach: **4 min** on foot |

The teal shape is the real 15-minute walk. The dashed circle is how far you'd get in a straight line.

The map routes to the hospital or clinic that is closest in a straight line, which isn't always the quickest to reach. In Alinjivakkam that route takes 39 minutes, but another hospital is 36 minutes away.

## What the map shows

| Essential | Share of 8.48 M people within ~15 min on foot |
|---|---|
| School | 90% |
| Hospital or clinic | 81% |
| Pharmacy | 78% |
| Grocery or market | 73% |
| Train, metro or bus station | 55% |
| Park | 49% |
| **All six** | **29%** |

The biggest gaps are on the edges: Alinjivakkam and Vadaperumbakkam in the north, Sholinganallur and Nookampalayam in the south.

On the map you can play a 40-second guided story, switch between the six essentials, search an address, and share a link to any walk.

## How it's built

![Architecture: open data on Amazon S3, a Python pipeline, and a static page calling Amazon Location Service](docs/img/architecture.png)

1. **Read only the slice you need.** Overture's places file covers the planet. `pyarrow` filters on its `bbox` column and skips row groups that can't touch Chennai, so 139,332 places arrive in about 3 seconds with no AWS account. The population raster is a Cloud-Optimized GeoTIFF, read by HTTP range request.
2. **Estimate the whole city.** Population is summed into 6,695 H3 hexagons. A KD-tree finds the nearest place of each kind, and the walking model turns that distance into minutes. The output is about 720 KB of static JSON.
3. **Check any spot on demand.** A click calls `CalculateIsolines` for the 5, 10 and 15-minute walking areas, and `CalculateRoutes` for the walk to the nearest hospital or clinic. Counting what's inside happens in the browser.

**Why not route every hexagon?** It would take 6,695 isoline calls per build. The estimate shows the pattern, and a click checks it.

**Why no backend?** An API key restricted by referrer lets a static page call Amazon Location directly. If the key or the base map fails, the hexagons still draw and walks fall back to labelled straight-line estimates.

## How far to trust the estimate

Estimated minutes = straight-line distance × **1.35** (street detour) ÷ **57.8 m/min** (pace).

Both numbers are medians of 35 pedestrian routes from Amazon Location, each from a random populated hexagon to its nearest hospital or clinic. The routes are saved in [`calibration_routes.json`](pipeline/calibration_routes.json).

| Check on those 35 routes | Result |
|---|---|
| Estimate and route agree on "within 15 minutes" | 34 of 35 |
| Middle half of detours | 1.25× to 2.07× |
| Worst detour | 3.9× |

- **The pace matters most.** My first version assumed 80 m/min and gave 988,000 people. The routed pace gave 1.6 million.
- **It's a routing service's pace,** not a measurement of people walking in Chennai.
- **The same routes set the model and check it,** so 34 of 35 is a consistency check, not independent validation.

## Where would new clinics help most?

[`next_clinics.py`](pipeline/next_clinics.py) picks the ten spots that would bring the most people within 15 minutes. The straight-line model promises **239,000** people. On real streets the same ten spots reach **128,000**.

![Ten possible clinic sites: every one reaches fewer people on real streets than the model promises](docs/img/next-clinics-chart.png)

Treat them as places to check, not places to build: at least one gap is probably a clinic missing from the data. The street results are in [`next_clinics_street_check.json`](pipeline/next_clinics_street_check.json).

## Limits

- **The place data has gaps.** Overture misses some government health centres and many small shops, and "hospital" includes private nursing homes and specialist clinics. Errors can go either way.
- **Transit means stations.** Roadside MTC bus stops aren't in the data.
- **Reach isn't access.** A clinic 5 minutes away can still be full, unaffordable or closed at night.
- **The area is a box.** It covers Greater Chennai plus edges of Tiruvallur and Chengalpattu districts.

## Run it locally

```bash
git clone https://github.com/MdIbuA/reach-map && cd reach-map
python -m http.server -d site    # open http://localhost:8000
```

This works without an API key: you get the hexagons and straight-line walks, but no base map. To add the key and host it, see [docs/DEPLOY.md](docs/DEPLOY.md).

```bash
pip install -r pipeline/requirements.txt pytest
pytest
```

The tests recompute the headline numbers from the published data, and check that this README and the walking model match them.

## Reuse it for your city

1. Change `BBOX` in `pipeline/extract_places.py` and `pipeline/build_layers.py`, and `POP_COG` to the HRSL tile covering your city (tiles are listed in `hrsl_general-latest.vrt`).
2. Run `python pipeline/extract_places.py && python pipeline/build_layers.py`.
3. Recalibrate: update `LAT0` in `pipeline/calibrate.py`, run it with your API key, put the two medians into `build_layers.py`, and build again.
4. Change `CENTER` and `LAT0` in `site/app.js`, and the copy in `site/index.html`.

To track different essentials, edit the `ESSENTIALS` list in `build_layers.py`.

## Datasets

| Dataset | What's in it | Where it comes from |
|---|---|---|
| **Overture Maps Places**, release `2026-10-21.0` | 139,332 places in the Chennai box; 6,533 kept as essentials (confidence ≥ 0.5, not closed) | GeoParquet on S3, `s3://overturemaps-us-west-2`, [Registry of Open Data on AWS](https://registry.opendata.aws/overture/) |
| **Overture Maps Divisions** | 762 named neighbourhoods and localities, used to name the gaps | same release |
| **High Resolution Settlement Layer** v1.5 (Meta & CIESIN) | Population per ~30 m cell; 8.48 M people in the box | Cloud-Optimized GeoTIFF on S3, `s3://dataforgood-fb-data/hrsl-cogs`, [Registry of Open Data on AWS](https://registry.opendata.aws/dataforgood-fb-hrsl/) |

There's no personal data. Every place is a public business or facility, and population is modelled per grid cell.

## Licences

Code: MIT. Places and divisions © Overture Maps Foundation (CDLA Permissive 2.0, with ODbL for OpenStreetMap-derived data). Population: Meta & CIESIN HRSL, CC BY 4.0. Base map and routing © Amazon Location Service data providers. Vendored MapLibre GL JS (BSD-3) and h3-js (Apache 2.0) licences are in `site/vendor/`.
