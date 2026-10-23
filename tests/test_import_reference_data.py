import json
import sqlite3

import pytest

from tools.import_reference_data import run_import


def _db(path):
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE tourism_places (
            id INTEGER PRIMARY KEY, place_name TEXT NOT NULL, place_name_ms TEXT,
            destination TEXT NOT NULL, category TEXT NOT NULL, category_ms TEXT,
            address TEXT NOT NULL, address_ms TEXT, latitude FLOAT, longitude FLOAT,
            dietary_status TEXT, operating_hours TEXT NOT NULL, operating_hours_ms TEXT,
            description TEXT, description_ms TEXT, estimated_visit_duration TEXT,
            entrance_fee TEXT, entrance_fee_ms TEXT, contact_info TEXT,
            status TEXT NOT NULL DEFAULT 'active'
        );
        CREATE TABLE accommodations (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, name_ms TEXT NOT NULL,
            destination TEXT NOT NULL, address TEXT NOT NULL, address_ms TEXT NOT NULL,
            estimated_nightly_price INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'active'
        );
        CREATE TABLE restaurant_dietary_evidence (id INTEGER PRIMARY KEY, place_id INTEGER);
        INSERT INTO tourism_places
          (id,place_name,destination,category,address,operating_hours,status)
          VALUES (1,'Test Attraction','Kedah','Nature','Kedah address','Open daily','active');
        """
    )
    conn.commit()
    conn.close()


def _record(operation="UPDATE_EXISTING_PLACE", **extra):
    value = {
        "operation": operation, "verification_status": "verified",
        "source_url": "https://example.test/source", "place_id": "1",
        "place_name": "Test Attraction", "destination": "Kedah",
        "address": "Kedah address", "latitude": 6.12, "longitude": 100.36,
    }
    value.update(extra)
    return value


def _write_json(path, records):
    path.write_text(json.dumps(records), encoding="utf-8")


def test_default_dry_run_does_not_modify_database(tmp_path):
    db = tmp_path / "test.db"
    inp = tmp_path / "batch.json"
    _db(db)
    _write_json(inp, [_record()])
    result = run_import(inp, db)
    assert result["mode"] == "dry-run"
    conn = sqlite3.connect(db)
    assert conn.execute("select latitude from tourism_places where id=1").fetchone()[0] is None
    conn.close()


def test_csv_input_is_supported(tmp_path):
    db = tmp_path / "test.db"
    inp = tmp_path / "batch.csv"
    _db(db)
    inp.write_text(
        "operation,place_id,place_name,destination,address,latitude,longitude,verification_status,source_url\n"
        "UPDATE_EXISTING_PLACE,1,Test Attraction,Kedah,Kedah address,6.12,100.36,verified,https://example.test/source\n",
        encoding="utf-8",
    )
    result = run_import(inp, db)
    assert result["mode"] == "dry-run"
    assert result["plans"][0][1]["kind"] == "update"


def test_apply_updates_missing_coordinates_only(tmp_path):
    db = tmp_path / "test.db"
    inp = tmp_path / "batch.json"
    _db(db)
    _write_json(inp, [_record()])
    result = run_import(inp, db, apply=True)
    assert result["mode"] == "apply"
    conn = sqlite3.connect(db)
    assert conn.execute("select latitude,longitude from tourism_places where id=1").fetchone() == (6.12, 100.36)
    assert result["counts_before"] == result["counts_after"]
    conn.close()


def test_reliable_coordinates_are_not_overwritten(tmp_path):
    db = tmp_path / "test.db"
    inp = tmp_path / "batch.json"
    _db(db)
    conn = sqlite3.connect(db)
    conn.execute("update tourism_places set latitude=6.2, longitude=100.4 where id=1")
    conn.commit(); conn.close()
    _write_json(inp, [_record(latitude=6.12, longitude=100.36)])
    result = run_import(inp, db)
    assert result["plans"][0][1]["kind"] == "conflict"
    assert result["errors"] == []
    result = run_import(inp, db, apply=True)
    assert result["mode"] == "apply"
    conn = sqlite3.connect(db)
    assert conn.execute("select latitude,longitude from tourism_places where id=1").fetchone() == (6.2, 100.4)
    conn.close()


def test_insert_place_and_accommodation(tmp_path):
    db = tmp_path / "test.db"
    inp = tmp_path / "batch.json"
    _db(db)
    records = [
        {
            "operation": "INSERT_NEW_PLACE", "verification_status": "verified",
            "source_url": "https://example.test/place", "place_name": "Bukit Test",
            "place_name_ms": "Bukit Test", "destination": "Kedah", "category": "Nature",
            "category_ms": "Alam Semula Jadi", "address": "Kedah road", "address_ms": "Kedah road",
            "operating_hours": "Open", "operating_hours_ms": "Buka", "description": "Test",
            "description_ms": "Tempat ujian", "latitude": 6.2, "longitude": 100.4,
        },
        {
            "operation": "INSERT_NEW_ACCOMMODATION", "verification_status": "verified",
            "source_url": "https://example.test/hotel", "name": "Hotel Test", "name_ms": "Hotel Test",
            "destination": "Kedah", "address": "Kedah road", "address_ms": "Kedah road",
            "estimated_nightly_price": 150,
        },
    ]
    _write_json(inp, records)
    result = run_import(inp, db, apply=True)
    assert {p[1]["kind"] for p in result["plans"]} == {"insert_place", "insert_accommodation"}
    conn = sqlite3.connect(db)
    assert conn.execute("select count(*) from tourism_places").fetchone()[0] == 2
    assert conn.execute("select count(*) from accommodations").fetchone()[0] == 1
    assert conn.execute("select count(*) from restaurant_dietary_evidence").fetchone()[0] == 0
    conn.close()


def test_invalid_unverified_and_chinese_records_are_rejected(tmp_path):
    db = tmp_path / "test.db"
    inp = tmp_path / "batch.json"
    _db(db)
    _write_json(inp, [_record(verification_status="needs_verification", latitude=6.2), _record(latitude=0)])
    result = run_import(inp, db)
    assert len(result["errors"]) == 2
    assert result["mode"] == "dry-run"


def test_batch_error_blocks_apply_without_partial_write(tmp_path):
    db = tmp_path / "test.db"
    inp = tmp_path / "batch.json"
    _db(db)
    _write_json(inp, [_record(), _record(place_name="Wrong Name")])
    result = run_import(inp, db, apply=True)
    assert result["mode"] == "blocked"
    conn = sqlite3.connect(db)
    assert conn.execute("select latitude,longitude from tourism_places where id=1").fetchone() == (None, None)
    conn.close()


def test_sqlite_failure_rolls_back_the_whole_batch(tmp_path):
    db = tmp_path / "test.db"
    inp = tmp_path / "batch.json"
    _db(db)
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TRIGGER fail_second_insert BEFORE INSERT ON accommodations "
        "WHEN NEW.name='Boom Hotel' BEGIN SELECT RAISE(ABORT, 'forced failure'); END"
    )
    conn.commit()
    conn.close()
    records = [
        {
            "operation": "INSERT_NEW_ACCOMMODATION", "verification_status": "verified",
            "source_url": "https://example.test/one", "name": "First Hotel", "name_ms": "First Hotel",
            "destination": "Kedah", "address": "Address one", "address_ms": "Address one",
            "estimated_nightly_price": 100,
        },
        {
            "operation": "INSERT_NEW_ACCOMMODATION", "verification_status": "verified",
            "source_url": "https://example.test/two", "name": "Boom Hotel", "name_ms": "Boom Hotel",
            "destination": "Kedah", "address": "Address two", "address_ms": "Address two",
            "estimated_nightly_price": 110,
        },
    ]
    _write_json(inp, records)
    with pytest.raises(sqlite3.IntegrityError):
        run_import(inp, db, apply=True)
    conn = sqlite3.connect(db)
    assert conn.execute("select count(*) from accommodations").fetchone()[0] == 0
    conn.close()

