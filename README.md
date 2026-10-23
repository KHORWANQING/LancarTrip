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

## Default Accounts

- Admin email: `admin@example.com`
- Admin password: `admin12345`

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
