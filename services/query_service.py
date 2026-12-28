import re

from services.i18n import ui_text as _

from models.place import TourismPlace


# Destination aliases for better detection
DESTINATION_ALIASES = {
    "penang": "Pulau Pinang",
    "pulau pinang": "Pulau Pinang",
    "george town": "Pulau Pinang",
    "ipoh": "Ipoh",
    "alor setar": "Kedah",
    "kangar": "Perlis",
    "kuantan": "Pahang",
    "kota bharu": "Kelantan",
    "kuala terengganu": "Terengganu",
    "johor bahru": "Johor",
    "seremban": "Negeri Sembilan",
    "subang": "Selangor",
    "langkawi": "Langkawi",
    "melaka": "Melaka",
    "malacca": "Melaka",
    "kl": "Kuala Lumpur",
    "kuala lumpur": "Kuala Lumpur",
    "genting": "Genting Highlands",
    "genting highlands": "Genting Highlands",
    "tanah tinggi genting": "Genting Highlands",
    "cameron": "Cameron Highlands",
    "cameron highland": "Cameron Highlands",
    "cameron highlands": "Cameron Highlands",
    "tanah tinggi cameron": "Cameron Highlands",
    "sabah": "Sabah",
    "kota kinabalu": "Sabah",
    "sarawak": "Sarawak",
    "kuching": "Sarawak",
}

MALAYSIA_FLIGHT_LOCATIONS = [
    "Alor Setar",
    "Ipoh",
    "Johor Bahru",
    "Johor",
    "Kedah",
    "Kelantan",
    "Kuala Lumpur",
    "Kota Bharu",
    "Kota Kinabalu",
    "Kuching",
    "Melaka",
    "Negeri Sembilan",
    "Pahang",
    "Perak",
    "Perlis",
    "Pulau Pinang",
    "Sabah",
    "Sarawak",
    "Selangor",
    "Terengganu",
]


DAY_PATTERNS = [
    re.compile(r"(\d+)\s*(?:hari|day|days)\b", re.IGNORECASE),
    re.compile(r"for\s+(\d+)\b", re.IGNORECASE),
]


def extract_duration(query):
    invalid_range = re.search(
        r"(\d+)\s*(?:hari|day|days)\b.*?(\d+)\s*(?:malam|night|nights)\b",
        query or "",
        re.IGNORECASE,
    )
    if invalid_range and int(invalid_range.group(2)) > int(invalid_range.group(1)):
        return None
    for pattern in DAY_PATTERNS:
        match = pattern.search(query or "")
        if match:
            return int(match.group(1))
    return None


def available_destinations():
    rows = (
        TourismPlace.query.with_entities(TourismPlace.destination)
        .filter_by(status="active")
        .distinct()
        .all()
    )
    return sorted({row.destination for row in rows})


def extract_destination(query, destinations=None):
    query_lower = (query or "").lower()
    destination_list = destinations if destinations is not None else available_destinations()
    
    # First, try to match using aliases
    for alias, canonical_dest in DESTINATION_ALIASES.items():
        if alias in query_lower and (
            canonical_dest in destination_list or canonical_dest == "Ipoh"
        ):
            return canonical_dest
    
    # Then, try direct matching
    for destination in sorted(destination_list, key=len, reverse=True):
        if destination.lower() in query_lower:
            return destination
    return None


def parse_travel_query(query, selected_destination=None):
    duration = extract_duration(query)
    destination = selected_destination or extract_destination(query)
    errors = []

    if not query or not query.strip():
        errors.append(_("Please enter a travel query."))
    if not destination:
        errors.append(_("Destination was not found in the tourism database."))
    if not duration:
        errors.append(_("Trip duration is required, for example 3 hari or 2 days."))
    elif duration < 1 or duration > 14:
        errors.append(_("Trip duration must be between 1 and 14 days."))

    return {
        "destination": destination,
        "duration": duration,
        "intent": "generate_itinerary",
        "errors": errors,
    }
