# June CO Camping Trip — Project Context

Living notes for Claude. Keep factual and current.

## What this is

Planning site for a **backpacking trip with Laura** (the user's wife) up the
**Pine Creek Trail** near Buena Vista, CO — ~10 mi to the top lake, dispersed
camping 4–8 mi in, day hikes to the lake / 14ers (Harvard, Columbia). Built from
the Apple Note "June CO Camping Trip", **Option 2** (3 nights in the tent).

Cloned from the `../sabbatical` disc-golf site design and customized for couples
backpacking. **The map shows the hike only — no driving.**

## Layout

```
index.html       # single page: calendar (Mon-start weeks, trip days only) + a
                 #   Leaflet hike map. Hover a day -> that day's trail lights up;
                 #   click -> zoom. Reads trip-plan/schedule.json + route_segments.geojson.
plan/index.html  # plan & checklist, backpacking-customized. localStorage key
                 #   "june-camping-plan-v1". Sections (phase) > days, collapsible.
                 #   Stats: trail miles, nights out, peaks/lakes bagged (from targets).
trip-plan/       # schedule.json (calendar; days have optional `hike` object) +
                 #   itinerary.md + hikes.json/build_hike.py -> route_segments.geojson
assets/          # palettes/exports/reference for any visual
.claude/         # this file
```

## Data model

- `schedule.json`: {start, end, subtitle, date_note, targets[], phases{key:{label,color}},
  days[{date, phase, title, location, items[], hike?{name,dist,gain,note}}]}.
- `route_segments.geojson`: FeatureCollection. Line features
  {kind:"hike", date, label, miles, hours}; point features
  {kind:"trailhead"|"camp"|"lake"|"peak", name, date, note}. The page filters
  kind==="hike" for trail lines and renders the points as markers.
- Hike geometry comes from the public **BRouter** API (hiking profile) along OSM
  trails, split per day; re-run `trip-plan/build_hike.py` after editing `hikes.json`.

## Status / decisions

- Trip = 8 days, **Sun 6/7 – Sun 6/14, 2026**; 4 hike days (6/9 in, 6/10 up,
  6/11 lake day-hike out-and-back, 6/12 out), ~22.8 trail miles, 3 nights camping.
- Hike geometry: real OSM/BRouter trails; trailhead solid, upper lake/camp coords
  approximate (note didn't pin them) — flagged in README + build output.
- Now on GitHub: **taylorandrews/june-co-camping** (public). Phone-viewable stopgap
  via githack (raw.githack.com/taylorandrews/june-co-camping/main/index.html). A
  Pages deploy workflow lives on `main` (`.github/workflows/pages.yml`) but Pages
  must be toggled on **once** by an admin in-browser — the Actions token can't
  bootstrap it (fails "Resource not accessible by integration").

## TODO — before the trip (mobile + OFFLINE ready)

Goal: usable on a phone with **no cell signal** (Pine Creek has none on-trail).
This is the gap to close before 6/2026; right now the page needs a connection.

- **Finish hosting / mobile.** Enable GitHub Pages (Settings → Pages → Source).
  iPhone mobile Safari hides that toggle and "Request Desktop Site" was blocked,
  so do it from a desktop browser. Target URL:
  https://taylorandrews.github.io/june-co-camping/ (+ `/plan/`). Once chosen,
  reconcile the workflow: keep it for "GitHub Actions" source, or delete it +
  add `.nojekyll` for "Deploy from a branch". Add an apple-touch-icon + web
  manifest so "Add to Home Screen" launches it full-screen like an app.
- **Make it OFFLINE-ready (critical):**
  - Add a service worker that pre-caches index.html, plan/, schedule.json,
    route_segments.geojson, the Leaflet assets, and map tiles for the Pine Creek
    bounding box + zoom range. Today the base tiles (CARTO) + Leaflet load from
    CDNs and need a signal.
  - Vendor Leaflet locally (drop the unpkg CDN) so the map code works offline.
  - Snapshot/bundle the area's map tiles (live tile fetch won't work in the
    field). Route geometry is already baked into route_segments.geojson, so the
    trail lines render offline once the page + geojson are cached.
  - Checklist already persists to localStorage — fine offline.
  - Field fallback regardless: screenshot the map + checklist before losing signal.

## Built via subagents

Three parallel subagents: (1) hike geometry + build script, (2) main calendar+map
page, (3) couples-camping checklist page — against a pinned schedule/geojson schema.
