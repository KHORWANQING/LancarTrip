"""Live API test for Travelpayouts GraphQL prices_one_way endpoint.

This test performs a real request to the official Travelpayouts GraphQL API.
It loads the API token from .env and queries prices for KUL -> PEN on 18 Sep 2026.

To run this test:
    pytest tests/test_travelpayouts_graphql_live.py -v -s

The API token is not printed or exposed.
"""

import os
import pytest
from services.travelpayouts_graphql_adapter import (
    build_prices_one_way_query,
    request_travelpayouts_prices_one_way,
    extract_prices_one_way,
    format_travelpayouts_prices,
    TravelpayoutsConfigurationError,
)


# Live network calls must never run as part of the normal test suite.  Run
# this module explicitly with RUN_LIVE_API_TESTS=1 when an external check is
# intentional and network access/credentials are available.
pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_LIVE_API_TESTS") != "1",
    reason="Live Travelpayouts tests are opt-in; set RUN_LIVE_API_TESTS=1 explicitly.",
)


def _env(name, default=""):
    """Get environment variable safely."""
    return (os.environ.get(name, default) or "").strip()


class TestTravelpayoutsPricesOneWayLive:
    """Live tests against the official Travelpayouts GraphQL API."""

    def test_api_token_is_configured(self):
        """Verify that TRAVELPAYOUTS_API_TOKEN is available."""
        token = _env("TRAVELPAYOUTS_API_TOKEN")
        assert token, "TRAVELPAYOUTS_API_TOKEN must be set in .env"
        # Verify it looks like a valid token (not empty)
        assert len(token) > 10, "TRAVELPAYOUTS_API_TOKEN appears too short"

    def test_build_query_for_kul_to_pen_september_2026(self):
        """Test building a query for KUL -> PEN September 2026."""
        query = build_prices_one_way_query(
            origin="KUL",
            destination="PEN",
            depart_month="2026-09",
            sort_by="price",
            sort_order="asc",
        )

        assert "prices_one_way" in query
        assert "KUL" in query
        assert "PEN" in query
        assert "2026-09-01" in query  # Should be YYYY-MM-DD format
        assert 'currency: "MYR"' in query
        assert "sorting: VALUE_ASC" in query
        assert "departure_at" in query
        assert "value" in query
        assert "trip_duration" in query
        assert "ticket_link" in query

    def test_request_prices_one_way_kul_to_pen_september_2026(self):
        """Perform a real request for KUL -> PEN September 2026.

        This test:
        - Loads the API token from environment
        - Builds a query for one-way flights
        - Sends it to the official Travelpayouts endpoint
        - Verifies the response structure
        - Prints the generated query (without token) if it fails
        - Does NOT print or expose the token
        """
        api_token = _env("TRAVELPAYOUTS_API_TOKEN")
        if not api_token:
            pytest.skip("TRAVELPAYOUTS_API_TOKEN not configured")

        # Build the query
        query = build_prices_one_way_query(
            origin="KUL",
            destination="PEN",
            depart_months="2026-09-18",
            limit=5,  # Limit results for faster testing
            sort_by="price",
            sort_order="asc",
        )

        # Print query for debugging (safe - no token)
        print(f"\n\nGenerated GraphQL Query:")
        print(query)

        # Make the request
        response = request_travelpayouts_prices_one_way(query, api_token=api_token)

        # Verify response structure
        assert response is not None, "Response should not be None"
        assert isinstance(response, dict), "Response should be a dict"

        assert "data" in response, response
        assert not response.get("errors"), response.get("errors")
        prices = extract_prices_one_way(response)
        assert prices, "Expected at least one KUL-PEN MYR price"
        assert all(price["departure_at"].startswith("2026-09-18") for price in prices)

        first_price = prices[0]
        assert isinstance(first_price["value"], (int, float)), "value should be numeric"
        assert isinstance(first_price["ticket_link"], str), "ticket_link should be string"
        assert "expected_price_currency=myr" in first_price["ticket_link"].lower()

        print(f"\nReceived {len(prices)} MYR prices")
        print(f"  First price: {first_price['value']} MYR")

    def test_format_live_response(self):
        """Test formatting the live API response."""
        api_token = _env("TRAVELPAYOUTS_API_TOKEN")
        if not api_token:
            pytest.skip("TRAVELPAYOUTS_API_TOKEN not configured")

        # Make request
        query = build_prices_one_way_query(
            origin="KUL",
            destination="PEN",
            depart_month="2026-12",
            limit=3,
        )
        response = request_travelpayouts_prices_one_way(query, api_token=api_token)

        # Format the response
        formatted = format_travelpayouts_prices(response)

        assert formatted is not None
        assert isinstance(formatted, dict)
        assert "prices" in formatted
        assert "count" in formatted
        assert isinstance(formatted["prices"], list)
        assert isinstance(formatted["count"], int)

        if formatted["count"] > 0:
            print(f"\nFormatted response contains {formatted['count']} prices")

    def test_error_without_token(self):
        """Verify that missing token raises appropriate error."""
        # Clear token temporarily for this test
        original_token = _env("TRAVELPAYOUTS_API_TOKEN")
        if "TRAVELPAYOUTS_API_TOKEN" in os.environ:
            del os.environ["TRAVELPAYOUTS_API_TOKEN"]

        try:
            query = build_prices_one_way_query(
                origin="KUL",
                destination="PEN",
                depart_month="2026-12",
            )
            # Should raise TravelpayoutsConfigurationError
            with pytest.raises(TravelpayoutsConfigurationError):
                request_travelpayouts_prices_one_way(query, api_token=None)
        finally:
            # Restore token
            if original_token:
                os.environ["TRAVELPAYOUTS_API_TOKEN"] = original_token

    def test_different_route_prices(self):
        """Test querying a different route (optional extended test)."""
        api_token = _env("TRAVELPAYOUTS_API_TOKEN")
        if not api_token:
            pytest.skip("TRAVELPAYOUTS_API_TOKEN not configured")

        # Try a different route
        query = build_prices_one_way_query(
            origin="SIN",
            destination="BKK",
            depart_month="2026-12",
            limit=3,
        )

        response = request_travelpayouts_prices_one_way(query, api_token=api_token)

        assert response is not None
        # Response may have data or errors, both are valid
        assert isinstance(response, dict)
