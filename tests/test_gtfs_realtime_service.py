from services import gtfs_realtime_service as gtfs


def test_realtime_feed_url_maps_ktmb_and_bus_agencies():
    assert gtfs.realtime_feed_url("ETS") == (
        "https://api.data.gov.my/gtfs-realtime/vehicle-position/ktmb"
    )
    assert gtfs.realtime_feed_url("Bus", "Melaka") == (
        "https://api.data.gov.my/gtfs-realtime/vehicle-position/mybas-melaka"
    )


def test_realtime_feed_url_returns_empty_for_unknown_bus_destination():
    assert gtfs.realtime_feed_url("Bus", "Unknown destination") == ""


def test_realtime_status_is_safe_when_feed_is_not_available(monkeypatch):
    def fail(*args, **kwargs):
        raise OSError("offline")

    monkeypatch.setattr(gtfs, "urlopen", fail)
    result = gtfs.get_realtime_status("KTM", "Melaka")

    assert result["available"] is False
    assert result["source"] == "data.gov.my"
    assert result["source_url"].endswith("/ktmb")
