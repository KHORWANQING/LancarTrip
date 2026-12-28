"""Conservative parsing of the stored English and Malay opening-hours formats."""

import re
from datetime import date


WEEKDAYS = {
    "monday": 0, "mon": 0, "isnin": 0,
    "tuesday": 1, "tue": 1, "selasa": 1,
    "wednesday": 2, "wed": 2, "rabu": 2,
    "thursday": 3, "thu": 3, "khamis": 3,
    "friday": 4, "fri": 4, "jumaat": 4,
    "saturday": 5, "sat": 5, "sabtu": 5,
    "sunday": 6, "sun": 6, "ahad": 6,
}

_DAY_PATTERN = re.compile(
    r"(?<!\w)(" + "|".join(
        re.escape(day) for day in sorted(WEEKDAYS, key=len, reverse=True)
    ) + r")(?!\w)"
)
_TIME = (
    r"(?:\d{1,2}(?::[0-5]\d)?\s*"
    r"(?:tengah\s+(?:hari|malam)|am|pm|pg|ptg|mlm|pagi|petang|malam)"
    r"|(?:[01]?\d|2[0-3]):[0-5]\d)"
)
_TIME_RANGE = re.compile(rf"({_TIME})\s*[-–—]\s*({_TIME})")
_UNCERTAIN = re.compile(
    r"\b(?:approx(?:imately)?|unavailable|not available|according to|"
    r"menurut|menyatakan|mungkin|sila sahkan|semak|tidak tersedia|"
    r"tidak direkod|berbeza|varies|check official|by market schedule|"
    r"hingga habis dijual|cawangan tertentu|not known|unknown|"
    r"belum dipastikan|belum disahkan|tidak diketahui)\b"
)
_EXPLICIT_UNKNOWN = re.compile(
    r"\b(?:unavailable|not available|not known|unknown|tidak tersedia|"
    r"belum dipastikan|belum disahkan|tidak diketahui)\b"
)


def _extract_days(text):
    matches = list(_DAY_PATTERN.finditer(text))
    days = set()
    for match in matches:
        days.add(WEEKDAYS[match.group(1)])
    for left, right in zip(matches, matches[1:]):
        connector = text[left.end():right.start()].casefold()
        if re.fullmatch(r"\s*(?:[-–—]|to|hingga|sampai)\s*", connector):
            current = WEEKDAYS[left.group(1)]
            final = WEEKDAYS[right.group(1)]
            while current != final:
                current = (current + 1) % 7
                days.add(current)
    return days, matches


def _parse_clock(value):
    match = re.fullmatch(
        r"\s*(\d{1,2})(?::([0-5]\d))?\s*"
        r"(tengah\s+(?:hari|malam)|am|pm|pg|ptg|mlm|pagi|petang|malam)?\s*",
        value,
    )
    if not match:
        return None
    hour, minute, period = match.groups()
    hour, minute = int(hour), int(minute or 0)
    if period is None:
        if match[2] is None or hour > 23:
            return None
        return hour * 60 + minute
    if hour < 1 or hour > 12:
        return None
    period = " ".join(period.split())
    if period == "tengah hari":
        hour = hour % 12 + 12
    elif period in {"mlm", "malam"}:
        hour = 0 if hour == 12 else hour + 12
    elif period == "tengah malam":
        hour = hour % 12
    elif period in {"pm", "ptg", "petang"}:
        hour = hour % 12 + 12
    elif period in {"am", "pg", "pagi"}:
        hour %= 12
    return hour * 60 + minute


def _parse_segment(segment):
    text = segment.casefold().strip()

    next_day = bool(re.search(r"\b(?:hari berikutnya|next day)\b", text))
    text = re.sub(r"\b(?:hari berikutnya|next day)\b", " ", text)

    daily = bool(re.search(
        r"\b(?:setiap hari|every day|daily|open daily|buka setiap hari)\b", text
    ))
    text = re.sub(
        r"\b(?:setiap hari|every day|daily|open daily|buka setiap hari)\b", " ", text
    )

    if re.fullmatch(
        r"\s*(?:(?:open\s+)?24\s+hours?(?:\s*/\s*24\s*jam)?|"
        r"(?:buka\s+)?24\s*jam(?:\s*/\s*24\s+hours?)?)\s*",
        text,
    ):
        return set(range(7)), [(0, 1440)], False, daily, False

    ranges = []
    for match in _TIME_RANGE.finditer(text):
        start = _parse_clock(match.group(1))
        end = _parse_clock(match.group(2))
        if start is None or end is None or start == end:
            return None
        if end < start:
            end += 1440
        ranges.append((start, end))
    residual = _TIME_RANGE.sub(" ", text)

    days, day_matches = _extract_days(residual)
    for match in reversed(day_matches):
        residual = residual[:match.start()] + " " + residual[match.end():]

    if _EXPLICIT_UNKNOWN.search(text) and not ranges:
        unknown_days = days or (set(range(7)) if daily else set())
        if unknown_days:
            return unknown_days, [], False, daily, True
    if _UNCERTAIN.search(text):
        return None

    closed = bool(re.search(r"\b(?:closed|tutup)\b", residual))
    residual = re.sub(r"\b(?:closed|tutup|open|buka)\b", " ", residual)
    residual = re.sub(r"\b(?:operating\s+hours?|waktu\s+operasi|hours?|jam)\b", " ", residual)
    residual = re.sub(r"[,\s;&()\-–—:.]+", "", residual)
    if residual or (not ranges and not closed):
        return None
    if closed and ranges:
        return None
    if next_day and not ranges:
        return None
    return days, ranges, closed, daily, False


def opening_intervals_for_date(
    hours, travel_date=None, *, unlisted_days_closed=False
):
    """Return confirmed intervals for a local date, or an explicit unknown status.

    Unsupported or contradictory records stay unknown. When requested, weekdays
    omitted from a successfully parsed weekday schedule are treated as closed.
    """
    text = " ".join(str(hours or "").casefold().split())
    if not text:
        return [], "unknown"

    date_value = travel_date
    if isinstance(date_value, str):
        try:
            date_value = date.fromisoformat(date_value)
        except ValueError:
            return [], "unknown"
    if date_value is not None and not isinstance(date_value, date):
        return [], "unknown"

    segments = text.split(";")
    all_days, _ = _extract_days(text)
    has_daily = bool(re.search(
        r"\b(?:setiap hari|every day|daily|open daily|buka setiap hari)\b", text
    ))
    parsed_segments = [_parse_segment(segment) for segment in segments]
    simple_weekly_closure = (
        len(parsed_segments) > 1
        and parsed_segments[0] is not None
        and bool(parsed_segments[0][1])
        and not parsed_segments[0][0]
        and not parsed_segments[0][4]
        and all(
            parsed is not None and parsed[0] and parsed[2] and not parsed[1]
            and not parsed[4]
            for parsed in parsed_segments[1:]
        )
    )
    closed_overrides = {
        weekday
        for parsed in parsed_segments
        if parsed is not None and parsed[2] and not parsed[4]
        for weekday in parsed[0]
    }
    broad_schedule = (
        has_daily
        or not all_days
        or simple_weekly_closure
        or bool(
            parsed_segments
            and parsed_segments[0] is not None
            and parsed_segments[0][0] == set(range(7))
        )
    )
    apply_closed_overrides = bool(closed_overrides) and broad_schedule
    schedules = [None] * 7
    inherited_days = None
    explicit_unknown_days = set()
    pending_intervals = []
    pending_inherited_days = None
    first_segment = 0

    if simple_weekly_closure:
        base_days = set(range(7)) - closed_overrides
        for weekday in base_days:
            schedules[weekday] = list(parsed_segments[0][1])
        inherited_days = base_days
        first_segment = 1

    def assign_intervals(days, intervals, closed=False):
        for weekday in days:
            current = schedules[weekday]
            if closed:
                if current and not apply_closed_overrides:
                    return False
                schedules[weekday] = []
            else:
                if current == []:
                    return False
                if current is None:
                    current = []
                current.extend(intervals)
                schedules[weekday] = current
        return True

    for index in range(first_segment, len(parsed_segments)):
        parsed = parsed_segments[index]
        if parsed is None:
            return [], "unknown"
        days, intervals, closed, daily, is_unknown = parsed
        if is_unknown:
            if not days:
                return [], "unknown"
            explicit_unknown_days.update(days)
            inherited_days = set(days)
            continue

        if days and pending_intervals:
            if closed and pending_inherited_days is not None:
                if not assign_intervals(
                    pending_inherited_days, pending_intervals
                ):
                    return [], "unknown"
                pending_intervals = []
                pending_inherited_days = None
            elif not closed:
                intervals = pending_intervals + intervals
                pending_intervals = []
                pending_inherited_days = None

        if daily:
            days = set(range(7)) - closed_overrides if apply_closed_overrides else set(range(7))
        elif days == set(range(7)) and apply_closed_overrides and intervals:
            days -= closed_overrides
        elif not days:
            if intervals:
                if not pending_intervals:
                    pending_inherited_days = (
                        set(inherited_days) if inherited_days is not None else None
                    )
                pending_intervals.extend(intervals)
                continue
            if closed and inherited_days is not None:
                days = set(inherited_days)
            elif closed:
                return [], "unknown"
            elif not all_days and not has_daily:
                days = set(range(7)) - closed_overrides if apply_closed_overrides else set(range(7))
            else:
                return [], "unknown"
        inherited_days = set(days)

        if not assign_intervals(days, intervals, closed):
            return [], "unknown"

    if pending_intervals:
        if pending_inherited_days is not None:
            days = pending_inherited_days
        elif not all_days and not has_daily:
            days = set(range(7))
        else:
            return [], "unknown"
        if not assign_intervals(days, pending_intervals):
            return [], "unknown"

    for weekday in explicit_unknown_days:
        schedules[weekday] = None

    if unlisted_days_closed and all_days:
        schedules = [
            [] if schedule is None and weekday not in explicit_unknown_days else schedule
            for weekday, schedule in enumerate(schedules)
        ]

    if date_value is None:
        if any(schedule is None for schedule in schedules):
            return [], "unknown"
        if any(schedule != schedules[0] for schedule in schedules[1:]):
            return [], "unknown"
        weekday = 0
    else:
        weekday = date_value.weekday()

    intervals = schedules[weekday]
    if intervals is None:
        return [], "unknown"
    if not intervals:
        return [], "closed"

    previous = schedules[(weekday - 1) % 7]
    if previous:
        intervals = list(intervals) + [
            (start - 1440, end - 1440)
            for start, end in previous if end > 1440
        ]
    return sorted(intervals), "known"
