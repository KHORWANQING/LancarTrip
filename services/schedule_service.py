"""Deterministic, read-only schedules using stored hours and labelled estimates.

No network requests or database writes: saved plans, HTML and PDF share the same
calculation. Transport is a driving estimate, not a routed or live traffic ETA.
"""
import json
import math
import re
from datetime import date, timedelta
from types import SimpleNamespace

from services.itinerary_service import (
    _coordinate_distance_km, is_valid_map_coordinate, itinerary_schedule_by_day,
)
from services.opening_hours import opening_intervals_for_date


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


def opening_window(hours, travel_date=None, *, unlisted_days_closed=False):
    """Return all confirmed opening intervals for a local date."""
    return opening_intervals_for_date(
        hours, travel_date, unlisted_days_closed=unlisted_days_closed
    )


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
            windows, hours_status = opening_intervals_for_date(
                hours,
                travel_date,
                unlisted_days_closed=entry["kind"] == "food",
            )
            begin = arrival
            if hours_status == "known":
                fitting_starts = [
                    max(arrival, start)
                    for start, end in windows
                    if max(arrival, start) + duration <= end
                ]
                if fitting_starts:
                    begin = min(fitting_starts)
                elif entry["kind"] == "place":
                    earlier_fits = [
                        max(earliest, start)
                        for start, end in windows
                        if max(earliest, start) + duration <= end
                    ]
                    if earlier_fits:
                        begin = min(earlier_fits)
            end = begin + duration
            warnings = []
            if hours_status == "closed":
                warnings.append("Premis tutup pada tarikh ini. Tukar hari atau pilih tempat lain.")
            elif hours_status == "known" and not any(
                begin >= start and end <= close for start, close in windows
            ):
                warnings.append("Tempoh lawatan melepasi waktu tutup. Lawati lebih awal atau pindahkan ke hari lain.")
            elif hours_status == "unknown":
                warnings.append("Waktu operasi untuk tarikh ini perlu disahkan dengan pengendali.")
            if travel_status == "unknown":
                warnings.append("Koordinat tidak lengkap; 30 minit diperuntukkan sementara. Sahkan masa perjalanan.")
            if end > 21 * 60:
                warnings.append("Jadual melepasi 21:00. Kurangkan hentian atau pindahkan lawatan ke hari lain.")
            conflict = hours_status == "closed" or (
                hours_status == "known"
                and not any(begin >= start and end <= close for start, close in windows)
            )
            entry.update(
                time=f"{clock_label(begin)}–{clock_label(end)}",
                scheduled_clock=clock_label(begin), start_minutes=begin, end_minutes=end,
                duration_minutes=duration, duration_default=default_duration,
                travel_minutes=travel, travel_status=travel_status, rest_minutes=rest,
                waiting_minutes=max(0, begin - arrival), schedule_warnings=warnings,
                schedule_conflict=conflict or end > 21 * 60,
                travel_date=travel_date.isoformat() if travel_date else None,
                opening_hours_check={"status": "conflict" if conflict else
                                     "within_hours" if hours_status == "known" else "unknown"},
            )
            previous, previous_end = point, end
    return schedule


def schedule_map_points(schedule, language="ms"):
    points = []
    for day, entries in schedule.items():
        attraction_sequence = 0
        for entry in entries:
            # Meal stops remain in the timed itinerary, but never become map
            # points. This keeps the animated route focused on attractions
            # and prevents restaurant coordinates from affecting the route.
            if entry["kind"] != "place":
                continue
            attraction_sequence += 1
            place = entry["detail"].place
            name = (place.place_name_ms if language == "ms" else None) or place.place_name
            address = (place.address_ms if language == "ms" else None) or place.address
            points.append(dict(day=day, sequence=attraction_sequence, name=name, address=address,
                               latitude=place.latitude, longitude=place.longitude))
    return points
