from decimal import Decimal
from types import SimpleNamespace

import pytest

from services.itinerary_service import calculate_itinerary_total_cost, ticket_fee_summary
from services.ticket_pricing import ticket_field_summary


@pytest.mark.parametrize("english,malay,amount", [
    ("Adult RM5; child RM3", "Dewasa RM5; kanak-kanak RM3", "5"),
    ("RM15 (Adult) / RM10 (Child)", "RM15 (Dewasa) / RM10 (Kanak-kanak)", "15"),
    ("MyKad: adult RM68; child RM48; under 2 free", "MyKad: dewasa RM68; kanak-kanak RM48; bawah 2 percuma", "68"),
    ("Malaysian adult RM2; OKU free", "Warganegara dewasa RM2; OKU percuma", "2"),
    ("Malaysian adult RM5, child RM2, school uniform RM1; foreign adult RM15", "Dewasa Malaysia RM5, kanak RM2, beruniform sekolah RM1; dewasa asing RM15", "5"),
    ("Foreign adult RM50; Malaysian adult RM10; age 2-17 RM5", "Dewasa asing RM50; dewasa warganegara RM10; umur 2-17 RM5", "10"),
    ("Park admission RM10; guides separate", "Masuk taman RM10; pemandu berasingan", "10"),
    ("MyKad adult RM12; non-MyKad adult RM17", "Dewasa MyKad RM12; dewasa tanpa MyKad RM17", "12"),
    ("RM12 adult MyKad/MM2H / RM17 foreign adult", "RM12 dewasa MyKad/MM2H / RM17 dewasa asing", "12"),
    ("RM16 adult Malaysian, RM8 child Malaysian", "RM16 dewasa Malaysia / RM40 dewasa biasa; kanak-kanak RM8/RM20", "16"),
    ("Age 4 and above RM38; age 0-3 free", "4 tahun ke atas RM38; 0-3 tahun percuma", "38"),
    ("Malaysian adult/senior RM2; under 5 free", "Warganegara dewasa/warga emas RM2; bawah 5 percuma", "2"),
    ("Adult RM50; child (4-11 years / above 100 cm) RM10", "Dewasa RM50; kanak-kanak (4-11 tahun / melebihi 100 cm) RM10", "50"),
    ("Adult RM25; student RM23; family (2 adults + 2 students) RM80", "Dewasa RM25; pelajar RM23; keluarga (2 dewasa + 2 pelajar) RM80", "25"),
    ("General public RM35/person; hotel guests RM20/person", "Orang awam RM35/seorang; tetamu hotel RM20/seorang", "35"),
    ("Adult RM18; child RM10; under 3 free. With 3D museum: adult RM28", "Dewasa RM18; kanak-kanak RM10; bawah 3 percuma. Kombo muzium 3D: dewasa RM28", "18"),
    ("Malaysian adult RM2; OKU free. Optional pool: adult RM5", "Warganegara dewasa RM2; OKU percuma. Kolam pilihan: dewasa RM5", "2"),
    ("RM35 / RM35", "RM35 / RM35", "35"),
    ("RM1,200 adult; child RM600", "RM1,200 dewasa; kanak-kanak RM600", "1200"),
])
def test_local_adult_fee_in_both_languages(english, malay, amount):
    place = SimpleNamespace(entrance_fee=english, entrance_fee_ms=malay)
    result = ticket_fee_summary(place)
    assert result["status"] == "paid"
    assert result["amount"] == Decimal(amount)
    assert result["is_included_in_total"] is True


@pytest.mark.parametrize("text", [
    "Free", "Percuma", "Free entry; purchases extra",
    "Free admission; animal feed RM2/bundle",
    "Masuk percuma; makanan haiwan RM2/seikat",
    "Main grounds generally free; some attractions may charge",
    "Percuma; pagoda RM2 dan lif condong RM4",
    "Museum 1.0 free; optional Museum 2.0: adult RM6; under 3 free",
    "Muzium 1.0 percuma; Muzium 2.0 pilihan: dewasa RM6; bawah 3 percuma",
    "RM0 (Free entry; donations welcome)",
    "Free to visit the ruins / Percuma untuk melawat runtuhan",
])
def test_general_free_admission_keeps_optional_spending_separate(text):
    assert ticket_field_summary(text) == {"status": "free", "amount": Decimal("0")}


@pytest.mark.parametrize("text", [
    "Children free", "OKU percuma", "Under 3 free with paying adult",
    "Kanak-kanak bawah 3 percuma bersama dewasa bertiket",
    "Age 0-2 free", "Free parking", "Parking RM5", "Free with paid ticket",
    "Child RM10; senior RM5", "Age 6-17 RM84; under 3 free",
    "Age 60+ free", "Umur 60+ RM10", "Students RM10", "Seniors RM5",
    "RM250 per boat", "RM250 setiap bot", "RM250/boat", "Family RM80",
    "Foreign adult RM50", "Dewasa bukan warganegara RM50", "Non-MyKad RM50",
    "RM130 - RM180", "MyKad adult RM20-37; child RM15-25",
    "Adult from RM50; child from RM10; under 3 free",
    "Dewasa dari RM50; kanak-kanak dari RM10; bawah 3 percuma",
    "MyKad RM48 (starting price); below 90cm free",
    "Weekday adult RM13; weekend adult RM23",
    "Adult RM13 weekdays", "Friday free", "Percuma hari Isnin",
    "Hari biasa dewasa RM13; hujung minggu dewasa RM23",
    "RM10 (Standard) / RM35 (Glass Floor)",
    "River Thrill RM70 (online RM55); Rapid Extreme RM80 (online RM65); Malaysian park entry extra RM4 weekday/RM5 weekend; parking RM5",
    "River Thrill RM70 (dalam talian RM55); Rapid Extreme RM80 (dalam talian RM65); masuk taman warganegara tambahan RM4 hari biasa/RM5 hujung minggu; parkir RM5",
    "Admission free; adult RM20", "Ticket required; check operator",
])
def test_insufficient_or_conditional_prices_are_not_guessed(text):
    assert ticket_field_summary(text) == {"status": "unknown", "amount": Decimal("0")}


@pytest.mark.parametrize("english,malay", [
    ("Adult RM20", "Dewasa RM25"),
    ("Free entry", "Dewasa RM20"),
    ("Adult RM20", "Berubah; semak pengendali rasmi"),
])
def test_real_bilingual_disagreements_remain_unknown(english, malay):
    result = ticket_fee_summary(SimpleNamespace(entrance_fee=english, entrance_fee_ms=malay))
    assert result["status"] == "unknown"
    assert result["is_included_in_total"] is False


def test_corrected_tickets_reach_itinerary_total_without_optional_or_child_fees():
    pairs = [
        ("MyKad adult RM68; child RM48; under 2 free", "MyKad dewasa RM68; kanak-kanak RM48; bawah 2 percuma"),
        ("Park admission RM10; guides separate", "Masuk taman RM10; pemandu berasingan"),
        ("Free admission; animal feed RM2", "Masuk percuma; makanan haiwan RM2"),
        ("Weekday RM13; weekend RM23", "Hari biasa RM13; hujung minggu RM23"),
    ]
    itinerary = SimpleNamespace(details=[SimpleNamespace(place=SimpleNamespace(
        category="Nature", entrance_fee=en, entrance_fee_ms=ms,
    )) for en, ms in pairs])
    result = calculate_itinerary_total_cost(itinerary, {"selected_transport_cost": "RM50", "selected_accommodation_cost": "RM100"})
    assert result["attraction_cost"] == Decimal("78")
    assert result["total_cost"] == Decimal("228")
    assert result["unknown_attraction_count"] == 1
