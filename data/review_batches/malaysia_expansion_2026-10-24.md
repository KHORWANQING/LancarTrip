# Malaysia database expansion — 2026-10-24

Applied 25 new venues: 17 attractions and 8 restaurants across 15 destinations. Tourism-place count: 461 → 486.

## Verification and scope

- Visitor hours and admission requirements were checked against operator or government pages linked below.
- Price categories, last-entry times, weekly closures, split sessions and holiday exceptions are preserved in the import JSON. This is a dated reference check, not a guarantee of future opening.
- 24 venues have NULL coordinates. The Perlis Snake and Reptile Farm coordinates come directly from its visitor-information page.
- Restaurant dietary_status stays NULL; no halal certification, allergen claim or dietary-evidence row was created. Food/menu prices are separate from admission.
- Crocodile Adventureland Langkawi and Perlis Snake and Reptile Farm are confirmed ticketed venues. Numeric prices could not be read from the official ticket material, so price_verification_status is amount_unconfirmed. No historical or reseller price was substituted.
- Current detailed JMM /ms/content/ pages were preferred over older JMM directory pages for Perak and Sungai Lembing. The old free-admission listings were not imported.
- Muzium Islam uses the relocated UTC address. Muzium Wau closes Friday and Saturday according to its operator. BNM gallery closures and Sarawak museum holiday exceptions are retained.

## Imported venues and primary sources

| ID | Destination | Venue | Type | Source |
|---|---|---|---|---|
| 462 | Kedah | Muzium Kota Kuala Kedah | Attraction | [Operator / government](https://www.jmm.gov.my/ms/content/muzium-kota-kuala-kedah-0) |
| 463 | Perak | Muzium Matang | Attraction | [Operator / government](https://www.jmm.gov.my/ms/content/muzium-matang-0) |
| 464 | Negeri Sembilan | Muzium Adat | Attraction | [Operator / government](https://www.jmm.gov.my/ms/content/muzium-adat-0) |
| 465 | Johor | Muzium Kota Johor Lama | Attraction | [Operator / government](https://www.jmm.gov.my/ms/content/muzium-kota-johor-lama-0) |
| 466 | Selangor | Muzium Automobil Nasional | Attraction | [Operator / government](https://www.jmm.gov.my/ms/content/muzium-automobil-nasional-0) |
| 467 | Melaka | Muzium Seni Bina Malaysia | Attraction | [Operator / government](https://www.jmm.gov.my/ms/content/muzium-seni-bina-malaysia-0) |
| 468 | Perak | Muzium Perak | Attraction | [Operator / government](https://www.jmm.gov.my/ms/content/muzium-perak-0) |
| 469 | Pahang | Muzium Sungai Lembing | Attraction | [Operator / government](https://www.jmm.gov.my/ms/content/muzium-sungai-lembing-0) |
| 470 | Terengganu | Terengganu State Museum | Attraction | [Operator / government](https://museum.terengganu.gov.my/index.php/perkhidmatan/soalan-lazim) |
| 471 | Kelantan | Muzium Islam Kelantan | Attraction | [Operator / government](https://muzium.kelantan.gov.my/index.php?catid=13&id=17&option=com_content&view=article) |
| 472 | Kelantan | Muzium Wau Kelantan | Attraction | [Operator / government](https://muzium.kelantan.gov.my/index.php?catid=35&id=268&view=article) |
| 473 | Sarawak | Chinese History Museum Kuching | Attraction | [Operator / government](https://museum.sarawak.gov.my/web/subpage/webpage_view/102) |
| 474 | Sarawak | Miri Petroleum Museum | Attraction | [Operator / government](https://museum.sarawak.gov.my/web/subpage/webpage_view/97) |
| 475 | Sabah | Bornean Sun Bear Conservation Centre | Attraction | [Operator / government](https://www.bsbcc.org.my/visit-us) |
| 476 | Kuala Lumpur | Bank Negara Malaysia Museum and Art Gallery | Attraction | [Operator / government](https://museum.bnm.gov.my/v2/) |
| 477 | Perlis | Perlis Snake and Reptile Farm | Attraction | [Operator / government](https://tamanularperlis.wixsite.com/tamanularperlis/visitors-info) |
| 478 | Langkawi | Crocodile Adventureland Langkawi | Attraction | [Operator / government](https://www.crocodileadventureland.com/) |
| 479 | Perlis | Hannah Cookies Exclusive Kangar Jaya | Restaurant | [Operator / government](https://hannahcookies.co/) |
| 480 | Perlis | Hannah Cookies Cafe Batu Dua | Restaurant | [Operator / government](https://hannahcookies.co/) |
| 481 | Kedah | Hannah Cookies Changlun | Restaurant | [Operator / government](https://hannahcookies.co/) |
| 482 | Selangor | Serai Empire | Restaurant | [Operator / government](https://seraigroup.com.my/outlet/serai/) |
| 483 | Kuala Lumpur | Serai Pavilion | Restaurant | [Operator / government](https://seraigroup.com.my/outlet/serai/) |
| 484 | Langkawi | Planter's at The Danna Langkawi | Restaurant | [Operator / government](https://www.thedanna.com/dining/planters) |
| 485 | Putrajaya | Citra Rasa Dorsett Putrajaya | Restaurant | [Operator / government](https://www.dorsetthotels.com/dorsett-putrajaya/dining/citra-rasa.html) |
| 486 | Pahang | The Dining Room Zenith Kuantan | Restaurant | [Operator / government](https://thezenithhotel.com/kuantan/) |

## Import validation

- All 15 importer tests passed, including null coordinates, invalid/partial coordinate rejection, rollback and repeat-import duplicate detection.
- Dry run: 25 inserts, no validation errors. Repeat dry run after apply: 25 skips.
- Existing tourism-place rows compared before and after: unchanged.
- Accommodation, dietary-evidence, itinerary and itinerary-detail counts: unchanged.
- SQLite integrity check: ok.
- Backup: `/home/wanqing/developments/itinerary_system/database/travel.db.backup-import-20261024-211229`.

## Reproduce on another initialized database

```bash
.venv/bin/python tools/import_reference_data.py --input data/import_batches/malaysia_verified_expansion_2026-10-24.json
# After reviewing the dry run:
.venv/bin/python tools/import_reference_data.py --input data/import_batches/malaysia_verified_expansion_2026-10-24.json --apply
```

The batch is additive and idempotent. Existing venues are skipped rather than overwritten. Coordinate updates still require a complete valid coordinate pair.

## Deferred candidates

Cruise Tasik Putrajaya and Wetland Studios were not added because accessible official material did not establish all required visitor information. No additional record was created for attractions already present under another name.
