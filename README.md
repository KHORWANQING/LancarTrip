# Travel Itinerary Recommendation System

Flask + SQLite implementation based on `Detailed_Travel_Itinerary_Requirements.md` and `implementation.md`.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
flask --app app init-db
flask --app app run
```

Open `http://127.0.0.1:5000`.

## Admin Account

Set `ADMIN_EMAIL` and `ADMIN_PASSWORD` as environment variables before running
`flask --app app init-db` to create the initial administrator account.

Create normal user accounts through `/signup`.

## Flight live pricing setup

To enable real-time flight pricing, set these environment variables before starting Flask:

```bash
export FLIGHT_API_PROVIDER=amadeus
export FLIGHT_API_KEY=your_amadeus_api_key
export FLIGHT_API_SECRET=your_amadeus_api_secret
export FLIGHT_API_BASE_URL=https://test.api.amadeus.com
export FLIGHT_API_TIMEOUT_SECONDS=10

# Optional bus API. The adapter requests GET {BUS_API_BASE_URL}/search and
# expects {"offers": [{"price": 35, "currency": "MYR", "operator": "..."}]}.
export BUS_API_PROVIDER=your_provider_name
export BUS_API_KEY=your_bus_api_key
export BUS_API_BASE_URL=https://your-bus-provider.example/api
export BUS_API_TIMEOUT_SECONDS=10
```

If the flight key is missing or uses demo values, the app falls back to the built-in Malaysia fare estimate. If the bus key or endpoint is missing, bus recommendations continue using the built-in fare estimate and booking link instead of crashing.

The AI dialog uses `GEMINI_MODEL` and defaults to `gemini-3.8-flash`. Set this
variable in `.env` if the available model for your Gemini API key changes.

The itinerary options page shows indicative accommodation recommendations for
the requested number of nights, including a hotel name and Agoda/Booking.com
search links. These are estimates rather than live quotes; the booking site
must be checked for current availability and final prices. Accommodation
remains separate from the transport and attraction total.

## Malaysia attraction data

The database includes the original bilingual workbooks plus a curated set of
additional attractions in
[`data/malaysia_additional_attractions.py`](data/malaysia_additional_attractions.py).
The additional list covers Kuala Lumpur and the Klang Valley, Penang, Melaka,
Cameron Highlands, Ipoh and Perak, Johor, Pahang, Langkawi and Kedah, Sabah,
Sarawak, and several other Malaysian states and federal territories. It is
loaded by `flask --app app init-db` through `seed.py`; imports are idempotent by
attraction name.

Opening hours and admission prices for the newly added entries are deliberately
marked as requiring an official operator check because they change by season,
weather, maintenance, and public holiday. Confirm those details before
presenting them as fixed itinerary commitments.

## Main Features

- User sign up, login, logout, password hashing, and account lock after five failed attempts.
- Natural-language travel query parsing for Malay and English examples.
- Destination validation using active tourism data in SQLite.
- Day-by-day itinerary generation with place details.
- Save and print itinerary support.
- Admin login and tourism place create, edit, search, filter, and soft delete.

## Testing

```bash
python -m pytest -q
```

In this environment, Python is available as `python3`, but `pip`, Flask, Flask-SQLAlchemy, Flask-Login, and pytest are not installed, so only syntax compilation was verified here.

## Timed itinerary schedules

Itinerary pages, the final view, and PDF downloads now share a deterministic
schedule. Stored visit durations (including hour/minute ranges) are used; missing
or unsupported durations reserve 90 minutes and are labelled provisional. Meals
reserve 60 minutes. Each subsequent stop includes a 15-minute rest buffer and a
clearly labelled driving estimate (straight-line distance × 1.4 at 30 km/h,
rounded up to five minutes). Missing coordinates reserve a provisional 30 minutes
and show a warning. These are not road-network or live-traffic travel times;
hotel/airport transfers, ferries and public transport are not calculated.

The scheduler waits for opening and, when space permits, brings a visit forward
to finish before closing. It preserves stop order and never shortens visits to
hide conflicts. Explicit daily hours and `; closed Monday` / `; tutup Isnin`
style weekly closures are checked against the departure date. Qualified, split,
overnight or otherwise unsupported hours remain unverified. Closing conflicts
and days ending after 21:00 are included in PDF notes for manual replanning.
The web timeline shows start/end times without the additional scheduling notes. Stored plans
are not rewritten when viewed, and no database migration is required.

## Verified database expansion (24 October 2026)

An additive batch of 17 attractions and 8 restaurants is available in
[`data/import_batches/malaysia_verified_expansion_2026-10-24.json`](data/import_batches/malaysia_verified_expansion_2026-10-24.json).
Operator sources, verification dates, admission categories and closure exceptions
are retained in that file. See the
[import report](data/review_batches/malaysia_expansion_2026-10-24.md) for the applied
counts, backup and replay commands. New-place imports now accept both coordinates
as NULL; partial or invalid coordinate pairs are still rejected. Restaurant
inclusion does not assert halal or allergen status. This batch is replayed through
the reference importer rather than the legacy seed command.
