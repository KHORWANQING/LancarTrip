#!/usr/bin/env python3
"""Safe, repeatable importer for reviewed tourism reference data.

The importer is deliberately conservative: dry-run is the default, only
records marked ``verified`` are eligible, and ``--apply`` is required before
the SQLite transaction can start.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "database" / "travel.db"
CHINESE_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
PLACE_COLUMNS = {
    "place_name", "place_name_ms", "destination", "category", "category_ms",
    "address", "address_ms", "latitude", "longitude", "dietary_status",
    "operating_hours", "operating_hours_ms", "description", "description_ms",
    "estimated_visit_duration", "entrance_fee", "entrance_fee_ms", "contact_info",
    "price_range", "status",
}
ACCOMMODATION_COLUMNS = {
    "name", "name_ms", "destination", "address", "address_ms",
    "estimated_nightly_price", "status",
}
REQUIRED_COMMON = {"operation", "verification_status", "source_url"}


class ImportValidationError(ValueError):
    pass


def _text(value):
    return "" if value is None else str(value).strip()


def _key(value):
    return " ".join(_text(value).casefold().split())


def _number(value, field):
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ImportValidationError(f"{field} must be numeric") from exc


def _check_url(value):
    parsed = urlparse(_text(value))
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ImportValidationError("source_url must be an absolute http(s) URL")


def _check_language(record):
    for field, value in record.items():
        if isinstance(value, str) and CHINESE_RE.search(value):
            raise ImportValidationError(f"Chinese text is not allowed in {field}")


def _check_verified(record):
    if _text(record.get("verification_status")).lower() != "verified":
        raise ImportValidationError("only verification_status=verified can be imported")
    _check_url(record.get("source_url"))
    if _text(record.get("needs_manual_review")).lower() in {"1", "true", "yes"}:
        raise ImportValidationError("record requires manual review")


def _check_coordinate(record):
    latitude = _number(record.get("latitude"), "latitude")
    longitude = _number(record.get("longitude"), "longitude")
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ImportValidationError("coordinate is outside the global range")
    # Malaysia mainland, Sabah, Sarawak and federal territories.
    if not 0.8 <= latitude <= 7.5 or not 99.0 <= longitude <= 120.0:
        raise ImportValidationError("coordinate is outside the supported Malaysia range")
    return latitude, longitude


def _optional_place_coordinate(record):
    """New venues may have no coordinates; partial/invalid pairs remain errors."""
    latitude = _text(record.get("latitude"))
    longitude = _text(record.get("longitude"))
    if not latitude and not longitude:
        return None, None
    if not latitude or not longitude:
        raise ImportValidationError("latitude and longitude must both be supplied or both omitted")
    return _check_coordinate(record)


def load_records(path):
    path = Path(path)
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = data.get("records", data.get("items"))
        if not isinstance(data, list):
            raise ImportValidationError("JSON must contain a list or records/items list")
        return [{str(k): v for k, v in item.items()} for item in data]
    if path.suffix.lower() == ".csv":
        with path.open(newline="", encoding="utf-8-sig") as handle:
            return list(csv.DictReader(handle))
    raise ImportValidationError("input must be JSON or CSV")


def _tables(conn):
    return {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _table_columns(conn, table):
    """Return columns currently available in a table.

    Import batches may be reused against a database created before optional
    tourism-place fields were added.  Building INSERT statements from the
    live schema keeps those databases importable without dropping data.
    """
    return {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}


def _destination_values(conn):
    return {
        row[0] for row in conn.execute(
            "SELECT DISTINCT destination FROM tourism_places WHERE destination IS NOT NULL"
        )
    }


def _existing_rows(conn, table, name_column):
    return conn.execute(
        f"SELECT id, {name_column}, destination, address, latitude, longitude FROM {table}"
    ).fetchall()


def _validate_base(record, destinations):
    missing = [field for field in REQUIRED_COMMON if not _text(record.get(field))]
    if missing:
        raise ImportValidationError("missing required fields: " + ", ".join(sorted(missing)))
    _check_verified(record)
    _check_language(record)
    destination = _text(record.get("destination"))
    if destination not in destinations:
        raise ImportValidationError(f"destination is not an existing standard value: {destination}")


def _plan_update(conn, record, destinations):
    _validate_base(record, destinations)
    _check_coordinate(record)
    place_id = _text(record.get("place_id"))
    if not place_id.isdigit():
        raise ImportValidationError("place_id must be an integer")
    row = conn.execute(
        "SELECT id, place_name, destination, address, latitude, longitude "
        "FROM tourism_places WHERE id=?", (int(place_id),)
    ).fetchone()
    if row is None:
        raise ImportValidationError(f"place_id does not exist: {place_id}")
    if _key(row[1]) != _key(record.get("place_name")):
        raise ImportValidationError("place_name does not match place_id")
    if row[2] != _text(record.get("destination")):
        raise ImportValidationError("destination does not match place_id")
    candidate_address = _key(record.get("address") or record.get("existing_address"))
    if candidate_address and candidate_address != _key(row[3]):
        raise ImportValidationError("address does not match the existing place")
    latitude, longitude = _check_coordinate(record)
    if row[4] is not None or row[5] is not None:
        if row[4] == latitude and row[5] == longitude:
            return {"kind": "skip", "reason": "coordinate already matches", "id": row[0]}
        return {"kind": "conflict", "reason": "reliable coordinate already exists", "id": row[0]}
    return {
        "kind": "update", "id": row[0], "latitude": latitude, "longitude": longitude,
        "old_latitude": row[4], "old_longitude": row[5],
    }


def _place_duplicate(conn, record):
    name = _key(record.get("place_name"))
    address = _key(record.get("address"))
    rows = conn.execute(
        "SELECT id, place_name, address FROM tourism_places WHERE destination=?",
        (_text(record.get("destination")),),
    ).fetchall()
    for row in rows:
        if _key(row[1]) == name or (address and _key(row[2]) == address):
            return row[0]
    return None


def _plan_insert_place(conn, record, destinations):
    _validate_base(record, destinations)
    required = {
        "place_name", "place_name_ms", "category", "category_ms", "address", "address_ms",
        "operating_hours", "operating_hours_ms", "description", "description_ms",
    }
    missing = [field for field in required if not _text(record.get(field))]
    if missing:
        raise ImportValidationError("missing place fields: " + ", ".join(sorted(missing)))
    categories = {
        row[0] for row in conn.execute(
            "SELECT DISTINCT category FROM tourism_places WHERE category IS NOT NULL"
        )
    }
    if _text(record.get("category")) not in categories:
        raise ImportValidationError("category is not an existing standard value")
    latitude, longitude = _optional_place_coordinate(record)
    duplicate = _place_duplicate(conn, record)
    if duplicate is not None:
        return {"kind": "skip", "reason": "duplicate place", "id": duplicate}
    return {"kind": "insert_place", "latitude": latitude, "longitude": longitude}


def _accommodation_duplicate(conn, record):
    name = _key(record.get("name"))
    address = _key(record.get("address"))
    rows = conn.execute("SELECT id, name, address FROM accommodations WHERE destination=?", (_text(record.get("destination")),)).fetchall()
    for row in rows:
        if _key(row[1]) == name or (address and _key(row[2]) == address):
            return row[0]
    return None


def _plan_insert_accommodation(conn, record, destinations):
    _validate_base(record, destinations)
    required = {"name", "name_ms", "address", "address_ms", "estimated_nightly_price"}
    missing = [field for field in required if not _text(record.get(field))]
    if missing:
        raise ImportValidationError("missing accommodation fields: " + ", ".join(sorted(missing)))
    try:
        price = int(record["estimated_nightly_price"])
    except (TypeError, ValueError) as exc:
        raise ImportValidationError("estimated_nightly_price must be an integer") from exc
    if price < 0:
        raise ImportValidationError("estimated_nightly_price cannot be negative")
    duplicate = _accommodation_duplicate(conn, record)
    if duplicate is not None:
        return {"kind": "skip", "reason": "duplicate accommodation", "id": duplicate}
    return {"kind": "insert_accommodation", "price": price}


def build_plan(conn, records):
    tables = _tables(conn)
    required_tables = {"tourism_places", "accommodations", "restaurant_dietary_evidence"}
    missing_tables = required_tables - tables
    if missing_tables:
        raise ImportValidationError("database is missing required tables: " + ", ".join(sorted(missing_tables)))
    destinations = _destination_values(conn)
    plans = []
    errors = []
    planned_place_keys = set()
    planned_accommodation_keys = set()
    for index, record in enumerate(records, start=1):
        try:
            operation = _text(record.get("operation")).upper()
            if operation == "UPDATE_EXISTING_PLACE":
                plan = _plan_update(conn, record, destinations)
            elif operation == "INSERT_NEW_PLACE":
                plan = _plan_insert_place(conn, record, destinations)
                if plan["kind"] == "insert_place":
                    key = (_key(record.get("place_name")), _key(record.get("address")))
                    if key in planned_place_keys or any(
                        key[0] == old[0] or (key[1] and key[1] == old[1])
                        for old in planned_place_keys
                    ):
                        raise ImportValidationError("duplicate place within the input batch")
                    planned_place_keys.add(key)
            elif operation == "INSERT_NEW_ACCOMMODATION":
                plan = _plan_insert_accommodation(conn, record, destinations)
                if plan["kind"] == "insert_accommodation":
                    key = (_key(record.get("name")), _key(record.get("address")))
                    if key in planned_accommodation_keys or any(
                        key[0] == old[0] or (key[1] and key[1] == old[1])
                        for old in planned_accommodation_keys
                    ):
                        raise ImportValidationError("duplicate accommodation within the input batch")
                    planned_accommodation_keys.add(key)
            else:
                raise ImportValidationError(f"unsupported operation: {operation}")
            plans.append((record, plan))
        except ImportValidationError as exc:
            errors.append({"row": index, "error": str(exc), "record": record})
    return plans, errors


def _place_insert_values(record, latitude, longitude):
    return {
        "place_name": _text(record["place_name"]), "place_name_ms": _text(record["place_name_ms"]),
        "destination": _text(record["destination"]), "category": _text(record["category"]),
        "category_ms": _text(record["category_ms"]), "address": _text(record["address"]),
        "address_ms": _text(record["address_ms"]), "latitude": latitude, "longitude": longitude,
        "dietary_status": _text(record.get("dietary_status")) or None,
        "operating_hours": _text(record["operating_hours"]),
        "operating_hours_ms": _text(record["operating_hours_ms"]),
        "description": _text(record["description"]), "description_ms": _text(record["description_ms"]),
        "estimated_visit_duration": _text(record.get("estimated_visit_duration")) or None,
        "entrance_fee": _text(record.get("entrance_fee")) or None,
        "entrance_fee_ms": _text(record.get("entrance_fee_ms")) or None,
        "price_range": _text(record.get("price_range")) or None,
        "contact_info": _text(record.get("contact_info")) or None, "status": "active",
    }


def apply_plan(conn, plans):
    place_columns = _table_columns(conn, "tourism_places")
    accommodation_columns = _table_columns(conn, "accommodations")
    for record, plan in plans:
        if plan["kind"] == "update":
            conn.execute(
                "UPDATE tourism_places SET latitude=?, longitude=? WHERE id=?",
                (plan["latitude"], plan["longitude"], plan["id"]),
            )
        elif plan["kind"] == "insert_place":
            values = _place_insert_values(record, plan["latitude"], plan["longitude"])
            values = {column: value for column, value in values.items() if column in place_columns}
            columns = ", ".join(values)
            placeholders = ", ".join("?" for _ in values)
            conn.execute(
                f"INSERT INTO tourism_places ({columns}) VALUES ({placeholders})",
                tuple(values.values()),
            )
        elif plan["kind"] == "insert_accommodation":
            values = {
                "name": _text(record["name"]), "name_ms": _text(record["name_ms"]),
                "destination": _text(record["destination"]), "address": _text(record["address"]),
                "address_ms": _text(record["address_ms"]),
                "estimated_nightly_price": plan["price"], "status": "active",
            }
            values = {
                column: value
                for column, value in values.items()
                if column in accommodation_columns
            }
            columns = ", ".join(values)
            placeholders = ", ".join("?" for _ in values)
            conn.execute(
                f"INSERT INTO accommodations ({columns}) VALUES ({placeholders})",
                tuple(values.values()),
            )


def _counts(conn):
    return {
        table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        for table in ("tourism_places", "accommodations", "restaurant_dietary_evidence")
    }


def _backup_database(db_path):
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = db_path.with_name(f"{db_path.name}.backup-import-{stamp}")
    source = sqlite3.connect(db_path)
    target = sqlite3.connect(backup_path)
    try:
        source.backup(target)
        target.commit()
        if target.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("backup integrity check failed")
    finally:
        target.close()
        source.close()
    return backup_path


def run_import(input_path, db_path=DEFAULT_DB, apply=False):
    db_path = Path(db_path)
    if not db_path.exists():
        raise FileNotFoundError(f"database does not exist: {db_path}")
    records = load_records(input_path)
    conn = sqlite3.connect(db_path)
    try:
        if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("database integrity check failed")
        before = _counts(conn)
        plans, errors = build_plan(conn, records)
        if errors:
            return {"mode": "dry-run" if not apply else "blocked", "plans": plans, "errors": errors, "counts": before}
        if not apply:
            return {"mode": "dry-run", "plans": plans, "errors": [], "counts": before}
        backup_path = _backup_database(db_path)
        try:
            conn.execute("BEGIN")
            apply_plan(conn, plans)
            conn.commit()
            if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise RuntimeError("post-import integrity check failed")
        except Exception:
            conn.rollback()
            raise
        after = _counts(conn)
        return {"mode": "apply", "plans": plans, "errors": [], "counts_before": before, "counts_after": after, "backup": str(backup_path)}
    finally:
        conn.close()


def _print_result(result):
    counts = {}
    for _, plan in result.get("plans", []):
        counts[plan["kind"]] = counts.get(plan["kind"], 0) + 1
    print(json.dumps({**result, "summary": counts}, ensure_ascii=False, indent=2, default=str))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Dry-run-first importer for reviewed tourism data")
    parser.add_argument("--input", required=True, help="reviewed .json or .csv file")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="SQLite database path")
    parser.add_argument("--apply", action="store_true", help="apply the validated batch")
    args = parser.parse_args(argv)
    result = run_import(args.input, args.db, args.apply)
    _print_result(result)
    if result.get("errors"):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
