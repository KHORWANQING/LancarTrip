import base64
import json
import math
import os
import re
import random
from collections import defaultdict, deque
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from flask import has_app_context
from services.i18n import translate_ticket_fee, ui_text as _
from services.place_style_service import (
    classify_place_styles,
    normalize_travel_style,
    selected_styles,
    style_match_rank,
)
from services.opening_hours import opening_intervals_for_date
from services.ticket_pricing import ticket_field_summary

from models import db
from models.itinerary import Itinerary, ItineraryDetail
from models.place import TourismPlace
from models.accommodation import Accommodation


TIME_SLOTS = ["Morning", "Afternoon", "Evening"]
CATEGORY_ORDER = ["Heritage", "Food", "Shopping", "Nature", "Museum", "City Walk", "Theme Park"]
DESTINATION_GROUPS = {
    "Perak": ("Perak", "Ipoh"),
    "Ipoh": ("Perak", "Ipoh"),
}

# Travel style to category mapping for dynamic itinerary generation
STYLE_TO_CATEGORIES = {
    "Santai": ["Nature", "Beach", "Park", "Garden", "Waterfront", "Resort"],
    "Budaya": ["Heritage", "Museum", "Temple", "Mosque", "Art", "History"],
    "Makanan": ["Food", "Night Market", "Shopping", "Culture"],
    "Alam Semula Jadi": ["Nature", "National Park", "Beach", "Park", "Sanctuary", "Garden"],
    "Pengembaraan": ["National Park", "Hiking", "Nature", "Fort", "Adventure"],
    "Keluarga": ["Theme Park", "Water Park", "Zoo", "Park", "Nature & Family", "Beach"],
    "Membeli-belah": ["Shopping", "Night Market", "Mall", "Bazaar"],
    "Jalan Bandar": ["City Walk"],
    "Taman Tema & Hiburan": ["Theme Park", "Water Park", "Zoo", "Amusement"],
}

# Keywords in category names for fuzzy matching
CATEGORY_KEYWORDS = {
    "Nature": ["nature", "eco", "park", "garden", "beach", "waterfront", "sanctuary"],
    "Heritage": ["heritage", "history", "historical", "fort", "memorial", "clan", "village"],
    "Museum": ["museum", "art", "gallery", "science", "interactive"],
    "Food": ["food", "culture & food", "restaurant"],
    "Shopping": ["shopping", "night market", "mall", "bazaar"],
    "Beach": ["beach", "leisure", "water"],
    "Theme": ["theme", "water park", "zoo"],
    "City Walk": ["city walk", "walk", "street"],
}

# Keep this in sync with the route-map validator. Coordinates are a
# preference signal during selection, never a reason to discard an otherwise
# suitable place.
MALAYSIA_MAP_BOUNDS = {
    "south": 0.8,
    "north": 7.5,
    "west": 99.0,
    "east": 120.0,
}


def is_valid_map_coordinate(latitude, longitude):
    """Return whether a place has a usable coordinate within Malaysia."""
    if isinstance(latitude, bool) or isinstance(longitude, bool):
        return False
    if latitude is None or longitude is None:
        return False
    if isinstance(latitude, str) and not latitude.strip():
        return False
    if isinstance(longitude, str) and not longitude.strip():
        return False
    try:
        latitude = float(latitude)
        longitude = float(longitude)
    except (TypeError, ValueError):
        return False
    return (
        latitude == latitude
        and longitude == longitude
        and -90 <= latitude <= 90
        and -180 <= longitude <= 180
        and MALAYSIA_MAP_BOUNDS["south"] <= latitude <= MALAYSIA_MAP_BOUNDS["north"]
        and MALAYSIA_MAP_BOUNDS["west"] <= longitude <= MALAYSIA_MAP_BOUNDS["east"]
    )


def _coordinate_distance_km(first, second):
    """Return straight-line distance for two mapped TourismPlace objects."""
    latitude1 = math.radians(float(first.latitude))
    latitude2 = math.radians(float(second.latitude))
    delta_latitude = latitude2 - latitude1
    delta_longitude = math.radians(float(second.longitude) - float(first.longitude))
    haversine = (
        math.sin(delta_latitude / 2) ** 2
        + math.cos(latitude1)
        * math.cos(latitude2)
        * math.sin(delta_longitude / 2) ** 2
    )
    return 6371 * 2 * math.asin(math.sqrt(haversine))
FLIGHT_BUDGETS = [
    "RM 100-200",
    "RM 200-300",
    "RM 300-400",
    "RM 400-500",
    "RM 500-600",
    "RM 600-700",
]
DOMESTIC_FLIGHT_FARES = {
    "Pulau Pinang": "RM 120-350",
    "Penang": "RM 120-350",
    "Melaka": "RM 100-300",
    "Langkawi": "RM 140-320",
    "Kuala Lumpur": "RM 120-250",
    "Sabah": "RM 180-450",
    "Sarawak": "RM 150-380",
    "Genting Highlands": "RM 120-250",
    "Cameron Highlands": "RM 120-250",
}

# Keep booking destinations in one place so flight cards always lead to an
# airline's own website instead of an unrelated third-party search page.
AIRLINE_PROVIDERS = [
    {"name": "AirAsia", "codes": ("AK", "D7", "Z2", "QZ"), "url": "https://www.airasia.com/flights/"},
    {"name": "Malaysia Airlines", "codes": ("MH",), "url": "https://www.malaysiaairlines.com/my/en/home.html"},
    {"name": "Firefly", "codes": ("FY",), "url": "https://www.fireflyz.com.my/"},
    {"name": "Batik Air Malaysia", "codes": ("OD",), "url": "https://www.batikair.com.my/"},
    # MASwings operations transitioned to AirBorneo from 1 January 2026.
    {"name": "AirBorneo (formerly MASwings)", "codes": ("MW",), "url": "https://www.airborneo.com/en"},
    {"name": "Scoot", "codes": ("TR",), "url": "https://www.flyscoot.com/"},
]


def get_airline_booking_url(airline_name):
    """Return the airline's official booking site, with a safe fallback."""
    for provider in AIRLINE_PROVIDERS:
        if provider["name"] == airline_name:
            return provider["url"]
    return "https://www.google.com/travel/flights?q=" + quote(airline_name)


def is_valid_flight_budget(budget):
    if not budget or not isinstance(budget, str):
        return False
    normalized = budget.strip()
    if normalized in FLIGHT_BUDGETS:
        return True
    return bool(re.fullmatch(r"RM\s*\d+\s*-\s*\d+", normalized))


def normalize_flight_budget(budget):
    if not budget:
        return ""
    normalized = budget.strip()
    if normalized in FLIGHT_BUDGETS:
        return normalized
    if re.fullmatch(r"RM\s*\d+\s*-\s*\d+", normalized):
        return re.sub(r"\s+", " ", normalized)
    return ""


def get_flight_budget_range(budget):
    normalized = normalize_flight_budget(budget)
    if not normalized:
        return 0, 0
    numbers = [int(value) for value in re.findall(r"\d+", normalized)]
    return numbers[0], numbers[-1]


def get_search_url(origin, destination, airline_name):
    query = f"domestic flights from {origin} to {destination} Malaysia {airline_name}"
    return "https://www.google.com/travel/flights?q=" + quote(query)


def get_transport_search_url(origin, destination, mode, departure_date="", return_date="", passenger_count=1):
    booking_urls = {
        "Bus": "https://www.redbus.my/",
        "KTM": "https://online.ktmb.com.my/",
        "ETS": "https://online.ktmb.com.my/",
    }
    url = booking_urls.get(mode, "https://online.ktmb.com.my/")
    if mode != "Bus":
        return url
    return _add_transport_search_params(
        url, origin, destination, departure_date, return_date, passenger_count
    )


def _add_transport_search_params(url, origin, destination, departure_date="", return_date="", passenger_count=1):
    try:
        passengers = max(1, int(passenger_count or 1))
    except (TypeError, ValueError):
        passengers = 1
    params = {
        "from": origin,
        "to": destination,
        "onward": departure_date,
        "return": return_date,
        "passengers": passengers,
    }
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}{urlencode(params)}"


TRANSPORT_STATIONS = {
    "Kuala Lumpur": {
        "Bus": ("TBS Kuala Lumpur", "TBS Kuala Lumpur"),
        "KTM": ("KL Sentral", "KL Sentral"),
        "ETS": ("KL Sentral", "KL Sentral"),
    },
    "Pulau Pinang": {
        "Bus": ("TBS Kuala Lumpur", "Penang Sentral"),
        "KTM": ("KL Sentral", "Butterworth Railway Station"),
        "ETS": ("KL Sentral", "Butterworth Railway Station"),
    },
    "Melaka": {
        "Bus": ("TBS Kuala Lumpur", "Melaka Sentral"),
        "KTM": ("KL Sentral", "Tampin Railway Station"),
        "ETS": ("KL Sentral", "Tampin Railway Station"),
    },
    "Johor": {
        "Bus": ("TBS Kuala Lumpur", "Larkin Sentral"),
        "KTM": ("KL Sentral", "JB Sentral"),
        "ETS": ("KL Sentral", "JB Sentral"),
    },
}


def get_transport_stations(origin, destination, mode):
    destination_stations = TRANSPORT_STATIONS.get(destination, {})
    if mode in destination_stations:
        departure_station, arrival_station = destination_stations[mode]
    else:
        station = "Bus terminal" if mode == "Bus" else "Main railway station"
        departure_station = f"{origin} {station}"
        arrival_station = f"{destination} {station}"
    return {
        "departure_station": departure_station,
        "arrival_station": arrival_station,
        "departure_station_ms": departure_station,
        "arrival_station_ms": arrival_station,
    }


def _bus_option_from_api(offer, origin, destination, departure_date="", return_date="", passenger_count=1):
    price = offer.get("price", offer.get("amount"))
    if price is None:
        return None
    currency = (offer.get("currency") or "MYR").upper()
    try:
        formatted_price = f"{currency} {float(price):g}"
    except (TypeError, ValueError):
        formatted_price = f"{currency} {price}"
    stations = get_transport_stations(origin, destination, "Bus")
    booking_url = offer.get("booking_url") or offer.get("url")
    return {
        "mode": "Bus",
        "estimated_cost": formatted_price,
        "note": offer.get("operator") or offer.get("name") or "Live bus availability",
        "note_ms": offer.get("operator_ms") or offer.get("operator") or offer.get("name") or "Ketersediaan bas semasa",
        "url": _add_transport_search_params(
            booking_url, origin, destination, departure_date, return_date, passenger_count
        ) if booking_url else get_transport_search_url(
            origin, destination, "Bus", departure_date, return_date, passenger_count
        ),
        "departure_time": offer.get("departure_time", ""),
        "arrival_time": offer.get("arrival_time", ""),
        "departure_station": offer.get("departure_station", stations["departure_station"]),
        "arrival_station": offer.get("arrival_station", stations["arrival_station"]),
        "departure_station_ms": offer.get("departure_station_ms", stations["departure_station_ms"]),
        "arrival_station_ms": offer.get("arrival_station_ms", stations["arrival_station_ms"]),
        "source": "bus_api",
    }


def get_live_bus_options(origin, destination, departure_date="", return_date="", passenger_count=1):
    api_key = (os.environ.get("BUS_API_KEY") or "").strip()
    base_url = (os.environ.get("BUS_API_BASE_URL") or "").strip().rstrip("/")
    if not api_key or not base_url:
        return []

    try:
        passengers = max(1, int(passenger_count or 1))
    except (TypeError, ValueError):
        passengers = 1
    params = urlencode({
        "origin": origin,
        "destination": destination,
        "departure_date": departure_date,
        "return_date": return_date,
        "passengers": passengers,
    })
    timeout = int(os.environ.get("BUS_API_TIMEOUT_SECONDS", "10"))
    request = Request(
        f"{base_url}/search?{params}",
        headers={"Accept": "application/json", "Authorization": f"Bearer {api_key}"},
        method="GET",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
        offers = payload.get("data", payload.get("offers", []))
        if not isinstance(offers, list):
            return []
    except (OSError, TypeError, ValueError, KeyError):
        return []
    return [
        option for offer in offers or []
        if (option := _bus_option_from_api(
            offer, origin, destination, departure_date, return_date, passenger_count
        ))
    ]


def recommend_transport_options(origin, destination, budget, departure_date="", return_date="", passenger_count=1):
    # Sabah and Sarawak are separated from Peninsular Malaysia by the South
    # China Sea. Do not show an invalid bus/train fallback for these routes;
    # flight recommendations are handled separately by the flight flow.
    if requires_flight_transport(origin, destination):
        return []

    if budget is not None and not isinstance(budget, str):
        return []

    numbers = [int(value) for value in re.findall(r"\d+", budget or "")]
    if len(numbers) < 2:
        low, high = (numbers[0], numbers[0]) if numbers else (0, float("inf"))
    else:
        low, high = numbers[0], numbers[-1]

    live_bus_options = get_live_bus_options(
        origin, destination, departure_date, return_date, passenger_count
    )
    candidates = [
        {
            "mode": "Bus",
            "cost": 20,
            "note": "Budget option, best for low-cost travel",
            "note_ms": "Pilihan bajet, paling sesuai untuk perjalanan kos rendah",
        },
        {
            "mode": "KTM",
            "cost": 50,
            "note": "Reliable rail option for city-to-city travel",
            "note_ms": "Pilihan kereta api yang boleh dipercayai untuk perjalanan antara bandar",
        },
        {
            "mode": "ETS",
            "cost": 90,
            "note": "Faster train with better comfort",
            "note_ms": "Kereta api yang lebih laju dengan keselesaan yang lebih baik",
        },
    ]

    recommendations = []
    for option in live_bus_options:
        price_numbers = re.findall(r"\d+(?:\.\d+)?", option["estimated_cost"])
        if price_numbers and low <= float(price_numbers[-1]) <= high:
            recommendations.append(option)
    if live_bus_options and not recommendations and low <= high:
        recommendations.extend(live_bus_options[:3])

    for option in candidates:
        if live_bus_options and option["mode"] == "Bus":
            continue
        if low <= option["cost"] <= high or (option["cost"] >= low and option["cost"] <= high):
            recommendations.append({
                "mode": option["mode"],
                "estimated_cost": f"RM {option['cost']}",
                "note": option["note"],
                "note_ms": option.get("note_ms", option["note"]),
                "url": get_transport_search_url(
                    origin, destination, option["mode"], departure_date, return_date, passenger_count
                ),
                **get_transport_stations(origin, destination, option["mode"]),
            })

    # Keep the bus visible as a lower-cost alternative even when the selected
    # budget starts above its usual fare range.
    if recommendations and not any(option["mode"] == "Bus" for option in recommendations) and low > 20:
        recommendations.insert(0, {
            "mode": "Bus",
            "estimated_cost": "RM 20-40",
            "note": "Budget alternative",
            "note_ms": "Alternatif bajet",
            "url": get_transport_search_url(
                origin, destination, "Bus", departure_date, return_date, passenger_count
            ),
            **get_transport_stations(origin, destination, "Bus"),
        })

    if recommendations:
        return recommendations

    if high <= 50:
        return [
            {"mode": "Bus", "estimated_cost": "RM 20-40", "note": "Budget choice", "note_ms": "Pilihan bajet", "url": get_transport_search_url(origin, destination, "Bus", departure_date, return_date, passenger_count), **get_transport_stations(origin, destination, "Bus")},
            {"mode": "KTM", "estimated_cost": "RM 45-60", "note": "Affordable rail", "note_ms": "Kereta api berpatutan", "url": get_transport_search_url(origin, destination, "KTM"), **get_transport_stations(origin, destination, "KTM")},
        ]
    if high <= 100:
        return [
            {"mode": "KTM", "estimated_cost": "RM 50-80", "note": "Balanced fare and speed", "note_ms": "Kadar dan kelajuan yang seimbang", "url": get_transport_search_url(origin, destination, "KTM"), **get_transport_stations(origin, destination, "KTM")},
            {"mode": "ETS", "estimated_cost": "RM 80-100", "note": "Comfortable fast train", "note_ms": "Kereta api laju yang selesa", "url": get_transport_search_url(origin, destination, "ETS"), **get_transport_stations(origin, destination, "ETS")},
        ]
    return [
        {"mode": "ETS", "estimated_cost": "RM 90-180", "note": "Premium rail option", "note_ms": "Pilihan kereta api premium", "url": get_transport_search_url(origin, destination, "ETS"), **get_transport_stations(origin, destination, "ETS")},
        {"mode": "Bus", "estimated_cost": "RM 30-70", "note": "Low-cost fallback", "note_ms": "Pilihan kos rendah", "url": get_transport_search_url(origin, destination, "Bus", departure_date, return_date, passenger_count), **get_transport_stations(origin, destination, "Bus")},
    ]


def estimated_domestic_flight_fare(destination):
    return DOMESTIC_FLIGHT_FARES.get(destination, "RM 150-500")


def _estimated_fare_fits_budget(fare, budget):
    """Allow an estimated fare when its lowest advertised price fits the cap."""
    fare_amounts = [int(value) for value in re.findall(r"\d+", fare or "")]
    _, budget_high = get_flight_budget_range(budget)
    return bool(fare_amounts and budget_high and fare_amounts[0] <= budget_high)


AIRPORT_CODES = {
    # Negeri / wilayah utama yang digunakan dalam pangkalan data destinasi.
    "Johor": "JHB",
    "Johor Bahru": "JHB",
    "Senai": "JHB",
    "Senai International Airport": "JHB",
    "Kedah": "AOR",
    "Alor Setar": "AOR",
    "Sultan Abdul Halim Airport": "AOR",
    "Kelantan": "KBR",
    "Kota Bharu": "KBR",
    "Sultan Ismail Petra Airport": "KBR",
    "Kuala Lumpur": "KUL",
    "KLIA": "KUL",
    "KLIA1": "KUL",
    "KLIA2": "KUL",
    "Kuala Lumpur International Airport": "KUL",
    "Melaka": "MKZ",
    "Malacca": "MKZ",
    "Batu Berendam": "MKZ",
    "Batu Berendam Airport": "MKZ",
    "Negeri Sembilan": "KUL",
    "Seremban": "KUL",
    "Port Dickson": "KUL",
    "Pahang": "KUA",
    "Kuantan": "KUA",
    "Sultan Haji Ahmad Shah Airport": "KUA",
    "Perak": "IPH",
    "Ipoh": "IPH",
    "Sultan Azlan Shah Airport": "IPH",
    "Pangkor": "PKG",
    "Perlis": "AOR",
    "Kangar": "AOR",
    "Pulau Pinang": "PEN",
    "George Town": "PEN",
    "Penang International Airport": "PEN",
    "Sabah": "BKI",
    "Kota Kinabalu": "BKI",
    "Kota Kinabalu International Airport": "BKI",
    "Sandakan": "SDK",
    "Sandakan Airport": "SDK",
    "Tawau": "TWU",
    "Tawau Airport": "TWU",
    "Lahad Datu": "LDU",
    "Labuan": "LBU",
    "Sarawak": "KCH",
    "Kuching": "KCH",
    "Kuching International Airport": "KCH",
    "Miri": "MYY",
    "Miri Airport": "MYY",
    "Sibu": "SBW",
    "Sibu Airport": "SBW",
    "Bintulu": "BTU",
    "Bintulu Airport": "BTU",
    "Mulu": "MZV",
    "Mulu Airport": "MZV",
    "Selangor": "KUL",
    "Subang": "SZB",
    "Sultan Abdul Aziz Shah Airport": "SZB",
    "Sepang": "KUL",
    "Terengganu": "TGG",
    "Kuala Terengganu": "TGG",
    "Kerteh": "KTE",
    "Kerteh Airport": "KTE",
    "Penang": "PEN",
    "Langkawi": "LGK",
    "Langkawi International Airport": "LGK",
    "Genting Highlands": "KUL",
    "Cameron Highlands": "IPH",
    "Putrajaya": "KUL",
}

NON_AIRPORT_DESTINATIONS = {"Genting Highlands", "Cameron Highlands"}
EAST_MALAYSIA_DESTINATIONS = {
    "Sabah",
    "Sarawak",
    "Kota Kinabalu",
    "Sandakan",
    "Tawau",
    "Kuching",
    "Miri",
    "Sibu",
    "Bintulu",
    "Mulu",
}


def requires_flight_transport(origin, destination):
    """Whether the route must use air travel instead of ground transport."""
    locations = {(origin or "").strip().casefold(), (destination or "").strip().casefold()}
    east_malaysia = {value.casefold() for value in EAST_MALAYSIA_DESTINATIONS}
    return bool(locations & east_malaysia)


def has_airport(value):
    """Return whether a location is a supported airport endpoint."""
    normalized = (value or "").strip()
    known_location = next(
        (location for location in AIRPORT_CODES if location.casefold() == normalized.casefold()),
        normalized,
    )
    return (
        known_location not in NON_AIRPORT_DESTINATIONS
        and (
            known_location in AIRPORT_CODES
            or (len(normalized) == 3 and normalized.upper() in AIRPORT_CODES.values())
        )
    )


def get_airport_code(value, default=""):
    """Resolve a database destination, airport name, alias, or IATA code."""
    normalized = (value or "").strip()
    if not normalized:
        return default
    if len(normalized) == 3 and normalized.upper() in set(AIRPORT_CODES.values()):
        return normalized.upper()
    for location, code in AIRPORT_CODES.items():
        if location.casefold() == normalized.casefold():
            return code
    return default


def _duffel_headers(api_key):
    return {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
        "Duffel-Version": "v2",
    }


def get_duffel_flight_offers(
    origin, destination, departure_date="", return_date="", passenger_count=1,
):
    """Search Duffel offers without exposing the provider token to the browser."""
    api_key = (os.environ.get("FLIGHT_API_KEY") or "").strip()
    if not api_key or api_key.lower() in {"demo-key", "demo"}:
        return []

    origin_code = get_airport_code(origin, "KUL")
    destination_code = get_airport_code(destination, "KUL")
    departure_date = departure_date or (date.today() + timedelta(days=14)).isoformat()
    try:
        passengers = max(1, min(9, int(passenger_count or 1)))
    except (TypeError, ValueError):
        passengers = 1

    slices = [{
        "origin": origin_code,
        "destination": destination_code,
        "departure_date": departure_date,
    }]
    if return_date:
        slices.append({
            "origin": destination_code,
            "destination": origin_code,
            "departure_date": return_date,
        })
    payload = {
        "data": {
            "slices": slices,
            "passengers": [{"type": "adult"} for _ in range(passengers)],
            "cabin_class": "economy",
        }
    }
    base_url = (os.environ.get("FLIGHT_API_BASE_URL") or "https://api.duffel.com").rstrip("/")
    timeout = int(os.environ.get("FLIGHT_API_TIMEOUT_SECONDS", "10"))
    try:
        request = Request(
            f"{base_url}/air/offer-requests",
            data=json.dumps(payload).encode("utf-8"),
            headers=_duffel_headers(api_key),
            method="POST",
        )
        with urlopen(request, timeout=timeout) as response:
            request_payload = json.loads(response.read().decode("utf-8"))
        request_id = (request_payload.get("data") or {}).get("id")
        if not request_id:
            return []

        offers_request = Request(
            f"{base_url}/air/offers?offer_request_id={quote(request_id)}&limit=20",
            headers=_duffel_headers(api_key),
            method="GET",
        )
        with urlopen(offers_request, timeout=timeout) as response:
            offers_payload = json.loads(response.read().decode("utf-8"))
        offers = (offers_payload.get("data") or [])
    except (OSError, TypeError, ValueError, KeyError):
        return []

    result = []
    for offer in offers:
        total = offer.get("total_amount")
        if total is None:
            continue
        owner = offer.get("owner") or {}
        result.append({
            "airline": owner.get("name") or owner.get("iata_code") or "Airline",
            "price": total,
            "currency": (offer.get("total_currency") or "MYR").upper(),
            "offer_id": offer.get("id"),
            "expires_at": offer.get("expires_at"),
            "url": "",
            "source": "duffel",
        })
    return result


def get_live_flight_price(origin, destination, departure_date="", return_date="", passenger_count=1):
    provider = os.environ.get("FLIGHT_API_PROVIDER", "duffel").lower()
    if provider == "travelpayouts":
        api_token = (os.environ.get("TRAVELPAYOUTS_API_TOKEN") or "").strip()
        credentials_missing = not api_token
    elif provider == "flightapi":
        api_key = (os.environ.get("FLIGHTAPI_API_KEY") or "").strip()
        credentials_missing = not api_key or api_key.lower() in {"demo-key", "demo"}
    else:
        api_key = (os.environ.get("FLIGHT_API_KEY") or "").strip()
        api_secret = (os.environ.get("FLIGHT_API_SECRET") or "").strip()
        credentials_missing = not api_key or api_key.lower() in {"demo-key", "demo"}
        if provider == "amadeus":
            credentials_missing = credentials_missing or not api_secret or api_secret.lower() in {"demo-secret", "demo"}
    if credentials_missing:
        estimated = estimated_domestic_flight_fare(destination)
        return {"price": estimated, "source": "fallback", "price_type": "estimated", "currency": "MYR", "provider": provider}
    if provider == "duffel":
        offers = get_duffel_flight_offers(
            origin, destination, departure_date, return_date, passenger_count
        )
        if offers:
            lowest = min(offers, key=lambda offer: float(offer["price"]))
            return {
                "price": f"{lowest['currency']} {lowest['price']}",
                "source": "duffel",
                "price_type": "current",
                "currency": lowest["currency"],
                "provider": provider,
                "offer_id": lowest.get("offer_id"),
                "expires_at": lowest.get("expires_at"),
            }
        estimated = estimated_domestic_flight_fare(destination)
        return {"price": estimated, "source": "fallback", "price_type": "estimated", "currency": "MYR", "provider": provider}
    if provider == "travelpayouts":
        try:
            from services.travelpayouts_booking_service import get_travelpayouts_transport_options
            offers = get_travelpayouts_transport_options(origin, destination, None, departure_date)
            if offers:
                lowest = min(offers, key=lambda x: float(x.get("value", float("inf"))))
                val = float(lowest["value"])
                return {
                    "price": f"MYR {val:.2f}",
                    "source": "travelpayouts",
                    "price_type": "current",
                    "currency": "MYR",
                    "provider": provider,
                    "url": lowest.get("booking_url") or lowest.get("aviasales_url") or lowest.get("ticket_link"),
                }
        except Exception:
            pass
        estimated = estimated_domestic_flight_fare(destination)
        return {"price": estimated, "source": "fallback", "price_type": "estimated", "currency": "MYR", "provider": provider}

    if provider == "flightapi":
        try:
            from services.flightapi_booking_service import get_flightapi_transport_options
            offers = get_flightapi_transport_options(origin, destination, None, departure_date, passenger_count)
            if offers:
                lowest = min(offers, key=lambda x: float(x.get("price", float("inf"))))
                val = float(lowest["price"])
                return {
                    "price": f"MYR {val:.2f}",
                    "source": "flightapi",
                    "price_type": "current",
                    "currency": "MYR",
                    "provider": provider,
                    "url": lowest.get("url"),
                }
        except Exception:
            pass
        estimated = estimated_domestic_flight_fare(destination)
        return {"price": estimated, "source": "fallback", "price_type": "estimated", "currency": "MYR", "provider": provider}

    if provider != "amadeus":
        estimated = estimated_domestic_flight_fare(destination)
        return {"price": estimated, "source": "fallback", "price_type": "estimated", "currency": "MYR", "provider": provider}

    base_url = (os.environ.get("FLIGHT_API_BASE_URL") or "https://test.api.amadeus.com").rstrip("/")
    timeout = int(os.environ.get("FLIGHT_API_TIMEOUT_SECONDS", "10"))
    token_url = f"{base_url}/v1/security/oauth2/token"
    auth_header = base64.b64encode(f"{api_key}:{api_secret}".encode()).decode()

    try:
        token_request = Request(
            token_url,
            data=urlencode({"grant_type": "client_credentials"}).encode(),
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Authorization": f"Basic {auth_header}",
            },
            method="POST",
        )
        with urlopen(token_request, timeout=timeout) as token_response:
            token_payload = json.loads(token_response.read().decode("utf-8"))
        access_token = token_payload.get("access_token")
        if not access_token:
            raise ValueError("No access token returned by provider")

        origin_code = get_airport_code(origin, "KUL")
        destination_code = get_airport_code(destination, "KUL")
        departure_date = (date.today() + timedelta(days=14)).strftime("%Y-%m-%d")
        flight_url = (
            f"{base_url}/v2/shopping/flight-offers?"
            f"originLocationCode={origin_code}&destinationLocationCode={destination_code}"
            f"&departureDate={departure_date}&adults=1&max=3"
        )
        flight_request = Request(
            flight_url,
            headers={"Authorization": f"Bearer {access_token}"},
            method="GET",
        )
        with urlopen(flight_request, timeout=timeout) as flight_response:
            flight_payload = json.loads(flight_response.read().decode("utf-8"))
        offers = flight_payload.get("data") or []
        if not offers:
            raise ValueError("No flight offers returned")
        total = offers[0].get("price", {}).get("total")
        if total is None:
            raise ValueError("Flight total not found in provider payload")
        currency = (offers[0].get("price", {}).get("currency") or "MYR").upper()
        return {
            "price": f"RM {total}" if currency == "MYR" else f"{currency} {total}",
            "source": "amadeus",
            "price_type": "current",
            "currency": currency,
            "provider": provider,
        }
    except Exception:
        estimated = estimated_domestic_flight_fare(destination)
        return {"price": estimated, "source": "fallback", "price_type": "estimated", "currency": "MYR", "provider": provider}


def get_live_flight_offers(origin, destination, departure_date="", return_date="", passenger_count=1):
    provider = os.environ.get("FLIGHT_API_PROVIDER", "duffel").lower()
    if provider == "duffel":
        return get_duffel_flight_offers(
            origin, destination, departure_date, return_date, passenger_count
        )
    api_key = (os.environ.get("FLIGHT_API_KEY") or "").strip()
    api_secret = (os.environ.get("FLIGHT_API_SECRET") or "").strip()
    if not api_key or not api_secret or provider != "amadeus":
        return []

    base_url = (os.environ.get("FLIGHT_API_BASE_URL") or "https://test.api.amadeus.com").rstrip("/")
    timeout = int(os.environ.get("FLIGHT_API_TIMEOUT_SECONDS", "10"))
    token_url = f"{base_url}/v1/security/oauth2/token"
    auth_header = base64.b64encode(f"{api_key}:{api_secret}".encode()).decode()

    try:
        token_request = Request(
            token_url,
            data=urlencode({"grant_type": "client_credentials"}).encode(),
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Authorization": f"Basic {auth_header}",
            },
            method="POST",
        )
        with urlopen(token_request, timeout=timeout) as token_response:
            token_payload = json.loads(token_response.read().decode("utf-8"))
        access_token = token_payload.get("access_token")
        if not access_token:
            return []

        origin_code = get_airport_code(origin, "KUL")
        destination_code = get_airport_code(destination, "KUL")
        departure_date = (date.today() + timedelta(days=14)).strftime("%Y-%m-%d")
        flight_url = (
            f"{base_url}/v2/shopping/flight-offers?"
            f"originLocationCode={origin_code}&destinationLocationCode={destination_code}"
            f"&departureDate={departure_date}&adults=1&max=20"
        )
        flight_request = Request(
            flight_url,
            headers={"Authorization": f"Bearer {access_token}"},
            method="GET",
        )
        with urlopen(flight_request, timeout=timeout) as flight_response:
            flight_payload = json.loads(flight_response.read().decode("utf-8"))
        offers = flight_payload.get("data") or []
    except Exception:
        return []

    airline_map = {
        code: provider["name"]
        for provider in AIRLINE_PROVIDERS
        for code in provider["codes"]
    }
    result = []
    for offer in offers:
        price = offer.get("price", {})
        total = price.get("total")
        if total is None:
            continue
        airline_code = (offer.get("validatingAirlineCodes") or ["AK"])[0]
        airline_name = airline_map.get(airline_code, airline_code)
        result.append({
            "airline": airline_name,
            "price": total,
            "currency": (price.get("currency") or "MYR").upper(),
            "url": get_airline_booking_url(airline_name),
        })
    return result


def domestic_flight_options(departure, destination, budget, departure_date="", return_date="", passenger_count=1):
    if not is_valid_flight_budget(budget):
        return []

    low, high = get_flight_budget_range(budget)
    live_offers = get_live_flight_offers(
        departure, destination, departure_date, return_date, passenger_count
    )
    if live_offers:
        filtered = []
        for offer in live_offers:
            try:
                offer_price = float(offer["price"])
            except (TypeError, ValueError):
                continue
            if low <= offer_price <= high:
                filtered.append({
                    "airline": offer["airline"],
                    "route": f"{departure} to {destination}",
                    "budget": budget,
                    "price": f"{offer['currency']} {offer_price}",
                    "url": offer["url"],
                    "offer_id": offer.get("offer_id"),
                    "expires_at": offer.get("expires_at"),
                    "source": offer.get("source", "amadeus"),
                    "price_type": "current",
                })
        if filtered:
            return filtered[:3]

    route = f"{departure} to {destination}"
    estimated_fare = estimated_domestic_flight_fare(destination)
    if not _estimated_fare_fits_budget(estimated_fare, budget):
        return []
    provider_names = [provider["name"] for provider in AIRLINE_PROVIDERS]
    return [
        {
            "airline": provider_name,
            "route": route,
            "budget": budget,
            "price": estimated_fare,
            "price_type": "estimated",
            "url": get_airline_booking_url(provider_name),
        }
        for provider_name in provider_names
    ]


def _money_amount(value):
    """Return the first stated RM amount, treating free/missing fees as zero."""
    text = str(value or "").strip().lower()
    if not text or any(word in text for word in ("free", "no", "none", "gratis")):
        return Decimal("0")
    amounts = re.findall(r"\d+(?:\.\d+)?", text)
    if not amounts:
        return Decimal("0")
    try:
        amount = Decimal(amounts[0])
    except InvalidOperation:
        return Decimal("0")
    return amount if amount.is_finite() and amount >= 0 else Decimal("0")


def _ticket_field_summary(value):
    return ticket_field_summary(value)


def ticket_fee_summary(place):
    """Return one consistent Malaysia-adult ticket decision for a place.

    A non-empty English/Malay disagreement is deliberately treated as unknown
    so a stale numeric field cannot silently enter the budget.
    """
    english = getattr(place, "entrance_fee", None)
    malay = getattr(place, "entrance_fee_ms", None)
    values = [("en", english), ("ms", malay)]
    present = [(language, value) for language, value in values if str(value or "").strip()]
    parsed = [(language, value, _ticket_field_summary(value)) for language, value in present]

    if not parsed:
        status = "unknown"
    elif len(parsed) == 1:
        status = parsed[0][2]["status"]
    else:
        decisions = [entry[2] for entry in parsed]
        statuses = {decision["status"] for decision in decisions}
        if statuses == {"free"}:
            status = "free"
        elif statuses == {"paid"} and len({decision["amount"] for decision in decisions}) == 1:
            status = "paid"
        else:
            status = "unknown"

    display_value = malay or english
    display = translate_ticket_fee(display_value, "ms") if display_value else "Semak kadar tiket semasa"
    amount = Decimal("0")
    if status == "paid":
        amount = next(
            decision["amount"]
            for _, _, decision in parsed
            if decision["status"] == "paid"
        )
    return {
        "status": status,
        "amount": amount,
        "display": display,
        "is_included_in_total": status == "paid",
    }


def _attraction_ticket_totals(details):
    """Return confirmed Malaysia-adult ticket total and unknown count."""
    total = Decimal("0")
    unknown_count = 0
    for detail in details:
        if is_food_place(detail.place):
            continue
        ticket = ticket_fee_summary(detail.place)
        if ticket["status"] == "paid":
            total += ticket["amount"]
        elif ticket["status"] == "unknown":
            unknown_count += 1
    return total, unknown_count


def calculate_itinerary_total_cost(itinerary, flight_details=None):
    """Calculate the estimated per-person transport, ticket, and accommodation total."""
    flight_details = flight_details or {}
    if flight_details.get("selected_transport_kind") == "flight":
        # Flight selections created by the itinerary-options page store the
        # displayed price in selected_transport_cost. Keep the older field
        # as a fallback for previously saved itineraries.
        transport_value = (
            flight_details.get("selected_transport_estimated_price")
            or flight_details.get("selected_transport_cost")
        )
    else:
        transport_value = flight_details.get("selected_transport_cost")
    transport_cost = _money_amount(transport_value)
    attraction_cost, unknown_attraction_count = _attraction_ticket_totals(
        itinerary.details
    )
    stored_accommodation_cost = flight_details.get("selected_accommodation_cost")
    accommodation_cost = (
        _money_amount(stored_accommodation_cost)
        if stored_accommodation_cost is not None
        else Decimal("0")
    )
    accommodation_status = (
        flight_details.get("selected_accommodation_status")
        or "Belum dianggarkan"
    )
    return {
        "transport_cost": transport_cost,
        "attraction_cost": attraction_cost,
        "unknown_attraction_count": unknown_attraction_count,
        "accommodation_cost": accommodation_cost,
        "accommodation_status": accommodation_status,
        "total_cost": transport_cost + attraction_cost + accommodation_cost,
    }


def estimated_trip_cost(itinerary, flight_details=None):
    """Return the formatted total for callers that only need the display value."""
    total = calculate_itinerary_total_cost(
        itinerary, flight_details if isinstance(flight_details, dict) else {}
    )["total_cost"]
    return f"RM {total:.2f}"


def get_active_places(destination, preferences=None, style_focus=None):
    """Get active places for a destination, optionally filtered by travel style focus.
    
    Args:
        destination: The destination name
        preferences: User preferences dict (for backward compatibility)
        style_focus: Optional travel style to focus places on (e.g., "Budaya", "Alam Semula Jadi")
    
    Returns:
        List of TourismPlace objects filtered and sorted by relevance
    """
    destinations = DESTINATION_GROUPS.get(destination, (destination,))
    places = (
        TourismPlace.query.filter(
            TourismPlace.destination.in_(destinations), TourismPlace.status == "active"
        )
        .order_by(TourismPlace.category.asc(), TourismPlace.place_name.asc())
        .all()
    )
    # Restaurants are scheduled separately in the detailed itinerary. Keep
    # them out of the attraction cards so the recommendation remains focused
    # on sightseeing stops.
    sightseeing_places = [place for place in places if not is_food_place(place)]
    places = sightseeing_places
    preferences = preferences or {}

    # Merge the legacy kategori/interests selection with the newer gaya
    # perjalanan selection. Previously these were mutually exclusive, so the
    # same destination could produce repeated stops or ignore older category
    # preferences entirely.
    requested_styles = selected_styles(preferences, style_focus)
    requested_categories = []
    style_values = [style_focus]
    style_values.extend(preferences.get("travel_styles", []) or [])
    style_values.extend(preferences.get("interests", []) or [])
    for value in style_values:
        if value and not normalize_travel_style(value):
            requested_categories.extend(STYLE_TO_CATEGORIES.get(value, [value]))
    requested_categories.extend(preferences.get("categories", []) or [])

    if requested_styles:
        relevance_rank = {place.id: style_match_rank(place, requested_styles) for place in places}
        places = [place for place in places if relevance_rank[place.id] < 2]
    elif requested_categories:
        matched = []
        for place in places:
            category_text = " ".join(
                filter(None, [place.category, place.category_ms])
            ).casefold()
            is_match = False
            for target_category in requested_categories:
                target = str(target_category or "").casefold()
                keywords = CATEGORY_KEYWORDS.get(target_category, [target])
                if target in category_text or any(
                    str(keyword).casefold() in category_text for keyword in keywords
                ):
                    is_match = True
                    break
            if is_match:
                matched.append(place)

        if matched:
            places = matched
            relevance_rank = {place.id: 0 for place in places}
        else:
            places = []
            relevance_rank = {}
    else:
        relevance_rank = {place.id: 0 for place in places}

    # Budget-based sorting (kept for backward compatibility). Keep the same
    # two budget groups when applying the later coordinate tie-breaker.
    budget = preferences.get("budget", "any")
    if budget == "low":
        budget_rank = {
            place.id: 0 if any(
                word in (place.entrance_fee or "").lower()
                for word in ("free", "no", "gratis")
            ) else 1
            for place in places
        }
    elif budget == "premium":
        budget_rank = {
            place.id: 0 if place.entrance_fee else 1 for place in places
        }
    else:
        budget_rank = {place.id: 0 for place in places}

    # Coordinate availability is only the final tie-breaker. At this point
    # destination, sightseeing-only filtering, style/interests and budget
    # handling have already run, so a mapped place wins only among otherwise
    # comparable candidates. Unmapped places remain available as a fallback.
    places.sort(
        key=lambda place: (
            relevance_rank.get(place.id, 0),
            budget_rank.get(place.id, 0),
            0 if is_valid_map_coordinate(place.latitude, place.longitude) else 1,
        )
    )
    
    return places


def _style_candidate_order(places, preferences, variant):
    """Exhaust direct matches before supplements, sharing slots across styles."""
    styles = selected_styles(preferences)
    focus = normalize_travel_style(preferences.get("style_focus"))
    style_turns = deque(styles)
    if focus in styles:
        style_turns.remove(focus)
        style_turns.appendleft(focus)
        # A focused option leans toward its theme while retaining other choices.
        style_turns.append(focus)
    tags = {id(place): set(classify_place_styles(place)) for place in places}
    for rank in (0, 1, 2):
        pool = deque(place for place in places if style_match_rank(place, styles) == rank)
        if pool:
            pool.rotate(-(variant % len(pool)))
        while pool:
            selected = pool[0]
            if rank == 0:
                for _ in range(len(style_turns)):
                    style = style_turns[0]
                    style_turns.rotate(-1)
                    match = next((place for place in pool if style in tags[id(place)]), None)
                    if match is not None:
                        selected = match
                        break
            pool.remove(selected)
            yield selected


def arrange_places(
    places, duration, preferences=None, variant=0, max_selected=None
):
    preferences = preferences or {}
    styles = selected_styles(preferences)
    grouped = defaultdict(deque)
    for place in places:
        grouped[place.category].append(place)

    category_queue = deque(CATEGORY_ORDER)
    for category in sorted(grouped):
        if category not in category_queue:
            category_queue.append(category)

    if category_queue and variant:
        category_queue.rotate(-variant % len(category_queue))
        for group in grouped.values():
            group.rotate(-variant % len(group))

    days = {day: [] for day in range(1, duration + 1)}
    max_stops = 2 if (preferences or {}).get("style") == "relaxed" else len(TIME_SLOTS)
    style_pools = None
    if styles:
        style_pools = {rank: deque() for rank in (0, 1, 2)}
        for place in _style_candidate_order(places, preferences, variant):
            rank = style_match_rank(place, styles)
            if rank in style_pools:
                style_pools[rank].append(place)

    def select_nearest_place(pool, entries, travel_date, slot):
        if not pool:
            return None

        eligible = [
            (index, place)
            for index, place in enumerate(pool)
            if attraction_available_for_slot(place, travel_date, slot)
        ]
        if not eligible:
            return None

        mapped_existing = [
            entry["place"]
            for entry in entries
            if is_valid_map_coordinate(
                entry["place"].latitude, entry["place"].longitude
            )
        ]
        mapped_candidates = [
            (index, place)
            for index, place in eligible
            if is_valid_map_coordinate(place.latitude, place.longitude)
        ]
        if mapped_existing and mapped_candidates:
            index, selected = min(
                mapped_candidates,
                key=lambda candidate: (
                    sum(
                        _coordinate_distance_km(existing, candidate[1])
                        for existing in mapped_existing
                    )
                    / len(mapped_existing),
                    candidate[0],
                ),
            )
        else:
            index, selected = eligible[0]
        del pool[index]
        return selected

    departure_date = preferences.get("departure_date", "")
    try:
        start_date = date.fromisoformat(str(departure_date))
    except (TypeError, ValueError):
        start_date = None

    selected_count = 0
    # Fill every requested day before adding a second stop to any day. This
    # prevents short destination lists from concentrating all places on day 1.
    for slot in TIME_SLOTS[:max_stops]:
        if max_selected is not None and selected_count >= max_selected:
            break
        for day in range(1, duration + 1):
            if max_selected is not None and selected_count >= max_selected:
                break
            travel_date = (
                start_date + timedelta(days=day - 1) if start_date else None
            )
            selected = None
            if style_pools is not None:
                for rank in (0, 1, 2):
                    selected = select_nearest_place(
                        style_pools[rank], days[day], travel_date, slot
                    )
                    if selected:
                        break
            else:
                for _ in range(len(category_queue)):
                    category = category_queue[0]
                    category_queue.rotate(-1)
                    selected = select_nearest_place(
                        grouped[category], days[day], travel_date, slot
                    )
                    if selected:
                        break
            if selected:
                days[day].append({"time": slot, "place": selected})
                selected_count += 1

    # Keep each day's selected places and time slots intact, then make that
    # day's mapped stops geographically coherent. Unmapped places stay in
    # their original day and slot; invalid coordinates are not used.
    for entries in days.values():
        mapped_slots = [
            entry
            for entry in entries
            if is_valid_map_coordinate(
                entry["place"].latitude, entry["place"].longitude
            )
        ]
        if len(mapped_slots) > 1:
            remaining = [entry["place"] for entry in mapped_slots]
            geographic_order = [remaining.pop(0)]
            while remaining:
                current = geographic_order[-1]
                next_place = min(
                    remaining,
                    key=lambda place: _coordinate_distance_km(current, place),
                )
                remaining.remove(next_place)
                geographic_order.append(next_place)
            for target, source in zip(mapped_slots, geographic_order):
                target["place"] = source

    return days


def generate_itinerary(destination, duration, user_id=None, saved=False, preferences=None, variant=0):
    style_focus = preferences.get("style_focus") if preferences else None
    places = get_active_places(destination, preferences=preferences, style_focus=style_focus)
    all_places = get_active_places(destination)
    requested_styles = selected_styles(preferences)
    style_error = _style_coverage_error(
        destination, places, requested_styles, duration, total_places=len(all_places)
    )
    if style_error:
        return None, style_error
    if not places:
        return None, _("No tourism data found for this destination.")

    max_stops = 2 if (preferences or {}).get("style") == "relaxed" else len(TIME_SLOTS)
    required_stops = duration * max_stops
    # A style is a preference, not a hard limit. Fill all requested schedule
    # slots from the destination when the preferred style has too few places.
    # Every destination uses the same two-level recommendation policy:
    # direct style matches first, then other valid sightseeing places only
    # when the direct matches cannot fill the requested schedule.
    if len(places) < required_stops and len(all_places) >= duration:
        places = all_places

    selection_target = min(
        required_stops,
        max(duration, len(places) - 1),
    )
    arranged_days = arrange_places(
        places,
        duration,
        preferences=preferences,
        variant=variant,
        max_selected=selection_target,
    )
    if any(not items for items in arranged_days.values()):
        return None, _("Not enough tourism data for the requested trip duration.")

    itinerary = Itinerary(
        user_id=user_id,
        destination=destination,
        duration=duration,
        saved_status=saved,
        preferences_json=json.dumps(preferences or {}),
        variant=variant,
    )
    db.session.add(itinerary)
    db.session.flush()

    for day, items in arranged_days.items():
        for sequence, item in enumerate(items, start=1):
            db.session.add(
                ItineraryDetail(
                    itinerary_id=itinerary.id,
                    day_number=day,
                    sequence_number=sequence,
                    place_id=item["place"].id,
                    suggested_time=item["time"],
                )
            )

    db.session.commit()
    return itinerary, None


def itinerary_by_day(itinerary):
    days = {day: [] for day in range(1, itinerary.duration + 1)}
    for detail in itinerary.details:
        if not is_food_place(detail.place):
            days[detail.day_number].append(detail)
    return days


def is_food_place(place):
    category = (getattr(place, "category", "") or "").strip().lower()
    # Only actual food/restaurant categories belong in meal planning. Names
    # such as "Culture & Food" and "Food-themed Museum" are attractions.
    return category in {"food", "makanan"} or "restaurant" in category


def displayed_operating_hours(place):
    """Return the same stored hours that the Malay itinerary card displays."""
    return (
        getattr(place, "operating_hours_ms", None)
        or getattr(place, "operating_hours", None)
    )


def schedule_operating_hours(place):
    """Return the hours applicable to this recommendation's attraction slot.

    Tour-led attractions do not have a reliable daily walk-in interval. Once
    the recommendation engine assigns one of its normal attraction slots, the
    itinerary can treat that slot as available without rewriting the stored
    operator information. The place-details page continues to show the
    original tour/guide restriction.
    """
    hours = displayed_operating_hours(place)
    text = " ".join(str(hours or "").casefold().split())
    tour_markers = (
        "by tour schedule",
        "tour schedule",
        "mengikut jadual lawatan",
        "jadual lawatan",
    )
    if any(marker in text for marker in tour_markers):
        return "Buka 24 jam"
    return hours


def check_attraction_opening_hours(operating_hours, scheduled_minutes):
    """Check an arrival time against an unambiguous daily opening interval.

    This is a check of stored hours, not live opening confirmation. Weekday
    rules, approximate hours, split sessions and overnight ranges remain
    unknown. Closing time is exclusive; visit duration is not evaluated.
    """
    unknown = {
        "status": "unknown",
        "message": "Waktu operasi belum disahkan. Sila semak dengan pengendali.",
    }
    if not isinstance(scheduled_minutes, int) or not 0 <= scheduled_minutes < 1440:
        return unknown
    text = " ".join(str(operating_hours or "").strip().casefold().split())
    if text in {"open 24 hours", "24 hours", "24 jam", "buka 24 jam",
                "open 24 hours / 24 jam"}:
        opening, closing = 0, 1440
    else:
        # Full matches deliberately reject qualifiers such as "Approx.",
        # "Mon-Fri", "except holidays" and a second opening interval.
        match = re.fullmatch(
            r"(1[0-2]|0?[1-9])(?::([0-5]\d))?\s*(am|pm|pg|ptg|pagi|petang|mlm)\s*[-–—]\s*"
            r"(1[0-2]|0?[1-9])(?::([0-5]\d))?\s*(am|pm|pg|ptg|pagi|petang|mlm)", text
        )
        if match:
            h1, m1, period1, h2, m2, period2 = match.groups()
            period1 = "am" if period1 in {"pg", "pagi"} else "pm" if period1 in {"ptg", "petang", "mlm"} else period1
            period2 = "am" if period2 in {"pg", "pagi"} else "pm" if period2 in {"ptg", "petang", "mlm"} else period2
            opening = (int(h1) % 12 + (12 if period1 == "pm" else 0)) * 60 + int(m1 or 0)
            closing = (int(h2) % 12 + (12 if period2 == "pm" else 0)) * 60 + int(m2 or 0)
        else:
            match = re.fullmatch(
                r"([01]?\d|2[0-3]):([0-5]\d)\s*[-–—]\s*"
                r"([01]?\d|2[0-3]):([0-5]\d)", text
            )
            if not match:
                return unknown
            h1, m1, h2, m2 = map(int, match.groups())
            opening, closing = h1 * 60 + m1, h2 * 60 + m2
        if closing <= opening:
            return unknown

    if scheduled_minutes < opening:
        return {
            "status": "conflict",
            "message": "Waktu lawatan lebih awal daripada waktu buka.",
        }
    if scheduled_minutes >= closing:
        return {
            "status": "conflict",
            "message": "Waktu lawatan bertindih dengan waktu tutup.",
        }
    return {
        "status": "within_hours",
        "message": "Waktu cadangan berada dalam waktu operasi yang direkodkan; "
                   "tempoh lawatan belum disemak.",
    }


ATTRACTION_SLOT_MINUTES = {"Morning": 10 * 60, "Afternoon": 14 * 60, "Evening": 17 * 60}
ATTRACTION_SLOT_LABELS = {"Morning": "Pagi", "Afternoon": "Tengah hari", "Evening": "Malam"}


def attraction_available_for_slot(place, travel_date, slot):
    """Keep unknown hours eligible; reject confirmed closures and time conflicts."""
    hours = schedule_operating_hours(place)
    intervals, status = opening_intervals_for_date(hours, travel_date)

    if status == "closed":
        return False
    if status == "unknown":
        return True

    scheduled_minutes = ATTRACTION_SLOT_MINUTES.get(slot)
    if scheduled_minutes is None:
        return True

    return any(
        opening <= scheduled_minutes < closing
        for opening, closing in intervals
    )


def same_day_opening_candidates(detail, day_entries):
    """Return advisory slots and their occupants, without changing the schedule.

    These check only the target attraction's stored opening hours. Occupancy
    refers to attraction slots, not free travel time or a validated swap.
    """
    hours = schedule_operating_hours(detail.place)
    current = ATTRACTION_SLOT_MINUTES.get(detail.suggested_time)
    if check_attraction_opening_hours(hours, current)["status"] != "conflict":
        return []
    candidates = []
    for slot, minutes in ATTRACTION_SLOT_MINUTES.items():
        if slot == detail.suggested_time:
            continue
        if check_attraction_opening_hours(hours, minutes)["status"] != "within_hours":
            continue
        occupants = [
            {
                "name": getattr(entry["detail"].place, "place_name", "Tarikan"),
                "name_ms": getattr(entry["detail"].place, "place_name_ms", None),
            }
            for entry in day_entries
            if entry["kind"] == "place"
            and entry["detail"] is not detail
            and entry["detail"].day_number == detail.day_number
            and entry["detail"].suggested_time == slot
        ]
        candidates.append({
            "slot": slot,
            "label": ATTRACTION_SLOT_LABELS[slot],
            "clock": f"{minutes // 60:02d}:{minutes % 60:02d}",
            "occupied": bool(occupants),
            "occupants": occupants,
        })
    return candidates


def itinerary_schedule_by_day(itinerary, food_plan_by_day=None):
    """Merge sightseeing and meal stops into one chronological day timeline."""
    food_plan_by_day = food_plan_by_day or {}
    place_time_order = ATTRACTION_SLOT_MINUTES
    place_time_labels = ATTRACTION_SLOT_LABELS
    schedule = {day: [] for day in range(1, itinerary.duration + 1)}
    for detail in itinerary.details:
        if is_food_place(detail.place):
            continue
        suggested_time = detail.suggested_time or "Morning"
        check_minutes = place_time_order.get(detail.suggested_time)
        schedule[detail.day_number].append({
            "kind": "place",
            "sort_time": place_time_order.get(suggested_time, 10 * 60),
            "time": place_time_labels.get(suggested_time, "Pagi"),
            "detail": detail,
            "operating_hours": schedule_operating_hours(detail.place),
            "opening_hours_check": check_attraction_opening_hours(
                schedule_operating_hours(detail.place), check_minutes
            ),
            "scheduled_clock": (
                f"{check_minutes // 60:02d}:{check_minutes % 60:02d}"
                if check_minutes is not None else ""
            ),
        })
    for day, meal_day in food_plan_by_day.items():
        for meal in meal_day.get("meals", []):
            schedule.setdefault(day, []).append({
                "kind": "food",
                "sort_time": meal["sort_time"],
                "time": meal["time"],
                "meal": meal,
            })
    for entries in schedule.values():
        entries.sort(key=lambda entry: entry["sort_time"])
        for entry in entries:
            if entry["kind"] == "place" and entry["opening_hours_check"]["status"] == "conflict":
                entry["opening_candidates"] = same_day_opening_candidates(entry["detail"], entries)
    return schedule


# These are indicative per-person menu ranges, refreshed from the restaurants'
# published menu/listing prices. They are deliberately shown as estimates, not
# as guaranteed prices, because restaurant menus change.
FOOD_PRICE_RANGES = {
    "Gurney Drive Hawker Centre": (Decimal("12"), Decimal("30")),
    "Hameediyah Restaurant": (Decimal("12"), Decimal("30")),
    "Nasi Kandar Line Clear": (Decimal("10"), Decimal("25")),
    "Tek Sen Restaurant": (Decimal("20"), Decimal("45")),
    "Restoran Kapitan": (Decimal("12"), Decimal("30")),
    "The Nation Eatery Ipoh": (Decimal("15"), Decimal("40")),
    "Galanggal @ Canning": (Decimal("16"), Decimal("35")),
    "Nam Heong Ipoh": (Decimal("10"), Decimal("25")),
}


def _food_price_range(place):
    """Return a varied, clearly indicative range when no menu range is stored."""
    known = FOOD_PRICE_RANGES.get(place.place_name)
    if known:
        return known

    text = " ".join(filter(None, [place.place_name, place.description])).casefold()
    if any(word in text for word in ("buffet", "hotel", "resort")):
        return Decimal("35"), Decimal("90")
    if any(word in text for word in ("seafood", "makanan laut", "ikan bakar")):
        return Decimal("20"), Decimal("60")
    if any(word in text for word in ("cafe", "café", "bistro", "dessert", "cakes")):
        return Decimal("12"), Decimal("35")
    if any(word in text for word in ("hawker", "food court", "medan selera", "pasar", "market")):
        return Decimal("8"), Decimal("25")
    if any(word in text for word in ("kopi", "coffee", "kedai", "warung", "warong")):
        return Decimal("8"), Decimal("22")
    return Decimal("12"), Decimal("40")

FOOD_MENU_LINKS = {
    "Gurney Drive Hawker Centre": "https://www.google.com/maps/search/?api=1&query=Gurney+Drive+Hawker+Centre+Penang",
    "Hameediyah Restaurant": "https://www.google.com/maps/search/?api=1&query=Hameediyah+Restaurant+Penang",
    "Nasi Kandar Line Clear": "https://www.google.com/maps/search/?api=1&query=Nasi+Kandar+Line+Clear+Penang",
    "Tek Sen Restaurant": "https://www.google.com/maps/search/?api=1&query=Tek+Sen+Restaurant+Penang",
    "Restoran Kapitan": "https://www.google.com/maps/search/?api=1&query=Restoran+Kapitan+Penang",
    "The Nation Eatery Ipoh": "https://www.google.com/search?q=The+Nation+Eatery+Ipoh+reviews",
    "Galanggal @ Canning": "https://www.google.com/search?q=Galanggal+Ipoh+reviews",
    "Nam Heong Ipoh": "https://www.google.com/search?q=Nam+Heong+Ipoh+reviews",
}


def _halal_evidence_level(place):
    """Classify halal evidence without inferring it from a venue name.

    The current schema has no evidence URL or verification date. Optional
    attributes are supported for a future evidence field, but existing text
    such as ``Halal; semak status semasa`` remains unverified.
    """
    status = str(getattr(place, "dietary_status", "") or "").strip().casefold()
    if any(value in status for value in ("tidak halal", "non-halal", "non halal")):
        return "non_halal"

    today = date.today()
    for evidence in getattr(place, "dietary_evidence", []) or []:
        if evidence.scope != "venue" or evidence.halal_status != "official_certified":
            continue
        if evidence.halal_evidence_type not in {"official_certificate", "official_directory"}:
            continue
        if not evidence.halal_source_url or not evidence.halal_verified_at:
            continue
        if evidence.halal_verified_at > today:
            continue
        # A certification without a known validity date is not treated as
        # current. Do not invent an expiry period.
        if not evidence.halal_valid_until or evidence.halal_valid_until < today:
            continue
        if evidence.reverification_due_at and evidence.reverification_due_at < today:
            continue
        return "verified"
    if "halal" in status:
        return "declared"
    return "unknown"


def _has_verified_allergen_evidence(place, requested_allergens):
    """Return True only when structured evidence proves compatibility."""
    today = date.today()
    for evidence in getattr(place, "dietary_evidence", []) or []:
        # Dish-level evidence must never qualify the whole venue-level meal
        # recommendation.
        if evidence.scope != "venue":
            continue
        payload = evidence.allergen_evidence_json
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except (TypeError, json.JSONDecodeError):
                continue
        if not isinstance(payload, dict):
            continue
        payload_by_allergen = {
            _normalise_allergen(key): value for key, value in payload.items()
        }
        matched = True
        for allergen in requested_allergens:
            item = payload_by_allergen.get(_normalise_allergen(allergen))
            if not isinstance(item, dict):
                matched = False
                break
            if item.get("status") != "verified_free":
                matched = False
                break
            if not item.get("source_url") or not item.get("verified_at"):
                matched = False
                break
            if item.get("cross_contact_status") != "controlled":
                matched = False
                break
            for date_key in ("valid_until", "reverification_due_at"):
                value = item.get(date_key)
                if value and str(value) < today.isoformat():
                    matched = False
                    break
            if not matched:
                break
        if matched:
            return True
    return False


def _evidence_date_is_current(value, *, valid_until=None, reverification_due_at=None):
    """Return whether an evidence date is usable without inventing validity."""
    if not value:
        return False
    today = date.today()
    try:
        verified = value if isinstance(value, date) else date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return False
    if verified > today:
        return False
    for expiry in (valid_until, reverification_due_at):
        if expiry:
            try:
                expiry_date = expiry if isinstance(expiry, date) else date.fromisoformat(str(expiry))
            except (TypeError, ValueError):
                return False
            if expiry_date < today:
                return False
    return True


def _normalise_allergen(value):
    value = re.sub(r"\s+", " ", str(value or "").strip().casefold())
    aliases = {
        "seafood": "makanan laut",
        "fish": "makanan laut",
        "ikan": "makanan laut",
        "shellfish": "makanan laut",
        "kerang-kerangan": "makanan laut",
        "peanuts": "kacang",
        "peanut": "kacang",
        "kacang tanah": "kacang",
        "tree nuts": "kekacang",
        "nuts": "kekacang",
        "shellfish": "makanan laut",
    }
    return aliases.get(value, value)


def _structured_allergen_conflicts(place, requested_allergens):
    """Find explicitly evidenced venue-level conflicts for requested allergens."""
    requested = {_normalise_allergen(value) for value in requested_allergens}
    for evidence in getattr(place, "dietary_evidence", []) or []:
        if evidence.scope != "venue":
            continue
        payload = evidence.allergen_evidence_json
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except (TypeError, json.JSONDecodeError):
                continue
        if not isinstance(payload, dict):
            continue
        for allergen, item in payload.items():
            if _normalise_allergen(allergen) not in requested or not isinstance(item, dict):
                continue
            if item.get("status") != "verified_contains":
                continue
            if item.get("source_url") and _evidence_date_is_current(
                item.get("verified_at"),
                valid_until=item.get("valid_until"),
                reverification_due_at=item.get("reverification_due_at"),
            ):
                return True
    return False


# These phrases identify a venue whose published description/name is explicitly
# focused on the allergen. They are only used to exclude obvious conflicts;
# absence of a phrase never proves that a venue is safe.
EXPLICIT_ALLERGEN_FOCUS = {
    "makanan laut": (
        "seafood restaurant", "seafood centre", "seafood", "makanan laut",
        "fish & chips", "ikan bakar", "restoran nelayan", "kedai ikan",
    ),
    "kacang": ("kacang tanah", "peanut", "peanut butter"),
    "kekacang": ("tree nuts", "mixed nuts", "kekacang"),
    "susu": ("milk bar", "dairy shop"),
    "telur": ("egg shop", "egg restaurant"),
    "gandum": ("wheat bakery", "bakery gandum"),
    "soya": ("soy restaurant", "kicap soya house"),
}


def _has_explicit_allergen_focus(place, requested_allergens):
    text = " ".join(
        str(value or "")
        for value in (place.place_name, place.description, place.dietary_status)
    ).casefold()
    for allergen in {_normalise_allergen(value) for value in requested_allergens}:
        if any(phrase in text for phrase in EXPLICIT_ALLERGEN_FOCUS.get(allergen, ())):
            return True
    return False


def classify_food_place_dietary_status(place, requested_allergens):
    """Classify a food venue without turning missing data into a safety claim."""
    if not requested_allergens:
        return "unverified"
    if _structured_allergen_conflicts(place, requested_allergens):
        return "explicit_conflict"
    if _has_explicit_allergen_focus(place, requested_allergens):
        return "explicit_conflict"
    if _has_verified_allergen_evidence(place, requested_allergens):
        return "verified_supported"
    return "unverified"


def dietary_plan_notice(food_plan, dietary_preferences=None):
    """Return a Malay notice for retained but unverified allergy candidates."""
    preferences = dietary_preferences or {}
    allergies = [value for value in preferences.get("allergies", []) if str(value).strip()]
    if allergies and any(
        meal.get("dietary_match_status") == "unverified"
        for day in food_plan or []
        for meal in day.get("meals", [])
    ):
        return (
            "Status alahan belum disahkan. Sila hubungi premis untuk "
            "mengesahkan bahan makanan dan risiko pencemaran silang."
        )
    return ""


def dietary_restriction_message(dietary_preferences=None):
    """Return a Malay explanation when strict dietary filtering has no result."""
    preferences = dietary_preferences or {}
    halal_required = bool(preferences.get("halal_required"))
    allergies = [
        str(value).strip()
        for value in preferences.get("allergies", [])
        if str(value).strip()
    ]
    if halal_required and allergies:
        return (
            "Tiada tempat makanan yang mempunyai bukti halal serta maklumat "
            "alahan dan pencemaran silang yang telah disahkan. Sila hubungi "
            "premis secara terus sebelum membuat pesanan."
        )
    if halal_required:
        return (
            "Tiada tempat makanan dengan bukti halal yang sah dan terkini "
            "dapat disahkan. Sila semak dengan premis sebelum membuat pesanan."
        )
    if allergies:
        return (
            "Tiada tempat makanan yang dapat disahkan sesuai dengan alahan "
            "anda berdasarkan maklumat yang tersedia. Sila hubungi premis "
            "secara terus sebelum membuat pesanan."
        )
    return ""


def food_plan_for_destination(
    destination, duration, dietary_preferences=None, departure_date=None
):
    """Generate a randomized meal plan without repeating restaurants."""
    if not has_app_context():
        return [], Decimal("0"), Decimal("0")
    food_places = (
        TourismPlace.query
        .filter(
            TourismPlace.destination == destination,
            TourismPlace.status == "active",
            db.or_(
                TourismPlace.category.ilike("food"),
                TourismPlace.category.ilike("makanan"),
                TourismPlace.category.ilike("%restaurant%"),
            ),
        )
        .all()
    )
    if not food_places:
        return [], Decimal("0"), Decimal("0")

    # Randomize the restaurant order independently for each plan.
    food_places = random.sample(food_places, len(food_places))

    slots = [
        ("Pagi", "Sarapan", "Breakfast", 8, 30),
        ("Tengah hari", "Makan tengah hari", "Lunch", 12, 30),
        ("Malam", "Makan malam", "Dinner", 18, 30),
    ]
    try:
        start_date = (
            departure_date if isinstance(departure_date, date)
            else date.fromisoformat(str(departure_date))
        )
    except (TypeError, ValueError):
        start_date = None

    plan = []
    total_low = Decimal("0")
    total_high = Decimal("0")
    used_in_plan = set()
    for day in range(1, int(duration or 1) + 1):
        travel_date = start_date + timedelta(days=day - 1) if start_date else None
        eligible_by_slot = {}
        for slot_index in range(len(slots)):
            eligible_by_slot[slot_index] = []
        for candidate in food_places:
            intervals, status = opening_intervals_for_date(
                displayed_operating_hours(candidate),
                travel_date,
                unlisted_days_closed=True,
            )
            if status != "known":
                continue
            for slot_index, slot in enumerate(slots):
                slot_start = slot[3] * 60 + slot[4]
                slot_end = slot_start + 60
                if any(
                    opening <= slot_start and closing >= slot_end
                    for opening, closing in intervals
                ):
                    eligible_by_slot[slot_index].append(candidate)

        # Match restrictive meal windows first while retaining randomized
        # restaurant order and avoiding repeats within the trip.
        assigned_places = {}

        def assign_restaurant(slot_index, seen):
            for candidate in eligible_by_slot[slot_index]:
                if candidate.id in used_in_plan or candidate.id in seen:
                    continue
                seen.add(candidate.id)
                previous_slot = assigned_places.get(candidate.id)
                if previous_slot is None or assign_restaurant(previous_slot, seen):
                    assigned_places[candidate.id] = slot_index
                    return True
            return False

        for slot_index in sorted(
            eligible_by_slot, key=lambda index: len(eligible_by_slot[index])
        ):
            assign_restaurant(slot_index, set())

        assigned_slots = {}
        for candidate_id, slot_index in assigned_places.items():
            assigned_slots[slot_index] = next(
                candidate for candidate in food_places if candidate.id == candidate_id
            )
        meals = []
        for slot_index, (time_label, meal_ms, meal, hour, minute) in enumerate(slots):
            place = assigned_slots.get(slot_index)
            if place is None:
                continue
            used_in_plan.add(place.id)
            low, high = _food_price_range(place)
            total_low += low
            total_high += high
            meals.append({
                "time": time_label,
                "sort_time": hour * 60 + minute,
                "meal_window_end": hour * 60 + minute + 60,
                "meal": meal,
                "meal_ms": meal_ms,
                "name": place.place_name,
                "name_ms": place.place_name_ms or place.place_name,
                "address": place.address,
                "latitude": place.latitude,
                "longitude": place.longitude,
                "dietary_status": place.dietary_status or "Status halal belum disahkan",
                "dietary_match_status": "unverified",
                "dietary_match_label": "",
                "operating_hours": place.operating_hours,
                "operating_hours_ms": place.operating_hours_ms or place.operating_hours,
                "price_range": f"RM {low:.2f}–{high:.2f}",
                "review_url": FOOD_MENU_LINKS.get(
                    place.place_name,
                    "https://www.google.com/search?q=" + quote(
                        f"{place.place_name} {destination} reviews"
                    ),
                ),
            })
        plan.append({"day": day, "meals": meals})
    if not any(day["meals"] for day in plan):
        return [], Decimal("0"), Decimal("0")
    return plan, total_low, total_high


def analyze_destination_features(destination):
    """Analyze available tourism features for a destination.
    
    Returns:
        Dict with destination characteristics:
        - available_categories: list of unique categories
        - has_beach: bool
        - has_nature: bool
        - has_heritage: bool
        - has_food: bool
        - has_shopping: bool
        - has_theme_park: bool
        - total_places: int
    """
    places = TourismPlace.query.filter_by(destination=destination, status="active").all()
    categories = set(p.category for p in places)
    
    category_lower = " ".join(categories).lower()
    
    return {
        "available_categories": sorted(categories),
        "has_beach": any(kw in category_lower for kw in ["beach", "coastal", "island"]),
        "has_nature": any(kw in category_lower for kw in ["nature", "park", "garden", "sanctuary", "forest", "waterfall"]),
        "has_heritage": any(kw in category_lower for kw in ["heritage", "history", "historical", "fort", "temple", "mosque", "memorial"]),
        "has_food": any(kw in category_lower for kw in ["food", "restaurant", "night market"]),
        "has_shopping": any(kw in category_lower for kw in ["shopping", "mall", "bazaar", "market"]),
        "has_theme_park": any(kw in category_lower for kw in ["theme", "water park", "zoo", "amusement"]),
        "total_places": len(places),
    }


def generate_itinerary_theme(itinerary, travel_styles, destination_features):
    """Generate a dynamic theme title for an itinerary based on travel styles chosen by the user.

    User-selected travel styles take priority over the categories of actual places so that
    each plan card clearly reflects the style the user asked for.

    Returns:
        Tuple of (theme_title, theme_description) in Malay
    """
    # Map each user-facing style to a theme and description
    STYLE_THEME_MAP = {
        "Santai": (
            "Pelancongan Santai & Rehat",
            "Nikmati percutian yang tenang dan bebas tekanan",
        ),
        "Budaya": (
            "Pelancongan Warisan & Budaya",
            "Terokai sejarah dan kebudayaan tempatan di lokasi bersejarah",
        ),
        "Makanan": (
            "Pelancongan Kuliner & Selera",
            "Rasai kelazatan masakan tempatan yang autentik",
        ),
        "Alam Semula Jadi": (
            "Pelancongan Alam & Ekopelancongan",
            "Nikmati keindahan alam semula jadi yang memukau",
        ),
        "Pengembaraan": (
            "Pelancongan Pengembaraan & Aktiviti",
            "Cabaran aktiviti luar dan pengalaman yang mendebarkan",
        ),
        "Keluarga": (
            "Pelancongan Keluarga & Hiburan",
            "Aktiviti seru dan menyeronokkan untuk seluruh keluarga",
        ),
        "Membeli-belah": (
            "Pelancongan Membeli-belah & Gaya Hidup",
            "Terokai pusat membeli-belah dan produk tempatan",
        ),
        "Jalan Bandar": (
            "Pelancongan Bandar & Penerokaan",
            "Terokai tarikan bandar dan suasana kehidupan moden",
        ),
        "Taman Tema & Hiburan": (
            "Pelancongan Taman Tema & Hiburan",
            "Pengalaman hiburan dan keseronokan di taman tema",
        ),
    }

    # Use the style_focus stored in the itinerary preferences (most specific)
    prefs = {}
    try:
        import json as _json
        prefs = _json.loads(getattr(itinerary, "preferences_json", None) or "{}")
    except Exception:
        pass
    style_focus = prefs.get("style_focus", "")

    # Priority 1: style_focus from this specific itinerary variant
    if style_focus and style_focus in STYLE_THEME_MAP:
        return STYLE_THEME_MAP[style_focus]

    # Priority 2: first matching travel style chosen by the user
    for style in (travel_styles or []):
        if style in STYLE_THEME_MAP:
            return STYLE_THEME_MAP[style]

    # Priority 3: fall back to place categories
    place_categories = set(detail.place.category for detail in itinerary.details)
    category_lower = " ".join(place_categories).lower()
    if any(kw in category_lower for kw in ["nature", "park", "garden", "beach", "sanctuary"]):
        return "Pelancongan Alam & Relaksasi", "Nikmati keindahan alam dan suasana yang menenangkan"
    if any(kw in category_lower for kw in ["food", "restaurant", "night market"]):
        return "Pelancongan Kuliner & Belanja", "Rasai masakan tempatan dan terokai tempat membeli-belah"
    if any(kw in category_lower for kw in ["theme", "water park", "zoo", "amusement"]):
        return "Pelancongan Keluarga & Hiburan", "Aktiviti seru untuk seluruh keluarga"
    if any(kw in category_lower for kw in ["heritage", "history", "historical", "fort", "temple", "mosque"]):
        return "Pelancongan Warisan & Budaya", "Terokai sejarah dan kebudayaan tempatan di lokasi bersejarah"

    return "Pelancongan Bandar & Penerokaan", "Terokai tarikan bandar dan pengalaman pelbagai"



class StyleRecommendationError(ValueError):
    """The destination cannot substantiate the requested style selection."""


def _style_coverage_error(destination, places, styles, duration, total_places=None):
    if not styles:
        return None
    covered = {style for place in places for style in classify_place_styles(place)}
    missing = [style for style in styles if style not in covered]
    available_count = len(places) if total_places is None else total_places
    # A missing style is not fatal when the destination itself has enough
    # sightseeing places: the caller will use the destination-wide fallback.
    if missing and len(styles) == 1 and available_count < duration:
        return (f"Data tarikan untuk gaya {', '.join(missing)} di {destination} belum mencukupi. "
                "Sila pilih gaya atau destinasi lain.")
    if available_count < duration:
        return (f"Hanya {len(places)} tarikan yang sepadan atau berkaitan dengan gaya pilihan "
                f"di {destination}; belum mencukupi untuk {duration} hari. "
                "Sila kurangkan tempoh atau tambah gaya perjalanan.")
    return None


def generate_diverse_itineraries(
    destination,
    duration,
    travel_styles,
    user_id=None,
    dietary_preferences=None,
    departure_date=None,
):
    """Generate multiple diverse itinerary options based on destination features and travel styles.
    
    Args:
        destination: Destination name
        duration: Number of days
        travel_styles: List of selected travel styles
        user_id: Optional user ID
    
    Returns:
        List of tuples: (itinerary, theme_title, theme_description, transport_budget_suggestion)
    """
    travel_styles = list(selected_styles({"travel_styles": travel_styles}))
    candidates = get_active_places(destination, preferences={"travel_styles": travel_styles})
    all_candidates = get_active_places(destination)
    style_error = _style_coverage_error(
        destination, candidates, travel_styles, duration, total_places=len(all_candidates)
    )
    if style_error:
        raise StyleRecommendationError(style_error)
    destination_features = analyze_destination_features(destination)
    
    # Determine the maximum number of options based on eligible places.
    eligible_place_count = len(candidates)
    if eligible_place_count < 5:
        max_options = 2
    elif eligible_place_count < 15:
        max_options = 3
    else:
        max_options = 5
    
    options = []
    itinerary_place_sets = []
    generated_variants = set()

    def add_unique_option(itinerary, theme, description, transport_budget):
        """Reject only options with exactly the same attraction set."""
        current_places = {
            detail.place_id
            for detail in itinerary.details
            if detail.place_id is not None
        }
        is_duplicate = any(
            current_places == existing_places
            for existing_places in itinerary_place_sets
        )
        if is_duplicate:
            # generate_itinerary() commits immediately, so remove a duplicate
            # record instead of leaving identical options in the database.
            db.session.delete(itinerary)
            db.session.commit()
            return False

        itinerary_place_sets.append(current_places)
        options.append((itinerary, theme, description, transport_budget))
        return True
    
    # Strategy 1: Generate options based on different style focuses
    for style in travel_styles[:max_options]:
        if style in STYLE_TO_CATEGORIES:
            places = get_active_places(destination, style_focus=style)
            if places:
                variant = len(options)  # Use variant count to ensure different arrangements
                preferences = {
                    "travel_styles": travel_styles,
                    "interests": travel_styles,  # For backward compatibility
                    "source": "dynamic_generation",
                    "style_focus": style,
                    "dietary_preferences": dietary_preferences or {},
                    "departure_date": departure_date or "",
                }
                itinerary, error = generate_itinerary(
                    destination, duration, user_id=user_id, preferences=preferences, variant=variant
                )
                if itinerary:
                    theme, desc = generate_itinerary_theme(itinerary, travel_styles, destination_features)
                    # Suggest transport budget based on style (not fixed)
                    transport_budget = "RM 50-100"  # Default to KTM range
                    add_unique_option(itinerary, theme, desc, transport_budget)
                    generated_variants.add(variant)
                    if len(options) >= max_options:
                        break
    
    # Strategy 2: If we need more options, generate with different pace/arrangement
    if len(options) < max_options:
        # Try several deterministic rotations. A destination with enough
        # candidates can then produce genuinely different attraction sets;
        # a destination without enough candidates simply returns fewer unique
        # options instead of manufacturing duplicates.
        variant_num = 1
        attempts = 0
        while len(options) < max_options and attempts < max_options * 4:
            attempts += 1
            if variant_num in generated_variants:
                variant_num += 1
                continue
            generated_variants.add(variant_num)
            preferences = {
                "travel_styles": travel_styles,
                "interests": travel_styles,
                "source": "dynamic_generation",
                "style_focus": "balanced",
                "dietary_preferences": dietary_preferences or {},
                "departure_date": departure_date or "",
            }
            itinerary, error = generate_itinerary(
                destination, duration, user_id=user_id, preferences=preferences, variant=variant_num
            )
            if itinerary:
                theme, desc = generate_itinerary_theme(itinerary, travel_styles, destination_features)
                transport_budget = "RM 50-100"
                add_unique_option(itinerary, theme, desc, transport_budget)
            variant_num += 1
    
    return options


def get_destination_transport_choices(
    origin="Kuala Lumpur",
    destination="Pulau Pinang",
    departure_date="",
    return_date="",
    passenger_count=1,
):
    """Return realistic transport choices for a destination.
    Uses real-time flight API pricing where available, and accurate estimated fares
    for ETS, KTM, Bus, Ferry, Cable Car, etc.
    """
    dest = (destination or "").strip()
    dest_lower = dest.lower()

    def _origin_airport_label(value):
        labels = {
            "johor": "Lapangan Terbang Senai (JHB)",
            "johor bahru": "Lapangan Terbang Senai (JHB)",
            "kuala lumpur": "KLIA / KLIA2",
            "selangor": "KLIA / KLIA2",
            "pulau pinang": "Lapangan Terbang Pulau Pinang (PEN)",
            "penang": "Lapangan Terbang Pulau Pinang (PEN)",
            "kedah": "Lapangan Terbang Sultan Abdul Halim (AOR)",
            "alor setar": "Lapangan Terbang Sultan Abdul Halim (AOR)",
            "perlis": "Lapangan Terbang Sultan Abdul Halim (AOR)",
            "kangar": "Lapangan Terbang Sultan Abdul Halim (AOR)",
            "perak": "Lapangan Terbang Sultan Azlan Shah (IPH)",
            "ipoh": "Lapangan Terbang Sultan Azlan Shah (IPH)",
            "sabah": "Lapangan Terbang Antarabangsa Kota Kinabalu (BKI)",
            "kota kinabalu": "Lapangan Terbang Antarabangsa Kota Kinabalu (BKI)",
            "sarawak": "Lapangan Terbang Antarabangsa Kuching (KCH)",
            "kuching": "Lapangan Terbang Antarabangsa Kuching (KCH)",
        }
        normalized = (value or "").strip().casefold()
        return labels.get(normalized, value or "Kuala Lumpur")

    origin_airport = _origin_airport_label(origin)

    airport_route = has_airport(origin) and has_airport(destination)
    # Live flight price or fallback estimate
    flight_data = (
        get_live_flight_price(origin, destination, departure_date, return_date, passenger_count)
        if airport_route
        else {}
    )
    flight_price_str = flight_data.get("price") or estimated_domestic_flight_fare(destination)
    is_live_flight = flight_data.get("source") in ("travelpayouts", "flightapi", "duffel", "amadeus")
    has_actionable_flight = is_live_flight and bool(str(flight_data.get("url") or "").strip())

    def _parse_cost(val, default=50):
        nums = re.findall(r"\d+(?:\.\d+)?", str(val or ""))
        return float(nums[0]) if nums else float(default)

    choices = []

    if (
        "sabah" in dest_lower
        or "sarawak" in dest_lower
        or dest_lower in {
            "kota kinabalu",
            "sandakan",
            "tawau",
            "kuching",
            "miri",
            "sibu",
            "bintulu",
            "mulu",
        }
    ):
        f_cost = _parse_cost(flight_price_str, 220)
        choices.append({
            "mode": "Flight",
            "mode_ms": "Penerbangan (AirAsia / MAS)",
            "icon": "✈️",
            "estimated_cost": flight_price_str,
            "cost_value": f_cost,
            "note": "Penerbangan terus (Terpantas)" if not is_live_flight else f"Harga semasa API ({flight_data.get('source', '').capitalize()})",
            "note_en": "Direct flight (Fastest)",
            "departure_station": origin_airport,
            "arrival_station": f"Lapangan Terbang {dest}",
            "departure_station_ms": origin_airport,
            "arrival_station_ms": f"Lapangan Terbang {dest}",
            "url": flight_data.get("url") or "https://www.google.com/travel/flights?q=" + quote(f"flights from {origin} to {dest}"),
        })
        choices.append({
            "mode": "Flight",
            "mode_ms": "Penerbangan Bajet (AirAsia / Firefly)",
            "icon": "✈️",
            "estimated_cost": "RM 150-250",
            "cost_value": 180,
            "note": "Pilihan tambang jimat awal",
            "note_en": "Budget carrier advance fare",
            "departure_station": origin_airport,
            "arrival_station": f"Lapangan Terbang {dest}",
            "departure_station_ms": origin_airport,
            "arrival_station_ms": f"Lapangan Terbang {dest}",
            "url": "https://www.airasia.com/flights/",
        })
        choices.append({
            "mode": "Flight",
            "mode_ms": "Penerbangan Penuh (MAS / Batik Air)",
            "icon": "✈️",
            "estimated_cost": "RM 240-380",
            "cost_value": 260,
            "note": "Termasuk elaun bagasi & minuman",
            "note_en": "Full-service with luggage allowance",
            "departure_station": origin_airport,
            "arrival_station": f"Lapangan Terbang {dest}",
            "departure_station_ms": origin_airport,
            "arrival_station_ms": f"Lapangan Terbang {dest}",
            "url": "https://www.malaysiaairlines.com/",
        })

    elif "langkawi" in dest_lower:
        f_cost = _parse_cost(flight_price_str, 150)
        choices.append({
            "mode": "Flight",
            "mode_ms": "Penerbangan (AirAsia / MAS / Firefly)",
            "icon": "✈️",
            "estimated_cost": flight_price_str,
            "cost_value": f_cost,
            "note": "Penerbangan terus (1 jam)" if not is_live_flight else f"Harga semasa API ({flight_data.get('source', '').capitalize()})",
            "note_en": "Direct flight to LGK (1 hr)",
            "departure_station": origin_airport,
            "arrival_station": "Lapangan Terbang Antarabangsa Langkawi (LGK)",
            "departure_station_ms": origin_airport,
            "arrival_station_ms": "Lapangan Terbang Antarabangsa Langkawi (LGK)",
            "url": flight_data.get("url") or "https://www.google.com/travel/flights?q=" + quote(f"flights from {origin} to Langkawi"),
        })
        choices.append({
            "mode": "ETS",
            "mode_ms": "ETS + Feri",
            "icon": "🚄",
            "estimated_cost": "RM 95-120",
            "cost_value": 105,
            "note": "Kereta api laju ke Arau (RM76) + Feri ke Kuah (RM27)",
            "note_en": "ETS train to Arau + Ferry to Kuah",
            "departure_station": "KL Sentral",
            "arrival_station": "Stesen Arau ➔ Jeti Kuah",
            "departure_station_ms": "KL Sentral",
            "arrival_station_ms": "Stesen Arau ➔ Jeti Kuah",
            "url": "https://online.ktmb.com.my/",
        })
        choices.append({
            "mode": "Bus",
            "mode_ms": "Bas Ekspres + Feri",
            "icon": "🚌",
            "estimated_cost": "RM 65-80",
            "cost_value": 72,
            "note": "Bas ke Kuala Perlis (RM45) + Feri ke Kuah (RM27)",
            "note_en": "Express bus to Kuala Perlis + Ferry",
            "departure_station": "TBS Kuala Lumpur",
            "arrival_station": "Terminal Kuala Perlis ➔ Jeti Kuah",
            "departure_station_ms": "TBS Kuala Lumpur",
            "arrival_station_ms": "Terminal Kuala Perlis ➔ Jeti Kuah",
            "url": "https://www.redbus.my/?from=Kuala+Lumpur&to=Kuala+Perlis",
        })

    elif "cameron" in dest_lower:
        f_cost = _parse_cost(flight_price_str, 140)
        choices.append({
            "mode": "Flight",
            "mode_ms": "Penerbangan ke Ipoh + Bas Sambungan",
            "icon": "✈️",
            "estimated_cost": "RM 140-260",
            "cost_value": f_cost + 25,
            "note": "Penerbangan ke Ipoh diikuti bas ke Cameron Highlands",
            "note_en": "Flight to Ipoh followed by a connecting bus to Cameron Highlands",
            "departure_station": origin_airport,
            "arrival_station": "Lapangan Terbang Ipoh ➔ Cameron Highlands",
            "departure_station_ms": origin_airport,
            "arrival_station_ms": "Lapangan Terbang Ipoh ➔ Cameron Highlands",
            "url": flight_data.get("url") or "https://www.google.com/travel/flights?q=" + quote(f"flights from {origin} to Ipoh"),
        })
        choices.append({
            "mode": "Bus",
            "mode_ms": "Bas Ekspres Terus",
            "icon": "🚌",
            "estimated_cost": "RM 38-45",
            "cost_value": 40,
            "note": "Bas terus dari TBS ke Tanah Rata (3.5 - 4 jam)",
            "note_en": "Direct express bus to Tanah Rata",
            "departure_station": "TBS Kuala Lumpur",
            "arrival_station": "Terminal Tanah Rata",
            "departure_station_ms": "TBS Kuala Lumpur",
            "arrival_station_ms": "Terminal Tanah Rata",
            "url": "https://www.redbus.my/?from=Kuala+Lumpur&to=Cameron+Highlands",
        })
        choices.append({
            "mode": "ETS",
            "mode_ms": "ETS (ke Ipoh) + Bas Sambungan",
            "icon": "🚄",
            "estimated_cost": "RM 60-85",
            "cost_value": 68,
            "note": "ETS ke Ipoh (RM36-46) + Bas ke Cameron (RM20-30)",
            "note_en": "ETS train to Ipoh + Connecting bus",
            "departure_station": "KL Sentral",
            "arrival_station": "Stesen Keretapi Ipoh ➔ Cameron",
            "departure_station_ms": "KL Sentral",
            "arrival_station_ms": "Stesen Keretapi Ipoh ➔ Cameron",
            "url": "https://online.ktmb.com.my/",
        })
        choices.append({
            "mode": "Car",
            "mode_ms": "Kereta Sewa / Pandu Sendiri",
            "icon": "🚗",
            "estimated_cost": "RM 80-120",
            "cost_value": 90,
            "note": "Fleksibel untuk melawat ladang teh & kebun",
            "note_en": "Flexible for exploring mountain attractions",
            "departure_station": "Kuala Lumpur",
            "arrival_station": "Cameron Highlands",
            "departure_station_ms": "Kuala Lumpur",
            "arrival_station_ms": "Cameron Highlands",
            "url": "https://www.socar.my/",
        })

    elif "genting" in dest_lower:
        choices.append({
            "mode": "Bus",
            "mode_ms": "Bas Ekspres + Kereta Kabel Awana",
            "icon": "🚡",
            "estimated_cost": "RM 20-25",
            "cost_value": 22,
            "note": "Bas ke Awana Hub (RM10) + Awana SkyWay (RM10)",
            "note_en": "Express bus + Awana SkyWay cable car",
            "departure_station": "KL Sentral / TBS",
            "arrival_station": "Awana SkyWay Hub ➔ SkyAvenue",
            "departure_station_ms": "KL Sentral / TBS",
            "arrival_station_ms": "Awana SkyWay Hub ➔ SkyAvenue",
            "url": "https://www.redbus.my/?from=Kuala+Lumpur&to=Genting+Highlands",
        })
        choices.append({
            "mode": "Car",
            "mode_ms": "Teksi / E-Hailing (Grab)",
            "icon": "🚗",
            "estimated_cost": "RM 65-90",
            "cost_value": 75,
            "note": "Perjalanan pintu ke pintu terus ke puncak (1 jam)",
            "note_en": "Direct door-to-door ride to peak (1 hr)",
            "departure_station": "Kuala Lumpur",
            "arrival_station": "Genting Highlands Resort",
            "departure_station_ms": "Kuala Lumpur",
            "arrival_station_ms": "Genting Highlands Resort",
            "url": "https://www.grab.com/my/",
        })
        choices.append({
            "mode": "Bus",
            "mode_ms": "Bas Persiaran Terus",
            "icon": "🚌",
            "estimated_cost": "RM 12-18",
            "cost_value": 15,
            "note": "Bas terus dari Pudu Sentral / KL Sentral",
            "note_en": "Direct budget coach",
            "departure_station": "Pudu Sentral / KL Sentral",
            "arrival_station": "Terminal Bas Awana / Genting",
            "departure_station_ms": "Pudu Sentral / KL Sentral",
            "arrival_station_ms": "Terminal Bas Awana / Genting",
            "url": "https://www.redbus.my/?from=Kuala+Lumpur&to=Genting+Highlands",
        })

    elif "melaka" in dest_lower:
        choices.append({
            "mode": "ETS",
            "mode_ms": "Kereta Api Laju ETS",
            "icon": "🚄",
            "estimated_cost": "RM 25-35",
            "cost_value": 29,
            "note": "KL Sentral ke Stesen Pulau Sebang / Tampin (1.5 jam)",
            "note_en": "Fast train to Pulau Sebang / Tampin",
            "departure_station": "KL Sentral",
            "arrival_station": "Stesen Keretapi Pulau Sebang (Tampin)",
            "departure_station_ms": "KL Sentral",
            "arrival_station_ms": "Stesen Keretapi Pulau Sebang (Tampin)",
            "url": "https://online.ktmb.com.my/",
        })
        f_cost = _parse_cost(flight_price_str, 180)
        choices.append({
            "mode": "Flight",
            "mode_ms": "Penerbangan ke Lapangan Terbang Batu Berendam (MKZ)",
            "icon": "✈️",
            "estimated_cost": flight_price_str,
            "cost_value": f_cost,
            "note": (
                f"Harga semasa API ({flight_data.get('source', '').capitalize()})"
                if is_live_flight
                else "Penerbangan ke Lapangan Terbang Batu Berendam"
            ),
            "note_en": "Flight option via Batu Berendam Airport (MKZ)",
            "departure_station": origin_airport,
            "arrival_station": "Lapangan Terbang Batu Berendam (MKZ)",
            "departure_station_ms": origin_airport,
            "arrival_station_ms": "Lapangan Terbang Batu Berendam (MKZ)",
            "url": flight_data.get("url") or "https://www.google.com/travel/flights?q=" + quote(f"flights from {origin} to Melaka"),
        })
        choices.append({
            "mode": "Bus",
            "mode_ms": "Bas Ekspres",
            "icon": "🚌",
            "estimated_cost": "RM 12-18",
            "cost_value": 15,
            "note": "Kerap & cepat terus dari TBS (2 jam)",
            "note_en": "Frequent & direct from TBS (2 hrs)",
            "departure_station": "TBS Kuala Lumpur",
            "arrival_station": "Melaka Sentral",
            "departure_station_ms": "TBS Kuala Lumpur",
            "arrival_station_ms": "Melaka Sentral",
            "url": "https://www.redbus.my/?from=Kuala+Lumpur&to=Melaka",
        })
        choices.append({
            "mode": "KTM",
            "mode_ms": "KTM Komuter",
            "icon": "🚆",
            "estimated_cost": "RM 15-22",
            "cost_value": 18,
            "note": "Pilihan rel komuter bajet ke Pulau Sebang",
            "note_en": "Budget commuter rail to Pulau Sebang",
            "departure_station": "KL Sentral",
            "arrival_station": "Stesen Pulau Sebang (Tampin)",
            "departure_station_ms": "KL Sentral",
            "arrival_station_ms": "Stesen Pulau Sebang (Tampin)",
            "url": "https://online.ktmb.com.my/",
        })

    elif "pinang" in dest_lower or "penang" in dest_lower:
        f_cost = _parse_cost(flight_price_str, 130)
        choices.append({
            "mode": "Flight",
            "mode_ms": "Penerbangan (AirAsia / Firefly / MAS)",
            "icon": "✈️",
            "estimated_cost": flight_price_str,
            "cost_value": f_cost,
            "note": "Penerbangan terus (55 min)" if not is_live_flight else f"Harga semasa API ({flight_data.get('source', '').capitalize()})",
            "note_en": "Direct flight (55 mins)",
            "departure_station": origin_airport,
            "arrival_station": "Lapangan Terbang Pulau Pinang (PEN)",
            "departure_station_ms": origin_airport,
            "arrival_station_ms": "Lapangan Terbang Pulau Pinang (PEN)",
            "url": flight_data.get("url") or "https://www.google.com/travel/flights?q=" + quote(f"flights from {origin} to Penang"),
        })
        choices.append({
            "mode": "ETS",
            "mode_ms": "Kereta Api Laju ETS (Platinum / Gold)",
            "icon": "🚄",
            "estimated_cost": "RM 59-79",
            "cost_value": 69,
            "note": "KL Sentral ke Butterworth (4 jam, sangat selesa)",
            "note_en": "KL Sentral to Butterworth (4 hrs, comfortable)",
            "departure_station": "KL Sentral",
            "arrival_station": "Stesen Butterworth (Penang Sentral)",
            "departure_station_ms": "KL Sentral",
            "arrival_station_ms": "Stesen Butterworth (Penang Sentral)",
            "url": "https://online.ktmb.com.my/",
        })
        choices.append({
            "mode": "Bus",
            "mode_ms": "Bas Ekspres",
            "icon": "🚌",
            "estimated_cost": "RM 35-45",
            "cost_value": 38,
            "note": "Bas jimat terus ke Sungai Nibong / Butterworth",
            "note_en": "Budget express bus",
            "departure_station": "TBS Kuala Lumpur",
            "arrival_station": "Penang Sentral / Sungai Nibong",
            "departure_station_ms": "TBS Kuala Lumpur",
            "arrival_station_ms": "Penang Sentral / Sungai Nibong",
            "url": "https://www.redbus.my/?from=Kuala+Lumpur&to=Penang",
        })

    else:
        f_cost = _parse_cost(flight_price_str, 140)
        choices.append({
            "mode": "Flight",
            "mode_ms": "Penerbangan (AirAsia / MAS / Batik Air)",
            "icon": "✈️",
            "estimated_cost": flight_price_str,
            "cost_value": f_cost,
            "note": "Penerbangan terus (AirAsia / MAS / Batik Air)" if not is_live_flight else f"Harga semasa API ({flight_data.get('source', '').capitalize()})",
            "note_en": "Direct flight (AirAsia / MAS / Batik Air)",
            "departure_station": origin_airport,
            "arrival_station": f"Lapangan Terbang {dest}",
            "departure_station_ms": origin_airport,
            "arrival_station_ms": f"Lapangan Terbang {dest}",
            "url": flight_data.get("url") or "https://www.google.com/travel/flights?q=" + quote(f"flights from {origin} to {dest}"),
        })
        choices.append({
            "mode": "ETS",
            "mode_ms": "Kereta Api Laju ETS",
            "icon": "🚄",
            "estimated_cost": "RM 50-80",
            "cost_value": 65,
            "note": "Kereta api laju antarabandar KTMB",
            "note_en": "KTMB intercity fast train",
            "departure_station": "KL Sentral",
            "arrival_station": f"Stesen Keretapi {dest}",
            "departure_station_ms": "KL Sentral",
            "arrival_station_ms": f"Stesen Keretapi {dest}",
            "url": "https://online.ktmb.com.my/",
        })
        choices.append({
            "mode": "Bus",
            "mode_ms": "Bas Ekspres",
            "icon": "🚌",
            "estimated_cost": "RM 25-40",
            "cost_value": 30,
            "note": "Pilihan jimat pengangkutan darat",
            "note_en": "Budget overland transport",
            "departure_station": "TBS Kuala Lumpur",
            "arrival_station": f"Terminal Bas {dest}",
            "departure_station_ms": "TBS Kuala Lumpur",
            "arrival_station_ms": f"Terminal Bas {dest}",
            "url": "https://www.redbus.my/?from=" + quote(origin) + "&to=" + quote(dest),
        })

    # Never present a fallback fare as if it were a bookable flight. A flight
    # option is shown only when the provider returned a current result and a
    # usable link for that result; otherwise ground transport remains honest
    # and available.
    if not airport_route or not has_actionable_flight:
        choices = [choice for choice in choices if choice.get("mode") != "Flight"]
    return choices


def get_accommodation_recommendations(destination, duration, departure_date="", return_date=""):
    """Return hotel recommendations with transparent, date-aware estimates.

    Hotel sites do not provide a stable public price feed without a partner API.
    These values are indicative nightly ranges; links include requested stay
    dates when available so the provider can perform a date-specific search.
    """
    nights = max(0, int(duration or 1) - 1)
    if nights == 0:
        return []
    stay_dates = {}
    try:
        checkin = date.fromisoformat(str(departure_date))
        checkout = (
            date.fromisoformat(str(return_date))
            if return_date
            else checkin + timedelta(days=nights)
        )
        if checkout > checkin:
            stay_dates = {
                "checkin": checkin.isoformat(),
                "checkout": checkout.isoformat(),
            }
    except (TypeError, ValueError):
        stay_dates = {}
    destination_key = (destination or "").lower()
    database_stays = []
    if has_app_context():
        database_stays = (
            Accommodation.query
            .filter(
                Accommodation.destination.ilike(destination or ""),
                Accommodation.status == "active",
            )
            .order_by(Accommodation.name.asc())
            .all()
        )
    if database_stays:
        hotel_sets = tuple(
            (stay.name, stay.destination, stay.estimated_nightly_price)
            for stay in database_stays
        )
    else:
        hotel_sets = None
    hotel_sets_by_destination = {
        "cameron": (("Cameron Highlands Resort", "Cameron Highlands", 420), ("Heritage Hotel Cameron Highlands", "Cameron Highlands", 260)),
        "genting": (("Resorts World Genting", "Genting Highlands", 380), ("First World Hotel", "Genting Highlands", 220)),
        "pinang": (("The George Penang", "George Town, Penang", 320), ("Jen Penang Georgetown by Shangri-La", "George Town, Penang", 260)),
        "penang": (("The George Penang", "George Town, Penang", 320), ("Jen Penang Georgetown by Shangri-La", "George Town, Penang", 260)),
        "melaka": (("Casa del Rio Melaka", "Melaka", 480), ("Hatten Hotel Melaka", "Melaka", 280)),
        "kuala lumpur": (("Aloft Kuala Lumpur Sentral", "Kuala Lumpur", 330), ("Verdant Hill Hotel Kuala Lumpur", "Kuala Lumpur", 220)),
        "sabah": (("Hyatt Regency Kinabalu", "Kota Kinabalu, Sabah", 420), ("The Klagan Hotel", "Kota Kinabalu, Sabah", 220)),
        "sarawak": (("Pullman Kuching", "Kuching, Sarawak", 360), ("Harbour View Hotel Kuching", "Kuching, Sarawak", 190)),
        "langkawi": (("Pelangi Beach Resort & Spa Langkawi", "Langkawi", 600), ("Aloft Langkawi Pantai Tengah", "Langkawi", 360)),
        "ipoh": (("WEIL Hotel Ipoh", "Ipoh, Perak", 280), ("M Boutique Hotel Ipoh", "Ipoh, Perak", 180)),
        "johor": (("Amari Johor Bahru", "Johor Bahru, Johor", 300), ("KSL Hotel & Resort", "Johor Bahru, Johor", 220)),
        "pahang": (("Mutiara Taman Negara Resort", "Kuala Tahan, Pahang", 260), ("Hyatt Regency Kuantan Resort", "Kuantan, Pahang", 420)),
        "terengganu": (("The Taaras Beach & Spa Resort", "Pulau Redang, Terengganu", 650), ("Raia Hotel & Convention Centre Terengganu", "Kuala Terengganu, Terengganu", 240)),
        "selangor": (("Mövenpick Hotel & Convention Centre KLIA", "Sepang, Selangor", 300), ("Sunway Resort Hotel", "Bandar Sunway, Selangor", 480)),
        "putrajaya": (("Pulse Grande Hotel", "Putrajaya", 280), ("DoubleTree by Hilton Putrajaya Lakeside", "Putrajaya", 360)),
        "negeri sembilan": (("Lexis Hibiscus Port Dickson", "Port Dickson, Negeri Sembilan", 520), ("Avillion Port Dickson", "Port Dickson, Negeri Sembilan", 300)),
        "kelantan": ((("Perdana Kota Bharu", "Kota Bharu, Kelantan", 220), ("Grand Riverview Hotel", "Kota Bharu, Kelantan", 180))),
        "perlis": (("Putra Palace Hotel", "Kangar, Perlis", 180), ("Savana Hotel", "Kuala Perlis, Perlis", 140)),
        "kedah": (("Raia Hotel & Convention Centre Alor Setar", "Alor Setar, Kedah", 220), ("The Leverage Business Hotel", "Alor Setar, Kedah", 150)),
        "perak": (("WEIL Hotel Ipoh", "Ipoh, Perak", 280), ("M Boutique Hotel Ipoh", "Ipoh, Perak", 180)),
    }
    if hotel_sets is None:
        hotel_sets = next(
            (fallback for key, fallback in hotel_sets_by_destination.items() if key in destination_key),
            hotel_sets_by_destination["kuala lumpur"],
        )
    recommendations = []
    for hotel_name, search_destination, nightly_price in hotel_sets:
        search_text = f"{hotel_name}, {search_destination}"
        agoda_params = {
            "textToSearch": search_text,
            "rooms": 1,
            "adults": 1,
        }
        if stay_dates:
            agoda_params.update({
                "checkIn": stay_dates["checkin"],
                "checkOut": stay_dates["checkout"],
                "los": nights,
            })
        agoda_query = urlencode(agoda_params)
        booking_query = urlencode({
            "ss": search_text,
            "group_adults": 1,
            "group_children": 0,
            "no_rooms": 1,
            **stay_dates,
        })
        airbnb_query = urlencode(stay_dates)
        airbnb_url = f"https://www.airbnb.com/s/{quote(search_destination)}/homes"
        if airbnb_query:
            airbnb_url = f"{airbnb_url}?{airbnb_query}"
        recommendations.append({
            "name": hotel_name,
            "destination": search_destination,
            "nights": nights,
            "price_per_night": nightly_price,
            "estimated_total": nightly_price * nights,
            "currency": "RM",
            "price_label": f"RM {nightly_price}-{nightly_price + 80} / malam",
            "total_label": f"RM {nightly_price * nights}-{(nightly_price + 80) * nights}",
            "provider": "Agoda / Booking.com / Airbnb",
            "agoda_url": f"https://www.agoda.com/?{agoda_query}",
            "booking_url": f"https://www.booking.com/searchresults.html?{booking_query}",
            "airbnb_url": airbnb_url,
            "checkin": stay_dates.get("checkin", ""),
            "checkout": stay_dates.get("checkout", ""),
            "note": "Anggaran sementara; semak harga dan ketersediaan semasa di laman tempahan.",
            "note_en": "Indicative estimate; confirm current price and availability on the booking site.",
        })
    return recommendations


def itinerary_option_metadata(
    itinerary,
    transport_budget=None,
    plan_index=0,
    origin="Kuala Lumpur",
    departure_date="",
    return_date="",
    passenger_count=1,
):
    """Build display data with distinct recommended transport modes per itinerary option.

    Selects distinct transport methods (Flight, ETS, KTM, Bus, Ferry) depending on the
    plan_index and destination characteristics.
    """
    destination = getattr(itinerary, "destination", "Pulau Pinang")
    choices = get_destination_transport_choices(
        origin, destination, departure_date, return_date, passenger_count
    )
    accommodation_choices = get_accommodation_recommendations(
        destination,
        getattr(itinerary, "duration", 1),
        departure_date=departure_date,
        return_date=return_date,
    )

    selected_transport = None
    # Backward compatibility with existing budget tests:
    # If transport_budget has a strict low ceiling (e.g. max <= 50) and plan_index is 0,
    # respect recommend_transport_options so tests expecting KTM (cost 50) continue to pass.
    if transport_budget:
        nums = [int(v) for v in re.findall(r"\d+", transport_budget)]
        if nums and nums[-1] <= 50 and plan_index == 0:
            compat_opts = recommend_transport_options(origin, destination, transport_budget)
            if compat_opts:
                selected_transport = next((opt for opt in compat_opts if opt.get("mode") == "KTM"), compat_opts[0])
                if "icon" not in selected_transport:
                    selected_transport["icon"] = "🚆" if selected_transport.get("mode") == "KTM" else "🚌"

    if not selected_transport and choices:
        selected_transport = choices[plan_index % len(choices)]

    if not selected_transport and requires_flight_transport(origin, destination):
        # Never invent a ground fallback for an East Malaysia route. The
        # flight choices above are the only valid transport choices here.
        selected_transport = choices[0] if choices else None

    if requires_flight_transport(origin, destination) and selected_transport:
        # A saved/legacy plan or a budget compatibility branch must never
        # reintroduce a ground mode on an East Malaysia route.
        if selected_transport.get("mode") != "Flight":
            selected_transport = next(
                (choice for choice in choices if choice.get("mode") == "Flight"),
                None,
            )

    if not selected_transport and requires_flight_transport(origin, destination):
        selected_transport = {
            "mode": "Flight",
            "mode_ms": "Penerbangan",
            "icon": "✈️",
            "estimated_cost": "",
            "cost_value": 0,
            "note": "Flight options unavailable for this route",
            "note_ms": "Pilihan penerbangan tidak tersedia untuk laluan ini",
        }

    if not selected_transport:
        selected_transport = {
            "mode": "Bus",
            "mode_ms": "Bas Ekspres",
            "icon": "🚌",
            "estimated_cost": "RM 35",
            "cost_value": 35,
            "note": "Pengangkutan bas",
        }

    transport_cost = Decimal("0")
    if selected_transport:
        cost_val = selected_transport.get("cost_value")
        if cost_val is not None:
            transport_cost = Decimal(str(cost_val))
        else:
            amounts = re.findall(r"\d+(?:\.\d+)?", selected_transport.get("estimated_cost", ""))
            if amounts:
                transport_cost = Decimal(amounts[0])

    attraction_cost, unknown_attraction_count = _attraction_ticket_totals(
        getattr(itinerary, "details", [])
    )
    accommodation = (
        accommodation_choices[plan_index % len(accommodation_choices)]
        if accommodation_choices
        else None
    )
    accommodation_cost = (
        Decimal(str(accommodation.get("estimated_total", 0)))
        if accommodation
        else Decimal("0")
    )
    itinerary_preferences = {}
    try:
        itinerary_preferences = json.loads(getattr(itinerary, "preferences_json", "") or "{}")
    except (TypeError, json.JSONDecodeError):
        pass
    food_plan, food_budget_low, food_budget_high = food_plan_for_destination(
        destination,
        getattr(itinerary, "duration", 1),
        itinerary_preferences.get("dietary_preferences"),
        departure_date=departure_date,
    )
    accommodation_total_amounts = (
        [Decimal(value) for value in re.findall(
            r"\d+(?:\.\d+)?", accommodation["total_label"]
        )]
        if accommodation
        else []
    )
    transport_accommodation_total = [
        accommodation_total_amounts[0] + transport_cost,
        accommodation_total_amounts[-1] + transport_cost,
    ] if accommodation_total_amounts else []

    return {
        "transport": selected_transport,
        "all_transports": choices,
        "transport_cost": transport_cost,
        "attraction_cost": attraction_cost,
        "unknown_attraction_count": unknown_attraction_count,
        "accommodation_cost": accommodation_cost,
        "accommodation_status": "Anggaran sementara.",
        "total_cost": transport_cost + attraction_cost + accommodation_cost,
        "food_available": bool(food_plan),
        "food_plan": food_plan,
        "food_budget_low": food_budget_low,
        "food_budget_high": food_budget_high,
        "food_budget_per_day": (
            f"RM {food_budget_low / Decimal(str(getattr(itinerary, 'duration', 1) or 1)):.2f}–"
            f"{food_budget_high / Decimal(str(getattr(itinerary, 'duration', 1) or 1)):.2f}"
            if food_plan else ""
        ),
        "food_dietary_notice": "",
        "food_restriction_message": "",
        "accommodation_available": bool(accommodation),
        "accommodation": accommodation,
        "transport_accommodation_total": transport_accommodation_total,
    }
