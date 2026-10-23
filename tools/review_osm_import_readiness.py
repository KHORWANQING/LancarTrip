#!/usr/bin/env python3
"""Audit the existing OSM match batch without touching the application DB."""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import osmium

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.match_osm_reference_data import (
    DEFAULT_PBF,
    EXCEPTIONS_CSV,
    MATCH_CSV,
    VERIFIED_JSON,
    _destination_evidence,
    _kind,
    _norm,
    _tag_text,
)

READINESS_CSV = ROOT / "data/review_batches/osm_import_readiness.csv"
READY_JSON = ROOT / "data/import_batches/osm_ready_to_import.json"


def _distance_km(a, b):
    if not a or not b:
        return 0.0
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    x = math.sin((lat2 - lat1) / 2) ** 2
    y = math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371.0088 * 2 * math.asin(math.sqrt(x + y))


def _extract_objects(pbf, rows):
    wanted = {(r["osm_type"], int(r["osm_id"])) for r in rows}
    ids = {int(r["osm_id"]) for r in rows}
    found = {}
    processor = osmium.FileProcessor(str(pbf)).with_locations().with_filter(osmium.filter.IdFilter(ids))
    for obj in processor:
        key = (obj.__class__.__name__.lower(), int(obj.id))
        if key not in wanted:
            continue
        tags = {str(k): str(v) for k, v in obj.tags}
        coords = []
        if key[0] == "node" and obj.location.valid():
            coords = [(obj.location.lat, obj.location.lon)]
        elif key[0] == "way":
            coords = [(n.lat, n.lon) for n in obj.nodes if n.location.valid()]
        if coords:
            lats = [x[0] for x in coords]
            lons = [x[1] for x in coords]
            representative = (sum(lats) / len(lats), sum(lons) / len(lons))
            extent = _distance_km((min(lats), min(lons)), (max(lats), max(lons)))
        else:
            representative, extent = None, None
        found[key] = {
            "name": tags.get("name", ""),
            "name_en": tags.get("name:en", ""),
            "name_ms": tags.get("name:ms", ""),
            "tags": tags,
            "tag_text": _tag_text(tags),
            "representative": representative,
            "extent_km": extent,
        }
    return found


def _classify(row, obj, duplicate_refs):
    if obj is None or not obj.get("representative"):
        return "reject", "OSM object or usable geometry was not found"
    expected_name = _norm(row["place_name"])
    osm_names = {_norm(obj["name"]), _norm(obj["name_en"]), _norm(obj["name_ms"])} - {""}
    if expected_name not in osm_names:
        return "reject", "OSM name does not exactly match the TourismPlace name"

    category_food = _norm(row["category"]) == "food"
    actual_kind = _kind(obj["tags"])
    if category_food and actual_kind != "restaurant":
        return "reject", "TourismPlace is food but OSM object is not a restaurant/food amenity"
    if not category_food and actual_kind == "restaurant":
        return "reject", "TourismPlace is an attraction but OSM object is a restaurant/food amenity"
    if not _destination_evidence(row["destination"], obj):
        return "manual_review", "Destination/state evidence is not explicit in the OSM tags"
    if _norm(row["destination"]) == "ipoh" and "batu gajah" in _norm(row["existing_address"]):
        return "manual_review", "The record is grouped under Ipoh but the stated address is Batu Gajah; confirm destination grouping before routing"
    if duplicate_refs:
        return "manual_review", "The same OSM object is linked to multiple TourismPlace records"

    if row["osm_type"] == "way":
        if category_food:
            return "manual_review", "Restaurant Way uses a representative geometry point; entrance/branch needs confirmation"
        if obj["extent_km"] is None or obj["extent_km"] > 0.5:
            return "manual_review", "Large or area-like Way; coordinate is a representative point, not a confirmed visitor entrance"
        if any(word in _norm(row["place_name"]) for word in ("street", "beach", "pantai", "park", "taman", "forest", "waterfall", "marine", "garden", "lagoon", "lake", "pulau", "island")):
            return "manual_review", "Public-space/area feature; representative point should not be treated as an entrance"

    if category_food:
        addr = _norm(obj["tag_text"])
        existing = _norm(row["existing_address"])
        if not addr or not any(token in addr for token in _norm(row["destination"]).split()):
            return "manual_review", "Restaurant branch/address evidence is limited"
        if existing and len(existing.split()) > 2 and not any(token in addr for token in existing.split() if len(token) >= 4):
            return "manual_review", "Restaurant address does not provide enough branch evidence"
    return "ready_to_import", "Exact OSM name, compatible type, destination evidence and point suitable for map use"


def run(pbf=DEFAULT_PBF, matches_csv=MATCH_CSV):
    rows = list(csv.DictReader(Path(matches_csv).open(encoding="utf-8")))
    objects = _extract_objects(pbf, rows)
    refs = Counter((r["osm_type"], int(r["osm_id"])) for r in rows)
    output = []
    ready = []
    for row in rows:
        key = (row["osm_type"], int(row["osm_id"]))
        obj = objects.get(key)
        status, notes = _classify(row, obj, refs[key] > 1)
        representative = obj.get("representative") if obj else None
        output.append({
            **row,
            "osm_name": obj.get("name", "") if obj else "",
            "osm_tag_text": obj.get("tag_text", "") if obj else "",
            "geometry_extent_km": f"{obj['extent_km']:.4f}" if obj and obj.get("extent_km") is not None else "",
            "readiness_status": status,
            "readiness_notes": notes,
            "proposed_action": "include_in_ready_batch" if status == "ready_to_import" else "manual_review_or_reject",
        })
        if status == "ready_to_import":
            ready.append({
                "operation": "UPDATE_EXISTING_PLACE", "place_id": row["place_id"],
                "place_name": row["place_name"], "destination": row["destination"],
                "address": row["existing_address"], "latitude": row["proposed_latitude"],
                "longitude": row["proposed_longitude"], "verification_status": "verified",
                "source_url": row["source_url"],
            })
    READINESS_CSV.parent.mkdir(parents=True, exist_ok=True)
    fields = list(output[0].keys()) if output else []
    with READINESS_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(output)
    READY_JSON.parent.mkdir(parents=True, exist_ok=True)
    READY_JSON.write_text(json.dumps(ready, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "input": str(matches_csv), "readiness_csv": str(READINESS_CSV),
        "ready_json": str(READY_JSON), "counts": dict(Counter(r["readiness_status"] for r in output)),
        "by_destination": {d: dict(Counter(r["readiness_status"] for r in output if r["destination"] == d)) for d in sorted({r["destination"] for r in output})},
        "missing_osm_objects": sum(1 for r in rows if (r["osm_type"], int(r["osm_id"])) not in objects),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pbf", default=str(DEFAULT_PBF))
    parser.add_argument("--matches", default=str(MATCH_CSV))
    args = parser.parse_args()
    print(json.dumps(run(args.pbf, args.matches), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
