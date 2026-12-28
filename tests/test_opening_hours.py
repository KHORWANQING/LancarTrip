from datetime import date

import pytest

from services.opening_hours import opening_intervals_for_date
from services.schedule_service import opening_window


@pytest.mark.parametrize("hours", [
    "10:00 PG–10:00 MLM",
    "Setiap hari 10:00 PG–10:00 MLM",
    "10:00 AM – 10:00 PM (Isnin–Ahad)",
])
def test_daily_malay_and_qualified_hours_parse(hours):
    assert opening_intervals_for_date(hours, date(2026, 12, 19)) == (
        [(600, 1320)],
        "known",
    )


def test_weekday_ranges_and_explicit_rest_day_are_date_aware():
    hours = "Isnin–Khamis 8:00 PG–6:00 PTG; Jumaat 8:00 PG–12:00 PTG, 2:00 PTG–6:00 PTG; Sabtu–Ahad tutup"

    assert opening_intervals_for_date(hours, date(2026, 12, 17)) == (
        [(480, 1080)],
        "known",
    )
    assert opening_intervals_for_date(hours, date(2026, 12, 18)) == (
        [(480, 720), (840, 1080)],
        "known",
    )
    assert opening_intervals_for_date(hours, date(2026, 12, 19)) == ([], "closed")


def test_unlisted_weekdays_can_be_closed_without_hiding_parse_failures():
    hours = "Monday-Friday 9:00 AM-5:00 PM"

    assert opening_intervals_for_date(hours, date(2026, 12, 12)) == (
        [],
        "unknown",
    )
    assert opening_intervals_for_date(
        hours, date(2026, 12, 12), unlisted_days_closed=True
    ) == ([], "closed")
    assert opening_intervals_for_date(
        "Monday-Friday 9:00 AM-5:00 PM; Saturday hours not known",
        date(2026, 12, 12),
        unlisted_days_closed=True,
    ) == ([], "unknown")


@pytest.mark.parametrize(("hours", "travel_date"), [
    ("6:30 AM-3:00 PM (Isnin-Sabtu)", date(2026, 12, 13)),
    ("9:00 AM-5:30 PM (Selasa-Ahad)", date(2026, 12, 14)),
    ("10:30 AM-5:00 PM (Sabtu-Ahad)", date(2026, 12, 11)),
    (
        "12:30 PM-11:00 PM (Isnin-Khamis, Sabtu-Ahad)",
        date(2026, 12, 11),
    ),
])
def test_food_weekday_formats_close_unlisted_days(hours, travel_date):
    assert opening_intervals_for_date(
        hours, travel_date, unlisted_days_closed=True
    ) == ([], "closed")


def test_split_sessions_and_overnight_hours_return_distinct_intervals():
    split = "Setiap hari 11:00 PG–3:30 PTG; 5:30 PTG–9:00 MLM"
    overnight = "Setiap hari 4:00 PTG–3:00 PG (hari berikutnya)"
    midnight_close = "Setiap hari 4:00 PTG–12:00 MLM"

    assert opening_intervals_for_date(split, date(2026, 12, 19)) == (
        [(660, 930), (1050, 1260)],
        "known",
    )
    assert opening_intervals_for_date(midnight_close, date(2026, 12, 19)) == (
        [(960, 1440)],
        "known",
    )
    intervals, status = opening_intervals_for_date(overnight, date(2026, 12, 19))
    assert status == "known"
    assert intervals == [(-480, 180), (960, 1620)]


@pytest.mark.parametrize("hours", [
    None,
    "",
    "Closed",
    "Open daily",
    "By Market Schedule",
    "10:00 PG–12:00 PTG / 2:00 PTG–5:00 PTG",
])
def test_missing_or_ambiguous_hours_stay_unknown(hours):
    assert opening_intervals_for_date(hours, date(2026, 12, 19)) == ([], "unknown")


def test_opening_window_returns_all_confirmed_intervals():
    assert opening_window("10:00 PG–10:00 MLM", date(2026, 12, 19)) == (
        [(600, 1320)],
        "known",
    )
    assert opening_window(
        "Setiap hari 11:00 PG–3:30 PTG; 5:30 PTG–9:00 MLM",
        date(2026, 12, 19),
    ) == ([(660, 930), (1050, 1260)], "known")


def test_weekday_group_applies_to_multiple_preceding_sessions():
    hours = (
        "7:00 PG–2:30 PTG; "
        "5:30 PTG–11:00 MLM (Isnin–Rabu); "
        "7:00 PG–2:30 PTG (Khamis); "
        "5:30 PTG–11:00 MLM (Jumaat); "
        "7:00 PG–11:30 PG; "
        "5:30 PTG–11:00 MLM (Sabtu); "
        "7:00 PG–12:00 PTG; "
        "5:30 PTG–11:00 MLM (Ahad)"
    )

    assert opening_intervals_for_date(hours, date(2026, 12, 7)) == (
        [(420, 870), (1050, 1380)],
        "known",
    )
    assert opening_intervals_for_date(hours, date(2026, 12, 10)) == (
        [(420, 870)],
        "known",
    )
    assert opening_intervals_for_date(hours, date(2026, 12, 11)) == (
        [(1050, 1380)],
        "known",
    )


def test_unlabeled_sessions_remain_with_the_prior_group_before_a_closed_day():
    tek_sen = (
        "Isnin, Rabu–Ahad 11:30 PG–2:00 PTG; "
        "5:30 PTG–8:00 PTG; Selasa tutup"
    )
    lepau = (
        "Isnin–Sabtu 11:00 PG–2:00 PTG; "
        "6:00 PTG–10:00 PTG; Ahad tutup"
    )

    assert opening_intervals_for_date(tek_sen, date(2026, 12, 7)) == (
        [(690, 840), (1050, 1200)],
        "known",
    )
    assert opening_intervals_for_date(tek_sen, date(2026, 12, 8)) == (
        [],
        "closed",
    )
    assert opening_intervals_for_date(lepau, date(2026, 12, 7)) == (
        [(660, 840), (1080, 1320)],
        "known",
    )
    assert opening_intervals_for_date(lepau, date(2026, 12, 13)) == (
        [],
        "closed",
    )


def test_explicit_unknown_weekday_does_not_hide_known_weekdays():
    hours = (
        "Setiap hari 10:00 PG–10:00 MLM; "
        "waktu Isnin tidak tersedia"
    )

    assert opening_intervals_for_date(
        hours, date(2026, 12, 14)
    ) == ([], "unknown")

    assert opening_intervals_for_date(
        hours, date(2026, 12, 15)
    ) == ([(600, 1320)], "known")

    assert opening_intervals_for_date(
        hours,
        date(2026, 12, 14),
        unlisted_days_closed=True,
    ) == ([], "unknown")


def test_unlisted_weekdays_close_but_explicit_unknown_stays_unknown():
    hours = (
        "Monday-Friday 9:00 AM-5:00 PM; "
        "Saturday hours not known"
    )

    assert opening_intervals_for_date(
        hours, date(2026, 12, 12), unlisted_days_closed=True
    ) == ([], "unknown")

    assert opening_intervals_for_date(
        hours, date(2026, 12, 13), unlisted_days_closed=True
    ) == ([], "closed")
