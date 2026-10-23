from pathlib import Path


ROUTE_ANIMATION = (
    Path(__file__).resolve().parents[1] / "static" / "js" / "route_animation.js"
).read_text(encoding="utf-8")


def _parse_coordinate(value):
    if value is None or not isinstance(value, (int, float, str)):
        return None
    if isinstance(value, str) and not value.strip():
        return None
    try:
        number = float(value.strip()) if isinstance(value, str) else value
    except ValueError:
        return None
    return number if number == number and number not in (float("inf"), float("-inf")) else None


def _is_valid_coordinate(latitude, longitude):
    latitude = _parse_coordinate(latitude)
    longitude = _parse_coordinate(longitude)
    return (
        latitude is not None
        and longitude is not None
        and -90 <= latitude <= 90
        and -180 <= longitude <= 180
        and 0.8 <= latitude <= 7.5
        and 99.0 <= longitude <= 120.0
    )


def _filter_and_sort_points(points):
    return sorted(
        [point for point in points if _is_valid_coordinate(point.get("latitude"), point.get("longitude"))],
        key=lambda point: (point["day"], point["sequence"]),
    )


def test_coordinate_validation_rejects_missing_zero_and_non_malaysia_values():
    assert not _is_valid_coordinate(None, 100)
    assert not _is_valid_coordinate("", "100")
    assert not _is_valid_coordinate("not-a-number", 100)
    assert not _is_valid_coordinate(0, 0)
    assert not _is_valid_coordinate(20, 100)
    assert not _is_valid_coordinate(5, 130)


def test_coordinate_validation_accepts_valid_malaysia_coordinate():
    assert _is_valid_coordinate("5.4148", "100.3377")
    assert _is_valid_coordinate(1.5, 110.3)


def test_valid_points_keep_all_days_and_sort_by_day_then_sequence():
    points = _filter_and_sort_points([
        {"day": 2, "sequence": 2, "latitude": 5.1, "longitude": 100.1},
        {"day": 1, "sequence": 2, "latitude": 5.2, "longitude": 100.2},
        {"day": 1, "sequence": 1, "latitude": 5.3, "longitude": 100.3},
        {"day": 3, "sequence": 1, "latitude": None, "longitude": 100.4},
    ])
    assert [(point["day"], point["sequence"]) for point in points] == [
        (1, 1), (1, 2), (2, 2),
    ]


def test_javascript_contains_explicit_validation_and_single_point_handling():
    assert "value === null || value === undefined" in ROUTE_ANIMATION
    assert 'typeof value === "string" && value.trim() === ""' in ROUTE_ANIMATION
    assert "latitude >= -90 && latitude <= 90" in ROUTE_ANIMATION
    assert "longitude >= -180 && longitude <= 180" in ROUTE_ANIMATION
    assert "latitude >= MALAYSIA_BOUNDS.south" in ROUTE_ANIMATION
    assert "Hanya satu tempat mempunyai koordinat yang sah" in ROUTE_ANIMATION


def test_map_is_initialized_even_when_no_valid_points_exist():
    map_constructor = ROUTE_ANIMATION.index("new google.maps.Map")
    no_points_branch = ROUTE_ANIMATION.index("if (!points.length)")
    assert map_constructor < no_points_branch
    assert "Data peta tidak dapat dibaca" in ROUTE_ANIMATION
    assert "Peta asas dipaparkan tanpa hentian" in ROUTE_ANIMATION
