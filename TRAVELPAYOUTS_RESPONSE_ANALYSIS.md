# Travelpayouts GraphQL API Response Analysis

**Generated:** 2026-09-12  
**API Endpoint:** https://api.travelpayouts.com/graphql/v1/query  
**Query Type:** `prices_one_way`  
**Test Route:** KUL (Kuala Lumpur) → PEN (Penang), December 2026

---

## 1. Complete Response Structure

### Sample Response
```json
{
  "data": {
    "prices_one_way": [
      {
        "departure_at": "2026-12-09T12:10:00+08:00",
        "value": 2016.93,
        "trip_duration": 0,
        "ticket_link": "/KUL0912PEN1?t=FY17968182001796821800000060KULPEN_5dbd25ef31c762f10ea949068f1dba87_2024&search_date=10092026&expected_price_uuid=01a08b54-0626-8030-2e1a-7808adc5fe7d&static_fare_key=TY%7CP0%7CH1%7CL0%7CCH1%7CR0%7CTBC0&itinerary_key=j0lYv7X4JnRluP8O0My8Hw&expected_price_source=share&expected_price_currency=rub&expected_price=2017"
      },
      {
        "departure_at": "2026-12-15T06:40:00+08:00",
        "value": 2121,
        "trip_duration": 0,
        "ticket_link": "/KUL1512PEN1?t=MH17973168001797320700000065SZBPEN_079d225a84489fabded20a9e82a4ca32_2121&search_date=12092026&expected_price_uuid=01a093c8-01c3-8030-e90e-9d247368add0&static_fare_key=TY%7CP0%7CH1%7CL1_1_10%7CCH0%7CR0%7CTBC1&itinerary_key=H3nTK5n5XY3PLzZYCYO6RQ&expected_price_source=share&expected_price_currency=rub&expected_price=2121"
      },
      {
        "departure_at": "2026-12-21T06:40:00+08:00",
        "value": 2152.48,
        "trip_duration": 0,
        "ticket_link": "/KUL2112PEN1?t=MH17978352001797839100000065SZBPEN_cf0a6e69948532d9653ea27be3156907_2151&search_date=06092026&expected_price_uuid=01a07680-c2c0-8030-204e-b69de0bedb97&static_fare_key=TY%7CP0%7CH1%7CL1_1_10%7CCH0%7CR0%7CTBC1&itinerary_key=H3nTK5n5XY3PLzZYCYO6RQ&expected_price_source=share&expected_price_currency=rub&expected_price=2152"
      }
    ]
  }
}
```

---

## 2. Response Fields Explanation

### `prices_one_way[]` Array

Each price object contains **exactly 4 fields**:

| Field | Type | Example | Description |
|-------|------|---------|-------------|
| `departure_at` | String (ISO 8601) | `2026-12-09T12:10:00+08:00` | Departure date/time in ISO 8601 format with timezone |
| `value` | Number (Float) | `2016.93` | Price amount in **Russian Rubles (RUB)** |
| `trip_duration` | Integer | `0` | Trip duration in hours (0 suggests same-day or duration not calculated) |
| `ticket_link` | String (Relative URL) | `/KUL0912PEN1?t=...&...` | Relative path to ticket/booking page at Aviasales |

---

## 3. Understanding `ticket_link` Format

### Structure: Relative Path (Not Full URL)

The `ticket_link` is a **relative path**, not a complete URL:
- **Starts with:** `/` (leading slash indicates relative path)
- **Does NOT contain:** Domain name or protocol
- **Cannot be clicked directly** - must be converted to full URL first

### Path Decomposition

```
/KUL0912PEN1?t=...
  │   │ │ │  │
  │   │ │ │  └─ Stops (1 = direct flight, 2+ = connections)
  │   │ │ └──── Destination IATA code (PEN = Penang)
  │   │ └────── Departure month (12 = December)
  │   └──────── Departure day (09)
  └──────────── Origin IATA code (KUL = Kuala Lumpur)
```

### Query Parameters

The query string encodes flight and fare information:

```
ticket_link: /KUL0912PEN1?
  t=FY17968182001796821800000060KULPEN_5dbd25ef31c762f10ea949068f1dba87_2024
  &search_date=10092026
  &expected_price_uuid=01a08b54-0626-8030-2e1a-7808adc5fe7d
  &static_fare_key=TY%7CP0%7CH1%7CL0%7CCH1%7CR0%7CTBC0
  &itinerary_key=j0lYv7X4JnRluP8O0My8Hw
  &expected_price_source=share
  &expected_price_currency=rub
  &expected_price=2017
```

| Parameter | Value | Purpose |
|-----------|-------|---------|
| `t` | Encoded string | **Main tracking token** - encodes flight details, fare, airlines |
| `search_date` | DDMMYYYY | When the price was searched (10092026 = 10 Sept 2026) |
| `expected_price_uuid` | UUID | Unique identifier for this specific price quote |
| `static_fare_key` | Pipe-separated codes | Fare class, cancellation, luggage restrictions (decoded: TY\|P0\|H1\|L0\|CH1\|R0\|TBC0) |
| `itinerary_key` | Base64-like string | Itinerary reference for tracking |
| `expected_price_source` | `share` | Affiliate link source ("share" = shared/affiliate) |
| `expected_price_currency` | `rub` | Currency code (Russian Ruble) |
| `expected_price` | Integer | Price rounded for validation |

---

## 4. Converting to Clickable URL

### ⚠️ Critical Issue

The `ticket_link` field is **a relative path** and cannot be used as-is. It needs a **base domain**.

### The Uncertainty: Which Domain?

Travelpayouts ecosystem includes multiple domains:

1. **https://www.aviasales.com/** - Flight search engine (most likely)
   - Standard flight price booking interface
   - Most common source for price data
   - Recommended default

2. **https://www.travelpayouts.com/** - Affiliate platform
   - Could be used for affiliate tracking
   - Less common for direct flight purchases

3. **https://www.skyscanner.com/** - Another partner
   - Possible alternate destination

4. **Other partner domains** - Depending on `expected_price_source`

### Solution: Use Aviasales (Recommended)

```python
# Convert ticket_link to full URL
base_domain = "https://www.aviasales.com"
ticket_link = "/KUL0912PEN1?t=FY17968182001796821800000060KULPEN_..."
full_url = base_domain + ticket_link
# Result: https://www.aviasales.com/KUL0912PEN1?t=FY17968182001796821800000060KULPEN_...
```

### Example Conversions

| ticket_link (from API) | Full URL (for user) |
|------------------------|-------------------|
| `/KUL0912PEN1?t=FY1796...` | `https://www.aviasales.com/KUL0912PEN1?t=FY1796...` |
| `/KUL1512PEN1?t=MH1797...` | `https://www.aviasales.com/KUL1512PEN1?t=MH1797...` |
| `/KUL2112PEN1?t=MH1797...` | `https://www.aviasales.com/KUL2112PEN1?t=MH1797...` |

---

## 5. Key Findings

### ✅ What Works
- ✅ Official Travelpayouts GraphQL API is responding correctly
- ✅ Query format is correct (YYYY-MM-DD, offset required, params wrapper)
- ✅ Live API test successfully retrieves real flight prices
- ✅ Response structure is consistent
- ✅ All 4 required fields present in every price object

### ❌ What Needs Implementation
- ❌ `ticket_link` is a **relative path**, not a full URL
- ❌ Cannot be clicked directly - must prepend base domain
- ❌ Base domain choice is unclear (Aviasales vs Travelpayouts vs other)
- ❌ Affiliate tracking depends on correct domain
- ❌ Currency is always RUB (Russian Rubles) - may need conversion for user

### 📊 Observed Data Characteristics
- **Response contains:** Array of flight prices sorted by departure date (ascending)
- **Price range:** 2016-2152 RUB for KUL→PEN December 2026
- **Trip duration:** Always 0 hours (data limitation or API behavior)
- **Departure times:** Vary between early morning (06:40) to midday (12:10)
- **Flight patterns:** Mix of direct (PEN1) and possibly connected flights
- **Currency:** All prices in Russian Rubles (RUB) - **not user-local currency**

---

## 6. Implementation Recommendations

### Short-term (Analysis Phase)
1. **Display ticket_link as-is for now** (acknowledge it's a relative path)
2. **Document the base domain issue** for later decision
3. **Store raw response** in database for future use

### Medium-term (Before User Display)
1. **Decide on base domain** strategy
   - Default: `https://www.aviasales.com/` (most likely correct)
   - Configurable: Via environment variable or config file
   - Smart: Check `expected_price_source` for domain hints

2. **Create URL conversion helper function**
   ```python
   def convert_ticket_link_to_url(ticket_link, base_domain=None):
       if not base_domain:
           base_domain = "https://www.aviasales.com"
       if ticket_link.startswith("http"):
           return ticket_link  # Already full URL
       if not ticket_link.startswith("/"):
           ticket_link = "/" + ticket_link  # Add slash if missing
       return base_domain.rstrip("/") + ticket_link
   ```

3. **Add affiliate tracking parameters** (if applicable)
   - Preserve existing query parameters
   - Add Travelpayouts affiliate ID if available
   - Track click-through conversions

### Long-term (Integration)
1. **Decide on currency handling**
   - Display prices in RUB (as returned)
   - Convert to user's local currency (requires exchange rate API)
   - Show both RUB and local currency

2. **Store converted URLs** in database
   - Cache full URL (don't regenerate each time)
   - Enable URL consistency for tracking

3. **Test affiliate link validity**
   - Verify links actually work when clicked
   - Monitor conversion/booking rates
   - Validate affiliate attribution

---

## 7. Data Quality Notes

### Known Limitations

1. **Currency is hardcoded to RUB**
   - All prices returned in Russian Rubles
   - No per-user or per-route currency customization
   - User may need conversion to local currency

2. **Trip duration always 0**
   - Likely data limitation in API
   - May indicate data not provided for all routes
   - Cannot use for flight duration display

3. **Relative paths require domain knowledge**
   - API doesn't specify which domain to use
   - No `domain` or `booking_site` field in response
   - Inferred from industry knowledge (Travelpayouts → Aviasales)

4. **Search date vs departure date**
   - `search_date` in query params = when search was performed
   - `departure_at` = actual flight departure
   - Useful for tracking pricing changes over time

5. **Itinerary vs single flight**
   - Despite field name `prices_one_way`, returns complete itineraries
   - Could be single or multi-leg flights
   - `trip_duration: 0` suggests either data limitation or same-day delivery

---

## 8. Appendix: Full Example URL

```
Base: https://www.aviasales.com
Path: /KUL0912PEN1
Query: ?t=FY17968182001796821800000060KULPEN_5dbd25ef31c762f10ea949068f1dba87_2024
       &search_date=10092026
       &expected_price_uuid=01a08b54-0626-8030-2e1a-7808adc5fe7d
       &static_fare_key=TY%7CP0%7CH1%7CL0%7CCH1%7CR0%7CTBC0
       &itinerary_key=j0lYv7X4JnRluP8O0My8Hw
       &expected_price_source=share
       &expected_price_currency=rub
       &expected_price=2017

Full URL:
https://www.aviasales.com/KUL0912PEN1?t=FY17968182001796821800000060KULPEN_5dbd25ef31c762f10ea949068f1dba87_2024&search_date=10092026&expected_price_uuid=01a08b54-0626-8030-2e1a-7808adc5fe7d&static_fare_key=TY%7CP0%7CH1%7CL0%7CCH1%7CR0%7CTBC0&itinerary_key=j0lYv7X4JnRluP8O0My8Hw&expected_price_source=share&expected_price_currency=rub&expected_price=2017
```

This URL should be clickable for users to book tickets directly via Aviasales.
