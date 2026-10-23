import re

from flask import has_request_context, session, request
from flask_babel import Babel, gettext

babel = Babel()

TICKET_TRANSLATIONS = {
    "free": "Percuma",
    "free / percuma": "Percuma",
    "check official website": "Semak laman web rasmi",
    "check current admission rate": "Semak kadar kemasukan semasa",
    "free entry; purchases extra": "Kemasukan percuma; pembelian dikenakan bayaran tambahan",
    "free to visit the ruins / percuma untuk melawat runtuhan": "Percuma untuk melawat runtuhan",
    "free to walk around; weekend night market may vary / percuma untuk berjalan-jalan; pasar malam hujung minggu mungkin berbeza": "Percuma untuk berjalan-jalan; pasar malam hujung minggu mungkin berbeza",
    "free; donations optional": "Percuma; sumbangan adalah pilihan",
    "free; water activities charged separately": "Percuma; aktiviti air dikenakan bayaran secara berasingan",
    "guided-tour ticket required": "Tiket lawatan berpandu diperlukan",
    "main grounds generally free; some attractions may charge": "Kawasan utama umumnya percuma; sesetengah tarikan mungkin dikenakan bayaran",
    "museum areas may have ticketed admission / kawasan muzium mungkin bertiket": "Kawasan muzium mungkin bertiket",
    "park entry generally free; boat/services charged separately": "Kemasukan taman umumnya percuma; bot/perkhidmatan dikenakan bayaran secara berasingan",
    "ticket required": "Tiket diperlukan",
    "ticket required; check current rate": "Tiket diperlukan; semak kadar semasa",
    "ticket required; check official source": "Tiket diperlukan; semak sumber rasmi",
    "ticket required; check official website": "Tiket diperlukan; semak laman web rasmi",
    "ticket required; package rates vary / tiket diperlukan; kadar pakej berbeza": "Tiket diperlukan; kadar pakej berbeza",
    "ticket required; package-dependent": "Tiket diperlukan; bergantung pada pakej",
    "ticket required; price varies": "Tiket diperlukan; harga berbeza",
    "ticket required; rates may change / tiket diperlukan; kadar boleh berubah": "Tiket diperlukan; kadar boleh berubah",
    "tour/visit conditions vary": "Syarat lawatan berbeza",
    "varies / berbeza": "Berbeza",
}


def ui_text(message):
    """Translate user-facing text when called during an HTTP request.

    Services are also used directly by background jobs and tests, where Flask
    has no request context. In that case the English source text is returned.
    """
    return gettext(message) if has_request_context() else message


def translate_ticket_fee(value, language=None):
    """Return a localized ticket description without changing monetary values."""
    if value is None:
        return value
    if language is None:
        language = get_locale() if has_request_context() else "en"
    if language != "ms":
        return value
    text = str(value).strip()
    normalized = re.sub(r"\s+", " ", text).lower()
    return TICKET_TRANSLATIONS.get(normalized, text)

SUPPORTED_LANGUAGES = {'ms': 'Bahasa Melayu'}

def get_locale():
    """Return the current locale based on user preferences"""
    # Check session first
    if 'language' in session:
        return session['language']
    
    # Check user preference if logged in
    from flask_login import current_user
    if current_user.is_authenticated and hasattr(current_user, 'language'):
        return current_user.language
    
    # Check request headers
    return 'ms'

def init_babel(app):
    """Initialize Babel with the app"""
    babel.init_app(app, locale_selector=get_locale)
