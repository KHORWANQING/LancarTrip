import re

import pytest

from services import travelpayouts_booking_service as booking_service


def _price(value, ticket_link="/KUL0912PEN1?t=example"):
    return {
        "departure_at": "2026-12-09T12:10:00+08:00",
        "value": value,
        "trip_duration": 0,
        "ticket_link": ticket_link,
    }


def test_myr_budget_filter_covers_bounds_and_malformed_prices():
    prices = [
        _price(99.99),
        _price(100),
        _price(150.5),
        _price(200),
        _price(200.01),
        _price("unknown"),
    ]

    filtered = booking_service.filter_travelpayouts_prices_by_budget(
        prices, "RM 100-200"
    )

    assert [price["value"] for price in filtered] == [100, 150.5, 200]
    assert filtered[0]["value"] == 100
    assert filtered[-1]["value"] == 200


def test_build_aviasales_url_uses_configured_base_url(monkeypatch):
    monkeypatch.setenv(
        "TRAVELPAYOUTS_AVIASALES_BASE_URL", "https://www.aviasales.com/"
    )

    result = booking_service.build_aviasales_url(
        "/KUL0912PEN1?t=example&expected_price=2017"
    )

    assert result == (
        "https://www.aviasales.com/search/KUL0912PEN1?"
        "t=example&expected_price=2017"
    )


def test_build_aviasales_url_rejects_direct_external_ticket_url(monkeypatch):
    monkeypatch.setenv(
        "TRAVELPAYOUTS_AVIASALES_BASE_URL", "https://www.aviasales.com"
    )

    try:
        booking_service.build_aviasales_url("https://airline.example/ticket")
    except ValueError as error:
        assert "relative path" in str(error)
    else:
        raise AssertionError("Expected an absolute ticket URL to be rejected")


def test_build_aviasales_url_rejects_generic_search_link(monkeypatch):
    monkeypatch.setenv(
        "TRAVELPAYOUTS_AVIASALES_BASE_URL", "https://www.aviasales.com/search"
    )

    with pytest.raises(ValueError, match="relative path"):
        booking_service.build_aviasales_url("/search")


def test_service_returns_empty_for_empty_api_results(monkeypatch):
    monkeypatch.setenv(
        "TRAVELPAYOUTS_AVIASALES_BASE_URL", "https://www.aviasales.com"
    )
    monkeypatch.setattr(
        booking_service,
        "request_travelpayouts_prices_one_way",
        lambda query, api_token=None: {"data": {"prices_one_way": []}},
    )

    result = booking_service.get_travelpayouts_transport_options(
        "Kuala Lumpur", "Pulau Pinang", "RM 100-200", "2026-12-09"
    )

    assert result == []


@pytest.mark.parametrize(
    ("budget", "expected_bounds"),
    [
        ("RM 100-200", (100, 200)),
        ("RM 200-300", (200, 300)),
        ("RM 300-400", (300, 400)),
        ("RM 500-600", (500, 600)),
    ],
)
def test_service_paginates_before_filtering_each_myr_budget(
    monkeypatch, budget, expected_bounds
):
    monkeypatch.setenv(
        "TRAVELPAYOUTS_AVIASALES_BASE_URL", "https://www.aviasales.com"
    )
    requested_offsets = []
    page_values = [
        list(range(10, 121, 10)),
        list(range(130, 241, 10)),
        list(range(250, 361, 10)),
        list(range(370, 481, 10)),
        list(range(490, 601, 10)),
        list(range(610, 721, 10)),
        list(range(730, 841, 10)),
    ]

    def fake_request(query, api_token=None):
        offset = int(re.search(r"offset: (\d+)", query).group(1))
        requested_offsets.append(offset)
        page_number = offset // 12
        return {
            "data": {
                "prices_one_way": [
                    _price(value, f"/KUL{value}PEN1?t=example")
                    for value in page_values[page_number]
                ]
            }
        }

    monkeypatch.setattr(
        booking_service,
        "request_travelpayouts_prices_one_way",
        fake_request,
    )

    result = booking_service.get_travelpayouts_transport_options(
        "Kuala Lumpur", "Pulau Pinang", budget, "2026-12-09"
    )

    values = [option["value"] for option in result]
    minimum, maximum = expected_bounds
    assert values
    assert all(minimum <= value <= maximum for value in values)
    assert minimum in values
    assert maximum in values
    assert requested_offsets[-1] > 0


def test_service_preserves_raw_fields_and_adds_aviasales_url(monkeypatch):
    monkeypatch.setenv(
        "TRAVELPAYOUTS_AVIASALES_BASE_URL", "https://www.aviasales.com"
    )
    raw_price = _price(150, "/KUL0912PEN1?t=opaque-token")
    captured = {}

    def fake_request(query, api_token=None):
        captured["query"] = query
        return {"data": {"prices_one_way": [raw_price]}}

    monkeypatch.setattr(
        booking_service,
        "request_travelpayouts_prices_one_way",
        fake_request,
    )

    result = booking_service.get_travelpayouts_transport_options(
        "Kuala Lumpur",
        "Pulau Pinang",
        "RM 100-200",
        "2026-12-09",
        passenger_count=2,
        api_token="test-token",
    )

    assert "origin: \"KUL\"" in captured["query"]
    assert "destination: \"PEN\"" in captured["query"]
    assert 'depart_dates: "2026-12-09"' in captured["query"]
    assert "depart_months" not in captured["query"]
    assert result == [{
        "departure_at": raw_price["departure_at"],
        "value": raw_price["value"],
        "trip_duration": raw_price["trip_duration"],
        "ticket_link": raw_price["ticket_link"],
        "booking_url": "https://www.aviasales.com/search/KUL0912PEN1?t=opaque-token",
        "budget": "RM 100-200",
        "passenger_count": 2,
    }]


def test_service_only_accepts_prices_on_requested_date_and_budget(monkeypatch):
    monkeypatch.setenv(
        "TRAVELPAYOUTS_AVIASALES_BASE_URL", "https://www.aviasales.com"
    )
    monkeypatch.setattr(
        booking_service,
        "request_travelpayouts_prices_one_way",
        lambda query, api_token=None: {"data": {"prices_one_way": [
            {**_price(138.10, "/on-date?t=one"), "departure_at": "2026-09-18T09:00:00+08:00"},
            {**_price(150, "/on-date-2?t=two"), "departure_at": "2026-09-19T09:00:00+08:00"},
            {**_price(250, "/too-expensive?t=three"), "departure_at": "2026-09-18T10:00:00+08:00"},
        ]}},
    )

    result = booking_service.get_travelpayouts_transport_options(
        "Kuala Lumpur", "Pulau Pinang", "RM 100-200", "2026-09-18"
    )

    assert [option["value"] for option in result] == [138.10]
    assert result[0]["departure_at"].startswith("2026-09-18")


def test_service_returns_empty_when_api_has_no_requested_date(monkeypatch):
    monkeypatch.setenv(
        "TRAVELPAYOUTS_AVIASALES_BASE_URL", "https://www.aviasales.com"
    )
    monkeypatch.setattr(
        booking_service,
        "request_travelpayouts_prices_one_way",
        lambda query, api_token=None: {"data": {"prices_one_way": [
            {**_price(138.10), "departure_at": "2026-09-19T09:00:00+08:00"},
        ]}},
    )

    assert booking_service.get_travelpayouts_transport_options(
        "Kuala Lumpur", "Pulau Pinang", "RM 100-200", "2026-09-18"
    ) == []


def test_service_keeps_price_without_ticket_link(monkeypatch):
    monkeypatch.setenv(
        "TRAVELPAYOUTS_AVIASALES_BASE_URL", "https://www.aviasales.com"
    )
    missing_link = _price(150)
    missing_link.pop("ticket_link")
    monkeypatch.setattr(
        booking_service,
        "request_travelpayouts_prices_one_way",
        lambda query, api_token=None: {"data": {"prices_one_way": [missing_link]}},
    )

    offers = booking_service.get_travelpayouts_transport_options(
        "Kuala Lumpur", "Pulau Pinang", None, "2026-12-09"
    )
    assert len(offers) == 1
    assert offers[0]["value"] == 150
    assert not offers[0]["booking_url"]


def test_service_rejects_invalid_date_format():
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        booking_service.get_travelpayouts_transport_options(
            "Kuala Lumpur", "Pulau Pinang", None, "2026/12/09"
        )


@pytest.mark.parametrize("base", ["https://aviasales.com", "https://aviasales.com/search/"])
@pytest.mark.parametrize("prefix", ["", "/search"])
def test_aviasales_search_path_once(base, prefix):
    ticket = "/KUL1501PEN1?t=opaque%2Btoken&search_date=23122026"
    assert booking_service.build_aviasales_url(prefix + ticket, base) == (
        "https://aviasales.com/search" + ticket
    )
