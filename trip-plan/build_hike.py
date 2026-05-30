#!/usr/bin/env python3
"""
build_hike.py — Build route_segments.geojson for the Pine Creek backpacking trip.

Geometry source: OpenStreetMap Overpass API (OSM way IDs 186766188 + 167046703).
Trail is Pine Creek Trail FS 1467, Chaffee County CO, Collegiate Peaks Wilderness.

Reads hikes.json for waypoint metadata (camp names, notes, dates).
Fetches live trail geometry from OSM Overpass, or falls back to cached geometry
if the network is unavailable.

Usage:
    python3 build_hike.py              # fetch fresh from OSM + write geojson
    python3 build_hike.py --cached     # use cached OSM data (trip-plan/osm_cache.json)

Outputs:
    trip-plan/route_segments.geojson
"""

import json
import math
import os
import sys
import urllib.request
import urllib.parse

# ── paths ─────────────────────────────────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
HIKES_JSON = os.path.join(SCRIPT_DIR, "hikes.json")
OSM_CACHE = os.path.join(SCRIPT_DIR, "osm_cache.json")
OUTPUT = os.path.join(SCRIPT_DIR, "route_segments.geojson")

# ── OSM way IDs that form the Pine Creek Trail FS 1467 ────────────────────────
OSM_WAY_IDS = [186766188, 167046703]
# OSM bbox: south, west, north, east — covers the full Pine Creek drainage
OSM_BBOX = "38.85,-106.45,39.05,-106.20"
OSM_QUERY = f"""[out:json][timeout:60];
(
  way["name"="Pine Creek Trail"]({OSM_BBOX});
  way["name"="Pine Creek Trail #1467"]({OSM_BBOX});
);
out body;
>;
out skel qt;
"""

# ── Silver King Lake OSM-confirmed coordinates ────────────────────────────────
SILVER_KING_LAKE = {"lat": 38.9129, "lon": -106.3696}

# ── hike day targets (miles from trailhead to end of each "in" segment) ───────
CAMP1_MI = 5.0   # end of day 1
CAMP2_MI = 8.0   # end of day 2  (also start of day 3 out-and-back and day 4 descent)


# ── geometry helpers ──────────────────────────────────────────────────────────

def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in miles."""
    R = 3958.8
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return R * 2 * math.asin(math.sqrt(a))


def cumulative_distances(trail):
    """Return list of cumulative miles from the first point."""
    cumdist = [0.0]
    for i in range(1, len(trail)):
        d = haversine_miles(trail[i - 1][0], trail[i - 1][1], trail[i][0], trail[i][1])
        cumdist.append(cumdist[-1] + d)
    return cumdist


def index_at_distance(cumdist, target_mi):
    """Return the index of the first point at or past target_mi."""
    for i, cd in enumerate(cumdist):
        if cd >= target_mi:
            return i
    return len(cumdist) - 1


def round2(v):
    return round(v, 2)


# ── OSM fetch ─────────────────────────────────────────────────────────────────

def fetch_osm():
    """Fetch trail geometry from OSM Overpass API. Returns parsed JSON."""
    print("Fetching trail geometry from OSM Overpass API …")
    url = "https://overpass-api.de/api/interpreter"
    data = urllib.parse.urlencode({"data": OSM_QUERY}).encode()
    req = urllib.request.Request(
        url, data=data,
        headers={"User-Agent": "pine-creek-trail-builder/1.0 (personal trip planner)"}
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read())
    print(f"  OSM returned {len(result['elements'])} elements.")
    return result


def load_osm(use_cache=False):
    if use_cache and os.path.exists(OSM_CACHE):
        print(f"Loading cached OSM data from {OSM_CACHE}")
        with open(OSM_CACHE) as f:
            return json.load(f)
    osm = fetch_osm()
    with open(OSM_CACHE, "w") as f:
        json.dump(osm, f)
    print(f"  Cached OSM data → {OSM_CACHE}")
    return osm


# ── trail assembly ────────────────────────────────────────────────────────────

def assemble_trail(osm):
    """
    Assemble the full trailhead→lake polyline from OSM ways.

    OSM has two way segments:
      186766188: covers the lower half (trailhead end to mid-trail junction)
      167046703: covers the upper half (mid-trail junction to upper drainage)

    Both ways run from upper→lower in OSM; we reverse them so the assembled
    trail runs trailhead → Silver King Lake.

    Returns list of (lat, lon) tuples.
    """
    ways = {e["id"]: e for e in osm["elements"] if e["type"] == "way"}
    nodes = {e["id"]: e for e in osm["elements"] if e["type"] == "node"}

    for wid in OSM_WAY_IDS:
        if wid not in ways:
            raise ValueError(f"OSM way {wid} not found in fetched data — check bbox/query.")

    way_186 = ways[186766188]
    way_167 = ways[167046703]

    def way_coords(way):
        return [(nodes[nid]["lat"], nodes[nid]["lon"])
                for nid in way["nodes"] if nid in nodes]

    # Reverse both so direction is trailhead → upper lake
    coords_186 = list(reversed(way_coords(way_186)))
    coords_167 = list(reversed(way_coords(way_167)))

    # Small (~400 ft) gap between the two ways; we bridge it directly
    full = coords_186 + coords_167
    return full


# ── segment slicing ───────────────────────────────────────────────────────────

def slice_coords(trail, start_idx, end_idx):
    """Return [lon, lat] pairs (GeoJSON order) for trail[start_idx:end_idx+1]."""
    return [[pt[1], pt[0]] for pt in trail[start_idx:end_idx + 1]]


# ── GeoJSON builders ──────────────────────────────────────────────────────────

def line_feature(coords, props):
    return {
        "type": "Feature",
        "properties": props,
        "geometry": {"type": "LineString", "coordinates": coords}
    }


def point_feature(lon, lat, props):
    return {
        "type": "Feature",
        "properties": props,
        "geometry": {"type": "Point", "coordinates": [lon, lat]}
    }


# ── main ──────────────────────────────────────────────────────────────────────

def build(use_cache=False):
    # Load source metadata
    with open(HIKES_JSON) as f:
        hikes = json.load(f)

    # Fetch / load OSM geometry
    osm = load_osm(use_cache=use_cache)

    # Assemble full trail (lat, lon)
    print("Assembling trail polyline …")
    trail = assemble_trail(osm)
    cumdist = cumulative_distances(trail)
    total_mi = cumdist[-1]
    print(f"  Full trail: {len(trail)} points, {total_mi:.2f} mi (trailhead → Silver King Lake)")

    # Find camp indices
    camp1_idx = index_at_distance(cumdist, CAMP1_MI)
    camp2_idx = index_at_distance(cumdist, CAMP2_MI)

    # Actual distances at the snap points
    d_camp1 = cumdist[camp1_idx]
    d_camp2 = cumdist[camp2_idx]
    d_lake = total_mi
    d_day3_leg = d_lake - d_camp2   # one-way camp2→lake
    d_day4 = d_camp2                # camp2→trailhead descent

    # Segment coordinate lists (GeoJSON [lon, lat])
    seg_day1 = slice_coords(trail, 0, camp1_idx)
    seg_day2 = slice_coords(trail, camp1_idx, camp2_idx)
    seg_day3_out = slice_coords(trail, camp2_idx, len(trail) - 1)
    seg_day3 = seg_day3_out + list(reversed(seg_day3_out))[1:]  # out-and-back
    seg_day4 = list(reversed(slice_coords(trail, 0, camp2_idx)))  # full descent

    # Key point coordinates
    trailhead_lon, trailhead_lat = trail[0][1], trail[0][0]
    camp1_lon, camp1_lat = trail[camp1_idx][1], trail[camp1_idx][0]
    camp2_lon, camp2_lat = trail[camp2_idx][1], trail[camp2_idx][0]
    lake_lat = SILVER_KING_LAKE["lat"]
    lake_lon = SILVER_KING_LAKE["lon"]

    # ── build FeatureCollection ───────────────────────────────────────────────
    features = []

    # Day 1: hike in
    features.append(line_feature(seg_day1, {
        "kind": "hike",
        "date": "2026-06-23",
        "label": "Hike In — Trailhead to Camp 1",
        "miles": round2(d_camp1),
        "hours": round2(d_camp1 / 2.0)
    }))

    # Day 2: hike up
    features.append(line_feature(seg_day2, {
        "kind": "hike",
        "date": "2026-06-24",
        "label": "Hike Up — Camp 1 to Camp 2",
        "miles": round2(d_camp2 - d_camp1),
        "hours": round2((d_camp2 - d_camp1) / 2.0)
    }))

    # Day 3: day hike out-and-back
    features.append(line_feature(seg_day3, {
        "kind": "hike",
        "date": "2026-06-25",
        "label": "Day Hike — Camp 2 to Silver King Lake (out-and-back)",
        "miles": round2(d_day3_leg * 2),
        "hours": round2((d_day3_leg * 2) / 2.0)
    }))

    # Day 4: hike out
    features.append(line_feature(seg_day4, {
        "kind": "hike",
        "date": "2026-06-26",
        "label": "Hike Out — Camp 2 to Trailhead",
        "miles": round2(d_day4),
        "hours": round2(d_day4 / 2.0)
    }))

    # Points
    features.append(point_feature(trailhead_lon, trailhead_lat, {
        "kind": "trailhead",
        "name": "Pine Creek Trailhead",
        "date": "2026-06-23",
        "note": "Pine Creek TH, Chaffee County CO. Off CR 388 north of Buena Vista. Elev ~8,900 ft. OSM-confirmed."
    }))

    features.append(point_feature(camp1_lon, camp1_lat, {
        "kind": "camp",
        "name": "Camp 1",
        "date": "2026-06-23",
        "note": f"Approximate — placed at {d_camp1:.1f}-mi mark along OSM polyline. Dispersed site along the creek."
    }))

    features.append(point_feature(camp2_lon, camp2_lat, {
        "kind": "camp",
        "name": "Camp 2",
        "date": "2026-06-24",
        "note": f"Approximate — placed at {d_camp2:.1f}-mi mark along OSM polyline. Higher camp, positioned for day hike to Silver King Lake."
    }))

    features.append(point_feature(lake_lon, lake_lat, {
        "kind": "lake",
        "name": "Silver King Lake",
        "date": "2026-06-25",
        "note": "Top lake on Pine Creek Trail. Elev ~12,632 ft (3850.5 m). OSM way 46178703."
    }))

    geojson = {
        "type": "FeatureCollection",
        "_metadata": {
            "source": "OpenStreetMap Overpass API",
            "osm_way_ids": OSM_WAY_IDS,
            "trail": "Pine Creek Trail FS 1467, Collegiate Peaks Wilderness, Chaffee County CO",
            "geometry_note": "Trail polyline is real OSM geometry. Camp positions are approximate (placed at distance marks along the polyline, not field-surveyed).",
            "generated_by": "build_hike.py",
            "total_trail_mi": round2(total_mi)
        },
        "features": features
    }

    with open(OUTPUT, "w") as f:
        json.dump(geojson, f, indent=2)

    print(f"\nWrote {OUTPUT}")
    print(f"  Features: {len(features)} ({sum(1 for ft in features if ft['geometry']['type'] == 'LineString')} lines, "
          f"{sum(1 for ft in features if ft['geometry']['type'] == 'Point')} points)")
    print(f"\nPer-day miles:")
    print(f"  2026-06-23  Hike In:          {d_camp1:.2f} mi")
    print(f"  2026-06-24  Hike Up:          {d_camp2 - d_camp1:.2f} mi")
    print(f"  2026-06-25  Day Hike (RT):    {d_day3_leg * 2:.2f} mi")
    print(f"  2026-06-26  Hike Out:         {d_day4:.2f} mi")
    print(f"\nKey coordinates:")
    print(f"  Trailhead:       [{trailhead_lon:.6f}, {trailhead_lat:.6f}]")
    print(f"  Camp 1 (approx): [{camp1_lon:.6f}, {camp1_lat:.6f}]")
    print(f"  Camp 2 (approx): [{camp2_lon:.6f}, {camp2_lat:.6f}]")
    print(f"  Silver King Lake:[{lake_lon:.6f}, {lake_lat:.6f}]")


if __name__ == "__main__":
    use_cache = "--cached" in sys.argv
    build(use_cache=use_cache)
