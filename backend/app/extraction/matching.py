"""Cross-platform product matching.

Problem: Blinkit calls it "Amul Milk 500ml", Zepto "Amul Toned Milk 500 ml".
Solution: normalise the name, extract the pack size as a hard token (a 500ml
product must never match a 1L product), then token-similarity on the rest.
This module is REAL code: the seed loader and the tests use it.
"""
import re
from difflib import SequenceMatcher

PACK_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(ml|l|g|kg|pc|pcs|pack)\b", re.I)
UNIT_MAP = {"l": "ml", "kg": "g"}  # normalise litres->ml, kg->g for comparison


def normalise_name(name: str) -> str:
    name = name.lower()
    name = re.sub(r"[^a-z0-9 ]", " ", name)
    return re.sub(r"\s+", " ", name).strip()


def extract_pack(name: str) -> str:
    """Return canonical pack size, e.g. '500ml', '1kg' -> '1000g', '' if none."""
    m = PACK_RE.search(name.lower())
    if not m:
        return ""
    qty, unit = float(m.group(1)), m.group(2).lower()
    if unit == "l":
        return f"{int(qty * 1000)}ml"
    if unit == "kg":
        return f"{int(qty * 1000)}g"
    return f"{int(qty) if qty == int(qty) else qty}{unit}"


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, normalise_name(a), normalise_name(b)).ratio()


def match_products(name_a: str, name_b: str, threshold: float = 0.8) -> tuple[bool, float]:
    """True if two platform listings are the same canonical product.

    Pack sizes must agree when both listings state one; otherwise fall back to
    name similarity. Returns (matched, score).
    """
    pack_a, pack_b = extract_pack(name_a), extract_pack(name_b)
    if pack_a and pack_b and pack_a != pack_b:
        return False, 0.0
    score = similarity(name_a, name_b)
    return score >= threshold, round(score, 3)
