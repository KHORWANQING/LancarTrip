import json
import logging
import math
import os
from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape
import uuid

logger = logging.getLogger(__name__)

from flask import Blueprint, current_app, flash, redirect, render_template, request, send_file, url_for, session
from flask_login import current_user
from flask_babel import gettext as _
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from models import db
from models.itinerary import Itinerary
from models.place import TourismPlace
from services.itinerary_service import (
    domestic_flight_options,
    calculate_itinerary_total_cost,
    FLIGHT_BUDGETS,
    generate_itinerary,
    get_live_flight_price,
    is_valid_flight_budget,
    itinerary_option_metadata,
    itinerary_by_day,
    food_plan_for_destination,
    is_food_place,
    has_airport,
    get_airport_code,
    requires_flight_transport,
    recommend_transport_options,
    get_accommodation_recommendations,
)
from services.schedule_service import build_timed_schedule, schedule_map_points
from services.ai_dialog_service import (
    AIDialogError,
    continue_dialog,
    destination_choices,
    friendly_error,
    validate_selection,
    validate_requirements,
)
from services.flightapi_booking_service import (
    flightapi_enabled,
    get_flightapi_transport_options,
)
from services.travelpayouts_booking_service import (
    build_aviasales_url,
    create_travelpayouts_partner_url,
    get_travelpayouts_transport_options,
)
from services.travelpayouts_graphql_adapter import (
    TravelpayoutsAuthenticationError,
    TravelpayoutsConfigurationError,
    TravelpayoutsGraphQLError,
    TravelpayoutsHTTPError,
    TravelpayoutsNetworkError,
    TravelpayoutsResponseError,
)
from services.gtfs_realtime_service import get_realtime_status


user_bp = Blueprint("user", __name__)
logger = logging.getLogger(__name__)


def travelpayouts_enabled():
    return (os.environ.get("FLIGHT_API_PROVIDER") or "duffel").lower() == "travelpayouts"


def _travelpayouts_template_options(options, origin, destination):
    """Add route context for the Travelpayouts-specific template card."""
    normalized = []
    for option in options or []:
        normalized.append({
            **option,
            "provider": "travelpayouts",
            "origin": origin,
            "destination": destination,
        })
    return normalized


def _flight_query_session_key(itinerary_id):
    return f"travelpayouts_flight_query_{itinerary_id}"


def _flight_query_snapshot(options, origin, destination, departure_date):
    """Keep the current provider results for server-side POST validation."""
    fields = (
        "departure_at", "value", "trip_duration", "ticket_link", "booking_url",
    )
    return {
        "origin": origin,
        "destination": destination,
        "departure_date": departure_date,
        "options": [
            {field: option.get(field) for field in fields}
            for option in options or []
        ],
    }


def _find_selected_flight(snapshot, form):
    """Return the canonical server-side option matching the submitted choice."""
    if not isinstance(snapshot, dict):
        return None
    submitted_ticket_link = (form.get("selected_transport_ticket_link") or "").strip()
    submitted_departure_at = (form.get("selected_transport_departure_at") or "").strip()
    if not submitted_ticket_link or not submitted_departure_at:
        return None
    for option in snapshot.get("options", []):
        if (
            option.get("ticket_link") == submitted_ticket_link
            and option.get("departure_at") == submitted_departure_at
        ):
            return option
    return None


@user_bp.route("/ai-dialog")
def ai_dialog():
    return render_template(
        "ai_dialog.html",
        destinations=destination_choices(),
        duration_options=range(1, 15),
    )


@user_bp.route("/ai-dialog/message", methods=["POST"])
def ai_dialog_message():
    payload = request.get_json(silent=True) or {}
    try:
        result = continue_dialog(
            payload.get("conversation", []),
            language="ms",
            selected_styles=payload.get("selected_styles"),
        )
    except AIDialogError as error:
        language = "ms"
        return {"error": friendly_error(str(error), language)}, 400
    return result


@user_bp.route("/ai-dialog/generate", methods=["POST"])
def ai_dialog_generate():
    payload = request.get_json(silent=True) or {}
    try:
        requirements = validate_selection(payload)
    except AIDialogError as error:
        language = "ms"
        return {"error": friendly_error(str(error), language)}, 400

    user_id = current_user.id if current_user.is_authenticated else None
    
    # Use new dynamic itinerary generation
    from services.itinerary_service import generate_diverse_itineraries, StyleRecommendationError
    
    try:
        options = generate_diverse_itineraries(
            requirements["destination"],
            requirements["duration"],
            requirements["travel_styles"],
            dietary_preferences=requirements.get("dietary_preferences"),
            user_id=user_id,
            departure_date=requirements.get("departure_date", ""),
        )
    except StyleRecommendationError as error:
        return {"error": str(error)}, 422
    except Exception as error:
        logger.exception("Dynamic itinerary generation failed")
        # Keep a dynamic fallback without reintroducing fixed budget tiers.
        fallback_styles = requirements["travel_styles"] or ["Itinerary"]
        plans = (
            (f"{fallback_styles[0]} · Option 1", "RM 20-50", 0),
            (f"{fallback_styles[min(1, len(fallback_styles) - 1)]} · Option 2", "RM 50-100", 1),
            (f"{fallback_styles[-1]} · Option 3", "RM 100-200", 2),
        )
        options = []
        for label, transport_budget, variant in plans:
            preferences = {
                "travel_styles": requirements["travel_styles"],
                "interests": requirements["interests"],
                "dietary_preferences": requirements.get("dietary_preferences", {}),
                "transport_budget": transport_budget,
                "source": "selection_dialog_fallback",
                "departure_date": requirements.get("departure_date", ""),
            }
            itinerary, error = generate_itinerary(
                requirements["destination"],
                requirements["duration"],
                user_id=user_id,
                preferences=preferences,
                variant=variant,
            )
            if itinerary:
                options.append((itinerary, label, "", transport_budget))
    
    if not options:
        return {"error": _("Unable to generate itineraries for this destination.")}, 422
    
    # Store theme and transport budget in preferences for each itinerary
    departure_city = requirements.get("departure", "Kuala Lumpur")
    for itinerary, theme, description, transport_budget in options:
        prefs = json.loads(itinerary.preferences_json or "{}")
        prefs.update({
            "option_theme": theme,
            "option_description": description,
            "transport_budget": transport_budget,
            "departure": departure_city,
            "departure_date": requirements.get("departure_date", ""),
            "return_date": requirements.get("return_date", ""),
            "dietary_preferences": requirements.get("dietary_preferences", {}),
        })
        itinerary.preferences_json = json.dumps(prefs)
    db.session.commit()
    
    itinerary_ids = [opt[0].id for opt in options]
    return {
        "redirect_url": url_for(
            "user.itinerary_options", ids=",".join(map(str, itinerary_ids))
        )
    }


@user_bp.route("/itinerary-options")
def itinerary_options():
    raw_ids = request.args.get("ids", "")
    try:
        itinerary_ids = [int(value) for value in raw_ids.split(",") if value]
    except ValueError:
        itinerary_ids = []
    # A single unique plan is valid when the destination data cannot support
    # multiple genuinely different itineraries.
    if len(itinerary_ids) < 1:
        return redirect(url_for("user.ai_dialog"))

    plans = []
    seen_ids = set()
    seen_signatures = set()
    for itinerary_id in itinerary_ids:
        if itinerary_id in seen_ids:
            continue
        item = Itinerary.query.get_or_404(itinerary_id)
        signature = tuple(
            (detail.day_number, detail.sequence_number, detail.place_id, detail.suggested_time)
            for detail in item.details
        )
        if signature in seen_signatures:
            continue
        seen_ids.add(itinerary_id)
        seen_signatures.add(signature)
        plan_index = len(plans)
        preferences = json.loads(item.preferences_json or "{}")
        transport_budget = preferences.get("transport_budget", "RM 50-100")
        origin = preferences.get("departure", "Kuala Lumpur")
        departure_date = preferences.get("departure_date", "")
        return_date = preferences.get("return_date", "")
        passenger_count = int(preferences.get("num_people", 1) or 1)
        metadata = itinerary_option_metadata(
            item,
            transport_budget,
            plan_index=plan_index,
            origin=origin,
            departure_date=departure_date,
            return_date=return_date,
            passenger_count=passenger_count,
        )
        # Persist the selected transport info into preferences so the
        # itinerary detail page can reflect the chosen mode.
        selected = metadata.get("transport") or {}
        prefs = json.loads(item.preferences_json or "{}")
        if not prefs.get("selected_transport_confirmed", False):
            prefs.update({
                "selected_transport_mode": selected.get("mode", ""),
                "selected_transport_mode_ms": selected.get("mode_ms", ""),
                "selected_transport_cost": selected.get("estimated_cost", ""),
                "selected_transport_icon": selected.get("icon", ""),
                "selected_transport_note": selected.get("note", ""),
                "selected_transport_departure_station": selected.get("departure_station", ""),
                "selected_transport_arrival_station": selected.get("arrival_station", ""),
                "selected_transport_url": selected.get("url", ""),
                "selected_transport_provider": "",
                "selected_transport_confirmed": False,
                "selected_transport_kind": "flight" if selected.get("mode") == "Flight" else "ground",
            })
        prefs.update({
            "selected_accommodation_cost": str(metadata.get("accommodation_cost", 0)),
            "selected_accommodation_status": metadata.get("accommodation_status", "Belum dianggarkan"),
        })
        accommodation = metadata.get("accommodation") or {}
        if accommodation:
            prefs.update({
                "selected_accommodation_name": accommodation.get("name", ""),
                "selected_accommodation_price_label": accommodation.get("price_label", ""),
                "selected_accommodation_total_label": accommodation.get("total_label", ""),
                "selected_accommodation_agoda_url": accommodation.get("agoda_url", ""),
                "selected_accommodation_booking_url": accommodation.get("booking_url", ""),
                "selected_accommodation_airbnb_url": accommodation.get("airbnb_url", ""),
            })
        item.preferences_json = json.dumps(prefs)
        plans.append({
            "itinerary": item,
            "days": itinerary_by_day(item),
            "metadata": metadata,
            "theme": preferences.get("option_theme", _("Itinerary")),
            "description": preferences.get("option_description", ""),
            "styles": preferences.get("travel_styles", []),
        })
    db.session.commit()
    return render_template("itinerary_options.html", plans=plans)


@user_bp.route("/itinerary/<int:itinerary_id>/flights", methods=["GET", "POST"])
def flight_options(itinerary_id):
    item = Itinerary.query.get_or_404(itinerary_id)
    flight_details = json.loads(item.preferences_json or "{}")
    if request.method == "POST":
        selected_mode = request.form.get("selected_transport_mode")
        selected_cost = request.form.get("selected_transport_cost")
        selected_kind = request.form.get("selected_transport_kind", "ground")
        if selected_kind == "flight":
            snapshot = session.get(_flight_query_session_key(item.id))
            selected = _find_selected_flight(snapshot, request.form)
            if not (
                selected
                and snapshot.get("origin") == flight_details.get("departure", "Kuala Lumpur")
                and snapshot.get("destination") == item.destination
                and snapshot.get("departure_date") == flight_details.get("departure_date", "")
            ):
                selected = None
            else:
                try:
                    selected_price = float(selected.get("value"))
                except (TypeError, ValueError):
                    selected_price = None
                if selected_price is None or not math.isfinite(selected_price):
                    selected = None
                else:
                    try:
                        canonical_booking_url = build_aviasales_url(
                            selected.get("ticket_link", "")
                        )
                    except (TravelpayoutsConfigurationError, ValueError):
                        selected = None
                    else:
                        if canonical_booking_url != selected.get("booking_url"):
                            selected = None
            if selected:
                departure_at = selected.get("departure_at", "")
                selected_date = departure_at[:10]
                selected_time = ""
                try:
                    parsed_departure = datetime.fromisoformat(
                        departure_at.replace("Z", "+00:00")
                    )
                    selected_date = parsed_departure.date().isoformat()
                    selected_time = parsed_departure.strftime("%I:%M %p").lstrip("0")
                except ValueError:
                    pass
                flight_details.update({
                    "selected_transport_mode": "Flight",
                    "selected_transport_mode_ms": "Penerbangan",
                    "selected_transport_provider": "travelpayouts",
                    "selected_transport_kind": "flight",
                    "selected_transport_confirmed": True,
                    "selected_transport_estimated_price": selected_price,
                    "selected_transport_cost": f"RM {selected_price:.2f}",
                    "selected_transport_origin": snapshot["origin"],
                    "selected_transport_destination": snapshot["destination"],
                    "selected_transport_departure_date": selected_date,
                    "selected_transport_departure_time": selected_time,
                    "selected_transport_ticket_link": selected["ticket_link"],
                    "selected_transport_booking_url": canonical_booking_url,
                })
                item.preferences_json = json.dumps(flight_details)
                db.session.commit()
                return redirect(url_for("user.itinerary", itinerary_id=item.id))
            flash("Pilihan penerbangan tidak lagi tersedia. Sila cari semula.", "warning")
            return redirect(url_for("user.flight_options", itinerary_id=item.id))
        elif selected_mode and selected_cost:
            mode_ms = {
                "Bus": "Bas",
                "KTM": "KTM",
                "ETS": "ETS",
            }.get(selected_mode, selected_mode)
            flight_details["selected_transport_mode"] = selected_mode
            flight_details["selected_transport_mode_ms"] = mode_ms
            flight_details["selected_transport_cost"] = selected_cost
            flight_details["selected_transport_kind"] = selected_kind
        item.preferences_json = json.dumps(flight_details)
        db.session.commit()
        return redirect(url_for("user.flight_options", itinerary_id=item.id))

    transport_options = recommend_transport_options(
        flight_details.get("departure", "Kuala Lumpur"),
        item.destination,
        None,
        flight_details.get("departure_date", ""),
        flight_details.get("return_date", ""),
    )
    # Enrich ground-transport recommendations with official live-status data.
    # The fare remains an estimate because the open feed does not publish fares.
    if not current_app.testing:
        live_status_cache = {}
        for option in transport_options:
            mode = option.get("mode", "")
            cache_key = (mode, item.destination)
            if cache_key not in live_status_cache:
                live_status_cache[cache_key] = get_realtime_status(
                    mode,
                    item.destination,
                    timeout=3,
                )
            option["realtime_status"] = live_status_cache[cache_key]
    airport_route = has_airport(
        flight_details.get("departure", "Kuala Lumpur")
    ) and has_airport(item.destination)
    flight_service_error_kind = None
    if airport_route and travelpayouts_enabled():
        flight_service_error = False
        try:
            flight_recommendations = _travelpayouts_template_options(
                get_travelpayouts_transport_options(
                    flight_details.get("departure", "Kuala Lumpur"),
                    item.destination,
                    None,
                    flight_details.get("departure_date", ""),
                ),
                flight_details.get("departure", "Kuala Lumpur"),
                item.destination,
            )
            session[_flight_query_session_key(item.id)] = _flight_query_snapshot(
                flight_recommendations,
                flight_details.get("departure", "Kuala Lumpur"),
                item.destination,
                flight_details.get("departure_date", ""),
            )
        except TravelpayoutsConfigurationError:
            logger.error("Travelpayouts configuration is incomplete")
            flight_recommendations = []
            flight_service_error = True
            flight_service_error_kind = "configuration"
        except TravelpayoutsAuthenticationError:
            logger.error("Travelpayouts authentication failed")
            flight_recommendations = []
            flight_service_error = True
            flight_service_error_kind = "authentication"
        except TravelpayoutsHTTPError:
            logger.error("Travelpayouts HTTP request failed")
            flight_recommendations = []
            flight_service_error = True
            flight_service_error_kind = "http"
        except TravelpayoutsNetworkError:
            logger.error("Travelpayouts network request failed")
            flight_recommendations = []
            flight_service_error = True
            flight_service_error_kind = "network"
        except TravelpayoutsGraphQLError:
            logger.error("Travelpayouts GraphQL request failed")
            flight_recommendations = []
            flight_service_error = True
            flight_service_error_kind = "graphql"
        except TravelpayoutsResponseError:
            logger.error("Travelpayouts returned an invalid response")
            flight_recommendations = []
            flight_service_error = True
            flight_service_error_kind = "response"
        except Exception as error:
            logger.error("Travelpayouts flight search failed (%s)", type(error).__name__)
            flight_recommendations = []
            flight_service_error = True
            flight_service_error_kind = "unknown"
    elif airport_route and flightapi_enabled():
        flight_recommendations = get_flightapi_transport_options(
            flight_details.get("departure", "Kuala Lumpur"),
            item.destination,
            None,
            flight_details.get("departure_date", ""),
        )
        flight_service_error = False
    elif airport_route:
        flight_recommendations = domestic_flight_options(
            flight_details.get("departure", "Kuala Lumpur"),
            item.destination,
            None,
            flight_details.get("departure_date", ""),
            flight_details.get("return_date", ""),
        )
        flight_service_error = False
    else:
        flight_recommendations = []
        flight_service_error = False
    for flight in flight_recommendations:
        flight["metadata"] = flight.get("_metadata", {})
    return render_template(
        "flight_options.html",
        itinerary=item,
        flight_details=flight_details,
        overall_budget=flight_details.get("trip_budget", ""),
        show_options=bool(flight_details.get("departure_date")),
        transport_options=transport_options,
        # The two lowest transport budgets are intended for ground transport,
        # so do not force users into domestic flight recommendations.
        flight_options=flight_recommendations,
        flight_no_prices=(
            travelpayouts_enabled()
            and not flight_recommendations
            and not flight_service_error
            and bool(flight_details.get("departure_date"))
        ),
        flight_service_error=flight_service_error,
        flight_service_error_kind=flight_service_error_kind,
    )


@user_bp.route("/itinerary/<int:itinerary_id>/flight-booking")
def flight_booking_redirect(itinerary_id):
    """Redirect directly to a validated Travelpayouts/Aviasales result."""
    item = Itinerary.query.get_or_404(itinerary_id)
    flight_details = json.loads(item.preferences_json or "{}")
    requested_ticket_link = (request.args.get("ticket_link") or "").strip()
    requested_departure_at = (request.args.get("departure_at") or "").strip()
    has_requested_flight = bool(requested_ticket_link or requested_departure_at)
    if not travelpayouts_enabled() or (
        flight_details.get("selected_transport_kind") != "flight"
        and not has_requested_flight
    ):
        flash("Pautan tempahan penerbangan tidak tersedia untuk itinerari ini.", "warning")
        return redirect(url_for("user.itinerary", itinerary_id=item.id))

    saved_ticket_link = flight_details.get("selected_transport_ticket_link", "")
    saved_booking_url = flight_details.get("selected_transport_booking_url", "")
    selected_origin = get_airport_code(
        flight_details.get("selected_transport_origin", ""), ""
    )
    selected_destination = get_airport_code(
        flight_details.get("selected_transport_destination", ""), ""
    )
    current_origin = get_airport_code(
        flight_details.get("departure", ""), ""
    )
    current_destination = get_airport_code(item.destination, "")
    selected_date = flight_details.get("selected_transport_departure_date", "")
    current_date = flight_details.get("departure_date", "")

    if requested_ticket_link or requested_departure_at:
        if not requested_ticket_link or not requested_departure_at:
            flash("Pautan penerbangan tidak lengkap.", "warning")
            return redirect(url_for("user.itinerary", itinerary_id=item.id))

        snapshot = session.get(_flight_query_session_key(item.id))
        selected_option = None
        if (
            isinstance(snapshot, dict)
            and snapshot.get("origin") == flight_details.get("departure", "Kuala Lumpur")
            and snapshot.get("destination") == item.destination
            and snapshot.get("departure_date") == current_date
        ):
            for option in snapshot.get("options", []):
                if (
                    option.get("ticket_link") == requested_ticket_link
                    and option.get("departure_at") == requested_departure_at
                ):
                    selected_option = option
                    break

        if not selected_option:
            flash("Pautan penerbangan tidak lagi tersedia. Sila cari semula.", "warning")
            return redirect(url_for("user.itinerary", itinerary_id=item.id))

        try:
            selected_price = float(selected_option.get("value"))
            trusted_booking_url = build_aviasales_url(
                selected_option.get("ticket_link", "")
            )
        except (TypeError, ValueError, TravelpayoutsConfigurationError):
            trusted_booking_url = ""
            selected_price = None

        if (
            selected_price is None
            or not math.isfinite(selected_price)
            or trusted_booking_url != selected_option.get("booking_url")
        ):
            flash("Pautan penerbangan tidak sah. Sila cari semula.", "warning")
            return redirect(url_for("user.itinerary", itinerary_id=item.id))

        selected_date = requested_departure_at[:10]
        selected_time = ""
        try:
            parsed_departure = datetime.fromisoformat(
                requested_departure_at.replace("Z", "+00:00")
            )
            selected_date = parsed_departure.date().isoformat()
            selected_time = parsed_departure.strftime("%I:%M %p").lstrip("0")
        except ValueError:
            pass

        flight_details.update({
            "selected_transport_mode": "Flight",
            "selected_transport_mode_ms": "Penerbangan",
            "selected_transport_provider": "travelpayouts",
            "selected_transport_kind": "flight",
            "selected_transport_confirmed": True,
            "selected_transport_estimated_price": selected_price,
            "selected_transport_cost": f"RM {selected_price:.2f}",
            "selected_transport_origin": snapshot["origin"],
            "selected_transport_destination": snapshot["destination"],
            "selected_transport_departure_date": selected_date,
            "selected_transport_departure_time": selected_time,
            "selected_transport_ticket_link": selected_option["ticket_link"],
            "selected_transport_booking_url": selected_option["booking_url"],
        })
        saved_ticket_link = selected_option["ticket_link"]
        saved_booking_url = selected_option["booking_url"]
        selected_origin = get_airport_code(snapshot["origin"], "")
        selected_destination = get_airport_code(snapshot["destination"], "")

    try:
        trusted_booking_url = build_aviasales_url(saved_ticket_link)
    except (TravelpayoutsConfigurationError, ValueError):
        trusted_booking_url = ""
    if (
        flight_details.get("selected_transport_confirmed")
        and trusted_booking_url
        # Older itineraries saved the same ticket at the domain root.
        # Always redirect using the rebuilt search URL.
        and saved_booking_url in (trusted_booking_url, trusted_booking_url.replace("/search/", "/", 1))
        and selected_origin == current_origin
        and selected_destination == current_destination
        and selected_date == current_date
    ):
        sub_id = f"lt_{item.id}_{uuid.uuid4().hex[:10]}"

        try:
            partner_url = create_travelpayouts_partner_url(
                trusted_booking_url,
                sub_id,
            )
        except Exception as error:
            logger.error("Unable to create Travelpayouts partner link (%s)", type(error).__name__)
            flash(
                "Pautan rakan niaga tidak dapat dijana; pautan carian Aviasales digunakan.",
                "warning",
            )
            # The saved Aviasales URL has already passed the trusted-host and
            # route validation above. Keep the booking flow usable when the
            # optional tracking-link API is temporarily unavailable.
            return redirect(trusted_booking_url)

        flight_details.update({
            "flight_booking_sub_id": sub_id,
            "flight_booking_status": "redirected",
            "flight_booking_partner_url": partner_url,
        })

        item.preferences_json = json.dumps(flight_details)
        db.session.commit()

        return redirect(partner_url)

    # A saved link exists but no longer matches the itinerary. Never reuse it.
    if saved_ticket_link or saved_booking_url or flight_details.get("selected_transport_confirmed"):
        flash("Pautan tiket penerbangan tidak sepadan dengan laluan atau tarikh itinerari ini.", "warning")
        return redirect(url_for("user.itinerary", itinerary_id=item.id))

    origin = flight_details.get("departure", "")
    destination = item.destination
    departure_date = flight_details.get("departure_date", "")
    if not origin or not departure_date:
        flash("Maklumat laluan atau tarikh penerbangan belum lengkap.", "warning")
        return redirect(url_for("user.itinerary", itinerary_id=item.id))

    try:
        live_options = get_travelpayouts_transport_options(
            origin,
            destination,
            None,
            departure_date,
        )
    except (
        TravelpayoutsConfigurationError,
        TravelpayoutsAuthenticationError,
        TravelpayoutsHTTPError,
        TravelpayoutsNetworkError,
        TravelpayoutsGraphQLError,
        TravelpayoutsResponseError,
    ):
        logger.error("Travelpayouts booking link lookup failed")
        flash("Travelpayouts tidak dapat menyediakan pautan tempahan buat sementara waktu.", "warning")
        return redirect(url_for("user.itinerary", itinerary_id=item.id))

    valid_options = []
    for option in live_options or []:
        try:
            booking_url = build_aviasales_url(option.get("ticket_link", ""))
        except (TravelpayoutsConfigurationError, ValueError):
            continue
        if booking_url == option.get("booking_url"):
            valid_options.append(option)

    if len(valid_options) == 1:
        return redirect(valid_options[0]["booking_url"])
    if len(valid_options) > 1:
        flash("Terdapat beberapa penerbangan yang tersedia. Sila pilih penerbangan terlebih dahulu.", "warning")
    else:
        flash("Tiada pautan tempahan penerbangan yang sah untuk laluan dan tarikh ini.", "warning")
    return redirect(url_for("user.itinerary", itinerary_id=item.id))


@user_bp.route("/itinerary/<int:itinerary_id>")
def itinerary(itinerary_id):
    item = Itinerary.query.get_or_404(itinerary_id)
    # Allow viewing if user is not logged in (anonymous viewing)
    # Or if logged-in user owns the itinerary
    if item.user_id is not None and current_user.is_authenticated and item.user_id != current_user.id:
        flash(_("You do not have permission to view this itinerary."), "danger")
        return redirect(url_for("user.dashboard"))
    flight_details = json.loads(item.preferences_json or "{}")
    # Repair legacy itineraries that saved a bus/train before the East
    # Malaysia transport rule was enforced. Sabah/Sarawak routes must never
    # display or retain a ground-transport selection.
    if (
        requires_flight_transport(flight_details.get("departure", "Kuala Lumpur"), item.destination)
        and flight_details.get("selected_transport_kind") != "flight"
    ):
        flight_details.update({
            "selected_transport_mode": "Flight",
            "selected_transport_mode_ms": "Penerbangan",
            "selected_transport_kind": "flight",
            "selected_transport_cost": "",
            "selected_transport_estimated_price": "",
            "selected_transport_note": "Flight required for this route",
            "selected_transport_note_ms": "Penerbangan diperlukan untuk laluan ini",
            "selected_transport_url": "",
        })
        item.preferences_json = json.dumps(flight_details)
        db.session.commit()
    accommodation_choices = get_accommodation_recommendations(
        item.destination,
        item.duration,
        departure_date=flight_details.get("departure_date", ""),
        return_date=flight_details.get("return_date", ""),
    )
    accommodation = {
        "name": flight_details.get("selected_accommodation_name", ""),
        "price_label": flight_details.get("selected_accommodation_price_label", ""),
        "total_label": flight_details.get("selected_accommodation_total_label", ""),
        "agoda_url": flight_details.get("selected_accommodation_agoda_url", ""),
        "booking_url": flight_details.get("selected_accommodation_booking_url", ""),
        "airbnb_url": flight_details.get("selected_accommodation_airbnb_url", ""),
    }
    if not accommodation.get("name") and accommodation_choices:
        accommodation = accommodation_choices[0]
    elif accommodation.get("name") and accommodation_choices:
        # Existing itineraries may contain provider links generated before
        # date-aware accommodation URLs were introduced. Refresh only the
        # external search links while preserving the saved hotel and estimate.
        matching_accommodation = next(
            (
                choice for choice in accommodation_choices
                if choice.get("name") == accommodation.get("name")
            ),
            None,
        )
        if matching_accommodation:
            for field in ("agoda_url", "booking_url", "airbnb_url", "checkin", "checkout"):
                accommodation[field] = matching_accommodation.get(field, accommodation.get(field, ""))
            refreshed_preferences = {
                "selected_accommodation_agoda_url": accommodation.get("agoda_url", ""),
                "selected_accommodation_booking_url": accommodation.get("booking_url", ""),
                "selected_accommodation_airbnb_url": accommodation.get("airbnb_url", ""),
            }
            if any(
                flight_details.get(key) != value
                for key, value in refreshed_preferences.items()
            ):
                flight_details.update(refreshed_preferences)
                item.preferences_json = json.dumps(flight_details)
                db.session.commit()
    cost_breakdown = calculate_itinerary_total_cost(item, flight_details)
    food_plan, food_budget_low, food_budget_high = food_plan_for_destination(
        item.destination, item.duration, flight_details.get("dietary_preferences"),
        departure_date=flight_details.get("departure_date"),
    )
    food_restriction_message = ""
    schedule = build_timed_schedule(
        item, {meal_day["day"]: meal_day for meal_day in food_plan}
    )
    map_points = schedule_map_points(schedule, session.get("language", "ms"))
    live_price = get_live_flight_price(
        flight_details.get("departure", "Kuala Lumpur"),
        item.destination,
        flight_details.get("departure_date", ""),
        flight_details.get("return_date", ""),
        flight_details.get("passenger_count", 1),
    )
    return render_template(
        "itinerary.html",
        itinerary=item,
        days=itinerary_by_day(item),
        schedule_by_day=schedule,
        flight_fare=live_price["price"],
        flight_price_type=live_price.get("price_type", "estimated"),
        flight_details=flight_details,
        cost_breakdown=cost_breakdown,
        estimated_cost=cost_breakdown["total_cost"],
        map_points=map_points,
        food_plan_by_day={meal_day["day"]: meal_day for meal_day in food_plan},
        food_budget_low=food_budget_low,
        food_budget_high=food_budget_high,
        food_restriction_message=food_restriction_message,
        travelpayouts_enabled=travelpayouts_enabled(),
        accommodation=accommodation,
        final=False,
    )


@user_bp.route("/itinerary/<int:itinerary_id>/confirm", methods=["POST"])
def confirm_itinerary(itinerary_id):
    Itinerary.query.get_or_404(itinerary_id)
    return redirect(url_for("user.final_itinerary", itinerary_id=itinerary_id))


@user_bp.route("/itinerary/<int:itinerary_id>/final")
def final_itinerary(itinerary_id):
    item = Itinerary.query.get_or_404(itinerary_id)
    flight_details = json.loads(item.preferences_json or "{}")
    cost_breakdown = calculate_itinerary_total_cost(item, flight_details)
    food_plan, food_budget_low, food_budget_high = food_plan_for_destination(
        item.destination, item.duration, flight_details.get("dietary_preferences"),
        departure_date=flight_details.get("departure_date"),
    )
    food_restriction_message = ""
    live_price = get_live_flight_price(
        flight_details.get("departure", "Kuala Lumpur"),
        item.destination,
        flight_details.get("departure_date", ""),
        flight_details.get("return_date", ""),
        flight_details.get("passenger_count", 1),
    )
    return render_template(
        "final_itinerary.html",
        itinerary=item,
        days=itinerary_by_day(item),
        schedule_by_day=build_timed_schedule(
            item, {meal_day["day"]: meal_day for meal_day in food_plan}
        ),
        flight_fare=live_price["price"],
        flight_price_type=live_price.get("price_type", "estimated"),
        flight_details=flight_details,
        cost_breakdown=cost_breakdown,
        estimated_cost=cost_breakdown["total_cost"],
        food_plan_by_day={meal_day["day"]: meal_day for meal_day in food_plan},
        food_budget_low=food_budget_low,
        food_budget_high=food_budget_high,
        food_restriction_message=food_restriction_message,
        final=True,
    )


@user_bp.route("/itinerary/<int:itinerary_id>/download")
def download_itinerary(itinerary_id):
    item = Itinerary.query.get_or_404(itinerary_id)
    flight_details = json.loads(item.preferences_json or "{}")
    cost_breakdown = calculate_itinerary_total_cost(item, flight_details)
    styles = getSampleStyleSheet()
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm,
    )
    content = [
        Paragraph(f"{item.destination} Itinerary", styles["Title"]),
        Paragraph(f"{item.duration} day(s) | Departure: {flight_details.get('departure', 'Kuala Lumpur')}", styles["Normal"]),
        Paragraph(f"Flight budget: {flight_details.get('flight_budget') or 'Not selected'}", styles["Normal"]),
        Spacer(1, 8 * mm),
    ]
    food_plan, _, _ = food_plan_for_destination(
        item.destination, item.duration, flight_details.get("dietary_preferences"),
        departure_date=flight_details.get("departure_date"),
    )
    schedule = build_timed_schedule(item, {meal_day["day"]: meal_day for meal_day in food_plan})
    content.append(Paragraph(
        "Masa perjalanan ialah anggaran memandu, bukan trafik langsung. "
        "Perjalanan dari/ke hotel dan lapangan terbang belum dimasukkan.", styles["BodyText"]))
    for day, entries in schedule.items():
        travel_date = entries[0]["travel_date"] if entries else None
        content.append(Paragraph(f"Day {day}" + (f" | {travel_date}" if travel_date else ""), styles["Heading2"]))
        for entry in entries:
            name = entry["detail"].place.place_name if entry["kind"] == "place" else entry["meal"]["name"]
            fee = entry["detail"].place.entrance_fee if entry["kind"] == "place" else ""
            ticket = f" | Ticket: {fee}" if fee else ""
            content.append(Paragraph(escape(f"{entry['time']}: {name}{ticket}"), styles["BodyText"]))
            if entry["travel_minutes"]:
                content.append(Paragraph(
                    f"Perjalanan anggaran: {entry['travel_minutes']} min + rehat {entry['rest_minutes']} min",
                    styles["BodyText"]))
            if entry["waiting_minutes"]:
                content.append(Paragraph(f"Menunggu premis buka: {entry['waiting_minutes']} min", styles["BodyText"]))
            for warning in entry["schedule_warnings"]:
                content.append(Paragraph(escape(warning), styles["BodyText"]))
        content.append(Spacer(1, 4 * mm))
    content.append(Paragraph(
        f"Estimated total cost per person: RM {cost_breakdown['total_cost']:.2f}",
        styles["Heading2"],
    ))
    content.append(Paragraph(
        f"Transport: RM {cost_breakdown['transport_cost']:.2f} | "
        f"Confirmed attraction tickets: RM {cost_breakdown['attraction_cost']:.2f} | "
        f"Accommodation: RM {cost_breakdown['accommodation_cost']:.2f}",
        styles["BodyText"],
    ))
    if cost_breakdown["unknown_attraction_count"]:
        content.append(Paragraph(
            f"Not included: {cost_breakdown['unknown_attraction_count']} "
            "attraction ticket(s) with unconfirmed prices.",
            styles["BodyText"],
        ))
    content.append(Paragraph(
        f"Accommodation note: {cost_breakdown['accommodation_status']}",
        styles["BodyText"],
    ))
    document.build(content)
    buffer.seek(0)
    return send_file(
        buffer, mimetype="application/pdf", as_attachment=True,
        download_name=f"{item.destination.lower().replace(' ', '-')}-itinerary.pdf",
    )


@user_bp.route("/itinerary/<int:itinerary_id>/regenerate", methods=["POST"])
def regenerate_itinerary(itinerary_id):
    current = Itinerary.query.get_or_404(itinerary_id)
    preferences = json.loads(current.preferences_json or "{}")
    previous_places = {detail.place_id for detail in current.details}
    variant = current.variant + 1
    user_id = current.user_id

    for _ in range(20):
        regenerated, error = generate_itinerary(
            current.destination,
            current.duration,
            user_id=user_id,
            preferences=preferences,
            variant=variant,
        )
        if error:
            flash(error, "warning")
            return redirect(url_for("user.itinerary", itinerary_id=current.id))
        new_places = {detail.place_id for detail in regenerated.details}
        if new_places != previous_places or variant >= current.variant + 20:
            return redirect(url_for("user.itinerary", itinerary_id=regenerated.id))
        db.session.delete(regenerated)
        db.session.commit()
        variant += 1

    flash(_("Unable to generate a different itinerary."), "warning")
    return redirect(url_for("user.itinerary", itinerary_id=current.id))


@user_bp.route("/place/<int:place_id>")
def place_details(place_id):
    place = TourismPlace.query.get_or_404(place_id)
    return render_template("place_details.html", place=place)


@user_bp.route("/set_language/<language>")
def set_language(language):
    """Keep compatibility with old links while using Malay only."""
    language = "ms"
    
    session['language'] = language
    
    # If user is logged in, save to database
    if current_user.is_authenticated:
        current_user.language = language
        db.session.commit()
    
    # Redirect to referrer or home
    return redirect(request.referrer or url_for("index"))
