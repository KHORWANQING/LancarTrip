"""Travel-style evidence and matching shared by the dialog and recommender."""

import re


TRAVEL_STYLE_NAMES = (
    "Santai", "Budaya", "Makanan", "Alam Semula Jadi", "Pengembaraan",
    "Keluarga", "Membeli-belah", "Jalan Bandar",
)
STYLE_ALIASES = {style.casefold(): style for style in TRAVEL_STYLE_NAMES}
STYLE_ALIASES.update({
    "alam": "Alam Semula Jadi", "relaxed": "Santai",
    "percutian keluarga": "Keluarga", "jelajah bandar": "Jalan Bandar",
    # Accept older saved selections under the current family option.
    "taman tema & hiburan": "Keluarga",
})
COMPATIBLE_STYLE_GROUPS = {
    "Budaya": ("Budaya", "Jalan Bandar"),
    "Pengembaraan": ("Pengembaraan", "Alam Semula Jadi"),
    "Membeli-belah": ("Membeli-belah", "Jalan Bandar"),
    "Jalan Bandar": ("Jalan Bandar", "Budaya", "Membeli-belah"),
}


def normalize_travel_style(value):
    return STYLE_ALIASES.get(" ".join(str(value or "").casefold().split()))


def selected_styles(preferences=None, style_focus=None):
    preferences = preferences or {}
    values = []
    for key in ("travel_styles", "interests"):
        raw = preferences.get(key) or []
        values.extend([raw] if isinstance(raw, str) else raw)
    if not values:
        raw = preferences.get("categories") or []
        values.extend([raw] if isinstance(raw, str) else raw)
    focus = normalize_travel_style(style_focus or preferences.get("style_focus"))
    styles = list(dict.fromkeys(filter(None, map(normalize_travel_style, values))))
    if focus and focus not in styles:
        styles.insert(0, focus)
    return tuple(styles)


def _has(text, *keywords):
    return any(re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text) for word in keywords)


def classify_place_styles(place):
    """Use the attraction's category and activity, avoiding geographic hints.

    A museum on a street is still a museum; a mall mentioning a nearby park is
    still a mall. Descriptions refine a known type rather than assign arbitrary
    styles from location words. Unidentified records receive no invented tag.
    """
    def fields(*names):
        return " ".join(str(getattr(place, name, "") or "") for name in names).casefold()

    category = fields("category", "category_ms")
    name = fields("place_name", "place_name_ms")
    description = fields("description", "description_ms")
    identity = f"{category} {name}"
    activity = f"{name} {description}"
    styles = set()
    museum = _has(identity, "museum", "muzium", "gallery", "galeri")
    religious = _has(identity, "temple", "mosque", "kuil", "tokong", "masjid", "church", "gereja")
    theme = _has(identity, "theme park", "water park", "amusement", "taman tema", "taman air",
                 "funfair", "arcade", "taman hiburan", "taman permainan")
    wildlife = _has(identity, "zoo", "aquarium", "akuarium", "wildlife", "hidupan liar", "sanctuary", "santuari")
    shopping = _has(category, "shopping", "membeli-belah", "beli-belah", "retail", "market", "bazaar")
    if not museum and not religious:
        shopping = shopping or _has(name, "mall", "outlets", "outlet", "night market", "pasar", "bazaar")
    nature = not theme and _has(category, "nature", "alam semula jadi", "eco-tourism", "ecotourism",
                                "national park", "garden", "park", "sanctuary", "beach", "pantai", "taman negara")
    if wildlife:
        nature = True
    if nature:
        styles.add("Alam Semula Jadi")
    if shopping:
        styles.add("Membeli-belah")
    if museum or religious or _has(category, "heritage", "history", "historical", "historic", "warisan",
                                    "sejarah", "arts", "art", "seni", "culture", "budaya", "memorial", "fort"):
        styles.add("Budaya")

    # City-walk tags require an actual street/district/promenade attraction.
    if _has(category, "city walk", "jalan bandar", "observation tower", "menara pemerhatian") or (
        not (museum or religious or nature or theme)
        and _has(name, "street", "street art", "old town", "heritage zone", "waterfront", "riverfront",
                 "esplanade", "promenade", "square", "dataran", "padang kota", "chew jetty")
    ) or _has(category, "waterfront", "persisiran pantai"):
        styles.add("Jalan Bandar")

    if theme or _has(identity, "zoo", "aquarium", "akuarium", "bird park", "butterfly farm",
                     "family", "keluarga", "science centre", "science center", "pusat sains",
                     "interactive", "interaktif", "children", "kanak-kanak", "trick art") or (
        museum and _has(description, "interactive", "interaktif", "optical illusion", "family-friendly", "children")
    ):
        styles.add("Keluarga")
    if _has(identity, "food", "makanan", "restaurant", "restoran", "culinary", "kuliner", "night market", "pasar") or (
        shopping and _has(description, "dining", "food", "makanan", "restoran", "hawker")
    ):
        styles.add("Makanan")

    if (nature or theme) and _has(activity, "hiking", "hike", "trek", "trekking", "climbing", "diving",
                                 "snorkelling", "snorkeling", "rafting", "kayaking", "zipline", "canopy walkway",
                                 "trail", "trails", "caving", "pendakian", "mendaki", "kembara", "menyelam",
                                 "berakit", "berkayak", "denai", "kanopi"):
        styles.add("Pengembaraan")
    if not theme and (
        _has(category, "santai", "leisure", "recreation", "rekreasi", "resort", "observation tower", "viewpoint", "pemandangan")
        or (nature and _has(activity, "beach", "garden", "lake", "hot springs", "viewpoint", "picnic",
                             "pantai", "taman botani", "tasik", "air panas", "berkelah", "bersiar-siar"))
        or ("Jalan Bandar" in styles and _has(identity, "waterfront", "promenade", "esplanade", "riverfront"))
    ):
        styles.add("Santai")
    return tuple(style for style in TRAVEL_STYLE_NAMES if style in styles)


def compatible_styles(styles):
    compatible = set()
    for raw in styles or ():
        style = normalize_travel_style(raw)
        if style:
            compatible.update(COMPATIBLE_STYLE_GROUPS.get(style, (style,)))
    return tuple(style for style in TRAVEL_STYLE_NAMES if style in compatible)


def style_match_rank(place, styles):
    """Direct preferences outrank related supplements; unrelated places rank last."""
    tags = set(classify_place_styles(place))
    if tags.intersection(styles):
        return 0
    if tags.intersection(compatible_styles(styles)):
        return 1
    return 2
