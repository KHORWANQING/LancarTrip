"""
Tests for Travelpayouts GraphQL Data API adapter.

This module tests the Travelpayouts GraphQL API (prices_one_way) integration
for one-way flight searches using the official Data API.

Official API Reference:
- Endpoint: https://api.travelpayouts.com/graphql/v1/query
- Query: prices_one_way with origin, destination, depart_months, paging, sorting
- Response fields: departure_at, value, trip_duration, ticket_link
- Authentication: X-Access-Token header
"""

import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

import pytest

from services.travelpayouts_graphql_adapter import (
    build_prices_one_way_query,
    extract_prices_one_way,
    format_travelpayouts_prices,
    request_travelpayouts_prices_one_way,
    TravelpayoutsAuthenticationError,
    TravelpayoutsGraphQLError,
    TravelpayoutsNetworkError,
)


PROJECT_DIR = Path(__file__).resolve().parents[1]
TRAVELPAYOUTS_GRAPHQL_ENDPOINT = "https://api.travelpayouts.com/graphql/v1/query"


class TestPricesOneWayQueryBuilder:
    """Tests for prices_one_way GraphQL query construction."""

    def test_build_prices_one_way_query_basic(self):
        """Test building a basic prices_one_way query."""
        query = build_prices_one_way_query(
            origin="KUL",
            destination="PEN",
            depart_month="2026-12",
        )

        assert "prices_one_way" in query
        assert "KUL" in query
        assert "PEN" in query
        assert "2026-12" in query
        assert 'currency: "MYR"' in query
        params_block = query.split("params:", 1)[1].split("    }", 1)[0]
        assert "currency:" not in params_block
        assert "departure_at" in query
        assert "value" in query
        assert "trip_duration" in query
        assert "ticket_link" in query

    def test_build_prices_one_way_query_with_paging(self):
        """Test query with paging parameters."""
        query = build_prices_one_way_query(
            origin="SIN",
            destination="BKK",
            depart_month="2026-12",
            limit=10,
            offset=0,
        )

        assert "prices_one_way" in query
        assert "SIN" in query
        assert "BKK" in query
        assert "paging" in query
        assert "10" in query
        assert 'currency: "MYR"' in query

    def test_build_prices_one_way_query_with_sorting(self):
        """Test query with sorting parameters."""
        query = build_prices_one_way_query(
            origin="KUL",
            destination="CGK",
            depart_month="2026-12",
            sort_by="price",
            sort_order="asc",
        )

        assert "prices_one_way" in query
        assert "KUL" in query
        assert "CGK" in query
        assert "sorting" in query
        assert "sorting: VALUE_ASC" in query
        assert "VALUE_PRICE_ASC" not in query
        assert 'currency: "MYR"' in query

    def test_build_prices_one_way_query_accepts_configured_currency(self):
        """Currency remains a top-level prices_one_way argument."""
        query = build_prices_one_way_query(
            origin="KUL",
            destination="PEN",
            depart_month="2026-12",
            currency="USD",
        )

        assert 'currency: "USD"' in query
        params_block = query.split("params:", 1)[1].split("    }", 1)[0]
        assert "currency:" not in params_block

    def test_build_prices_one_way_query_multiple_months(self):
        """Test query with multiple departure months."""
        query = build_prices_one_way_query(
            origin="KUL",
            destination="PEN",
            depart_months=["2026-12", "2027-01"],
        )

        assert "prices_one_way" in query
        assert "KUL" in query
        assert "PEN" in query
        assert "2026-12" in query
        assert "2027-01" in query

    def test_build_prices_one_way_query_with_exact_departure_dates(self):
        query = build_prices_one_way_query(
            origin="KUL",
            destination="PEN",
            depart_month="2026-09",
            depart_dates=["2026-09-18"],
        )

        assert 'depart_dates: "2026-09-18"' in query
        assert "depart_months" not in query


class TestTravelpayoutsGraphQLRequests:
    """Tests for Travelpayouts GraphQL API requests."""

    def test_request_prices_one_way_succeeds_with_valid_response(self, monkeypatch):
        """Test successful prices_one_way GraphQL request."""
        response_data = json.dumps({
            "data": {
                "prices_one_way": [
                    {
                        "departure_at": "2026-12-02",
                        "value": 150,
                        "trip_duration": 2,
                        "ticket_link": "https://example.com/ticket/1"
                    },
                    {
                        "departure_at": "2026-12-03",
                        "value": 175,
                        "trip_duration": 2,
                        "ticket_link": "https://example.com/ticket/2"
                    }
                ]
            }
        }).encode()

        mock_response = MagicMock()
        mock_response.read.return_value = response_data
        # Configure context manager to return self
        mock_response.__enter__.return_value = mock_response
        mock_response.__exit__.return_value = None
        
        def mock_urlopen(request, *args, **kwargs):
            return mock_response

        monkeypatch.setattr("services.travelpayouts_graphql_adapter.urlopen", mock_urlopen)

        result = request_travelpayouts_prices_one_way(
            query='{ prices_one_way(origin: "KUL", destination: "PEN") { departure_at value trip_duration ticket_link } }',
            api_token="test-token",
        )

        assert result["data"] is not None
        assert "prices_one_way" in result["data"]
        assert len(result["data"]["prices_one_way"]) == 2

    def test_request_uses_correct_endpoint(self, monkeypatch):
        """Test that request uses official Travelpayouts GraphQL endpoint."""
        captured_url = {}

        class MockResponse:
            status = 200
            def read(self):
                return b'{"data": {"prices_one_way": []}}'
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass

        def mock_urlopen(url, *args, **kwargs):
            if isinstance(url, str):
                captured_url["url"] = url
            else:
                captured_url["url"] = url.get_full_url()
            return MockResponse()

        monkeypatch.setattr("services.travelpayouts_graphql_adapter.urlopen", mock_urlopen)

        request_travelpayouts_prices_one_way(
            query="{ prices_one_way { departure_at } }",
            api_token="test-token",
        )

        assert TRAVELPAYOUTS_GRAPHQL_ENDPOINT in captured_url["url"]

    def test_request_uses_x_access_token_header(self, monkeypatch):
        """Test that X-Access-Token header is used for authentication."""
        captured_headers = {}

        class MockResponse:
            status = 200
            def read(self):
                return b'{"data": {}}'
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass

        def mock_urlopen(request, *args, **kwargs):
            # Headers are case-insensitive, so check both forms
            for key, value in request.headers.items():
                captured_headers[key] = value
            return MockResponse()

        monkeypatch.setattr("services.travelpayouts_graphql_adapter.urlopen", mock_urlopen)

        test_token = "my-secret-api-token"
        request_travelpayouts_prices_one_way(
            query="{ prices_one_way { value } }",
            api_token=test_token,
        )

        # Check for X-Access-Token header (case-insensitive)
        header_found = False
        for key in captured_headers:
            if key.lower() == "x-access-token":
                assert captured_headers[key] == test_token
                header_found = True
                break
        assert header_found, f"X-Access-Token header not found in {list(captured_headers.keys())}"

    def test_request_handles_network_error(self, monkeypatch):
        """Test error handling for network failures."""
        def mock_urlopen_error(*args, **kwargs):
            raise ConnectionError("Network error")

        monkeypatch.setattr("services.travelpayouts_graphql_adapter.urlopen", mock_urlopen_error)

        with pytest.raises(TravelpayoutsNetworkError):
            request_travelpayouts_prices_one_way(
                query="{ prices_one_way { departure_at } }",
                api_token="test-token",
            )

    def test_request_handles_authentication_error(self, monkeypatch):
        """Test handling of authentication errors."""
        def mock_urlopen(url, *args, **kwargs):
            from urllib.error import HTTPError
            raise HTTPError(
                TRAVELPAYOUTS_GRAPHQL_ENDPOINT,
                401,
                "Unauthorized",
                {},
                Mock(read=lambda: b'{"errors": [{"message": "Authentication required"}]}'),
            )

        monkeypatch.setattr("services.travelpayouts_graphql_adapter.urlopen", mock_urlopen)

        with pytest.raises(TravelpayoutsAuthenticationError):
            request_travelpayouts_prices_one_way(
                query="{ prices_one_way { value } }",
                api_token="invalid-token",
            )

    def test_request_handles_forbidden_error(self, monkeypatch):
        from urllib.error import HTTPError

        def mock_urlopen(*args, **kwargs):
            raise HTTPError(
                TRAVELPAYOUTS_GRAPHQL_ENDPOINT,
                403,
                "Forbidden",
                {},
                Mock(read=lambda: b"{}"),
            )

        monkeypatch.setattr("services.travelpayouts_graphql_adapter.urlopen", mock_urlopen)

        with pytest.raises(TravelpayoutsAuthenticationError):
            request_travelpayouts_prices_one_way("{}", api_token="test-token")

    def test_request_handles_graphql_error_in_http_200(self, monkeypatch):
        response = MagicMock()
        response.read.return_value = json.dumps({
            "errors": [{"message": "Invalid query"}]
        }).encode()
        response.__enter__.return_value = response
        response.__exit__.return_value = None
        monkeypatch.setattr(
            "services.travelpayouts_graphql_adapter.urlopen",
            lambda *args, **kwargs: response,
        )

        with pytest.raises(TravelpayoutsGraphQLError):
            request_travelpayouts_prices_one_way("{}", api_token="test-token")

    def test_request_handles_timeout(self, monkeypatch):
        monkeypatch.setattr(
            "services.travelpayouts_graphql_adapter.urlopen",
            lambda *args, **kwargs: (_ for _ in ()).throw(TimeoutError("timed out")),
        )

        with pytest.raises(TravelpayoutsNetworkError):
            request_travelpayouts_prices_one_way("{}", api_token="test-token")


class TestPricesOneWayResponseExtraction:
    """Tests for prices_one_way response parsing and extraction."""

    def test_extract_prices_one_way_from_graphql_response(self):
        """Test extracting prices from prices_one_way GraphQL response."""
        response = {
            "data": {
                "prices_one_way": [
                    {
                        "departure_at": "2026-12-02",
                        "value": 150,
                        "trip_duration": 2,
                        "ticket_link": "https://example.com/ticket/1"
                    },
                    {
                        "departure_at": "2026-12-05",
                        "value": 200,
                        "trip_duration": 3,
                        "ticket_link": "https://example.com/ticket/2"
                    },
                ]
            }
        }

        prices = extract_prices_one_way(response)

        assert len(prices) == 2
        assert prices[0]["departure_at"] == "2026-12-02"
        assert prices[0]["value"] == 150
        assert prices[0]["trip_duration"] == 2
        assert prices[0]["ticket_link"] == "https://example.com/ticket/1"
        assert prices[1]["value"] == 200

    def test_extract_prices_one_way_handles_empty_response(self):
        """Test handling empty prices_one_way response."""
        response = {
            "data": {
                "prices_one_way": []
            }
        }

        prices = extract_prices_one_way(response)
        assert prices == []

    def test_extract_prices_one_way_handles_graphql_errors(self):
        """Test handling response with GraphQL errors."""
        response = {
            "errors": [
                {
                    "message": "Invalid origin airport code",
                    "extensions": {"code": "BAD_USER_INPUT"}
                }
            ]
        }

        prices = extract_prices_one_way(response)
        assert prices is None or len(prices) == 0

    def test_extract_prices_one_way_requires_all_fields(self):
        """Test that extracted prices include all required fields."""
        response = {
            "data": {
                "prices_one_way": [
                    {
                        "departure_at": "2026-12-02",
                        "value": 150,
                        "trip_duration": 2,
                        "ticket_link": "https://example.com/ticket/1"
                    }
                ]
            }
        }

        prices = extract_prices_one_way(response)

        assert len(prices) == 1
        assert "departure_at" in prices[0]
        assert "value" in prices[0]
        assert "trip_duration" in prices[0]
        assert "ticket_link" in prices[0]


class TestTravelpayoutsPricesFormatting:
    """Tests for response formatting and standardization."""

    def test_format_travelpayouts_prices_standardizes_output(self):
        """Test formatting response to standard format."""
        response = {
            "data": {
                "prices_one_way": [
                    {
                        "departure_at": "2026-12-02",
                        "value": 150,
                        "trip_duration": 2,
                        "ticket_link": "https://example.com/ticket/1"
                    },
                    {
                        "departure_at": "2026-12-05",
                        "value": 200,
                        "trip_duration": 3,
                        "ticket_link": "https://example.com/ticket/2"
                    }
                ]
            }
        }

        formatted = format_travelpayouts_prices(response)

        assert formatted is not None
        assert isinstance(formatted, dict)
        assert "prices" in formatted or "data" in formatted

    def test_format_travelpayouts_prices_includes_count_metadata(self):
        """Test that formatted response includes metadata about price count."""
        response = {
            "data": {
                "prices_one_way": [
                    {
                        "departure_at": "2026-12-02",
                        "value": 150,
                        "trip_duration": 2,
                        "ticket_link": "https://example.com/ticket/1"
                    }
                ]
            }
        }

        formatted = format_travelpayouts_prices(response)

        assert formatted is not None
        # Should have count or length metadata
        assert "count" in formatted or "total" in formatted or len(formatted.get("prices", [])) == 1


class TestTravelpayoutsPricesIntegration:
    """Integration tests for Travelpayouts prices_one_way service."""

    def test_full_prices_one_way_workflow(self, monkeypatch):
        """Test complete prices_one_way search workflow."""
        response_data = json.dumps({
            "data": {
                "prices_one_way": [
                    {
                        "departure_at": "2026-12-02",
                        "value": 150,
                        "trip_duration": 2,
                        "ticket_link": "https://example.com/ticket/1"
                    },
                    {
                        "departure_at": "2026-12-05",
                        "value": 175,
                        "trip_duration": 2,
                        "ticket_link": "https://example.com/ticket/2"
                    }
                ]
            }
        }).encode()

        mock_response = MagicMock()
        mock_response.read.return_value = response_data
        # Configure context manager to return self
        mock_response.__enter__.return_value = mock_response
        mock_response.__exit__.return_value = None
        
        def mock_urlopen(request, *args, **kwargs):
            return mock_response

        monkeypatch.setattr("services.travelpayouts_graphql_adapter.urlopen", mock_urlopen)

        # Simulate full workflow
        query = build_prices_one_way_query(
            origin="KUL",
            destination="PEN",
            depart_month="2026-12",
        )
        response = request_travelpayouts_prices_one_way(query, "test-token")
        prices = extract_prices_one_way(response)
        formatted = format_travelpayouts_prices(response)

        assert prices is not None
        assert len(prices) == 2
        assert formatted is not None
        assert prices[0]["value"] < prices[1]["value"]

    def test_prices_sorted_by_value(self):
        """Test that prices can be sorted by value."""
        response = {
            "data": {
                "prices_one_way": [
                    {
                        "departure_at": "2026-12-05",
                        "value": 200,
                        "trip_duration": 3,
                        "ticket_link": "https://example.com/ticket/2"
                    },
                    {
                        "departure_at": "2026-12-02",
                        "value": 150,
                        "trip_duration": 2,
                        "ticket_link": "https://example.com/ticket/1"
                    },
                ]
            }
        }

        prices = extract_prices_one_way(response)
        sorted_prices = sorted(prices, key=lambda x: x["value"])

        assert sorted_prices[0]["value"] == 150
        assert sorted_prices[1]["value"] == 200


# Fixtures


@pytest.fixture
def sample_prices_one_way_response():
    """Sample prices_one_way GraphQL response for testing."""
    return {
        "data": {
            "prices_one_way": [
                {
                    "departure_at": "2026-12-02",
                    "value": 150,
                    "trip_duration": 2,
                    "ticket_link": "https://example.com/ticket/1"
                },
                {
                    "departure_at": "2026-12-05",
                    "value": 175,
                    "trip_duration": 2,
                    "ticket_link": "https://example.com/ticket/2"
                },
                {
                    "departure_at": "2026-12-08",
                    "value": 200,
                    "trip_duration": 3,
                    "ticket_link": "https://example.com/ticket/3"
                },
            ]
        }
    }


@pytest.fixture
def sample_graphql_error_response():
    """Sample GraphQL error response for testing."""
    return {
        "errors": [
            {
                "message": "Invalid airport code",
                "extensions": {
                    "code": "BAD_USER_INPUT",
                }
            }
        ]
    }


@pytest.fixture
def sample_authentication_error_response():
    """Sample authentication error response."""
    return {
        "errors": [
            {
                "message": "API token is invalid or expired",
                "extensions": {
                    "code": "UNAUTHENTICATED",
                }
            }
        ]
    }
