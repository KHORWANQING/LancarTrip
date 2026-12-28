"""Conservative extraction of a published Malaysian adult admission price.

This does not select a date, package, concession or starting price. Those
need structured ticket choices before they can enter a confirmed total.
"""

import re
from decimal import Decimal


MONEY = re.compile(r"\b(?:rm|myr)\s*(\d+(?:\.\d+)?)\b")
FREE = re.compile(r"\b(?:free|percuma|gratis)\b")
FOREIGN = re.compile(
    r"\b(?:foreign|international|asing|antarabangsa|bukan warganegara|"
    r"non[- ]?mykad|non[- ]?malaysian|without mykad|tanpa mykad)\b"
)
LOCAL = re.compile(r"\b(?:mykad|mm2h|malaysian?|tempatan|local|warganegara|citizen)\b")
AUDIENCE = re.compile(
    r"\b(?P<adult>adults?|dewasa|general public|orang awam)\b|"
    r"\b(?P<concession>children|child|kids?|kanak(?:-kanak)?|students?|pelajar|"
    r"seniors?|warga emas|oku|disabled|concession|konsesi|infant|bayi|"
    r"school uniform|beruniform sekolah|"
    r"under|below|bawah|preschool|prasekolah|retiree|pesara)\b"
)
EXTRA = re.compile(
    r"\b(?:optional|pilihan|extra|tambahan|parking|parkir|camera|kamera|"
    r"animal feed|makanan haiwan|donations?|sumbangan|rebate|rebat|"
    r"shoe cover|sarung kasut|hotel guests?|tetamu hotel|pagoda|lif condong)\b|"
    r"^(?:with|combo|kombo)\b"
)
GROUP = re.compile(
    r"\b(?:family|keluarga|per boat|setiap bot|setiap boat|per vehicle|"
    r"setiap kereta|per group|per family)\b|/(?:boat|bot|vehicle|group)\b"
)
VARIABLE = re.compile(
    r"\b(?:from|starting|starts|bermula|dari)\b|"
    r"(?:rm|myr)\s*\d+(?:\.\d+)?\s*(?:-|–|—|to|hingga)\s*(?:(?:rm|myr)\s*)?\d"
)
DATE_DEPENDENT = re.compile(
    r"\b(?:weekdays?|weekends?|holidays?|hari biasa|hujung minggu|cuti|"
    r"mon(?:day)?|tue(?:sday)?|wed(?:nesday)?|thu(?:rsday)?|fri(?:day)?|"
    r"sat(?:urday)?|sun(?:day)?|isnin|selasa|rabu|khamis|jumaat|sabtu|ahad)\b"
)


def _audience(clause):
    """Use the first audience: 'child free with paying adult' is a child rule."""
    match = AUDIENCE.search(clause)
    if match:
        return match.lastgroup
    # Unlabelled age bands (e.g. age 6-17) must not become the adult price.
    age = re.search(r"(?:\b(?:age|umur)\s*)?(\d+)\s*(?:-|–|hingga)\s*(\d+)\s*(?:years?|tahun)?", clause)
    if age and not MONEY.search(clause[:age.start()]):
        return "adult" if int(age[1]) <= 18 <= int(age[2]) else "concession"
    minimum_age = re.search(r"\b(?:age|umur)\s*(\d+)\s*\+", clause)
    if minimum_age:
        return "adult" if int(minimum_age[1]) <= 18 else "concession"
    if re.search(r"\b\d+\s*(?:years?\s*)?(?:and above|and over)|\b\d+\s*tahun ke atas", clause):
        minimum = re.search(r"\d+", clause)
        return "adult" if int(minimum[0]) <= 18 else "concession"
    return None


def ticket_field_summary(value):
    text = " ".join(str(value or "").casefold().split())
    if not text:
        return None

    # Commas within a currency amount are not clause boundaries.
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)
    # Keep MyKad/MM2H, child/senior and age/height qualifiers together.
    clauses = re.split(r";|\||,|\.\s+(?=[a-z])|\s+/\s*(?=(?:rm|myr)\s*\d)", text)
    candidates = []
    nationality = None
    has_local = bool(LOCAL.search(FOREIGN.sub("", text)))

    for clause in clauses:
        clause = clause.strip(" / ")
        if not clause:
            continue
        foreign = bool(FOREIGN.search(clause))
        local = bool(LOCAL.search(FOREIGN.sub("", clause)))
        if foreign and local:
            # An unsplit mixture of local and foreign tariffs is ambiguous.
            return {"status": "unknown", "amount": Decimal("0")}
        if foreign or (has_local and re.search(r"\b(?:standard|dewasa biasa)\b", clause)):
            nationality = "foreign"
        elif local:
            nationality = "local"
        if nationality == "foreign":
            continue

        audience = _audience(clause)
        if audience == "concession" or GROUP.search(clause):
            continue
        if EXTRA.search(clause):
            continue

        amounts = [Decimal(m[1]) for m in MONEY.finditer(clause)]
        free = bool(FREE.search(clause))
        # Free parking, guided tours, or a condition such as 'free with ticket'
        # does not establish free general admission.
        free_condition = re.sub(r"\b(?:to visit|untuk melawat)\b", "", clause)
        if free and re.search(
            r"\b(?:for|untuk|with|bersama|if|jika|only|sahaja|not|bukan|"
            r"parking|parkir|tour|lawatan)\b", free_condition
        ):
            free = False
        if not amounts and not free:
            continue
        rank = 1 if nationality == "local" else 0
        if (VARIABLE.search(clause) or DATE_DEPENDENT.search(clause)
                or (free and any(amounts)) or len(set(amounts)) > 1):
            candidates.append((rank, None))
        elif free:
            candidates.append((rank, Decimal("0")))
        elif amounts:
            candidates.append((rank, amounts[0]))

    if not candidates:
        return {"status": "unknown", "amount": Decimal("0")}
    rank = max(item[0] for item in candidates)
    amounts = {amount for priority, amount in candidates if priority == rank}
    if None in amounts or len(amounts) != 1:
        return {"status": "unknown", "amount": Decimal("0")}
    amount = amounts.pop()
    return {"status": "paid" if amount else "free", "amount": amount}
