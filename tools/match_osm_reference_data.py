#!/usr/bin/env python3
"""Stream an OSM PBF and prepare conservative TourismPlace coordinate reviews.

This tool is intentionally read-only with respect to the application database.
It writes review artifacts only.  It does not call Nominatim and never creates
or updates application records.
"""

from __future__ import annotations

import argparse
import csv
import difflib
import json
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import osmium


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PBF = ROOT / "data/external/malaysia-singapore-brunei-261016.osm.pbf"
DEFAULT_DB = ROOT / "database/travel.db"
MATCH_CSV = ROOT / "data/review_batches/osm_national_matches.csv"
EXCEPTIONS_CSV = ROOT / "data/review_batches/osm_national_exceptions.csv"
VERIFIED_JSON = ROOT / "data/import_batches/osm_national_verified.json"

MALAYSIA_BOUNDS = (0.8, 7.5, 99.0, 120.0)
SINGAPORE_BOUNDS = (1.10, 1.50, 103.55, 104.10)
BRUNEI_BOUNDS = (4.00, 5.10, 114.00, 115.50)

RELEVANT_TAGS = {"tourism", "historic", "leisure", "natural", "amenity"}
TOURISM_VALUES = {
    "attraction", "museum", "gallery", "zoo", "theme_park", "viewpoint",
    "picnic_site", "information", "aquarium", "artwork", "camp_site",
    "resort", "hotel", "hostel", "guest_house", "wilderness_hut",
}
FOOD_AMENITIES = {"restaurant", "cafe", "fast_food", "food_court", "ice_cream"}
WORD_RE = re.compile(r"[^\w]+", re.UNICODE)


def _norm(value: str | None) -> str:
    value = unicodedata.normalize("NFKC", value or "").casefold()
    return " ".join(WORD_RE.sub(" ", value).split())


def _tokens(value: str | None) -> set[str]:
    return set(_norm(value).split())


def _inside(lat: float, lon: float, bounds) -> bool:
    return bounds[0] <= lat <= bounds[1] and bounds[2] <= lon <= bounds[3]


def _in_malaysia(lat: float, lon: float) -> bool:
    return _inside(lat, lon, MALAYSIA_BOUNDS) and not _inside(lat, lon, SINGAPORE_BOUNDS) and not _inside(lat, lon, BRUNEI_BOUNDS)


def _is_relevant(tags) -> bool:
    tourism = tags.get("tourism")
    amenity = tags.get("amenity")
    return (
        tourism in TOURISM_VALUES
        or amenity in FOOD_AMENITIES
        or any(tags.get(key) for key in ("historic", "leisure", "natural"))
    )


def _tag_text(tags) -> str:
    fields = [
        tags.get("name"), tags.get("name:en"), tags.get("name:ms"),
        tags.get("addr:street"), tags.get("addr:city"), tags.get("addr:state"),
        tags.get("addr:postcode"), tags.get("is_in:city"), tags.get("is_in:state"),
    ]
    return " ".join(str(v) for v in fields if v)


def _kind(tags) -> str:
    if tags.get("amenity") in FOOD_AMENITIES:
        return "restaurant"
    return "attraction"


class MalaysiaPoiHandler(osmium.SimpleHandler):
    """Collect only named relevant objects; geometry is reduced immediately."""

    def __init__(self):
        super().__init__()
        self.items = []
        self.counts = Counter()
        self.outside_or_excluded = Counter()

    def _add(self, obj, lat, lon):
        tags = obj.tags
        self.counts[obj.__class__.__name__.lower()] += 1
        if not _is_relevant(tags) or not tags.get("name"):
            return
        if lat is None or lon is None:
            self.outside_or_excluded["no_coordinate"] += 1
            return
        if not _in_malaysia(float(lat), float(lon)):
            self.outside_or_excluded["outside_malaysia_or_excluded_country"] += 1
            return
        self.items.append({
            "osm_type": obj.__class__.__name__.lower(),
            "osm_id": int(obj.id),
            "name": str(tags.get("name")),
            "name_en": str(tags.get("name:en") or ""),
            "name_ms": str(tags.get("name:ms") or ""),
            "kind": _kind(tags),
            "tag_text": _tag_text(tags),
            "latitude": float(lat),
            "longitude": float(lon),
            "source_url": f"https://www.openstreetmap.org/{obj.__class__.__name__.lower()}/{int(obj.id)}",
        })

    def consume(self, obj):
        """Consume one object from a filtered FileProcessor stream."""
        kind = obj.__class__.__name__.lower()
        if kind == "node":
            self._add(obj, obj.location.lat, obj.location.lon) if obj.location.valid() else self._add(obj, None, None)
        elif kind == "way":
            coords = [(n.lat, n.lon) for n in obj.nodes if n.location.valid()]
            if coords:
                self._add(obj, sum(x[0] for x in coords) / len(coords), sum(x[1] for x in coords) / len(coords))
            else:
                self._add(obj, None, None)
        elif kind == "relation":
            self.counts["relation"] += 1
            self.counts["relation_named_relevant"] += int(bool(obj.tags.get("name") and _is_relevant(obj.tags)))

    def node(self, node):
        if node.location.valid():
            self._add(node, node.location.lat, node.location.lon)
        else:
            self._add(node, None, None)

    def way(self, way):
        coords = [(n.lat, n.lon) for n in way.nodes if n.location.valid()]
        if coords:
            lat = sum(x[0] for x in coords) / len(coords)
            lon = sum(x[1] for x in coords) / len(coords)
            self._add(way, lat, lon)
        else:
            self._add(way, None, None)

    def relation(self, relation):
        # Relation geometry is not materialized by the basic handler.  Keep
        # the relation in the parse count, but do not invent a representative
        # point; such candidates remain unresolved for manual review.
        self.counts["relation_named_relevant"] += int(bool(relation.tags.get("name") and _is_relevant(relation.tags)))


def _load_missing(db_path: Path):
    conn = sqlite3.connect(f"file:{db_path.resolve()}?mode=ro", uri=True)
    try:
        return conn.execute(
            "SELECT id, place_name, destination, category, address, latitude, longitude "
            "FROM tourism_places WHERE status='active' AND (latitude IS NULL OR longitude IS NULL) "
            "ORDER BY destination, id"
        ).fetchall()
    finally:
        conn.close()


def _destination_evidence(destination: str, item: dict) -> bool:
    text = _norm(" ".join([destination, item["tag_text"], item["name"]]))
    d = _norm(destination)
    if d in text:
        return True
    aliases = {
        "pulau pinang": {"penang", "george town", "butterworth"},
        "kuala lumpur": {"kuala lumpur", "kl"},
        "putrajaya": {"putrajaya"},
        "ipoh": {"ipoh", "perak"},
        "langkawi": {"langkawi", "kedah"},
        "cameron highlands": {"cameron", "pahang", "brinchang", "tanah rata"},
        "genting highlands": {"genting", "bentong", "pahang"},
    }
    return any(_norm(alias) in text for alias in aliases.get(d, {d}))


def _candidate_score(place, item):
    name = _norm(place[1])
    variants = [_norm(item["name"]), _norm(item["name_en"]), _norm(item["name_ms"])]
    usable_variants = [v for v in variants if v]
    if not name or not usable_variants:
        return 0.0, False, False, False, 0.0
    similarity = max(difflib.SequenceMatcher(None, name, v).ratio() for v in usable_variants)
    exact = name in variants
    dest = _destination_evidence(place[2], item)
    category_food = _norm(place[3]) == "food"
    kind_ok = item["kind"] == "restaurant" if category_food else item["kind"] != "restaurant"
    score = (2.0 if exact else 0.0) + similarity + (1.0 if dest else 0.0) + (0.4 if kind_ok else -0.8)
    return score, exact, dest, kind_ok, similarity


def _match(place, by_name):
    candidates = []
    place_tokens = {token for token in _norm(place[1]).split() if len(token) >= 4}
    for key in {_norm(place[1]), *place_tokens}:
        for item in by_name.get(key, []):
            if item not in candidates:
                candidates.append(item)
    # Never compare every database record with every OSM POI.  A fuzzy
    # candidate must share at least one meaningful name token; otherwise it
    # is unresolved rather than being guessed from a city-wide search.
    if not candidates:
        return None, "unresolved", "No OSM candidate shares a meaningful name token"
    scored = sorted(((_candidate_score(place, item), item) for item in candidates), reverse=True, key=lambda x: x[0][0])
    if not scored:
        return None, "unresolved", "No named Malaysia OSM candidate"
    (score, exact, dest, kind_ok, similarity), best = scored[0]
    if exact and dest and kind_ok and similarity >= 0.92:
        return best, "verified", "Exact/high-confidence name, destination evidence and compatible OSM type"
    if similarity >= 0.75:
        return best, "needs_verification", "Candidate requires manual name/address/branch confirmation"
    return best, "unresolved", "No sufficiently similar OSM name"


def _write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def run(pbf_path=DEFAULT_PBF, db_path=DEFAULT_DB):
    pbf_path = Path(pbf_path)
    missing = _load_missing(Path(db_path))
    handler = MalaysiaPoiHandler()
    processor = (
        osmium.FileProcessor(str(pbf_path))
        .with_locations()
        .with_filter(osmium.filter.KeyFilter("tourism", "historic", "leisure", "natural", "amenity"))
    )
    for obj in processor:
        handler.consume(obj)

    by_name = defaultdict(list)
    for item in handler.items:
        for key in {_norm(item["name"]), _norm(item["name_en"]), _norm(item["name_ms"])}:
            if key:
                by_name[key].append(item)
    by_name["__all__"] = handler.items

    matches, exceptions, verified = [], [], []
    statuses = Counter()
    for place in missing:
        item, status, notes = _match(place, by_name)
        statuses[status] += 1
        base = {
            "place_id": place[0], "place_name": place[1], "destination": place[2],
            "category": place[3], "existing_address": place[4],
            "old_latitude": place[5], "old_longitude": place[6],
            "proposed_latitude": item["latitude"] if item and status == "verified" else "",
            "proposed_longitude": item["longitude"] if item and status == "verified" else "",
            "source_url": item["source_url"] if item else "",
            "verification_status": status, "verification_notes": notes,
            "osm_type": item["osm_type"] if item else "",
            "osm_id": item["osm_id"] if item else "",
        }
        if status == "verified":
            matches.append(base)
            verified.append({
                "operation": "UPDATE_EXISTING_PLACE", "place_id": str(place[0]),
                "place_name": place[1], "destination": place[2], "address": place[4],
                "latitude": item["latitude"], "longitude": item["longitude"],
                "verification_status": "verified", "source_url": item["source_url"],
            })
        else:
            exceptions.append(base)

    fields = list(matches[0].keys()) if matches else list({
        "place_id": "", "place_name": "", "destination": "", "category": "",
        "existing_address": "", "old_latitude": "", "old_longitude": "",
        "proposed_latitude": "", "proposed_longitude": "", "source_url": "",
        "verification_status": "", "verification_notes": "", "osm_type": "", "osm_id": "",
    }.keys())
    _write_csv(MATCH_CSV, matches, fields)
    _write_csv(EXCEPTIONS_CSV, exceptions, fields)
    VERIFIED_JSON.parent.mkdir(parents=True, exist_ok=True)
    VERIFIED_JSON.write_text(json.dumps(verified, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "pbf": str(pbf_path), "pbf_bytes": pbf_path.stat().st_size,
        "missing_tourism_places": len(missing), "osm_items_malaysia": len(handler.items),
        "osm_object_counts": dict(handler.counts),
        "osm_excluded_or_unusable": dict(handler.outside_or_excluded),
        "statuses": dict(statuses), "verified_json_records": len(verified),
        "matches_csv": str(MATCH_CSV), "exceptions_csv": str(EXCEPTIONS_CSV),
        "verified_json": str(VERIFIED_JSON),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pbf", default=str(DEFAULT_PBF))
    parser.add_argument("--db", default=str(DEFAULT_DB))
    args = parser.parse_args()
    print(json.dumps(run(args.pbf, args.db), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
