from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence" / "bab3_screenshots"


def svg_text(lines, x, y, line_height, font_size=22, colors=None):
    colors = colors or {}
    parts = []
    for index, line in enumerate(lines):
        color = colors.get(index, "#d7e0ea")
        parts.append(
            f'<text x="{x}" y="{y + index * line_height}" '
            f'font-family="JetBrains Mono,Consolas,monospace" font-size="{font_size}" '
            f'fill="{color}">{escape(line)}</text>'
        )
    return "\n".join(parts)


def frame(width, height, title, subtitle, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="{width}" height="{height}" fill="#0f172a"/>
  <rect x="0" y="0" width="{width}" height="86" fill="#1e293b"/>
  <circle cx="34" cy="30" r="8" fill="#fb7185"/><circle cx="60" cy="30" r="8" fill="#fbbf24"/><circle cx="86" cy="30" r="8" fill="#34d399"/>
  <text x="125" y="37" font-family="Arial,sans-serif" font-size="24" font-weight="700" fill="#f8fafc">{escape(title)}</text>
  <text x="125" y="67" font-family="Arial,sans-serif" font-size="16" fill="#94a3b8">{escape(subtitle)}</text>
  {body}
</svg>'''


def structure_figure():
    tree = [
        "LancaTrip_System/",
        "├── app.py                         # Flask application entry point",
        "├── config.py                      # application configuration",
        "├── models/                         # database models",
        "│   ├── itinerary.py",
        "│   ├── place.py",
        "│   ├── accommodation.py",
        "│   └── user.py",
        "├── routes/                         # HTTP routes / controllers",
        "│   ├── user_routes.py",
        "│   ├── auth_routes.py",
        "│   └── admin_routes.py",
        "├── services/                       # business logic",
        "│   ├── itinerary_service.py        # itinerary generation",
        "│   ├── ai_dialog_service.py",
        "│   ├── schedule_service.py",
        "│   └── ticket_pricing.py",
        "├── templates/                      # Jinja2 user interfaces",
        "│   ├── ai_dialog.html",
        "│   ├── itinerary_options.html",
        "│   └── itinerary.html",
        "├── static/                         # CSS, JavaScript and images",
        "├── data/                           # tourism reference data",
        "└── tests/                          # automated tests",
    ]
    body = '<rect x="42" y="118" width="1516" height="820" rx="12" fill="#111827" stroke="#334155"/>\n'
    body += '<text x="72" y="158" font-family="Arial,sans-serif" font-size="18" fill="#60a5fa">PROJECT EXPLORER</text>\n'
    body += svg_text(tree, 78, 205, 38, 22, {0: "#fbbf24", 1: "#e2e8f0", 4: "#cbd5e1", 9: "#cbd5e1", 14: "#cbd5e1", 20: "#cbd5e1"})
    return frame(1600, 1000, "LancarTrip — Project Structure", "File Explorer view | Flask + Python itinerary recommendation system", body)


def code_figure():
    source = (ROOT / "services" / "itinerary_service.py").read_text(encoding="utf-8").splitlines()
    start, end = 1286, 1349
    lines = source[start - 1:end]
    body = '<rect x="38" y="112" width="1724" height="1030" rx="12" fill="#0b1220" stroke="#334155"/>\n'
    body += '<rect x="38" y="112" width="1724" height="48" fill="#172033"/>\n'
    body += '<text x="62" y="143" font-family="Arial,sans-serif" font-size="17" fill="#cbd5e1">services / itinerary_service.py</text>\n'
    body += '<text x="1640" y="143" font-family="Arial,sans-serif" font-size="16" fill="#64748b">Python</text>\n'
    line_height = 25
    for i, line in enumerate(lines):
        y = 198 + i * line_height
        body += f'<text x="62" y="{y}" text-anchor="end" font-family="Consolas,monospace" font-size="17" fill="#64748b">{start + i}</text>\n'
        color = "#e2e8f0"
        if line.lstrip().startswith("#"):
            color = "#86efac"
        elif "def generate_itinerary" in line:
            color = "#fbbf24"
        elif any(word in line for word in ("return", "if ", "for ", "in ", "None")):
            color = "#c4b5fd"
        body += f'<text x="88" y="{y}" font-family="Consolas,monospace" font-size="17" fill="{color}">{escape(line)}</text>\n'
    return frame(1800, 1200, "LancarTrip — Itinerary Generation", "services/itinerary_service.py | generate_itinerary() | lines 1286–1348", body)


OUT.mkdir(parents=True, exist_ok=True)
(OUT / "11_rajah_3_4_source_structure.svg").write_text(structure_figure(), encoding="utf-8")
(OUT / "12_rajah_3_5_itinerary_generation.svg").write_text(code_figure(), encoding="utf-8")
print("Created Rajah 3.4 and Rajah 3.5 SVG figures")
