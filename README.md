# June CO Camping Trip

Planning site for a backpacking trip with Laura up the **Pine Creek Trail** near
Buena Vista, CO — ~10 miles to the top lake, dispersed camping along the creek,
day hikes to the lake and nearby 14ers (Mt. Harvard, Mt. Columbia). Following the
note's **Option 2** (3 nights in the tent).

Same design as the `sabbatical` disc-golf trip site, customized for a couples
backpacking trip — the map shows the **hike only** (no driving).

## The website

`index.html` (repo root) is the site: a **Calendar** (Monday-start weeks, trip
days only) over a **Leaflet map of the hike**; hover a day to light up that day's
trail segment, click to zoom. `plan/` is a per-day **plan & checklist** built for
two-person backpacking. Serve from this folder:

```bash
python3 -m http.server 8001   # then open http://localhost:8001/
```

(Open `index.html` via `file://` won't work — the pages `fetch()` local JSON.)

## Layout

```
june-co-camping/
├── index.html            # The site — Calendar + hike map
├── plan/index.html       # Plan & checklist (backpacking: gear, camps, hikes)
├── trip-plan/
│   ├── schedule.json     # Day-by-day data (drives the calendar)
│   ├── itinerary.md      # Canonical schedule (from the Apple Note)
│   ├── hikes.json        # Source: per-day hike waypoints
│   ├── build_hike.py     # Routes the hike (BRouter) -> route_segments.geojson
│   └── route_segments.geojson  # Generated: per-day hike lines + markers
├── assets/               # Working materials (palettes / exports / reference)
└── .claude/              # Project context for Claude
```

## Notes

- **Dates:** Sun 6/7 – Sun 6/14, 2026.
- The hike geometry follows real OSM trail data via the public BRouter API; the
  upper-basin lake/camp positions are approximate — verify on AllTrails/CalTopo
  before relying on it for navigation. Re-run `python3 trip-plan/build_hike.py`
  after editing `hikes.json`.
