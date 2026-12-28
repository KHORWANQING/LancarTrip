"""Small client for Malaysia's official GTFS-Realtime transport feeds.

The open feed contains live vehicle positions, not fares.  This service keeps
that distinction explicit so the UI can show live transport status while
continuing to label the local fare as an estimate.
"""

from datetime import datetime, timezone
from urllib.request import Request, urlopen


GTFS_REALTIME_BASE_URL = "https://api.data.gov.my/gtfs-realtime/vehicle-position"

DESTINATION_AGENCIES = {
    "Kuala Lumpur": "prasarana?category=rapid-bus-kl",
    "Pulau Pinang": "prasarana?category=rapid-bus-penang",
    "Melaka": "mybas-melaka",
    "Johor": "mybas-johor",
    "Perak": "mybas-ipoh",
    "Ipoh": "mybas-ipoh",
    "Kelantan": "mybas-kota-bharu",
    "Terengganu": "mybas-kuala-terengganu",
    "Negeri Sembilan": "mybas-seremban-a",
    "Perlis": "mybas-kangar",
    "Kedah": "mybas-alor-setar",
    "Sarawak": "mybas-kuching",
}


def realtime_feed_url(mode, destination=None):
    """Return the official feed URL for a transport mode and destination."""
    if mode in {"KTM", "ETS", "Train", "Rail"}:
        agency = "ktmb"
    elif mode == "Bus":
        agency = DESTINATION_AGENCIES.get(destination)
        if not agency:
            return ""
    else:
        return ""
    return f"{GTFS_REALTIME_BASE_URL}/{agency}"


def _parse_vehicle_count(payload):
    """Parse a GTFS-RT protobuf payload when the optional binding is installed."""
    try:
        from google.transit import gtfs_realtime_pb2
    except ImportError:
        return None

    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(payload)
    return sum(1 for entity in feed.entity if entity.HasField("vehicle"))


def get_realtime_status(mode, destination=None, timeout=5):
    """Fetch a best-effort live status for the official feed.

    A missing optional protobuf dependency or a provider/network error is
    represented as unavailable data instead of breaking itinerary rendering.
    """
    url = realtime_feed_url(mode, destination)
    if not url:
        return {
            "available": False,
            "source": "data.gov.my",
            "source_url": "",
            "vehicle_count": None,
            "checked_at": None,
        }

    request = Request(url, headers={"Accept": "application/octet-stream"}, method="GET")
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = response.read()
        vehicle_count = _parse_vehicle_count(payload)
    except Exception:
        return {
            "available": False,
            "source": "data.gov.my",
            "source_url": url,
            "vehicle_count": None,
            "checked_at": None,
        }

    return {
        "available": vehicle_count is not None,
        "source": "data.gov.my",
        "source_url": url,
        "vehicle_count": vehicle_count,
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
