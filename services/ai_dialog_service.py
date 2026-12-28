import json
import logging
import os
import re
from datetime import date, datetime, timedelta
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from services.place_style_service import STYLE_ALIASES

from services.query_service import (
    available_destinations,
    extract_destination,
    extract_duration,
    parse_travel_query,
)
from services.itinerary_service import get_airport_code


logger = logging.getLogger(__name__)
DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"
DEFAULT_OPENROUTER_MODEL = "openrouter/free"
TRAVEL_STYLES = STYLE_ALIASES
STYLE_CATEGORIES = {
    "Santai": ["Nature"],
    "Budaya": ["Heritage", "Museum"],
    "Makanan": ["Food"],
    "Alam Semula Jadi": ["Nature"],
    "Pengembaraan": ["Nature"],
    "Keluarga": ["Museum", "Nature"],
    "Membeli-belah": ["Shopping"],
    "Jalan Bandar": ["City Walk"],
    "Taman Tema & Hiburan": ["Theme Park"],
}


class AIDialogError(Exception):
    """Raised when the AI dialog cannot produce a valid response."""


def _client():
    api_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if not api_key:
        raise AIDialogError("missing_key")
    try:
        from google import genai
    except ImportError as error:
        raise AIDialogError("missing_package") from error
    return genai.Client(api_key=api_key)


def _model_name():
    """Read the model at request time so environment changes take effect."""
    return (os.environ.get("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL).strip()


def _openrouter_model_name():
    return (os.environ.get("OPENROUTER_MODEL") or DEFAULT_OPENROUTER_MODEL).strip()


def _openrouter_payload(conversation_text, language):
    api_key = (os.environ.get("OPENROUTER_API_KEY") or "").strip()
    if not api_key:
        raise AIDialogError("missing_key")

    request_body = json.dumps({
        "model": _openrouter_model_name(),
        "messages": [
            {"role": "system", "content": _system_prompt(language)},
            {"role": "user", "content": conversation_text},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.2,
    }).encode("utf-8")
    request = Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=request_body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://127.0.0.1:5001",
            "X-Title": "LancarTrip",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:500]
        logger.error("OpenRouter dialog request failed (%s): %s", error.code, detail)
        raise AIDialogError("provider_error") from error
    except (URLError, TimeoutError, json.JSONDecodeError) as error:
        logger.error("OpenRouter dialog request failed: %s", error)
        raise AIDialogError("provider_error") from error

    try:
        content = result["choices"][0]["message"].get("content") or ""
    except (KeyError, IndexError, TypeError) as error:
        logger.exception("OpenRouter returned an invalid dialog response")
        raise AIDialogError("invalid_response") from error

    if not isinstance(content, str):
        logger.warning("OpenRouter returned non-text dialog content")
        return {}
    if not content.strip():
        logger.warning("OpenRouter returned empty dialog content")
        return {}
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # Some routed models wrap JSON in Markdown fences or add a short
        # explanation even when JSON mode was requested.
        match = re.search(r"\{.*\}", content, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
        logger.warning("OpenRouter returned non-JSON dialog content")
        return {}


def _fallback_dialog_message(payload, language):
    if language == "ms":
        if not payload.get("destination"):
            return "Ke manakah anda ingin melancong?"
        if not payload.get("departure"):
            return "Dari mana anda akan bertolak?"
        if not payload.get("duration"):
            return "Berapa hari tempoh perjalanan anda?"
        if not payload.get("travel_styles"):
            return "Apakah gaya perjalanan yang anda inginkan?"
        return "Terima kasih. Maklumat perjalanan anda sudah lengkap."
    if not payload.get("destination"):
        return "Where would you like to travel?"
    if not payload.get("duration"):
        return "How many days will your trip be?"
    if not payload.get("travel_styles"):
        return "What travel style would you prefer?"
    return "Thanks. Your travel requirements are complete."


def _language_name(language):
    return "Bahasa Melayu"


def _normalize_dietary_preferences(data):
    raw = data.get("dietary_preferences") if isinstance(data, dict) else None
    raw = raw if isinstance(raw, dict) else {}
    allergies = raw.get("allergies", data.get("allergies", []))
    if isinstance(allergies, str):
        allergies = [part.strip() for part in re.split(r"[,;\n]+", allergies) if part.strip()]
    if not isinstance(allergies, list):
        allergies = []
    allergies = list(dict.fromkeys(str(item).strip() for item in allergies if str(item).strip()))
    halal_value = raw.get("halal_required", data.get("halal_required", False))
    if isinstance(halal_value, str):
        halal_value = halal_value.strip().lower() in {"true", "1", "yes", "ya", "halal"}
    return {"halal_required": bool(halal_value), "allergies": allergies}


def _system_prompt(language):
    return f"""
You are LancarTrip's travel requirements assistant. Reply only in {_language_name(language)}.
Your only job is to collect exactly these fields: destination, duration, and travel_styles.
Never ask about budget, prices, hotels, flights, dates, passenger count, or payment.
Ask one short, friendly question at a time. If the user provides multiple fields in one
message, keep them and ask only for missing fields. Supported travel styles are relaxed,
Santai, Budaya, Alam Semula Jadi, Pengembaraan, Keluarga, Membeli-belah,
Jalan Bandar.
When travel_styles are missing, ask only for the user's preferred travel style without
listing examples or putting options in parentheses; the interface provides the selectable
options.
Return JSON only with this shape:
{{
  "message": "the next assistant message",
  "destination": null,
  "duration": null,
  "travel_styles": [],
  "complete": false
}}
Use null for fields not yet known. Set complete true only when all three fields are known.
Duration must be an integer number of days.
""".strip()


def normalize_dialog_data(data):
    if not isinstance(data, dict):
        raise AIDialogError("invalid_response")

    destination = data.get("destination")
    if isinstance(destination, str):
        destination = destination.strip() or None
    else:
        destination = None

    departure = data.get("departure")
    if isinstance(departure, str):
        departure = departure.strip() or None
        if (
            departure
            and (
                len(departure) < 2
                or not any(character.isalpha() for character in departure)
                or extract_duration(departure) is not None
                or re.fullmatch(r"\d{4}-\d{2}-\d{2}", departure)
            )
        ):
            departure = None
    else:
        departure = None

    duration = data.get("duration")
    try:
        if isinstance(duration, str):
            duration = int(duration.strip())
        else:
            duration = int(duration) if duration is not None else None
    except (TypeError, ValueError):
        duration = extract_duration(duration)

    raw_styles = data.get("travel_styles")
    if raw_styles is None:
        raw_styles = [data.get("travel_style")] if data.get("travel_style") else []
    if isinstance(raw_styles, str):
        raw_styles = [raw_styles]
    styles = []
    for raw_style in raw_styles:
        style = TRAVEL_STYLES.get(str(raw_style).strip().lower())
        if style and style not in styles:
            styles.append(style)

    if destination and duration:
        parsed = parse_travel_query(f"{destination} {duration} days")
        if parsed["errors"]:
            raise AIDialogError("invalid_requirements")
        destination = parsed["destination"]
    if duration is not None and not 1 <= duration <= 14:
        raise AIDialogError("invalid_requirements")

    return {
        "destination": destination,
        "departure": departure,
        "duration": duration,
        "travel_style": styles[0] if styles else None,
        "travel_styles": styles,
        "dietary_preferences": _normalize_dietary_preferences(data),
        "complete": bool(destination and duration and styles),
    }


def _conversation_text(conversation):
    lines = []
    for item in conversation or []:
        if not isinstance(item, dict) or item.get("role") not in {"user", "assistant"}:
            continue
        content = item.get("content")
        if isinstance(content, str) and content.strip():
            speaker = "User" if item["role"] == "user" else "Assistant"
            lines.append(f"{speaker}: {content.strip()}")
    return "\n".join(lines[-12:])


def _is_departure_candidate(message, destination=None):
    """Return whether a user message can reasonably be a departure city."""
    candidate = (message or "").strip()
    if len(candidate) < 2 or not any(character.isalpha() for character in candidate):
        return False
    if destination and _same_destination(candidate, destination):
        return False
    if extract_duration(candidate) or re.fullmatch(r"\d{4}-\d{2}-\d{2}", candidate):
        return False
    if any(candidate.casefold() == style.casefold() for style in TRAVEL_STYLES.values()):
        return False
    return True


def _same_destination(first, second):
    """Compare city names while accounting for the known destination aliases."""
    first_name = " ".join(str(first or "").casefold().split())
    second_name = " ".join(str(second or "").casefold().split())
    if not first_name or not second_name:
        return False
    if first_name == second_name:
        return True
    canonical_first = extract_destination(first_name, destinations=[second])
    return bool(canonical_first and canonical_first.casefold() == second_name)


def _local_dialog_fields(conversation):
    """Extract predictable Malay travel fields before asking an AI model."""
    user_messages = [
        item.get("content", "").strip()
        for item in conversation or []
        if isinstance(item, dict)
        and item.get("role") == "user"
        and isinstance(item.get("content"), str)
        and item.get("content", "").strip()
    ]
    destination = None
    duration = None
    departure = None
    destination_index = None
    for index, message in enumerate(user_messages):
        destination = destination or extract_destination(message)
        duration = extract_duration(message) or duration
        if destination and destination_index is None:
            destination_index = index

    # Do not reuse text entered before the destination as the departure city.
    candidate_messages = user_messages[destination_index + 1 :] if destination_index is not None else []
    for message in candidate_messages:
        if _is_departure_candidate(message, destination):
            departure = message
    return destination, duration, departure


def continue_dialog(conversation, language="en", selected_styles=None):
    conversation_text = _conversation_text(conversation)
    if not conversation_text or not conversation_text.splitlines()[-1].startswith("User:"):
        raise AIDialogError("empty_message")

    provider = (os.environ.get("AI_PROVIDER") or "gemini").strip().lower()
    local_destination, local_duration, local_departure = _local_dialog_fields(conversation)
    try:
        # Destination and duration are simple structured fields. Avoid a
        # provider round-trip when the local parser already understands them;
        # this prevents free-model JSON quirks from changing the user's data.
        if local_destination or local_duration:
            payload = {}
        elif provider == "openrouter":
            payload = _openrouter_payload(conversation_text, language)
        else:
            from google.genai import types

            with _client() as client:
                response = client.models.generate_content(
                model=_model_name(),
                contents=conversation_text,
                config=types.GenerateContentConfig(
                    system_instruction=_system_prompt(language),
                    response_mime_type="application/json",
                    response_schema={
                        "type": "OBJECT",
                        "properties": {
                            "message": {"type": "STRING"},
                            "destination": {"type": "STRING", "nullable": True},
                            "duration": {"type": "INTEGER", "nullable": True},
                            "travel_styles": {"type": "ARRAY", "items": {"type": "STRING"}},
                            "complete": {"type": "BOOLEAN"},
                        },
                        "required": ["message", "complete"],
                    },
                    temperature=0.2,
                ),
                )
                payload = json.loads(response.text or "{}")
        # A routed model can technically return a valid JSON array even though
        # the contract requires an object. Treat it as an empty response and
        # let the local extraction/fallback logic recover the conversation.
        if not isinstance(payload, dict):
            logger.warning("AI provider returned a non-object dialog payload")
            payload = {}
        user_messages = [
            item.get("content", "").strip()
            for item in conversation or []
            if isinstance(item, dict)
            and item.get("role") == "user"
            and isinstance(item.get("content"), str)
            and item.get("content", "").strip()
        ]
        latest_user_message = next(
            (
                message
                for message in reversed(user_messages)
            ),
            "",
        )
        if local_duration is not None:
            payload["duration"] = local_duration
        if local_destination:
            payload["destination"] = local_destination
        if local_departure:
            payload["departure"] = local_departure
        if selected_styles:
            payload["travel_styles"] = selected_styles
        if not payload.get("message"):
            payload["message"] = _fallback_dialog_message(payload, language)
    except AIDialogError:
        raise
    except ImportError as error:
        raise AIDialogError("missing_package") from error
    except (json.JSONDecodeError, TypeError, AttributeError) as error:
        logger.exception("AI provider returned an invalid dialog response")
        raise AIDialogError("invalid_response") from error
    except Exception as error:
        logger.exception("AI dialog request failed (%s): %s", provider, error)
        raise AIDialogError("provider_error") from error

    normalized = normalize_dialog_data(payload)
    return {
        "message": str(payload.get("message") or "").strip(),
        **normalized,
    }


def validate_requirements(data):
    normalized = normalize_dialog_data(data)
    if not normalized["complete"]:
        raise AIDialogError("incomplete_requirements")
    return normalized


def friendly_error(code, language):
    messages = {
        "missing_key": {
            "en": "The travel assistant is temporarily unavailable. Please try again later.",
            "ms": "Pembantu perjalanan tidak tersedia buat sementara waktu. Sila cuba lagi nanti.",
        },
        "missing_package": {
            "en": "The travel assistant is temporarily unavailable. Please try again later.",
            "ms": "Pembantu perjalanan tidak tersedia buat sementara waktu. Sila cuba lagi nanti.",
        },
        "empty_message": {
            "en": "Please enter your travel requirement.",
            "ms": "Sila masukkan keperluan perjalanan anda.",
        },
        "invalid_response": {
            "en": "I could not understand that response. Please try again.",
            "ms": "Saya tidak dapat memahami respons itu. Sila cuba lagi.",
        },
        "provider_error": {
            "en": "The travel assistant is temporarily unavailable. Please try again.",
            "ms": "Pembantu perjalanan tidak tersedia buat sementara waktu. Sila cuba lagi.",
        },
        "invalid_requirements": {
            "en": "Please provide a destination and a trip duration from 1 to 14 days.",
            "ms": "Sila masukkan destinasi dan tempoh perjalanan antara 1 hingga 14 hari.",
        },
        "incomplete_requirements": {
            "en": "Please complete your destination, duration and travel style.",
            "ms": "Sila lengkapkan destinasi, tempoh perjalanan dan gaya perjalanan anda.",
        },
        "same_origin_destination": {
            "en": "The departure city must be different from the destination. Please enter your starting city.",
            "ms": "Bandar bertolak mesti berbeza daripada destinasi. Sila masukkan bandar asal anda.",
        },
    }
    return messages.get(code, messages["provider_error"]).get(language, messages["provider_error"]["en"])


def destination_choices():
    return available_destinations()


def validate_selection(data):
    """Validate the structured selections used by the non-chat dialog."""
    if not isinstance(data, dict):
        raise AIDialogError("invalid_requirements")

    destination = data.get("destination")
    duration = data.get("duration")
    departure = (data.get("departure") or "").strip()
    styles = data.get("travel_styles", data.get("travel_style", []))
    if isinstance(styles, str):
        styles = [styles]
    if not isinstance(destination, str) or not destination.strip():
        raise AIDialogError("invalid_requirements")
    if (
        not departure
        or len(departure) < 2
        or not any(character.isalpha() for character in departure)
        or extract_duration(departure) is not None
        or re.fullmatch(r"\d{4}-\d{2}-\d{2}", departure)
    ):
        raise AIDialogError("invalid_requirements")
    if get_airport_code(departure, None) is None:
        raise AIDialogError("invalid_requirements")
    destination = destination.strip()
    destination = extract_destination(destination) or destination
    if destination not in available_destinations() and destination != "Ipoh":
        raise AIDialogError("invalid_requirements")
    if _same_destination(departure, destination):
        raise AIDialogError("same_origin_destination")
    try:
        duration = int(duration)
    except (TypeError, ValueError) as error:
        raise AIDialogError("invalid_requirements") from error
    normalized_destination = parse_travel_query(
        f"{destination} {duration} days",
        selected_destination=destination,
    )
    if normalized_destination["errors"]:
        raise AIDialogError("invalid_requirements")
    normalized_styles = []
    for style in styles:
        normalized = TRAVEL_STYLES.get(str(style).strip().lower())
        if normalized and normalized not in normalized_styles:
            normalized_styles.append(normalized)
    if not normalized_styles or not 1 <= duration <= 14:
        raise AIDialogError("invalid_requirements")
    departure_date = str(data.get("departure_date") or "").strip()
    try:
        parsed_departure_date = datetime.strptime(departure_date, "%Y-%m-%d").date()
    except (TypeError, ValueError) as error:
        raise AIDialogError("invalid_requirements") from error
    if parsed_departure_date <= date.today():
        raise AIDialogError("invalid_requirements")
    return_date = parsed_departure_date + timedelta(days=duration - 1)
    interests = []
    for style in normalized_styles:
        for category in STYLE_CATEGORIES[style]:
            if category not in interests:
                interests.append(category)
    return {
        "destination": normalized_destination["destination"],
        "duration": duration,
        "departure": departure,
        "departure_date": departure_date,
        "return_date": return_date.isoformat(),
        "travel_styles": normalized_styles,
        "interests": interests,
        "dietary_preferences": _normalize_dietary_preferences(data),
    }
