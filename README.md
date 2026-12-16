# CES 2027 360 Tour

Same stack as the reference tour (`20261215_360_clean`): **Photo Sphere Viewer 5.15.1 + Markers plugin + three.js 0.169.0**, loaded from jsDelivr through an import map. No npm, no build step.

## Files
| Path | What |
|---|---|
| `hotspots.csv` | All hotspot content (headline, copy, CTAs) + placement (`scene`, `yaw`, `pitch`). **Edit this.** |
| `scenes.csv` | One row per panorama: id, name, image path, opening view. |
| `scenes/<id>/photo.jpg` | Web-sized panorama per scene (`_placeholder` = labeled grid until real ones arrive). |
| `links.csv` | Navigation arrows: `scene` → `target` at `yaw`/`pitch`. |
| `01/`…`09/` | One folder per panorama: `photo.webp` (6144×3072) + `photo-preview.webp` (2048×1024), like the reference. 06 and 07 have no capture yet. |
| `map/` | `map_legend.webp` (1200×800) + `zones.json` (hover zones from map.ai layers 01–09, via `tools/ai_zones.py`). |
| `stage/` | Staging viewer: reads the CSVs, reloads every 2 s, saves placements via `tools/stage_server.py`. Development only, not the final tour. |
| `tools/check_hotspots.py` | Reports missing copy, unplaced hotspots and broken links. |

## Daily use (VS Code)
1. Open `ces_2027_360.code-workspace`.
2. **⇧⌘B** starts the staging server (localhost:8027, `tools/stage_server.py`).
3. Terminal ▸ Run Task ▸ **Open staging in Chrome** (or F5 to debug in Chrome).
4. Edit `hotspots.csv` and save: the staging page updates within 2 s.

## Placing a hotspot
In staging, click the hotspot (or **+ Arrow** with a destination, or an existing arrow to move it) in the right panel, then click the spot in the panorama: it's written straight into the CSV. **Set opening view** saves the current view as the scene's start. Don't keep a CSV open in Excel while placing (Excel would overwrite the change when you save).

## CSV rules
UTF-8, keep the header row, keep the `.csv` extension. Commas and line breaks inside copy are fine (they're quoted).
