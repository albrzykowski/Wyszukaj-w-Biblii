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

from app.load.ascii_fold import fold  # noqa: E402
from app.load.books import get_book  # noqa: E402
from app.load.xml_parser import parse_bible_xml  # noqa: E402
from app.search.match_mode import transform_query  # noqa: E402
from app.search.verify import verify  # noqa: E402

CORPUS = Path(__file__).resolve().parents[2] / "data" / "Polish2018Bible-book1-2-ch1-2.xml"


class _Lemma:
    """Same fake as tests.acceptance.fakes.FakeLemmatizer."""

    _MAP = {"czego": "co", "czym": "co", "światła": "światło", "światłem": "światło"}

    def lemmatize(self, text: str) -> str:
        return " ".join(self._MAP.get(w.lower(), w.lower()) for w in re.findall(r"\w+", text))


def refs(mode: str, query: str, *, ignore_case: bool = False) -> list[str]:
    lem = _Lemma()
    lemma_query = lem.lemmatize(query)
    verses = parse_bible_xml(CORPUS)
    out: list[str] = []
    for v in verses:
        spec = transform_query(mode, query, lemma_query)
        spans = verify(
            text=v.text,
            text_ascii=fold(v.text),
            text_lemma=lem.lemmatize(v.text),
            text_lemma_ascii=fold(lem.lemmatize(v.text)),
            spec=spec,
            ignore_case=ignore_case,
        )
        if spans:
            _, _, abbr = get_book(v.book_number)
            out.append(f"{abbr} {v.chapter},{v.verse}")
    return out


def main() -> None:
    print("EXACT_SWIATLO =", refs("exact", "światło"))
    print("EXACT_SWIATLOSC =", refs("exact", "światłość"))
    print("EXACT_ASCII_SWIATLO =", refs("exact_ascii", "swiatlo"))
    print("FORMS_SWIATLO =", refs("forms", "światło"))
    print("FORMS_ASCII_SWIATLO =", refs("forms_ascii", "swiatlo"))
    print("EXACT_NA_POCZATKU =", refs("exact", "Na początku"))
    print("EXACT_NA_POCZATKU_IC =", refs("exact", "NA POCZĄTKU", ignore_case=True))
    print("EXACT_BARANEK_BOZY =", refs("exact", "Baranek Boży"))


if __name__ == "__main__":
    main()
