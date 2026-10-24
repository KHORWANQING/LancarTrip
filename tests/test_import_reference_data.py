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



def _new_place(**extra):
    return _record(
        operation="INSERT_NEW_PLACE", place_name="New park", place_name_ms="Taman Baharu",
        category="Nature", category_ms="Alam Semula Jadi", address="Another road",
        address_ms="Another road", operating_hours="09:00-17:00",
        operating_hours_ms="09:00-17:00", description="Park", description_ms="Taman",
        **extra,
    )


def test_insert_without_coordinates_is_idempotent_and_preserves_unknown_diet(tmp_path):
    db_path, batch = tmp_path / "test.db", tmp_path / "batch.json"
    _db(db_path)
    record = _new_place(latitude=None, longitude=None)
    _write_json(batch, [record])
    result = run_import(batch, db_path, apply=True)
    assert not result["errors"]
    with sqlite3.connect(db_path) as conn:
        assert conn.execute("SELECT latitude, longitude, dietary_status FROM tourism_places WHERE place_name='New park'").fetchone() == (None, None, None)
        assert conn.execute("SELECT COUNT(*) FROM restaurant_dietary_evidence").fetchone()[0] == 0
    repeated = run_import(batch, db_path)
    assert repeated["plans"][0][1]["kind"] == "skip"


@pytest.mark.parametrize("lat,lng", [(6.1, None), (None, 100.3), (float('nan'), 100.3), (0, 0)])
def test_partial_or_invalid_insert_coordinates_still_block_batch(tmp_path, lat, lng):
    db_path, batch = tmp_path / "test.db", tmp_path / "batch.json"
    _db(db_path)
    _write_json(batch, [_new_place(latitude=lat, longitude=lng)])
    result = run_import(batch, db_path, apply=True)
    assert result["mode"] == "blocked"
    with sqlite3.connect(db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM tourism_places").fetchone()[0] == 1


def test_coordinate_update_still_requires_coordinates(tmp_path):
    db_path, batch = tmp_path / "test.db", tmp_path / "batch.json"
    _db(db_path)
    _write_json(batch, [_record(latitude=None, longitude=None)])
    assert run_import(batch, db_path, apply=True)["mode"] == "blocked"


def test_verified_expansion_imports_on_copy_without_duplicates_or_diet_claims(tmp_path):
    from pathlib import Path
    from tools.import_reference_data import load_records

    batch = Path(__file__).resolve().parents[1] / "data/import_batches/malaysia_verified_expansion_2026-10-24.json"
    records = load_records(batch)
    db_path = tmp_path / "test.db"
    _db(db_path)
    with sqlite3.connect(db_path) as conn:
        for destination in sorted({r["destination"] for r in records}):
            conn.execute("INSERT INTO tourism_places (place_name,destination,category,address,operating_hours) VALUES (?,?,?,?,?)",
                         ("Fixture " + destination, destination, "Museum", "Fixture " + destination, "Open"))
        conn.execute("INSERT INTO tourism_places (place_name,destination,category,address,operating_hours) VALUES ('Food fixture','Kedah','Food','Fixture food','Open')")
    result = run_import(batch, db_path, apply=True)
    assert not result["errors"]
    assert result["counts_after"]["tourism_places"] - result["counts_before"]["tourism_places"] == len(records)
    assert all(p["kind"] == "skip" for _, p in run_import(batch, db_path)["plans"])
    assert result["counts_after"]["restaurant_dietary_evidence"] == 0
    with sqlite3.connect(db_path) as conn:
        for record in records:
            row = conn.execute("SELECT operating_hours_ms, entrance_fee_ms, dietary_status FROM tourism_places WHERE place_name=?", (record["place_name"],)).fetchone()
            assert row == (record["operating_hours_ms"], record["entrance_fee_ms"], None)
