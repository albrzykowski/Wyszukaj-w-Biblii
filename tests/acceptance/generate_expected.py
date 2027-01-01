"""Generate expected reference lists for CR-21 golden acceptance cases.

Run: PYTHONPATH=. python tests/acceptance/generate_expected.py
Prints the golden-case reference lists for the fixture corpus
(data/Polish2018Bible-book1-2-ch1-2.xml) using the same fakes as the
acceptance suite. Paste the output into test_search_uc1.py.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.load.ascii_fold import fold
from app.load.books import get_book
from app.load.xml_parser import parse_bible_xml
from app.search.match_mode import transform_query
from app.search.verify import verify

CORPUS = Path(__file__).resolve().parents[2] / "data" / "Polish2018Bible-book1-2-ch1-2.xml"


class _Lemma:
    """Same fake as tests.acceptance.fakes.FakeLemmatizer."""

    def lemmatize(self, text: str) -> str:
        mapping = {
            "czego": "co",
            "czym": "co",
            "ziemi": "ziemia",
            "ziemię": "ziemia",
            "syna": "syn",
            "synowie": "syn",
            "synów": "syn",
            "córki": "córka",
        }
        return " ".join(mapping.get(w.lower(), w.lower()) for w in re.findall(r"\w+", text))


def refs(
    mode: str, query: str, *, ignore_case: bool = False, ignore_diacritics: bool = False
) -> list[str]:
    lem = _Lemma()
    verses = parse_bible_xml(CORPUS)
    out: list[str] = []
    for v in verses:
        spec = transform_query(
            mode, query, lem.lemmatize(query),
            ignore_case=ignore_case,
            ignore_diacritics=ignore_diacritics,
        )
        matched, _spans = verify(
            text=v.text,
            text_ascii=fold(v.text),
            text_lemma=lem.lemmatize(v.text),
            spec=spec,
            ignore_case=ignore_case,
        )
        if matched:
            _, _, abbr = get_book(v.book_number)
            out.append(f"{abbr} {v.chapter},{v.verse}")
    return out


def main() -> None:
    print("EXACT_ZIEMIA =", refs("exact", "ziemia"))
    print("EXACT_ZIEMIE_DIAC =", refs("exact", "ziemie", ignore_diacritics=True))
    print("EXACT_ZIEMIE = ", refs("exact", "ziemię"))
    print("FORMS_ZIEMIA =", refs("forms", "ziemia"))
    print("EXACT_ZIEMIA_IC =", refs("exact", "ZIEMIA", ignore_case=True))
    print("EXACT_ZIEMI =", refs("exact", "ziemi"))


if __name__ == "__main__":
    main()
