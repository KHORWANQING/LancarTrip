from pathlib import Path


ROUTE_ANIMATION = (
    Path(__file__).resolve().parents[1] / "static" / "js" / "route_animation.js"
).read_text(encoding="utf-8")
ITINERARY_TEMPLATE = (
    Path(__file__).resolve().parents[1] / "templates" / "itinerary.html"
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
    assert "latitude >= MALAYSIA_BOUNDS.south" in ROUTE_ANIMATION
    assert "Hanya satu tempat mempunyai koordinat yang sah" in ROUTE_ANIMATION


def test_map_is_initialized_even_when_no_valid_points_exist():
    map_constructor = ROUTE_ANIMATION.index("L.map(mapElement")
    no_points_branch = ROUTE_ANIMATION.index("if (!points.length)")
    assert map_constructor < no_points_branch
    assert "Data peta tidak dapat dibaca" in ROUTE_ANIMATION
    assert "Peta asas dipaparkan tanpa hentian" in ROUTE_ANIMATION


def test_leaflet_osrm_route_loading_and_template_cache_version():
    assert "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" in ROUTE_ANIMATION
    assert "https://router.project-osrm.org/route/v1/driving/" in ROUTE_ANIMATION
    assert "const groupPointsByDay" in ROUTE_ANIMATION
    assert "day.points.length - 1" in ROUTE_ANIMATION
    assert "const MIN_ZOOM = 11" in ROUTE_ANIMATION
    assert "const MAX_ZOOM = 15" in ROUTE_ANIMATION
    assert "const PLAY_PX_PER_SEC = 150" in ROUTE_ANIMATION
    assert "const MIN_DAY_MS = 1500" in ROUTE_ANIMATION
    assert 'setDayView(day, index === 0 ? "active" : "pending")' in ROUTE_ANIMATION
    assert "showDayMarkers(day)" in ROUTE_ANIMATION
    assert 'summary("laluan harian mengikut urutan hentian")' in ROUTE_ANIMATION
    assert "hentian tanpa koordinat (tidak dipetakan)" in ROUTE_ANIMATION
    assert "pathIsWithinMalaysia" in ROUTE_ANIMATION
    assert "maps.googleapis.com" not in ITINERARY_TEMPLATE
    assert "filename='js/route_animation.js', v='10'" in ITINERARY_TEMPLATE


def test_playback_hides_explanatory_text_and_handles_daily_route_fallbacks():
    animation = ROUTE_ANIMATION[
        ROUTE_ANIMATION.index("const animate ="):
        ROUTE_ANIMATION.index("const startAnimation =")
    ]
    assert "status.textContent" not in animation
    assert 'point.marker.on("click"' not in ROUTE_ANIMATION
    assert "const DAY_PAUSE_MS = 1500" in ROUTE_ANIMATION
    assert "Promise.allSettled(routedDays.map(loadRoadRoute))" in ROUTE_ANIMATION
    assert "const useStraightLines = (day)" in ROUTE_ANIMATION
    assert 'dashArray: "8 8"' in ROUTE_ANIMATION
    assert "addWalkConnectors(day, waypoints)" in ROUTE_ANIMATION
    assert "const declutterMarkers =" in ROUTE_ANIMATION
    assert "laluan jalan raya harian tidak tersedia buat masa ini" in ROUTE_ANIMATION


def test_map_starts_on_day_one_and_only_zooms_during_day_pause():
    day_view = ROUTE_ANIMATION[
        ROUTE_ANIMATION.index("const setDayView ="):
        ROUTE_ANIMATION.index("const reset =")
    ]
    assert "zoomToDay(routeDays[shownIndex], true)" in ROUTE_ANIMATION
    assert "map.flyTo(target, view.zoom" in ROUTE_ANIMATION
    assert 'if (routeDays[0]) zoomToDay(routeDays[0], false);' in ROUTE_ANIMATION
    assert "MIN_ZOOM, MAX_ZOOM" in ROUTE_ANIMATION
    assert "map.fitBounds" not in day_view
    assert "map.flyToBounds" not in ROUTE_ANIMATION
    assert "map.fitBounds(L.latLngBounds(coordinates)" not in ROUTE_ANIMATION


def test_playback_speed_uses_daily_zoom_and_camera_follows_only_wide_routes():
    assert "const metersPerPixel = (latitude, zoom)" in ROUTE_ANIMATION
    assert "const dayDurationMs = (day, zoom)" in ROUTE_ANIMATION
    assert "const getDayDuration = (day, map)" in ROUTE_ANIMATION
    assert "routeDays.map((day) => getDayDuration(day, map))" in ROUTE_ANIMATION
    assert "Math.max(MIN_DAY_MS, (pixels / PLAY_PX_PER_SEC) * 1000)" in ROUTE_ANIMATION
    assert "elapsed / totalPlaybackLength" in ROUTE_ANIMATION
    assert "follow: fit < MIN_ZOOM" in ROUTE_ANIMATION
    assert "if (getDayView(day, map).follow) map.panTo(current.position, { animate: false })" in ROUTE_ANIMATION
    assert "MAX_DAY_MS" not in ROUTE_ANIMATION
    assert "resetPlaybackState();" in ROUTE_ANIMATION


def test_dropped_map_stops_are_logged_with_original_coordinates():
    assert "const logDroppedPoints = (allPoints)" in ROUTE_ANIMATION
    assert "    logDroppedPoints\n" in ROUTE_ANIMATION
    assert "console.table(dropped.map((point) => ({" in ROUTE_ANIMATION
    assert "logDroppedPoints(allPoints);" in ROUTE_ANIMATION
    assert ROUTE_ANIMATION.index("logDroppedPoints(allPoints);") < ROUTE_ANIMATION.index(
        "const points = filterAndSortPoints(allPoints)"
    )
