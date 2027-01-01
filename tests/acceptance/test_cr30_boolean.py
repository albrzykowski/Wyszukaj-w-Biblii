"""CR-30 acceptance: boolean operators (AND/OR/NOT, quotes) over real Qdrant.

Real entrypoints (CLI + Bottle app) + real Qdrant; deterministic fakes.
Expected sets are COMPUTED from the fixture corpus (fetched via
/api/chapter), not hardcoded: the test derives the verse universe of the
spec corpus (Rdz 1-2, Wj 1-2) and evaluates the boolean semantics with
plain Python, then compares with the API result sets.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import pytest

qdrant_client = pytest.importorskip("qdrant_client")

from qdrant_client import QdrantClient  # noqa: E402

from app.load.cli import main  # noqa: E402
from app.search.api import create_app  # noqa: E402
from app.search.config import SearchConfig  # noqa: E402
from app.search.repository import SearchRepository  # noqa: E402
from app.search.service import SearchService  # noqa: E402
from tests.acceptance.conftest import TEST_COLLECTION as COLLECTION  # noqa: E402
from tests.acceptance.fakes import (  # noqa: E402
    FakeEmbedder,
    FakeLemmatizer,
    FakeQueryEmbedder,
)

pytestmark = pytest.mark.acceptance

QDRANT_URL = "http://localhost:6333"
CORPUS = Path(__file__).resolve().parents[2] / "data" / "Polish2018Bible-book1-2-ch1-2.xml"


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    if not CORPUS.exists():
        pytest.skip(f"missing spec test corpus: {CORPUS}")

    client = QdrantClient(url=QDRANT_URL)
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    assert (
        main(
            ["--source-file", str(CORPUS), "--bible", "snp"],
            qdrant_url=QDRANT_URL,
            lemmatizer=FakeLemmatizer(),
            embedder=FakeEmbedder(),
            collection=COLLECTION,
            logs_dir=tmp_path_factory.mktemp("logs"),
        )
        == 0
    )
    config = SearchConfig()
    service = SearchService(
        repo=SearchRepository(client, collection=COLLECTION),
        embedder=FakeQueryEmbedder(),
        config=config,
        collections={"snp": COLLECTION},
    )
    from wsgiref.simple_server import make_server

    httpd = make_server("127.0.0.1", 0, create_app(service=service, config=config))
    import threading

    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield {"base": f"http://127.0.0.1:{httpd.server_port}"}
    httpd.shutdown()
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)


def _get(base: str, path: str, **params: str | int | None) -> dict[str, Any]:
    # The GUI always sends `bible` (CR-26); tests pass bible=None to omit it.
    if path in ("/api/search", "/api/chapter") and "bible" not in params:
        params["bible"] = "snp"
    url = base + path
    params = {k: v for k, v in params.items() if v is not None}
    if params:
        url += "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=10) as response:
        assert response.status == 200
        return json.loads(response.read().decode("utf-8"))


def _all_refs(base: str, query: str, match: str = "exact") -> set[str]:
    """All references of a query across pages (the verified set is complete)."""
    refs: set[str] = set()
    page = 1
    while True:
        result = _get(base, "/api/search", q=query, match=match, page=page)
        if result["status"] != "ok":
            break
        refs |= {
            v["reference"] for item in result["items"] for v in item["verses"]
        }
        if page >= result["paging"]["total_pages"]:
            break
        page += 1
    return refs


def _corpus(base: str) -> dict[str, str]:
    """reference -> verse text for the whole fixture corpus."""
    verses: dict[str, str] = {}
    for book, abbr, chapters in ((1, "Rdz", (1, 2)), (2, "Wj", (1, 2))):
        for chapter in chapters:
            data = _get(base, "/api/chapter", book=book, chapter=chapter)
            for verse in data["chapter"]["verses"]:
                verses[f"{abbr} {chapter},{verse['verse']}"] = verse["text"]
    return verses


def _has_word(text: str, word: str) -> bool:
    return re.search(rf"\b{re.escape(word)}\b", text) is not None


def _has_word_ci(text: str, word: str) -> bool:
    # forms matching ignores case (CR-23), so expectations do too
    return re.search(rf"\b{re.escape(word)}\b", text, re.IGNORECASE) is not None


def _expected(
    corpus: dict[str, str], predicate: Any
) -> set[str]:
    return {ref for ref, text in corpus.items() if predicate(text)}


def test_cr30_and_requires_both_words(server) -> None:
    # Given
    corpus = _corpus(server["base"])
    expected = _expected(
        corpus, lambda t: _has_word(t, "ziemi") and _has_word(t, "drzewa")
    )

    # When
    result = _get(server["base"], "/api/search", q="ziemi AND drzewa", match="exact")

    # Then
    assert result["status"] == "ok"
    assert _all_refs(server["base"], "ziemi AND drzewa") == expected
    assert result["counts"]["verses"] == len(expected)
    # every hit underlines BOTH words (positive leaves)
    marks = [
        verse["text"][u["start"] : u["start"] + u["length"]]
        for item in result["items"]
        for verse in item["verses"]
        for u in verse["underlines"]
    ]
    assert marks
    assert set(marks) <= {"ziemi", "drzewa"}


def test_cr30_and_not_excludes(server) -> None:
    # Given
    corpus = _corpus(server["base"])
    expected = _expected(
        corpus, lambda t: _has_word(t, "ziemi") and not _has_word(t, "drzewa")
    )

    # When
    refs = _all_refs(server["base"], "ziemi AND NOT drzewa")

    # Then
    assert refs == expected
    assert refs  # the subtraction is non-trivial in this corpus

    # a real subtraction: every "drzewa" verse that mentions "ziemi" drops out
    # When
    drzewa = _all_refs(server["base"], "drzewa")
    ziemi = _all_refs(server["base"], "ziemi")
    # Then
    assert drzewa & ziemi  # overlap exists in the fixture
    assert _all_refs(server["base"], "drzewa AND NOT ziemi") == drzewa - ziemi


def test_cr30_or_is_inclusive_and_not_is_classical(server) -> None:
    # Given
    corpus = _corpus(server["base"])
    # p OR NOT q: rejection ONLY when (not p) and q
    expected = _expected(
        corpus, lambda t: _has_word(t, "ziemi") or not _has_word(t, "drzewa")
    )

    # When
    refs = _all_refs(server["base"], "ziemi OR NOT drzewa")

    # Then
    assert refs == expected
    excluded = _expected(
        corpus, lambda t: not _has_word(t, "ziemi") and _has_word(t, "drzewa")
    )
    assert excluded
    assert not (excluded & refs)


def test_cr30_precedence_and_over_or(server) -> None:
    # Given
    corpus = _corpus(server["base"])
    # a AND b OR c == (a AND b) OR c
    expected = _expected(
        corpus,
        lambda t: (
            (_has_word(t, "ziemi") and _has_word(t, "drzewa")) or _has_word(t, "syna")
        ),
    )

    # When
    refs = _all_refs(server["base"], "ziemi AND drzewa OR syna")

    # Then
    assert refs == expected


def test_cr30_quotes_are_literal_and_otherwise_neutral(server) -> None:
    # "ziemia" ≡ ziemia (quotes neutral outside operators)
    # When / Then
    plain = _all_refs(server["base"], "ziemia")
    assert _all_refs(server["base"], '"ziemia"') == plain
    # "AND" searches the word AND; it does not occur in the corpus, so the
    # query degenerates to the other branch
    # When / Then
    assert _all_refs(server["base"], '"AND" OR drzewa') == _all_refs(
        server["base"], "drzewa"
    )


def test_cr30_lowercase_operators_are_plain_words(server) -> None:
    # "ziemia and woda" is a PHRASE (adjacent); "and" never occurs -> empty.
    # When
    result = _get(server["base"], "/api/search", q="ziemia and woda", match="exact")
    # Then
    assert result["status"] == "no_matches"


def test_cr30_syntax_errors_are_http_400(server) -> None:
    # Given / When / Then
    for bad in ("NOT ziemia", "ziemia NOT drzewa", '"On', "ziemia AND"):
        url = server["base"] + "/api/search?" + urllib.parse.urlencode(
            {"q": bad, "match": "exact", "bible": "snp"}
        )
        with pytest.raises(urllib.error.HTTPError) as excinfo:
            urllib.request.urlopen(url, timeout=10)
        assert excinfo.value.code == 400, bad
        body = json.loads(excinfo.value.read().decode("utf-8"))
        assert body["status"] == "bad_request"


def test_cr30_negation_alone_yields_no_matches(server) -> None:
    # ziemia AND NOT ziemia is a contradiction -> no_matches (W-S-4), not an error.
    # When
    result = _get(server["base"], "/api/search", q="ziemia AND NOT ziemia", match="exact")
    # Then
    assert result["status"] == "no_matches"


def test_cr30_forms_mode_boolean(server) -> None:
    # Given
    corpus = _corpus(server["base"])
    # the fake lemmatizer maps syna/synowie/synów->syn and córki->córka, so
    # lemma presence covers the inflected surface forms
    def _has_any(t: str, *words: str) -> bool:
        return any(_has_word_ci(t, w) for w in words)

    expected = _expected(
        corpus,
        lambda t: _has_any(t, "syn", "syna", "synowie", "synów")
        and _has_any(t, "córka", "córki"),
    )

    # When
    refs = _all_refs(server["base"], "syn AND córka", match="forms")

    # Then
    assert refs == expected
    assert refs


def test_cr30_determinism_and_counter_consistency(server) -> None:
    # When
    first = _get(server["base"], "/api/search", q="ziemi AND NOT drzewa", match="exact")
    second = _get(server["base"], "/api/search", q="ziemi AND NOT drzewa", match="exact")
    # Then
    assert first == second  # determinism (Z-S-4)

    # counter == full verified set across pages (ADR-14/D-S-9)
    # When
    refs = _all_refs(server["base"], "ziemi AND NOT drzewa")
    # Then
    assert first["counts"]["verses"] == len(refs)
