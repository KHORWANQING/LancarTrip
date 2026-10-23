"""FlightAPI integration for the transportation booking flow."""

import os
import re

from services.flightapi_adapter import adapt_flightapi_response, request_flightapi
from services.itinerary_service import get_airport_code


def flightapi_enabled():
    return (os.environ.get("FLIGHT_API_PROVIDER") or "duffel").lower() == "flightapi"


def _budget_range(budget):
    amounts = [int(value) for value in re.findall(r"\d+", budget or "")]
    if len(amounts) < 2:
        return None
    return amounts[0], amounts[-1]


def flight_budget_allows_flights(budget):
    budget_range = _budget_range(budget)
    return bool(budget_range and budget_range[0] >= 100)


def filter_flightapi_results_by_budget(flights, budget):
    """Keep raw adapter results whose numeric current price is in the range."""
    budget_range = _budget_range(budget)
    if budget is None:
        return [flight for flight in flights if _valid_flight_price(flight)]
    if not budget_range:
        return []
    minimum, maximum = budget_range
    return [
        flight for flight in flights
        if minimum <= float(flight["price"]) <= maximum
    ]


def _valid_flight_price(flight):
    try:
        return float(flight["price"]) >= 0
    except (KeyError, TypeError, ValueError):
        return False


def get_flightapi_transport_options(
    origin,
    destination,
    budget,
    departure_date,
    passenger_count=1,
):
    """Fetch and budget-filter FlightAPI results for the booking controller."""
    if not flightapi_enabled() or (
        budget is not None and not flight_budget_allows_flights(budget)
    ):
        return []
    origin_code = get_airport_code(origin, origin)
    destination_code = get_airport_code(destination, destination)
    try:
        passengers = max(1, min(9, int(passenger_count or 1)))
    except (TypeError, ValueError):
        passengers = 1
    response = request_flightapi(
        origin_code,
        destination_code,
        departure_date,
        adults=passengers,
        children=0,
        infants=0,
        cabin_class="Economy",
        currency="MYR",
    )
    flights = adapt_flightapi_response(response)
    filtered = filter_flightapi_results_by_budget(flights, budget)
    filtered.sort(key=lambda flight: float(flight["price"]))
    return [dict(flight, budget=budget) for flight in filtered[:12]]
