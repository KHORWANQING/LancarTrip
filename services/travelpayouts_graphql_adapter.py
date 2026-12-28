"""Travelpayouts GraphQL Data API adapter for prices_one_way queries.

This module handles requests to the official Travelpayouts GraphQL Data API
for one-way flight price searches.

Official API Reference:
- Endpoint: https://api.travelpayouts.com/graphql/v1/query
- Query: prices_one_way
- Parameters: origin, destination, depart_months, paging, sorting, currency
- Response fields: departure_at, value, trip_duration, ticket_link
- Authentication: X-Access-Token header
"""

import json
import os
import socket
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class TravelpayoutsConfigurationError(RuntimeError):
    """Raised when Travelpayouts API token is not configured."""


class TravelpayoutsAuthenticationError(RuntimeError):
    """Raised when Travelpayouts rejects the API credentials."""


class TravelpayoutsHTTPError(RuntimeError):
    """Raised when Travelpayouts returns a non-success HTTP status."""

    def __init__(self, status_code, message="Travelpayouts HTTP request failed"):
        self.status_code = status_code
        super().__init__(message)


class TravelpayoutsNetworkError(RuntimeError):
    """Raised when the Travelpayouts endpoint cannot be reached."""


class TravelpayoutsResponseError(RuntimeError):
    """Raised when Travelpayouts returns invalid JSON."""


class TravelpayoutsGraphQLError(RuntimeError):
    """Raised when the GraphQL response contains an errors field."""


TRAVELPAYOUTS_GRAPHQL_ENDPOINT = "https://api.travelpayouts.com/graphql/v1/query"
DEFAULT_TRAVELPAYOUTS_CURRENCY = "MYR"


def _env(name, default=""):
    """Get environment variable with optional default."""
    return (os.environ.get(name, default) or "").strip()


def _travelpayouts_api_token():
    """Get Travelpayouts API token from environment."""
    return _env("TRAVELPAYOUTS_API_TOKEN")


def build_prices_one_way_query(
    origin,
    destination,
    depart_month=None,
    depart_months=None,
    limit=None,
    offset=None,
    sort_by=None,
    sort_order=None,
    currency=None,
    depart_dates=None,
):
    """Build a GraphQL query for prices_one_way.

    Args:
        origin: Airport code (e.g., "KUL")
        destination: Airport code (e.g., "PEN")
        depart_month: Single month in YYYY-MM format (e.g., "2026-12")
                      Will be converted to YYYY-MM-DD (day 01) as per official API
        depart_months: Single month string in YYYY-MM format (same as depart_month)
        depart_dates: Departure date or dates in YYYY-MM-DD format. When supplied,
                      this takes precedence over depart_month/depart_months and
                      uses the API's exact-date filter.
        limit: Number of results to return
        offset: Pagination offset
        sort_by: Sort field for enum value (e.g., "price" for VALUE_PRICE)
        sort_order: Sort order ("asc" for VALUE_ASC or "desc" for VALUE_DESC)
        currency: Price currency code. Defaults to MYR or
              TRAVELPAYOUTS_CURRENCY when configured.

    Returns:
        GraphQL query string for prices_one_way using official API format
    """
    # Build params object with origin, destination, and exactly one date filter.
    # Exact-date searches must use depart_dates; depart_months returns nearby
    # dates which are later rejected by our strict date check.
    params_lines = [
        f'      origin: "{origin}"',
        f'      destination: "{destination}"',
    ]
    
    if depart_dates:
        dates = [depart_dates] if isinstance(depart_dates, str) else list(depart_dates)
        dates_value = ", ".join(json.dumps(str(value)) for value in dates)
        if len(dates) == 1:
            params_lines.append(f"      depart_dates: {dates_value}")
        else:
            params_lines.append(f"      depart_dates: [{dates_value}]")
    else:
        month_values = depart_month if depart_month is not None else depart_months
        if month_values:
            months = [month_values] if isinstance(month_values, str) else list(month_values)
            normalized_months = []
            for month_value in months:
                month_value = str(month_value)
                if len(month_value) == 7 and month_value[4] == "-":
                    month_value = f"{month_value}-01"
                normalized_months.append(month_value)
            if len(normalized_months) == 1:
                params_lines.append(f'      depart_months: "{normalized_months[0]}"')
            else:
                months_value = ", ".join(json.dumps(value) for value in normalized_months)
                params_lines.append(f"      depart_months: [{months_value}]")
    
    params_str = "\n".join(params_lines)

    # Build paging parameter (both limit and offset are optional parameters)
    paging_lines = []
    if limit is not None:
        paging_lines.append(f"      limit: {limit}")
    # offset defaults to 0 if not provided but limit is given
    offset_value = offset if offset is not None else 0
    if limit is not None or offset is not None:
        paging_lines.append(f"      offset: {offset_value}")
    
    paging_str = ""
    if paging_lines:
        paging_str = "    paging: {\n" + "\n".join(paging_lines) + "\n    }"

    # Build sorting parameter as enum value (optional). The API uses VALUE_ASC
    # and VALUE_DESC for price sorting; PRICE is not part of the enum name.
    sorting_str = ""
    if sort_by or sort_order:
        sort_field = (sort_by or "value").upper()
        sort_dir = (sort_order or "asc").upper()
        sorting_value = (
            f"VALUE_{sort_dir}" if sort_field == "PRICE"
            else f"VALUE_{sort_field}_{sort_dir}"
        )
        sorting_str = f"    sorting: {sorting_value}"

    currency_value = currency or _env(
        "TRAVELPAYOUTS_CURRENCY", DEFAULT_TRAVELPAYOUTS_CURRENCY
    )
    currency_str = f'    currency: "{currency_value}"' if currency_value else ""

    # Combine all parts
    parts = [
        "    params: {",
        params_str,
        "    }",
        paging_str,
        sorting_str,
        currency_str,
    ]
    args_str = "\n".join(p for p in parts if p)

    # Build the query requesting all required fields
    query = f"""{{
  prices_one_way(
{args_str}
  ) {{
    departure_at
    value
    trip_duration
    ticket_link
  }}
}}"""

    return query


def request_travelpayouts_prices_one_way(query, api_token=None, timeout=30):
    """Send a GraphQL request to Travelpayouts prices_one_way endpoint.

    Args:
        query: GraphQL query string
        api_token: Travelpayouts API token (uses env if not provided)
        timeout: Request timeout in seconds

    Returns:
        Parsed JSON response dict.

    Raises:
        TravelpayoutsAuthenticationError: for HTTP 401/403 responses.
        TravelpayoutsHTTPError: for other non-2xx responses.
        TravelpayoutsNetworkError: for timeout/DNS/connection failures.
        TravelpayoutsResponseError: for invalid JSON responses.
        TravelpayoutsGraphQLError: for GraphQL errors in a 2xx response.
    """
    api_token = api_token or _travelpayouts_api_token()

    if not api_token:
        raise TravelpayoutsConfigurationError(
            "Set TRAVELPAYOUTS_API_TOKEN in the environment."
        )

    # Prepare the request payload
    payload = json.dumps({"query": query}).encode("utf-8")

    # Build the request with X-Access-Token header
    request = Request(
        TRAVELPAYOUTS_GRAPHQL_ENDPOINT,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "X-Access-Token": api_token,
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=timeout) as raw_response:
            response_data = json.loads(raw_response.read().decode("utf-8"))
    except HTTPError as error:
        message = f"Travelpayouts HTTP {error.code}"
        if error.code in {401, 403}:
            raise TravelpayoutsAuthenticationError(message) from error
        raise TravelpayoutsHTTPError(error.code, message) from error
    except (URLError, TimeoutError, socket.timeout, ConnectionError) as error:
        raise TravelpayoutsNetworkError(
            "Travelpayouts network request failed"
        ) from error
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise TravelpayoutsResponseError(
            "Travelpayouts returned invalid JSON"
        ) from error

    if not isinstance(response_data, dict):
        raise TravelpayoutsResponseError("Travelpayouts returned an invalid response")
    if response_data.get("errors"):
        raise TravelpayoutsGraphQLError("Travelpayouts returned GraphQL errors")
    return response_data


def extract_prices_one_way(response):
    """Extract prices_one_way array from GraphQL response.

    Args:
        response: Parsed GraphQL response dict

    Returns:
        List of price objects with departure_at, value, trip_duration, ticket_link,
        or None if response contains errors
    """
    if not isinstance(response, dict):
        return None

    # Check for GraphQL errors
    if "errors" in response:
        return None

    # Extract prices_one_way from data
    data = response.get("data", {})
    if not isinstance(data, dict):
        return None
    prices = data.get("prices_one_way", [])

    return prices if isinstance(prices, list) else None


def format_travelpayouts_prices(response):
    """Format Travelpayouts prices_one_way response to standard output.

    Args:
        response: Parsed GraphQL response dict

    Returns:
        Standardized response dict with prices and metadata
    """
    if not response:
        return {"prices": [], "count": 0}

    # Check for errors
    if "errors" in response:
        return {"prices": [], "count": 0, "errors": response["errors"]}

    # Extract prices
    prices = extract_prices_one_way(response)
    if prices is None:
        return {"prices": [], "count": 0}

    return {
        "prices": prices,
        "count": len(prices),
    }
