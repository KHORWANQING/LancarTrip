# LancaTrip — Updated System Requirements and Scope

**Project:** Sistem Penjanaan Itinerari Pelancongan Berasaskan Web  
**System name:** LancaTrip  
**Prepared by:** Khor Wan Qing (299176)  
**Document type:** Current system requirements and scope  
**Version:** 2.1  
**Updated:** 29 October 2026  
**Status note:** This document reflects the current project direction. Items marked “under refinement” are being checked and should not be treated as completed implementation.

---

## 1. Project Overview

LancaTrip is a web-based travel itinerary generation system developed with Python and Flask. It helps travel agency staff prepare structured travel plans from information collected through a guided Malay-language dialog. The system uses the confirmed travel requirements to generate itinerary options and display a selected plan with tourism information, estimated costs, and transport and accommodation suggestions.

The project combines Information Technology with Linguistics. Its Linguistics focus is Pragmatics, particularly directive speech acts used in the system's prompts to guide users through the dialog. Malay is the main language of the user-facing planning flow. Language planning provides additional context for the use and consistent presentation of Malay terminology in the system.

LancaTrip is intended to assist travel planning. It does not guarantee that every suggested itinerary is executable in real-world conditions, and it does not complete bookings or payments on behalf of users.

---

## 2. Current Project Direction

This version replaces the earlier concept of a general travel recommendation system based mainly on a free-form natural-language query.

| Earlier description | Current direction |
|---|---|
| General tourists as the main users | Travel agency staff are the primary users |
| One free-form query as the main interaction | Guided Malay dialog with staged prompts and confirmation |
| Natural-language extraction and semantic processing as the Linguistics focus | Pragmatics, directive speech acts, and dialog interaction as the Linguistics focus |
| Itinerary generation only | Dialog, itinerary options, selected itinerary, transport and accommodation information, and cost estimates |
| Transport and accommodation booking excluded | The system can present options or external provider links; booking and payment remain outside LancaTrip |

---

## 3. Users and Roles

### 3.1 Travel agency staff

The primary users prepare travel plans for clients. They provide trip requirements through the dialog, review the generated options, select a plan, and inspect or print the resulting itinerary where the current interface supports it.

### 3.2 Administrator

An administrator authenticates through the administrator interface and maintains tourism records used by the system, including place names, categories, locations, descriptions, operating hours, and ticket information.

### 3.3 Project boundary

The system is designed around travel agency use. It may be accessible to other users during demonstration or evaluation, but the project description should not present the general public as its primary target group.

The current user-facing planning flow does not require a general-user registration or login interface. Authentication requirements in this document therefore refer to administrator access unless stated otherwise.

---

## 4. System Scope

### 4.1 Included

- A staged Malay-language dialog that collects travel requirements and presents a confirmation summary.
- Generation and comparison of itinerary options based on available tourism records.
- Day-by-day itinerary display with attraction and food stops.
- Place information, operating-hour information, ticket information, and map links where available.
- Estimated attraction-ticket, transport, and accommodation costs, with limitations shown where data is unknown or estimated.
- Transport and accommodation recommendations or links to external providers.
- Printing or downloading the itinerary where the current interface supports it.
- Administrator authentication and tourism-data management.

### 4.2 Excluded

- General-user registration and login as part of the current planning flow.
- A general-user saved-itinerary account area for revisiting previously generated itineraries.
- Direct purchase or payment for flights, hotels, tickets, or other services.
- A guarantee of live availability, final provider prices, opening status, travel time, or route feasibility.
- Automatic reordering or moving of attractions to different days when a conflict is detected.
- Full road-route optimization or calculation of travel duration between every stop.
- A claim that the dialog understands unrestricted natural language like a human. The dialog guides users through defined travel fields.
- A mobile-native application; the project is a web system.

---

## 5. Main User Flow

1. The travel agency staff member starts the Malay-language dialog.
2. The system asks for travel details in stages, including destination, duration, travel date where applicable, and travel style.
3. The system shows a summary for the user to confirm or correct.
4. LancaTrip generates itinerary options using tourism data available for the selected destination.
5. The user reviews the options and selects one.
6. The selected itinerary is displayed by day, with place details, estimated costs, and relevant transport or accommodation information.
7. The user may print or download the itinerary where those functions are available. External provider links open outside LancaTrip.

---

## 6. Functional Requirements

### FR-01 — Administrator access

- The system shall provide administrator authentication for tourism-data management.
- Administrative pages and data-management actions shall be restricted to authorized administrators.
- The current travel-planning flow shall not require general-user registration or login.

### FR-02 — Guided Malay dialog

- The system shall conduct the itinerary-planning interaction primarily in Malay.
- The system shall present directive prompts that guide the user to provide travel information step by step.
- The dialog shall collect the trip fields required by the current generator, including destination, duration, and travel style; travel dates and other supported fields shall be collected where applicable.
- The system shall show a reviewable summary before generating itinerary options.
- The user shall be able to correct the collected details before proceeding.
- Dialog prompts and interface terms shall use consistent Malay terminology.

### FR-03 — Itinerary option generation

- The system shall generate itinerary options from tourism records available for the requested destination.
- Options shall provide distinguishable travel plans or budget levels where supported by the current implementation.
- The system shall show enough information for the user to compare and select an option.
- If destination data is insufficient, the system shall communicate that limitation instead of implying complete coverage.

### FR-04 — Itinerary display

- The selected plan shall be displayed by travel day and time period.
- Itinerary entries may include tourist attractions and food stops.
- Place cards shall show available information such as place name, category, description, address, operating hours, ticket information, and map link.
- Missing information shall not be presented as confirmed fact.
- The system shall preserve the generated itinerary during the current planning flow unless the user deliberately selects an available edit or regeneration function.

### FR-05 — Operating-hour notices

- Operating-hour checks shall use the same language-specific field or resolved value that is presented to the user.
- Explicitly parseable operating hours may be checked against the system's current suggested time for a slot.
- Ambiguous, missing, approximate, weekday-dependent, split-session, or unsupported hours shall not be treated as confirmed open or closed.
- A clear conflict may show a short Malay warning. Routine “within hours” and unknown-status labels should not clutter ordinary place cards.
- Same-day alternative slots, when shown, are suggestions based on recorded operating hours. Occupied slots shall identify the place already assigned there.
- Suggestions shall not automatically change the itinerary.

**Current limitation:** Morning, afternoon, and evening are represented by fixed suggested times in the current schedule logic (10:00, 14:00, and 17:00). These are not verified arrival times or complete visit periods. For example, a night market open from 19:00 to 23:00 may conflict with a 17:00 suggested time. A time warning therefore describes the current suggested time only; it does not prove that the attraction is unavailable throughout that whole period.

### FR-06 — Ticket information and cost summary

- Ticket information shall distinguish confirmed free entry, a confirmed applicable fare, and unknown or conflicting fare information.
- The current budget convention is the Malaysian adult fare where a Malaysian adult rate is available.
- Multiple rates for different visitor groups do not by themselves indicate a data conflict. The system shall use the applicable Malaysian adult rate for the stated budget convention.
- A confirmed paid fare shall be included in the attraction-ticket subtotal. Confirmed free entry shall add no ticket cost.
- Unknown or conflicting ticket information shall not be described as free or silently represented as a confirmed RM0 fare.
- The itinerary card and cost summary shall use a consistent ticket classification and display source.
- The cost summary should state briefly when one or more attraction tickets have not been confirmed or included.

**Under refinement:** A shared fare-classification rule is being checked across Malay and English fields and the itinerary, option, and place-detail pages. Until that work is verified, do not treat the current mixed-field output as the final ticket-budget behavior.

### FR-07 — Transport and accommodation information

- The system may present transport options such as flights, buses, KTM, or ETS according to available data and supported routes.
- The system may present accommodation recommendations and estimated price ranges.
- External provider links shall make clear that the user leaves LancaTrip and must confirm final availability and price with the provider.
- Estimates shall be labelled as estimates. The system shall not imply that an external booking has been completed.
- The final total shall explain the included cost categories and any relevant exclusions. Accommodation estimates may be per room or otherwise defined by the source; they must not be presented as per-person values unless that basis is established.

### FR-08 — Place details and maps

- The system shall provide a place-details view for supported places.
- The system may provide a map link or route visualization using available coordinates or mapping services.
- A visual map route shall not be described as a verified travel-time schedule unless travel duration has actually been calculated and checked.

### FR-09 — Print and download

- The system may provide a print-friendly itinerary view where supported by the current interface.
- The system may provide itinerary download functionality where supported.
- These functions shall not be described as a general-user saved-itinerary account feature.

### FR-10 — Tourism-data administration

- Authorized administrators shall be able to add, edit, activate, deactivate, or delete tourism records according to the current admin interface.
- Records may include Malay and English names or descriptions, destination, category, address, coordinates, operating hours, ticket information, and other supported fields.
- The system shall validate required fields and report unsuccessful data operations.

---

## 7. Data Requirements

The system may store the following data, subject to the current database model:

| Entity | Example data |
|---|---|
| Administrator | Authentication and authorization data supported by the current administrator implementation |
| Tourism place | Name, destination, category, address, coordinates, description, operating hours, ticket information, active status |
| Restaurant or food stop | Name, location, meal category, price range, operating-hour information |
| Itinerary | Destination, duration, preferences, creation date, selected option and cost estimates |
| Itinerary detail | Day, sequence, time period, place, and associated display or schedule information |
| Transport/accommodation selection | Provider or option, estimated price, external link, and relevant trip preferences |

Tourism data may have separate Malay and English fields. User-facing Malay text and calculation logic must not silently rely on inconsistent values across those fields.

---

## 8. Budget Rules and Limitations

- Only confirmed and applicable amounts should contribute to a displayed confirmed-cost subtotal.
- A missing or unparseable amount is not proof that a service is free.
- Transport and accommodation prices may be estimates and may change at the external provider.
- Food price ranges are informational and may not be included in the trip total unless the system explicitly says so.
- The system shall identify ticket costs that remain unconfirmed, using a concise notice.
- Cost-per-person claims require a clear basis for dividing shared expenses such as accommodation. If the number of travellers or room-sharing basis is unavailable, the total should be labelled as an estimate rather than a confirmed per-person cost.

---

## 9. Non-Functional Requirements

### 9.1 Usability

- The dialog and itinerary pages should use clear, consistent Malay labels.
- The itinerary should be scannable by day and time period.
- Warnings should be concise and shown only when they help users notice a relevant issue.
- Unknown data should be communicated without overwhelming the itinerary page.

### 9.2 Reliability and data quality

- The system shall handle missing or unsupported tourism fields without crashing.
- Itinerary and cost calculations shall use testable service logic.
- Tests should use isolated test data and must not modify the active tourism database.
- The quality of recommendations depends on the completeness and accuracy of tourism records and external provider data.

### 9.3 Security

- Administrator passwords shall be stored using secure password hashing rather than plain text.
- Protected administrator functions shall require appropriate authentication and authorization.
- API credentials and other secrets shall be kept outside tracked source files.

### 9.4 Compatibility

- The web interface should remain usable on common desktop and mobile-sized browser screens.
- The system's external links and map links depend on the relevant third-party service.

---

## 10. Linguistic and IT Project Alignment

### 10.1 Pragmatics and directive speech acts

The dialog prompts are the main linguistic interaction being studied. They guide travel agency users to supply the information needed by the system in a staged manner. The project examines how directive speech acts function in this interaction; it does not claim that every recommendation algorithm is a Pragmatics model.

### 10.2 Language planning

Malay is the principal language of the dialog and key itinerary outputs. Consistent interface terms and tourism labels support the project's language-planning discussion, including language status and corpus planning. Language planning is a related sociolinguistic framing and should not be described as a sub-branch of Pragmatics.

### 10.3 Information Technology

The IT contribution is the design and implementation of a web-based system using Python and Flask, tourism and itinerary data models, itinerary-generation services, user-facing templates, and supported external integrations.

---

## 11. Testing and Acceptance Criteria

The system should be evaluated through functional tests of the main user flow and focused tests of supporting services.

| Area | Acceptance criteria |
|---|---|
| Dialog | Malay prompts collect required fields and the user can review the summary before generation. |
| Itinerary options | The system generates options from available destination data and allows selection. |
| Itinerary display | Selected stops appear under the correct day and time period with available place details. |
| Operating hours | Explicit conflicts are warned about; unknown data is not treated as a confirmed conflict; suggestions do not mutate the original schedule. |
| Ticket costs | Free, paid, and unknown fare cases are distinguished; only confirmed applicable paid fares enter the confirmed ticket subtotal. |
| Transport and accommodation | Estimates and external links are clearly labelled; LancaTrip does not claim a booking was completed. |
| Administrator access | Administrator authentication and tourism-data operations behave according to the current admin implementation. |
| Print/download | Available itinerary print or download functions work without implying a general-user saved-itinerary account feature. |
| Data isolation | Automated tests do not change the active application database. |

Known test failures caused by tests targeting a route that is absent from the current application should be documented separately from failures in the feature under test; they should not be hidden by changing unrelated routes.

---

## 12. Current Limitations

1. Recommendations are limited to tourism records available in the database.
2. Operating hours may be incomplete, outdated, ambiguous, or dependent on weekday and season.
3. Fixed time-slot labels do not model exact arrival time, visit duration, waiting time, or travel duration.
4. Same-day candidate slots are not a fully coordinated alternative itinerary and may already be occupied.
5. Map routes or straight-line distance ordering do not guarantee a practical road route.
6. Ticket and accommodation prices may change; estimates require confirmation from the relevant operator or provider.
7. External booking is completed outside LancaTrip.
8. Complex or unsupported user requirements may not be represented in the generated plan.
9. The current user-facing planning flow does not include general-user registration, login, or a saved-itinerary account area.

---

## 13. Change Summary

This document updates the earlier requirements specification to match the project's current direction:

- Renames the system as LancaTrip and aligns it with the web-based FYP title.
- Identifies travel agency staff as the primary users.
- Replaces unrestricted natural-language query processing as the central interaction with a guided Malay dialog.
- Aligns the Linguistics focus with Pragmatics, directive speech acts, and dialog interaction.
- Adds itinerary options, transport and accommodation information, cost estimates, and external provider links.
- Adds current operating-hour warning behavior and its limits.
- Clarifies that unknown ticket prices must not be presented as confirmed free entry or silently treated as a reliable zero-cost fare.
- Removes the earlier assumption that the current user-facing planning flow provides general-user registration, login, and a saved-itinerary account area.
- Clarifies that administrator authentication remains part of the system.
- Clarifies that print or download functions, where available, are separate from general-user account-based itinerary saving.
- Removes the earlier claim that transport and accommodation are outside the system scope; direct booking and payment remain outside the scope.

---

## 14. Conclusion

LancaTrip supports travel agency staff by guiding them through a Malay-language dialog and generating structured itinerary options from available tourism data. Its linguistic focus is the use of directive speech acts in dialog interaction, while its IT contribution is the implementation of a web-based itinerary system. The system provides useful place and cost information, but operating hours, route feasibility, and prices remain dependent on data quality and external providers. These limits must be communicated clearly so that the itinerary is treated as a planning aid that still requires review.
