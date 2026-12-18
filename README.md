# CES 2027 360 Tour

Same stack as the reference tour (`20261215_360_clean`): **Photo Sphere Viewer 5 + Markers plugin + three.js 0.169**, loaded from jsDelivr through an import map. No npm, no build step.

Review link (updates on every push): https://rroth42086.github.io/20270101_ces_2027_360/

## Folder layout
```
README.md
index.html              redirects to stage/
hotspots.csv            hotspot content (headline, subhead, copy, CTAs) + home placement   ← edit this
placements.csv          extra copies of a hotspot in other scenes
scenes.csv              one row per scene: id, name, photo paths, opening view
links.csv               navigation arrows and Ride & Drive links between scenes
01/ … 10/               one folder per scene: photo.webp (6144×3072) + photo-preview.webp (2048×1024)
scenes/_placeholder/    labeled grid used by scenes with no photo yet (06, 07)
map/                    map_legend.webp + zones.json (used by the tour)
map/source/             map.ai and the legend/aerial images it was made from
thumbs/                 hotspot card images, named by hotspot id (01.webp = hotspot 1)
stage/                  staging viewer (development only, not the final tour)
tools/                  Python helpers (see below)
```

Naming rules: scene folders are the two-digit scene id from `scenes.csv` (`01`–`10`), nothing else lives in them; lowercase file names, no spaces or `&`; anything a scene needs is listed in a CSV, not implied by a folder.

Not in GitHub (Desktop project only): `_source/` (stitched camera JPGs and DNGs, `capture_NN.*`) and the Numbers working copy (`YYYYMMDD_hotspots.numbers`).

## Scenes
| id | name | photo |
|---|---|---|
| 01 | Aptiv Pavilion | CES 2026 placeholder |
| 02 | Reception | CES 2026 placeholder |
| 03 | Tech Theater | CES 2026 placeholder |
| 04 | Hospitality | CES 2026 placeholder |
| 05 | Lounge | CES 2026 placeholder |
| 06 | Meeting Room | none yet |
| 07 | Supply Chain | none yet |
| 08 | Functional Demo Vehicles | CES 2026 placeholder |
| 09 | Test Track | CES 2026 placeholder |
| 10 | Volvo XC90 User Experience Demo | reference-tour placeholder |

`scenes.csv` is the source of truth; update this table when scenes change.

## Daily use (VS Code)
1. Open `ces_2027_360.code-workspace`.
2. **⇧⌘B** starts the staging server (localhost:8027, `tools/stage_server.py`).
3. Terminal ▸ Run Task ▸ **Open staging in Chrome** (or F5 to debug in Chrome).
4. Edit `hotspots.csv` and save: the staging page updates within 2 s.

## Editing copy in Numbers
1. Work in the newest `YYYYMMDD_hotspots.numbers` (or open `hotspots.csv` in Numbers and save a new dated copy).
2. File ▸ Export To ▸ CSV: turn off **Include table names**, Advanced Options ▸ **Unicode (UTF-8)**, save over `hotspots.csv`.
3. Don't change `yaw`/`pitch` in Numbers; staging writes them. If you placed hotspots in staging since opening the Numbers file, start again from the current CSV.

Copy formatting: a blank line (Option-Return twice in Numbers) starts a new paragraph; a paragraph whose first line is ALL CAPS gets that line as a section heading. `subhead` shows above the copy.

## Placing hotspots and arrows
In staging, click the hotspot (or **+ Arrow** / **+ Vehicle** with a destination, or an existing arrow to move it) in the right panel, then click the spot in the panorama: it's written straight into the CSV. **Set opening view** saves the current view as the scene's start. Don't keep a CSV open in Excel or Numbers while placing.

## Tools
| Script | What |
|---|---|
| `tools/stage_server.py` | Staging server: static files + saves placements into the CSVs. |
| `tools/check_hotspots.py` | Missing copy, unplaced hotspots, broken links. |
| `tools/make_panos.py` | Builds each scene's webps from `scenes.csv` `source` (needs `_source/`). |
| `tools/fetch_thumbs.py` | Fills `thumbs/` from each hotspot's first link. |
| `tools/ai_zones.py` | Rebuilds `map/zones.json` from `map/source/map.ai` layers 01–09. |

## CSV rules
UTF-8, keep the header row, keep the `.csv` extension. Commas and line breaks inside copy are fine (they're quoted).
