"""Text normalization and date resolution utilities."""
import re
import unicodedata
from datetime import date, timedelta

DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def strip_punct(s: str) -> str:
    """Remove punctuation but preserve Devanagari marks (vowel signs, nukta)."""
    return "".join(
        " " if unicodedata.category(ch)[0] in ("P", "S") else ch
        for ch in s
    )


def norm_text(s) -> str:
    """Normalize text: NFC, Devanagari digits → ASCII, casefold, strip punctuation."""
    s = unicodedata.normalize("NFC", str(s or ""))
    s = s.translate(DEV_DIGITS).casefold()
    return re.sub(r"\s+", " ", strip_punct(s)).strip()


def resolve_date(expr: str, freeze: str):
    """
    Resolve relative date expressions to ISO format.
    Returns None if unresolvable (model error, never crash).
    """
    e = norm_text(expr)

    # Already ISO
    if re.fullmatch(r"\d{4} \d{2} \d{2}", e):
        y, m, d = e.split()
        try:
            return date(int(y), int(m), int(d)).isoformat()
        except ValueError:
            return None

    base = date.fromisoformat(freeze)

    # Simple relative dates
    if e == "today":
        return base.isoformat()
    if e == "tomorrow":
        return (base + timedelta(days=1)).isoformat()
    if e == "day after tomorrow":
        return (base + timedelta(days=2)).isoformat()

    # "in N days"
    m = re.fullmatch(r"in (\d+) days?", e)
    if m:
        return (base + timedelta(days=int(m.group(1)))).isoformat()

    # Weekday names (next occurrence)
    weekdays = {
        "monday": 0,
        "tuesday": 1,
        "wednesday": 2,
        "thursday": 3,
        "friday": 4,
        "saturday": 5,
        "sunday": 6,
    }
    if e in weekdays:
        delta = (weekdays[e] - base.weekday()) % 7 or 7
        return (base + timedelta(days=delta)).isoformat()

    return None


def iso_only(s) -> bool:
    """Check if string is strict, valid ISO date format (YYYY-MM-DD)."""
    val = str(s).strip()
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", val):
        return False
    try:
        date.fromisoformat(val)
        return True
    except ValueError:
        return False
