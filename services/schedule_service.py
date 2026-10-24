"""Deterministic, read-only schedules using stored hours and labelled estimates.

No network requests or database writes: saved plans, HTML and PDF share the same
calculation. Transport is a driving estimate, not a routed or live traffic ETA.
"""
import json
import math
import re
from datetime import date, timedelta
from functools import lru_cache
from types import SimpleNamespace

from services.itinerary_service import (
    _coordinate_distance_km, check_attraction_opening_hours,
    is_valid_map_coordinate, itinerary_schedule_by_day,
)


WEEKDAYS = {
    "monday": 0, "mon": 0, "isnin": 0,
    "tuesday": 1, "tue": 1, "selasa": 1,
    "wednesday": 2, "wed": 2, "rabu": 2,
    "thursday": 3, "thu": 3, "khamis": 3,
    "friday": 4, "fri": 4, "jumaat": 4,
    "saturday": 5, "sat": 5, "sabtu": 5,
    "sunday": 6, "sun": 6, "ahad": 6,
}


def clock_label(minutes):
    days, minute = divmod(minutes, 1440)
    return f"{minute // 60:02d}:{minute % 60:02d}" + (f" (+{days} hari)" if days else "")


def visit_duration(value):
    """Use the upper end of explicit hour/minute ranges; otherwise reserve 90m."""
    text = str(value or "").strip().lower()
    match = re.fullmatch(
        r"(\d+(?:\.\d+)?)(?:\s*[-–]\s*(\d+(?:\.\d+)?))?\s*"
        r"(hours?|hrs?|jam|minutes?|mins?|minit)", text,
    )
    if match:
        if match[2] and float(match[2]) < float(match[1]):
            return 90, True
        amount = float(match[2] or match[1])
        minutes = math.ceil(amount * (60 if match[3].startswith(("h", "jam")) else 1))
        if 0 < minutes <= 1440:
            return minutes, False
    return 90, True


@lru_cache(maxsize=512)
def opening_window(hours, travel_date=None):
    """Only accept explicit daily hours or a single explicit weekly closure.

    Qualified/split/overnight hours stay unknown instead of guessing. The
    original checker is reused to keep Malay and English clock parsing aligned.
    """
    text = " ".join(str(hours or "").strip().lower().split())
    closure = re.fullmatch(r"(.+?)\s*;\s*(?:closed|tutup)\s+(\w+)", text)
    if closure:
        weekday = WEEKDAYS.get(closure[2])
        if weekday is None or travel_date is None:
            return None, "unknown"
        if travel_date.weekday() == weekday:
            return None, "closed"
        text = closure[1]
    if check_attraction_opening_hours(text, 0)["status"] == "unknown":
        return None, "unknown"
    # At most 1,440 local comparisons, no external calls. Locate the exact
    # interval with a coarse scan and then refine its two boundaries.
    inside = [m for m in range(0, 1440, 30)
              if check_attraction_opening_hours(text, m)["status"] == "within_hours"]
    if not inside:
        # Very short intervals can lie entirely between coarse samples.
        inside = [m for m in range(1440)
                  if check_attraction_opening_hours(text, m)["status"] == "within_hours"]
    if not inside:
        return None, "unknown"
    start, end = inside[0], inside[-1]
    while start > 0 and check_attraction_opening_hours(text, start - 1)["status"] == "within_hours":
        start -= 1
    while end < 1439 and check_attraction_opening_hours(text, end + 1)["status"] == "within_hours":
        end += 1
    return (start, end + 1), "known"


def travel_estimate(previous, current):
    if previous is None:
        return 0, "first"
    if not all(is_valid_map_coordinate(p.latitude, p.longitude) for p in (previous, current)):
        return 30, "unknown"
    distance = _coordinate_distance_km(previous, current)
    # Distance uplift accounts roughly for indirect roads; 30 km/h is only a
    # planning assumption. Islands, ferries and congestion require checking.
    return max(5, math.ceil(distance * 1.4 / 30 * 60 / 5) * 5), "estimated"


def build_timed_schedule(itinerary, food_plan_by_day=None):
    schedule = itinerary_schedule_by_day(itinerary, food_plan_by_day)
    try:
        preferences = json.loads(getattr(itinerary, "preferences_json", "{}") or "{}")
        start_date = date.fromisoformat(preferences.get("departure_date", ""))
    except (ValueError, TypeError, AttributeError):
        start_date = None
    for day, entries in schedule.items():
        travel_date = start_date + timedelta(days=day - 1) if start_date else None
        previous, previous_end = None, 0
        for entry in entries:
            entry.pop("opening_candidates", None)
            if entry["kind"] == "place":
                place = entry["detail"].place
                duration, default_duration = visit_duration(getattr(place, "estimated_visit_duration", None))
                hours = entry["operating_hours"]
                point = SimpleNamespace(latitude=getattr(place, "latitude", None),
                                        longitude=getattr(place, "longitude", None))
            else:
                meal = entry["meal"]
                duration, default_duration = 60, False
                hours = meal.get("operating_hours_ms") or meal.get("operating_hours")
                point = SimpleNamespace(latitude=meal.get("latitude"), longitude=meal.get("longitude"))
            travel, travel_status = travel_estimate(previous, point)
            rest = 15 if previous is not None else 0
            earliest = previous_end + travel + rest if previous is not None else 8 * 60
            arrival = max(entry["sort_time"], earliest)
            window, hours_status = opening_window(hours, travel_date)
            begin = max(arrival, window[0]) if window else arrival
            # Bring a late visit forward only when the complete visit still
            # fits after the previous stop and before closing.
            if window and begin + duration > window[1]:
                earlier = max(earliest, window[0])
                if earlier + duration <= window[1]:
                    begin = earlier
            end = begin + duration
            warnings = []
            if hours_status == "closed":
                warnings.append("Premis tutup pada tarikh ini. Tukar hari atau pilih tempat lain.")
            elif window and (begin >= window[1] or end > window[1]):
                warnings.append("Tempoh lawatan melepasi waktu tutup. Lawati lebih awal atau pindahkan ke hari lain.")
            elif hours_status == "unknown":
                warnings.append("Waktu operasi untuk tarikh ini perlu disahkan dengan pengendali.")
            if travel_status == "unknown":
                warnings.append("Koordinat tidak lengkap; 30 minit diperuntukkan sementara. Sahkan masa perjalanan.")
            if end > 21 * 60:
                warnings.append("Jadual melepasi 21:00. Kurangkan hentian atau pindahkan lawatan ke hari lain.")
            conflict = hours_status == "closed" or bool(window and (begin >= window[1] or end > window[1]))
            entry.update(
                time=f"{clock_label(begin)}–{clock_label(end)}",
                scheduled_clock=clock_label(begin), start_minutes=begin, end_minutes=end,
                duration_minutes=duration, duration_default=default_duration,
                travel_minutes=travel, travel_status=travel_status, rest_minutes=rest,
                waiting_minutes=max(0, begin - arrival), schedule_warnings=warnings,
                schedule_conflict=conflict or end > 21 * 60,
                travel_date=travel_date.isoformat() if travel_date else None,
                opening_hours_check={"status": "conflict" if conflict else
                                     "within_hours" if window else "unknown"},
            )
            previous, previous_end = point, end
    return schedule


def schedule_map_points(schedule, language="ms"):
    points = []
    for day, entries in schedule.items():
        for sequence, entry in enumerate(entries, 1):
            if entry["kind"] == "place":
                place = entry["detail"].place
                name = (place.place_name_ms if language == "ms" else None) or place.place_name
                address = (place.address_ms if language == "ms" else None) or place.address
                lat, lng = place.latitude, place.longitude
            else:
                meal = entry["meal"]
                name = (meal.get("name_ms") if language == "ms" else None) or meal["name"]
                address, lat, lng = meal.get("address", ""), meal.get("latitude"), meal.get("longitude")
            points.append(dict(day=day, sequence=sequence, name=name, address=address,
                               latitude=lat, longitude=lng))
    return points
