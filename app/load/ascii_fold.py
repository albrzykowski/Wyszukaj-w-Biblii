import unicodedata


def fold(text: str) -> str:
    """ASCII-fold text: strip diacritics, map Polish-specific letters."""
    decomposed = unicodedata.normalize("NFD", text)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    # NFD does not decompose Polish ł/Ł; map them explicitly.
    stripped = stripped.replace("ł", "l").replace("Ł", "L")
    return stripped
