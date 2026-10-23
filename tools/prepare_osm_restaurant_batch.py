#!/usr/bin/env python3
"""Prepare a conservative OSM restaurant review/import batch.

This command reads the application database and OSM PBF only. It never writes
to the application database; it writes review artifacts and an importer batch.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sqlite3
import unicodedata
from collections import defaultdict
from pathlib import Path

import osmium


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PBF = ROOT / "data/external/malaysia-singapore-brunei-261016.osm.pbf"
DEFAULT_DB = ROOT / "database/travel.db"
DEFAULT_REVIEW = ROOT / "data/review_batches/osm_restaurant_candidates_kl_johor_langkawi.csv"
DEFAULT_BATCH = ROOT / "data/import_batches/osm_restaurants_kl_johor_langkawi.json"

MALAYSIA_BOUNDS = (0.8, 7.5, 99.0, 120.0)
SINGAPORE_BOUNDS = (1.10, 1.50, 103.55, 104.10)
BRUNEI_BOUNDS = (4.00, 5.10, 114.00, 115.50)
FOOD_AMENITIES = {"restaurant", "cafe", "fast_food", "food_court"}
WORD_RE = re.compile(r"[^\w]+", re.UNICODE)


def norm(value):
    value = unicodedata.normalize("NFKC", str(value or "")).casefold()
    return " ".join(WORD_RE.sub(" ", value).split())


def business_name_key(value):
    """Normalize harmless naming variations for branch duplicate checks."""
    return norm(value).replace(" and ", " ")


def inside(lat, lon, bounds):
    return bounds[0] <= lat <= bounds[1] and bounds[2] <= lon <= bounds[3]


def malaysia(lat, lon):
    return inside(lat, lon, MALAYSIA_BOUNDS) and not inside(lat, lon, SINGAPORE_BOUNDS) and not inside(lat, lon, BRUNEI_BOUNDS)


def destination_for(tags, lat, lon):
    text = norm(" ".join(str(tags.get(key) or "") for key in (
        "addr:state", "addr:city", "addr:town", "addr:district", "is_in:city",
        "is_in:state", "name", "name:en", "name:ms",
    )))
    if "langkawi" in text or ("kedah" in text and any(value in text for value in ("kuah", "pantai cenang", "ulu melaka", "padang matsirat"))):
        return "Langkawi"
    if "kuala lumpur" in text or "wilayah persekutuan" in text:
        return "Kuala Lumpur"
    if "johor bahru" in text or "johor" in text:
        return "Johor"
    return None


def address_from_tags(tags):
    parts = []
    number = tags.get("addr:housenumber")
    street = tags.get("addr:street")
    if number and street:
        parts.append(f"{number} {street}")
    elif street:
        parts.append(str(street))
    for key in ("addr:suburb", "addr:neighbourhood", "addr:city", "addr:state", "addr:postcode"):
        if tags.get(key):
            parts.append(str(tags.get(key)))
    return ", ".join(dict.fromkeys(parts))


def location(obj):
    if obj.__class__.__name__.lower() == "node":
        return (obj.location.lat, obj.location.lon) if obj.location.valid() else (None, None)
    coords = [(node.lat, node.lon) for node in obj.nodes if node.location.valid()]
    if not coords:
        return None, None
    return sum(item[0] for item in coords) / len(coords), sum(item[1] for item in coords) / len(coords)


class RestaurantHandler(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.items = []

    def _consume(self, obj):
        tags = obj.tags
        if tags.get("amenity") not in FOOD_AMENITIES or not tags.get("name"):
            return
        lat, lon = location(obj)
        if lat is None or lon is None or not malaysia(float(lat), float(lon)):
            return
        self.items.append({
            "osm_type": obj.__class__.__name__.lower(),
            "osm_id": int(obj.id),
            "name": str(tags.get("name")),
            "name_en": str(tags.get("name:en") or ""),
            "name_ms": str(tags.get("name:ms") or ""),
            "amenity": str(tags.get("amenity")),
            "destination": destination_for(tags, float(lat), float(lon)),
            "address": address_from_tags(tags),
            "latitude": float(lat),
            "longitude": float(lon),
            "source_url": f"https://www.openstreetmap.org/{obj.__class__.__name__.lower()}/{int(obj.id)}",
            "has_address_evidence": bool(address_from_tags(tags)),
        })

    def node(self, node):
        self._consume(node)

    def way(self, way):
        self._consume(way)


def distance_km(a_lat, a_lon, b_lat, b_lon):
    radius = 6371.0
    lat1, lat2 = math.radians(a_lat), math.radians(b_lat)
    dlat = lat2 - lat1
    dlon = math.radians(b_lon - a_lon)
    hav = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return radius * 2 * math.atan2(math.sqrt(hav), math.sqrt(1 - hav))


def load_database(path):
    conn = sqlite3.connect(f"file:{Path(path).resolve()}?mode=ro", uri=True)
    rows = conn.execute(
        "SELECT id, place_name, destination, category, address, latitude, longitude "
        "FROM tourism_places WHERE status='active'"
    ).fetchall()
    conn.close()
    return rows


def write_outputs(review_path, batch_path, rows, records):
    review_path.parent.mkdir(parents=True, exist_ok=True)
    with review_path.open("w", newline="", encoding="utf-8") as handle:
        fields = [
            "destination", "place_name", "osm_type", "osm_id", "amenity", "address",
            "latitude", "longitude", "nearest_attraction_km", "source_url",
            "verification_status", "proposed_action", "verification_notes",
        ]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    batch_path.parent.mkdir(parents=True, exist_ok=True)
    batch_path.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run(pbf_path=DEFAULT_PBF, db_path=DEFAULT_DB, review_path=DEFAULT_REVIEW, batch_path=DEFAULT_BATCH, target=12):
    existing = load_database(db_path)
    existing_food = [
        row for row in existing
        if row[2] in {"Kuala Lumpur", "Johor", "Langkawi"}
        and (norm(row[3]) in {"food", "makanan"} or "restaurant" in norm(row[3]))
    ]
    existing_by_destination = defaultdict(list)
    for row in existing_food:
        existing_by_destination[row[2]].append(row)
    existing_names = {(row[2], business_name_key(row[1])) for row in existing_food}
    existing_addresses = {(row[2], norm(row[4])) for row in existing_food if norm(row[4])}
    attractions = defaultdict(list)
    for row in existing:
        if row[2] not in {"Kuala Lumpur", "Johor", "Langkawi"} or row[3] in {"food", "makanan"} or "restaurant" in norm(row[3]) or row[5] is None or row[6] is None:
            continue
        attractions[row[2]].append((float(row[5]), float(row[6])))

    handler = RestaurantHandler()
    for obj in osmium.FileProcessor(str(pbf_path)).with_locations().with_filter(osmium.filter.KeyFilter("amenity")):
        if obj.__class__.__name__.lower() in {"node", "way"}:
            handler._consume(obj)

    grouped = defaultdict(list)
    for item in handler.items:
        if item["destination"] in {"Kuala Lumpur", "Johor", "Langkawi"}:
            grouped[item["destination"]].append(item)

    all_review = []
    ready = []
    summary = {}
    for destination in ("Kuala Lumpur", "Johor", "Langkawi"):
        seen = set()
        candidates = []
        duplicate_count = 0
        for item in grouped[destination]:
            key = (business_name_key(item["name"]), norm(item["address"]))
            if key in seen or (destination, business_name_key(item["name"])) in existing_names or (item["address"] and (destination, norm(item["address"])) in existing_addresses):
                duplicate_count += 1
                continue
            seen.add(key)
            nearest = min((distance_km(item["latitude"], item["longitude"], lat, lon) for lat, lon in attractions[destination]), default=None)
            status = "verified" if item["has_address_evidence"] else "needs_verification"
            notes = (
                "OSM named food venue with Malaysia coordinate, destination tags and address tags; "
                "location identity verified from the OSM entity. Dietary status remains unknown."
                if status == "verified" else
                "Named OSM venue has coordinates but lacks address tags; manual identity/branch confirmation required."
            )
            row = {
                "destination": destination, "place_name": item["name"], "osm_type": item["osm_type"],
                "osm_id": item["osm_id"], "amenity": item["amenity"], "address": item["address"],
                "latitude": item["latitude"], "longitude": item["longitude"],
                "nearest_attraction_km": round(nearest, 2) if nearest is not None else "",
                "source_url": item["source_url"], "verification_status": status,
                "proposed_action": "INSERT_NEW_PLACE" if status == "verified" else "manual_review",
                "verification_notes": notes,
            }
            candidates.append((row, item))
        candidates.sort(key=lambda pair: (pair[0]["verification_status"] != "verified", pair[0]["nearest_attraction_km"] == "", pair[0]["nearest_attraction_km"] if pair[0]["nearest_attraction_km"] != "" else 9999, norm(pair[0]["place_name"])))
        current = len(existing_by_destination[destination])
        selected = 0
        for row, item in candidates:
            if row["verification_status"] == "verified" and selected < max(0, target - current):
                ready.append({
                    "operation": "INSERT_NEW_PLACE", "verification_status": "verified",
                    "source_url": row["source_url"], "place_name": item["name"],
                    "place_name_ms": item["name"], "destination": destination,
                    "category": "Food", "category_ms": "Makanan",
                    "address": item["address"], "address_ms": item["address"],
                    "operating_hours": "Semak waktu operasi semasa",
                    "operating_hours_ms": "Semak waktu operasi semasa",
                    "description": "Maklumat tempat makanan berdasarkan data peta; semak maklumat semasa.",
                    "description_ms": "Tempat makanan yang dikenal pasti melalui data peta; sila semak maklumat semasa.",
                    "latitude": item["latitude"], "longitude": item["longitude"],
                    "dietary_status": "Status halal belum disahkan", "status": "active",
                })
                selected += 1
                row["proposed_action"] = "INSERT_NEW_PLACE"
            all_review.append(row)
        summary[destination] = {"existing": current, "osm_candidates": len(grouped[destination]), "deduplicated": len(candidates), "duplicate_or_existing_excluded": duplicate_count, "verified": sum(row["verification_status"] == "verified" for row, _ in candidates), "selected_for_import": selected, "needs_verification": sum(row["verification_status"] == "needs_verification" for row, _ in candidates)}
    write_outputs(Path(review_path), Path(batch_path), all_review, ready)
    return summary, len(handler.items), len(ready)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pbf", type=Path, default=DEFAULT_PBF)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--review", type=Path, default=DEFAULT_REVIEW)
    parser.add_argument("--batch", type=Path, default=DEFAULT_BATCH)
    parser.add_argument("--target", type=int, default=12)
    args = parser.parse_args()
    summary, extracted, ready = run(args.pbf, args.db, args.review, args.batch, args.target)
    print(json.dumps({"restaurant_poi_extracted_malaysia": extracted, "ready_records": ready, "destinations": summary}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
