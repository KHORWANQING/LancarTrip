"""Travelpayouts transport options for the booking flow.

This service deliberately keeps the raw Travelpayouts ``ticket_link`` and
stores the Aviasales URL separately. The API returns a relative path, not a
direct airline booking URL.
"""

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import math
import os
import re
from datetime import date, datetime
from urllib.parse import urlsplit, urlunsplit

from services.itinerary_service import get_airport_code
from services.travelpayouts_graphql_adapter import (
    TravelpayoutsConfigurationError,
    TravelpayoutsResponseError,
    build_prices_one_way_query,
    extract_prices_one_way,
    request_travelpayouts_prices_one_way,
)


AVIASALES_BASE_URL_ENV = "TRAVELPAYOUTS_AVIASALES_BASE_URL"
TRUSTED_AVIASALES_HOSTS = {"aviasales.com", "www.aviasales.com"}
REQUIRED_PRICE_FIELDS = (
    "departure_at",
    "value",
)
DEFAULT_PAGE_LIMIT = 12
DEFAULT_MAX_PRICE_PAGES = 10


def _budget_range(budget):
    amounts = [float(value) for value in re.findall(r"\d+(?:\.\d+)?", budget or "")]
    if len(amounts) < 2:
        return None
    return amounts[0], amounts[-1]


def filter_travelpayouts_prices_by_budget(prices, budget):
    """Return valid price records whose value is inside the inclusive budget."""
    budget_range = _budget_range(budget)
    if budget is None:
        budget_range = None
    elif not budget_range:
        return []

    minimum, maximum = budget_range or (None, None)
    filtered = []
    for price in prices or []:
        if not isinstance(price, dict) or not all(
            field in price for field in REQUIRED_PRICE_FIELDS
        ):
            continue
        try:
            numeric_value = float(price["value"])
        except (TypeError, ValueError):
            continue
        if not math.isfinite(numeric_value) or numeric_value <= 0:
            continue
        if budget_range is None or minimum <= numeric_value <= maximum:
            filtered.append(price)
    return filtered


def build_aviasales_url(ticket_link, base_url=None):
    """Build an Aviasales URL from a Travelpayouts relative ticket path."""
    base_url = (base_url or os.environ.get(AVIASALES_BASE_URL_ENV) or "").strip()
    if not base_url:
        raise TravelpayoutsConfigurationError(
            f"Set {AVIASALES_BASE_URL_ENV} in the environment."
        )
    if not isinstance(ticket_link, str) or not ticket_link.strip():
        raise ValueError("ticket_link must be a non-empty relative path")

    parsed_base = urlsplit(base_url)
    if parsed_base.scheme not in {"http", "https"} or not parsed_base.netloc:
        raise ValueError("Aviasales base URL must be an absolute HTTP(S) URL")
    if (parsed_base.hostname or "").casefold() not in TRUSTED_AVIASALES_HOSTS:
        raise ValueError("Aviasales base URL has an untrusted domain")

    parsed_link = urlsplit(ticket_link.strip())
    if (
        parsed_link.scheme
        or parsed_link.netloc
        or not parsed_link.path.startswith("/")
        or parsed_link.path.rstrip("/") in {"", "/search"}
        or not parsed_link.query
    ):
        raise ValueError("ticket_link must be a relative path returned by Travelpayouts")

    # Travelpayouts usually returns /KUL1501PEN1?... without the search prefix.
    path = parsed_link.path
    if not path.startswith("/search/"):
        path = "/search" + path
    return urlunsplit((
        parsed_base.scheme,
        parsed_base.netloc,
        path,
        parsed_link.query,
        parsed_link.fragment,
    ))

TRAVELPAYOUTS_PARTNER_LINK_ENDPOINT = (
    "https://api.travelpayouts.com/links/v1/create"
)


def create_travelpayouts_partner_url(
    booking_url,
    sub_id,
    *,
    api_token=None,
    trs=None,
    marker=None,
    timeout=20,
):
    """Convert an Aviasales URL into a tracked Travelpayouts partner URL."""

    api_token = (
        api_token
        or os.environ.get("TRAVELPAYOUTS_API_TOKEN", "")
    ).strip()

    trs = (
        str(trs)
        if trs is not None
        else os.environ.get("TRAVELPAYOUTS_TRS", "")
    ).strip()

    marker = (
        str(marker)
        if marker is not None
        else os.environ.get("TRAVELPAYOUTS_MARKER", "")
    ).strip()

    if not api_token:
        raise TravelpayoutsConfigurationError(
            "Set TRAVELPAYOUTS_API_TOKEN in the environment."
        )

    if not trs:
        raise TravelpayoutsConfigurationError(
            "Set TRAVELPAYOUTS_TRS in the environment."
        )

    if not marker:
        raise TravelpayoutsConfigurationError(
            "Set TRAVELPAYOUTS_MARKER in the environment."
        )

    if not re.fullmatch(r"[A-Za-z0-9_]+", sub_id or ""):
        raise ValueError("Invalid Travelpayouts SubID")

    payload = json.dumps({
        "trs": int(trs),
        "marker": int(marker),
        "shorten": False,
        "links": [
            {
                "url": booking_url,
                "sub_id": sub_id,
            }
        ],
    }).encode("utf-8")

    request = Request(
        TRAVELPAYOUTS_PARTNER_LINK_ENDPOINT,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "X-Access-Token": api_token,
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=timeout) as response:
            data = json.loads(
                response.read().decode("utf-8")
            )
    except (HTTPError, URLError, TimeoutError) as error:
        raise RuntimeError(
            "Travelpayouts partner link request failed"
        ) from error

    links = (
        data.get("result", {}).get("links", [])
        if isinstance(data, dict)
        else []
    )

    if not links:
        raise RuntimeError(
            "Travelpayouts did not return a partner link"
        )

    result = links[0]

    if result.get("code") != "success":
        raise RuntimeError(
            result.get("message")
            or "Travelpayouts could not create partner link"
        )

    partner_url = result.get("partner_url")

    if not partner_url:
        raise RuntimeError(
            "Travelpayouts partner URL is missing"
        )

    return partner_url

def _airport_code(value):
    return get_airport_code(value, (value or "").strip().upper())


def _departure_date(departure_date):
    if isinstance(departure_date, datetime):
        return departure_date.date().isoformat()
    if isinstance(departure_date, date):
        return departure_date.isoformat()
    value = (departure_date or "").strip()
    if not value:
        raise ValueError("departure_date is required")
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError as error:
        raise ValueError("departure_date must use YYYY-MM-DD") from error
    return value


def _price_matches_departure_date(price, departure_date):
    """Keep only records for the requested date, without changing the query date."""
    departure_at = price.get("departure_at") if isinstance(price, dict) else None
    return isinstance(departure_at, str) and departure_at.split("T", 1)[0] == departure_date


def get_travelpayouts_transport_options(
    origin,
    destination,
    budget,
    departure_date,
    passenger_count=1,
    *,
    api_token=None,
    limit=DEFAULT_PAGE_LIMIT,
    max_pages=DEFAULT_MAX_PRICE_PAGES,
):
    """Fetch and budget-filter one-way Travelpayouts transport options.

    ``prices_one_way`` does not expose passenger count in the current query
    schema. Passenger count is accepted and returned as context; the adapter
    requests MYR, so ``value`` is treated as a MYR amount without conversion.
    """
    try:
        passengers = max(1, min(9, int(passenger_count or 1)))
    except (TypeError, ValueError):
        passengers = 1

    budget_range = _budget_range(budget) if budget is not None else None
    if budget is not None and not budget_range:
        return []

    minimum, maximum = budget_range or (None, None)
    origin_code = _airport_code(origin)
    destination_code = _airport_code(destination)
    requested_date = _departure_date(departure_date)
    try:
        page_limit = max(1, int(limit))
        page_count = max(1, int(max_pages))
    except (TypeError, ValueError):
        page_limit = DEFAULT_PAGE_LIMIT
        page_count = DEFAULT_MAX_PRICE_PAGES

    prices = []
    for page_number in range(page_count):
        query = build_prices_one_way_query(
            origin=origin_code,
            destination=destination_code,
            depart_dates=[requested_date],
            currency="MYR",
            limit=page_limit,
            offset=page_number * page_limit,
            sort_by="price",
            sort_order="asc",
        )
        response = request_travelpayouts_prices_one_way(
            query, api_token=api_token
        )
        page_prices = extract_prices_one_way(response)
        if page_prices is None or "prices_one_way" not in response.get("data", {}):
            raise TravelpayoutsResponseError("Invalid prices_one_way response")
        if not page_prices:
            break
        prices.extend(
            price for price in page_prices
            if _price_matches_departure_date(price, requested_date)
        )

        numeric_page_values = [
            float(price["value"])
            for price in page_prices
            if isinstance(price, dict)
            and isinstance(price.get("value"), (int, float))
            and math.isfinite(float(price["value"]))
        ]
        if (
            len(page_prices) < page_limit
            or numeric_page_values and maximum is not None
            and max(numeric_page_values) > maximum
        ):
            break

    options = []
    for price in filter_travelpayouts_prices_by_budget(prices, budget):
        try:
            booking_url = build_aviasales_url(price.get("ticket_link"))
        except (TravelpayoutsConfigurationError, ValueError):
            booking_url = ""
        options.append({
            "departure_at": price["departure_at"],
            "value": float(price["value"]),
            "trip_duration": price.get("trip_duration"),
            "ticket_link": price["ticket_link"] if booking_url else "",
            "booking_url": booking_url,
            "budget": budget,
            "passenger_count": passengers,
        })
    return options
