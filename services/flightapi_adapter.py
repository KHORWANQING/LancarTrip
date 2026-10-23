"""FlightAPI request client and response adapter.

This module is deliberately separate from the existing Duffel/Amadeus code.
FlightAPI's response uses itineraries, legs, segments, places, carriers and
pricing_options, so it must not be parsed as a Duffel or Amadeus response.
"""

import json
import os
from urllib.parse import quote, urljoin
from urllib.request import Request, urlopen


class FlightAPIConfigurationError(RuntimeError):
    """Raised when the FlightAPI endpoint or credentials are not configured."""


class _UrllibResponse:
    """Small requests-like wrapper so the request path uses raise_for_status()."""

    def __init__(self, response):
        self._response = response

    def raise_for_status(self):
        status = getattr(self._response, "status", None)
        if status is None:
            status = self._response.getcode()
        if status < 200 or status >= 300:
            raise RuntimeError(f"FlightAPI returned HTTP {status}")

    def json(self):
        return json.loads(self._response.read().decode("utf-8"))


def _env(name, default=""):
    return (os.environ.get(name, default) or "").strip()


def _flightapi_api_key():
    return _env("FLIGHTAPI_API_KEY")


def _flightapi_base_url():
    provider = _env("FLIGHT_API_PROVIDER", "duffel").lower()
    configured = _env("FLIGHTAPI_BASE_URL")
    if configured:
        return configured.rstrip("/")
    if provider == "flightapi":
        return _env("FLIGHT_API_BASE_URL").rstrip("/")
    return ""


def _flightapi_search_url():
    explicit_url = _env("FLIGHTAPI_SEARCH_URL")
    if explicit_url:
        return explicit_url
    base_url = _flightapi_base_url()
    path = _env("FLIGHTAPI_SEARCH_PATH")
    if base_url and path:
        return f"{base_url}/{path.lstrip('/')}"
    raise FlightAPIConfigurationError(
        "Set FLIGHTAPI_SEARCH_URL, or set FLIGHTAPI_BASE_URL and "
        "FLIGHTAPI_SEARCH_PATH before calling FlightAPI."
    )


def build_flightapi_url(origin, destination, departure_date, *, adults=1, children=0, infants=0, cabin_class="Economy", currency="MYR", api_key=None, base_url=None, search_path=None):
    """Build FlightAPI's documented dynamic one-way GET URL."""
    if not departure_date:
        raise ValueError("departure_date is required")
    api_key = api_key or _flightapi_api_key()
    base_url = (base_url or _flightapi_base_url()).rstrip("/")
    search_path = (search_path or _env("FLIGHTAPI_SEARCH_PATH", "/onewaytrip")).strip("/")
    if not api_key:
        raise FlightAPIConfigurationError("Set FLIGHTAPI_API_KEY in the environment.")
    if not base_url:
        raise FlightAPIConfigurationError("Set FLIGHTAPI_BASE_URL in the environment.")
    if not search_path:
        raise FlightAPIConfigurationError("Set FLIGHTAPI_SEARCH_PATH in the environment.")

    print("FlightAPI DEBUG:")
    print("origin =", origin)
    print("destination =", destination)
    print("departure_date =", departure_date)
    print("adults =", adults)
    print("cabin_class =", cabin_class)
    print("currency =", currency)

    path_parts = (api_key, origin, destination, departure_date, adults, children, infants, cabin_class, currency)
    return "/".join([base_url, search_path, *(quote(str(part), safe="") for part in path_parts)])


def request_flightapi(origin, destination, departure_date, *, adults=1, children=0, infants=0, cabin_class="Economy", currency="MYR", timeout=None):
    """Send FlightAPI's documented GET request without exposing its key."""
    url = build_flightapi_url(
        origin,
        destination,
        departure_date,
        adults=adults,
        children=children,
        infants=infants,
        cabin_class=cabin_class,
        currency=currency,
    )
    request_timeout = timeout or int(_env("FLIGHTAPI_TIMEOUT_SECONDS", "10"))
    request = Request(
        url,
        headers={"Accept": "application/json"},
        method="GET",
    )
    with urlopen(request, timeout=request_timeout) as raw_response:
        response = _UrllibResponse(raw_response)
        response.raise_for_status()
        return response.json()


def _index_by_id(rows):
    return {row.get("id"): row for row in rows if isinstance(row, dict)}


def _full_booking_url(relative_or_absolute_url, booking_base_url):
    if not relative_or_absolute_url:
        return ""
    if relative_or_absolute_url.startswith(("http://", "https://")):
        return relative_or_absolute_url
    # FlightAPI currently returns relative Skyscanner-style paths, but the
    # correct public booking host has not been verified.  Do not turn a
    # relative path into an API-host URL, since that can create a misleading
    # link which ends in a 404.  An explicit, verified base URL may still be
    # supplied later.
    if not booking_base_url:
        return ""
    return urljoin(booking_base_url.rstrip("/") + "/", relative_or_absolute_url)


def _first_leg(itinerary, legs_by_id):
    for leg_id in itinerary.get("leg_ids", []):
        leg = legs_by_id.get(leg_id)
        if leg:
            return leg
    return None


def _segments_for_leg(leg, segments_by_id):
    return [
        segments_by_id[segment_id]
        for segment_id in leg.get("segment_ids", [])
        if segment_id in segments_by_id
    ]


def _carrier_names(ids, carriers_by_id):
    carriers = [carriers_by_id[carrier_id] for carrier_id in ids if carrier_id in carriers_by_id]
    return ", ".join(carrier.get("name", "Unknown carrier") for carrier in carriers)


def adapt_flightapi_response(payload, *, booking_base_url=None):
    """Convert FlightAPI response data into sorted unified flight objects.

    One unified object is returned per valid pricing option. Prices without an
    amount, or prices whose update status is not current, are excluded rather
    than presented as estimated fares.
    """
    if not isinstance(payload, dict):
        raise ValueError("FlightAPI response must be an object")

    legs_by_id = _index_by_id(payload.get("legs", []))
    segments_by_id = _index_by_id(payload.get("segments", []))
    places_by_id = _index_by_id(payload.get("places", []))
    carriers_by_id = _index_by_id(payload.get("carriers", []))
    agents_by_id = _index_by_id(payload.get("agents", []))
    booking_base_url = booking_base_url or _env("FLIGHTAPI_BOOKING_BASE_URL")

    flights = []
    for itinerary in payload.get("itineraries", []):
        if not isinstance(itinerary, dict):
            continue
        leg = _first_leg(itinerary, legs_by_id)
        if not leg:
            continue
        segments = _segments_for_leg(leg, segments_by_id)
        if not segments:
            continue
        first_segment, last_segment = segments[0], segments[-1]
        origin = places_by_id.get(first_segment.get("origin_place_id"), {})
        destination = places_by_id.get(last_segment.get("destination_place_id"), {})
        marketing_ids = leg.get("marketing_carrier_ids") or [
            first_segment.get("marketing_carrier_id")
        ]
        airline = _carrier_names(marketing_ids, carriers_by_id)
        flight_number = " / ".join(
            str(segment["marketing_flight_number"])
            for segment in segments
            if segment.get("marketing_flight_number") is not None
        )
        stops = int(leg.get("stop_count", max(0, len(segments) - 1)))

        for pricing_option in itinerary.get("pricing_options", []):
            price_data = pricing_option.get("price") or {}
            amount = price_data.get("amount")
            if amount is None or price_data.get("update_status") != "current":
                continue
            try:
                amount = float(amount)
            except (TypeError, ValueError):
                continue
            items = pricing_option.get("items") or []
            item = next((item for item in items if item.get("url")), None)
            if not item:
                continue
            agent_ids = pricing_option.get("agent_ids") or [item.get("agent_id")]
            agents = [agents_by_id[agent_id] for agent_id in agent_ids if agent_id in agents_by_id]
            flight = {
                "airline": airline or "Unknown carrier",
                "flight_number": flight_number,
                "price": amount,
                "currency": "MYR",
                "departure_airport": origin.get("display_code") or origin.get("name", ""),
                "departure_time": first_segment.get("departure") or leg.get("departure", ""),
                "arrival_airport": destination.get("display_code") or destination.get("name", ""),
                "arrival_time": last_segment.get("arrival") or leg.get("arrival", ""),
                "stops": stops,
                "is_direct": stops == 0,
                "booking_url": _full_booking_url(item["url"], booking_base_url),
                "price_type": "current",
                "_metadata": {
                    "update_status": price_data.get("update_status"),
                    "last_updated": price_data.get("last_updated"),
                    "quote_age": price_data.get("quote_age"),
                    "itinerary_id": itinerary.get("id"),
                    "pricing_option_id": pricing_option.get("id"),
                    "booking_agent": agents[0].get("name") if agents else "",
                    "self_transfer": leg.get("self_transfer", False),
                },
            }
            flights.append(flight)

    flights.sort(key=lambda flight: flight["price"])
    return flights


def load_flightapi_result_file(path):
    """Load the current result.txt representation for the local test script."""
    import ast

    with open(path, "r", encoding="utf-8") as result_file:
        return ast.literal_eval(result_file.read())
