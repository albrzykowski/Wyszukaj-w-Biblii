"""UC-S-1 acceptance tests (SPEC-SEARCH) over the spec test corpus.

Real entrypoints: `python -m app.load` CLI + a real wsgiref HTTP server
(`python -m app.search` composition via create_app) + real Qdrant.
ML models are deterministic fakes (tests/acceptance/fakes.py); the corpus
is `data/Polish2018Bible-book1-2-ch1-2.xml` (the spec's "Baza testowa").
"""

import json
import threading
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any
from wsgiref.simple_server import make_server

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
    ReadGuardClient,
    RecordingReranker,
)

pytestmark = pytest.mark.acceptance

QDRANT_URL = "http://localhost:6333"
CORPUS = Path(__file__).resolve().parents[2] / "data" / "Polish2018Bible-book1-2-ch1-2.xml"
# Fixture-sized page (plan S8): makes multi-page pagination cheap and deterministic.
PER_PAGE = 7


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    if not CORPUS.exists():
        pytest.skip(f"missing spec test corpus: {CORPUS}")

    client = QdrantClient(url=QDRANT_URL)
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    logs_dir = tmp_path_factory.mktemp("logs")
    assert (
        main(
            ["--source-file", str(CORPUS)],
            qdrant_url=QDRANT_URL,
            lemmatizer=FakeLemmatizer(),
            embedder=FakeEmbedder(),
            collection=COLLECTION,
            logs_dir=logs_dir,
        )
        == 0
    )

    guard = ReadGuardClient(client)
    reranker = RecordingReranker()
    # Fixture-sized config override (plan S8, criterion 7).
    config = SearchConfig(results_per_page=PER_PAGE)
    service = SearchService(
        repo=SearchRepository(guard, collection=COLLECTION),
        embedder=FakeQueryEmbedder(),
        reranker=reranker,
        config=config,
    )
    app = create_app(service=service, config=config, static_dir=tmp_path_factory.mktemp("static"))

    httpd = make_server("127.0.0.1", 0, app)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield {
        "base": f"http://127.0.0.1:{httpd.server_port}",
        "guard": guard,
        "reranker": reranker,
        "service": service,
    }
    httpd.shutdown()
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)


def _get(base: str, path: str, **params: str | int) -> dict[str, Any]:
    url = base + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=10) as response:
        assert response.status == 200
        return json.loads(response.read().decode("utf-8"))


def _references(result: dict[str, Any]) -> list[str]:
    return [verse["reference"] for item in result["items"] for verse in item["verses"]]


def test_uc1_step2_results_grouped_with_badges_and_rerank(server) -> None:
    base, reranker = server["base"], server["reranker"]
    calls_before = len(reranker.calls)

    # "niebo" with the deterministic fakes: exact "niebo" hits are
    # lexical+dense ("oba"), inflections (nieba/niebem/...) are dense-only
    # ("sens") - two badge kinds in one list. (The spec's literal "światłość"
    # example needs real BGE-M3 semantics; covered by optional real_e2e.)
    result = _get(base, "/api/search", q="niebo", mode="oba")

    assert result["status"] == "ok"
    assert result["type"] == "results"
    # Grouped into fragments, in rank order.
    assert len(result["items"]) >= 1
    assert all(item["label"] for item in result["items"])
    # At least two badge kinds across the page (W-S-8 / UC-S-1 step 3).
    badges = {verse["badge"] for item in result["items"] for verse in item["verses"]}
    assert len(badges) >= 2
    assert badges <= {"oba", "sens", "słowa"}
    # W-S-6: rerank ran for the first page in "oba" mode.
    assert len(reranker.calls) == calls_before + 1
    assert server["service"].last_timings["total"] < 2.0


def test_uc1_step2_reference_opens_chapter_with_highlight(server) -> None:
    result = _get(server["base"], "/api/search", q="Rdz 1,3")

    assert result["status"] == "ok"
    assert result["type"] == "chapter_view"
    assert result["highlight"] == 3
    assert result["notice"] is None
    assert result["chapter"]["book_abbr"] == "Rdz"
    assert result["chapter"]["chapter"] == 1
    assert len(result["chapter"]["verses"]) == 31
    assert result["chapter"]["verses"][2] == {
        "verse": 3,
        "text": "Wtedy Bóg powiedział: Niech się stanie światło! I stało się światło.",
    }


def test_uc1_step3_chapter_fetch_stable_and_same_format_as_chapter_view(server) -> None:
    first = _get(server["base"], "/api/chapter", book=1, chapter=1)
    second = _get(server["base"], "/api/chapter", book=1, chapter=1)
    assert first == second  # deterministic (Z-S-4/Z-S-1)

    view = _get(server["base"], "/api/search", q="Rdz 1,3")
    assert view["chapter"] == first["chapter"]  # same embedded format (D-S-1)


def test_uc1_step4_testament_filter_narrows_results(server) -> None:
    unfiltered = _get(server["base"], "/api/search", q="faraon", mode="słowa")
    assert unfiltered["status"] == "ok"
    assert unfiltered["counts"]["verses"] > 0
    assert all(item["book_number"] == 2 for item in unfiltered["items"])  # Wj only

    new_testament = _get(
        server["base"], "/api/search", q="faraon", mode="słowa", testament="Nowy Testament"
    )
    assert new_testament["status"] == "no_matches"  # fixture has no NT verse with "faraon"

    old_testament = _get(
        server["base"], "/api/search", q="faraon", mode="słowa", testament="Stary Testament"
    )
    assert old_testament["counts"] == unfiltered["counts"]


def test_uc1_step5_ascii_query_matches_diacritics_with_dotted_underline(server) -> None:
    diacritic = _get(server["base"], "/api/search", q="światło", mode="oba")
    ascii_query = _get(server["base"], "/api/search", q="swiatlo", mode="oba")

    assert diacritic["status"] == "ok"
    assert ascii_query["status"] == "ok"
    # W-S-3: the ASCII query finds the same verses (asymmetry: superset allowed).
    assert set(_references(ascii_query)) >= set(_references(diacritic))
    assert _references(diacritic)  # sanity: the diacritic query found something

    # The verse matched only after ASCII folding carries a dotted underline.
    dotted = [
        (verse["reference"], u["style"], verse["text"][u["start"] : u["start"] + u["length"]])
        for item in ascii_query["items"]
        for verse in item["verses"]
        for u in verse["underlines"]
    ]
    assert any(style == "dotted" and text == "światło" for _, style, text in dotted)


def test_cr12_lemma_matches_get_dashed_underlines(server) -> None:
    first = _get(server["base"], "/api/search", q="co", mode="słowa")
    assert first["status"] == "ok"
    dashed: set[tuple[str, str]] = set()
    for page in range(1, first["paging"]["total_pages"] + 1):
        data = (
            first
            if page == 1
            else _get(server["base"], "/api/search", q="co", mode="słowa", page=page)
        )
        for item in data["items"]:
            for verse in item["verses"]:
                for u in verse["underlines"]:
                    if u["style"] == "dashed":
                        word = verse["text"][u["start"] : u["start"] + u["length"]]
                        dashed.add((verse["reference"], word))
    assert ("Rdz 2,3", "czego") in dashed
    assert ("Wj 2,12", "czym") in dashed


def test_uc1_step6_first_page_within_time_budget(server) -> None:
    _get(server["base"], "/api/search", q="niebo", mode="oba")

    timings = server["service"].last_timings
    # D-S-7: per-stage timings are recorded; the 2 s budget is absolute.
    assert set(timings) == {"normalize", "embed", "query", "rerank", "shape", "total"}
    assert timings["total"] < 2.0
    # Informational: the 500 ms target (models here are fakes; real-model
    # timing belongs to real_e2e runs).
    print(f"\nper-stage timings (s): {timings} (target 0.5, budget 2.0)")


def test_uc1_step7_pagination_no_gaps_or_duplicates(server) -> None:
    # "Bóg" matches ~39 verses in the fixture: several pages at PER_PAGE=7.
    first = _get(server["base"], "/api/search", q="Bóg", mode="słowa", page=1)
    assert first["status"] == "ok"
    total_pages = first["paging"]["total_pages"]
    total_verses = first["counts"]["verses"]
    assert total_pages >= 2  # fixture-sized page: the corpus spans pages

    collected = _references(first)
    seen_pages = [first["paging"]["page"]]
    for page in range(2, total_pages + 1):
        result = _get(server["base"], "/api/search", q="Bóg", mode="słowa", page=page)
        assert result["status"] == "ok"
        assert result["paging"]["page"] == page
        assert result["counts"] == first["counts"]  # stable counter (W-S-13)
        collected.extend(_references(result))
        seen_pages.append(result["paging"]["page"])

    assert len(collected) == len(set(collected))  # no duplicates
    assert len(collected) == total_verses  # no gaps: full coverage
    assert seen_pages == list(range(1, total_pages + 1))

    # A page past the end is "no matches", not an error (W-S-11).
    beyond = _get(server["base"], "/api/search", q="Bóg", mode="słowa", page=total_pages + 1)
    assert beyond["status"] == "no_matches"


def test_uc1_step8_reference_edge_cases(server) -> None:
    # Chapter beyond the book's chapter count (W-S-2 step 5).
    invalid = _get(server["base"], "/api/search", q="Rdz 200,1")
    assert invalid["status"] == "invalid_ref"
    assert invalid["message"]
    assert invalid["suggestions"]

    # Verse beyond the chapter's verse count: chapter opens, no highlight.
    out_of_range = _get(server["base"], "/api/search", q="Rdz 1,999")
    assert out_of_range["status"] == "ok"
    assert out_of_range["type"] == "chapter_view"
    assert out_of_range["highlight"] is None
    assert out_of_range["notice"] == "w tym rozdziale nie ma takiego wersetu"

    # Unknown book abbreviation falls through to text search (W-S-2 step 4).
    fallthrough = _get(server["base"], "/api/search", q="Abc 4,12")
    assert fallthrough["status"] in {"ok", "no_matches"}
    assert fallthrough.get("type") != "chapter_view"


def test_uc1_zs1_only_read_operations_against_qdrant(server) -> None:
    guard = server["guard"]
    guard.calls.clear()

    _get(server["base"], "/api/search", q="niebo", mode="oba")
    _get(server["base"], "/api/search", q="Rdz 1,3")
    _get(server["base"], "/api/chapter", book=1, chapter=1)

    # Z-S-1: only Qdrant read operations (search/query, count, retrieve/scroll).
    assert set(guard.calls) <= {"query_points", "count", "scroll"}
    assert "query_points" in guard.calls


def test_uc1_rerank_never_in_slowa_mode(server) -> None:
    reranker = server["reranker"]
    calls_before = len(reranker.calls)

    result = _get(server["base"], "/api/search", q="faraon", mode="słowa")

    assert result["status"] == "ok"
    assert len(reranker.calls) == calls_before  # W-S-6: no rerank in "słowa"
