# AGENTS.md

Bible search engine (Polish, SNP 2018 translation). **Spec-driven repo: `docs/SPEC-*.md` + `docs/CHANGE-REQUESTS-TODO.md` + `docs/CHANGE-REQUESTS-DONE.md` are the only source of truth and supersede assumptions.** Read both specs (and the CR registers) before writing any code. Specs, README, and `DECISIONS.md` are in Polish; keep them that way. `docs/` is read-only for the agent (never modify) **except the four register files** `docs/BUGS-TODO.md`, `docs/BUGS-DONE.md`, `docs/CHANGE-REQUESTS-TODO.md`, `docs/CHANGE-REQUESTS-DONE.md` (sections are moved/appended there only on explicit user instruction; the agent never edits the content of a BUG/CR section, only its status line and the index tables) — keep their entries in Polish. **Two tracked objects only** (Occam's razor, user decision 2026-12-28): a BUG („implementacja ≠ specyfikacja", `docs/BUGS-TODO.md` / `docs/BUGS-DONE.md`) and a Change Request („zmiana specyfikacji / nowa funkcja", `docs/CHANGE-REQUESTS-TODO.md` / `docs/CHANGE-REQUESTS-DONE.md`); there is no third register — observations that are neither are not registered. Registers are split by status with an index table at the top of each file (hybrid, user decision 2026-12-30); a status change = update the status line in place, move the whole section between TODO/DONE and refresh both indices; IDs are globally unique and never reused. CRs are appended by the user; specs refer to them by ID. Locked implementation decisions are recorded in `DECISIONS.md` (append-only); ephemeral step plans live outside the repo. Source-of-truth hierarchy: `docs/SPEC-*.md` + `docs/CHANGE-REQUESTS-{TODO,DONE}.md` > `DECISIONS.md` > plan files.

## Register statuses

Single source of truth for the status vocabulary used in the four register
files (`docs/BUGS-{TODO,DONE}.md`, `docs/CHANGE-REQUESTS-{TODO,DONE}.md`),
whose entries stay in Polish:

| Object | Status | File | Meaning |
|--------|--------|------|---------|
| BUG | `NOWY` | `BUGS-TODO.md` | reported, not fixed |
| BUG | `NAPRAWIONY` | `BUGS-DONE.md` | fixed (allowed suffix: `przez USUNIĘCIE funkcji`, date or commit) |
| CR | `przyjęty, do wdrożenia` | `CHANGE-REQUESTS-TODO.md` | accepted, **not implemented** at the user's request |
| CR | `wdrożony` | `CHANGE-REQUESTS-DONE.md` | implemented (allowed suffix: date or commit) |
| CR | `wdrożony wstecznie` | `CHANGE-REQUESTS-DONE.md` | implemented retroactively against existing behaviour |
| CR | `COFNIĘTY` | `CHANGE-REQUESTS-DONE.md` | implemented, then reverted |

A status change = update the status line in place, move the whole section between
TODO/DONE and refresh both indices; never edit the content of a BUG/CR section.

## Status

- SPEC-LOAD implemented (base + CR-1 `text_ascii`/`bm25_ascii` + CR-2 batching/parallelism/progress): `app/load/`, CLI `python -m app.load`.
- SPEC-SEARCH implemented (v0.4): search API + GUI in `app/search/` — Bottle app (`python -m app.search`, dev server `wsgiref`), endpoints `GET /api/search`, `GET /api/chapter`, `GET /api/books`, vanilla-JS GUI in `app/search/static/` (no frameworks). Version 0.8.0.
- CR-19 implemented: semantic search (dense BGE-M3, `sens`/`oba` modes, reranker) temporarily REMOVED — lexical (`słowa`) only, no `mode` param (→ HTTP 400). Restore from git history + new CR + full rebuild.
- CR-18 implemented (`6e2b6ea`): `app/convert/`, CLI `python -m app.convert` (MyBible/MySword SQLite → Beblia XML, stdlib only).
- Tooling exists: `pyproject.toml`, `docker-compose.yml` (Qdrant), `shell.nix`. No CI.
- Implement one spec/CR at a time; W-x/Z-x/D-x IDs and CR sections are the acceptance criteria.

## Architecture (from specs; search implemented as described)

- Three components: `app.load` (CLI, builds the index), search API (Bottle + `wsgiref`, per ADR-11 — NOT Litestar; two read endpoints `search` and `chapter` — D-S-1, plus `books` feeding the GUI filter), and a vanilla-JS GUI (no frameworks; template: `docs/szablon-gui-wyszukiwarki-html.html`, D-S-6). The index is read-only for search (Z-S-1).
- Storage: single Qdrant collection `bible_snp`. Each point = one verse with two sparse vectors (`bm25_raw`, `bm25_lemma`, IDF weights; `bm25_ascii` and `dense` removed — CR-21/CR-19) plus payload fields (SPEC-LOAD D-1 + CR-21/23): `text`, `text_lemma`, `text_ascii`, provenance hashes.
- Payload full-text indexes (CR-21/23): on three text fields (`text`, `text_ascii`, `text_lemma`) with `lowercase: true`; `text_ascii` additionally `ascii_folding: true` + `scoring: true` (BM25 ranking via `TextQuery` — Option B, user decision 2026-12-28). `text_lemma_ascii` removed with CR-23.
- Models: spaCy `pl_core_news_lg` (lemmatization, both sides), fastembed `Qdrant/bm25` (sparse, both sides; Z-S-4). The dense model, reranker and `bm25_ascii` were removed with CR-19/CR-21 (restore from git history). Stack: Python 3.12, `qdrant-client`, `bottle`, Docker Compose; Qdrant image pinned in `docker-compose.yml`.
- Search behavior (CR-23, superseding CR-21's 4-mode matrix; `match` REQUIRED in API, no default; unknown/missing (incl. legacy `exact_ascii`/`forms_ascii`/`words`) → HTTP 400): `exact` (literal word-bounded substring on `text`), `forms` (adjacent lemma sequence on `text_lemma`, case-insensitive always). Options, exclusive to `exact`: `ignore_case=true` (case off), `ignore_diacritics=true` (match on `text_ascii`, fold both sides — replaces the removed `exact_ascii` mode). Two-step mechanism: recall filter (`match_text`, one MatchText per query word, AND, lowercased) is a SUPERSET; backend verification (verify.py) decides the final hit set — complete by definition. Ranking: ONE query per request (ADR-14) — RRF over `bm25_raw`+`bm25_lemma` for `exact` (without ignore_diacritics) and `forms`, `TextQuery` on `text_ascii` for `exact`+`ignore_diacritics` (sparse query vectors have zero overlap with folded text). Counts/pages come from the verified list; `counts_capped: true` at depth 10 000 (CR-17). Reference recognition (W-S-2) and wordless queries (CR-13) unchanged. No badges; underlines: full (exact) / dashed (forms, CR-12); the CR-1 ASCII asymmetry is REMOVED (no fallback, no threshold, no dotted underlines).
- Counting/pagination (ADR-14, CR-17): ONE fused query per request (depth 10 000) is the single source for the page slice, verse counter, fragment counter and `cd.` cut point. Qdrant RRF ordering is NOT prefix-stable across limits, so limit/offset pagination against separate queries duplicates/skips hits; do not reintroduce it. When `total_verses >= FRAGMENT_COUNT_DEPTH`, `shape_page` emits `counts_capped: true` and the GUI appends `+` to counters/pager (lower bound, real numbers still used for paging).
- Book metadata (66 books: number → Polish name → abbreviation → chapter count) is hardcoded in `app/load/books.py` (SPEC-LOAD D-4, ADR-12).
- Corpus: `data/Polish2018Bible.xml` (Beblia SNP 2018); gitignored. Sample subsets exist there for quick runs: `Polish2018Bible-ch1-2.xml` (3.1k verses), `Polish2018Bible-book1-2-ch1-2.xml` (103 verses). XML hierarchy: `bible > testament > book > chapter > verse`. Note: source has an empty `<chapter number="4">` in Ml (data quirk, harmless).

## Non-negotiable invariants (Z-x rules)

- Determinism: same index + same query = same results. All-or-nothing load runs.
- Provenance on every point: `doc_hash` (SHA-256 of the XML file) and `verse_hash` (SHA-256 of reference + text).
- `python -m app.load --source-file=data/Polish2018Bible.xml [--force]`: unchanged `doc_hash` without `--force` → skip entirely (no model calls, no DB changes); `--force` → full rebuild. Exit code 0/1 only.
- Empty search results (`status: "no_matches"`) are a valid state, not an error. Run log goes to `logs/load-<timestamp>.jsonl` (JSON Lines, UTC timestamps).

## Development rules

- KISS/DRY/YAGNI; prefer short, readable code (easy for agents to follow).
- Code is self-documenting; add comments only when needed (for a human or an agent).
- Code is in English (identifiers, comments, console/log/error messages). When a spec mandates an exact user-visible string/token, keep that string as specified.
- Workflow: tests/implementation (order flexible) -> run static analysis + tests -> dialectical code review -> refactor -> run static analysis + tests.
- Dialectical code review: for each key implementation decision (thesis), state at least one antithesis; conclude with a synthesis (the decision/action to take), then refactor accordingly.
- Static code analysis is required in the development cycle.
- Neutral vocabulary (CR-35): tests, fixtures, and all Markdown docs
  (EXCEPT `README.md`) must not use words strongly tied to the Bible or
  faith (e.g. Bóg, Jezus, Mojżesz, Baranek Boży, łaska, grzech, pokuta,
  miłość, modlitwa, kościół, anioł, Ewangelia). The judgment is semantic
  (made when working on the task), not a fixed list. Exception: the
  biblical STRUCTURE as the product's data model — book numbers/names/
  abbreviations (Rdz, Ap), testaments, verse addresses (Rdz 1,1),
  collection names. `data/` corpora are the product's real content and
  stay as-is; `README.md` is exempt by user decision; historical
  measurements and bug reports that quote corpus content as their
  subject matter stay untouched.
- Full-corpus uploads are done ONLY by the human, or by the agent on an
  explicit, unambiguous instruction to load a FULL corpus. During development
  ALWAYS use the small corpora (`data/*-book1-2-ch1-2.xml`,
  `tests/fixtures/bible_small.xml`): a full load takes tens of minutes and
  REPLACES the target collection (all-or-nothing rebuild), so an accidental
  full or small-file run against the wrong collection destroys its data
  (this happened: `bible_snp` was clobbered to 103 verses by an unguarded
  small-file run on 2026-12-28/29). Loading a subset into a collection is
  still a rebuild of that collection — pick the target deliberately
  (`--bible=<id>` is mandatory since CR-26).
- No new dependencies/libraries without explicit permission. When asking to add a dependency, include its license. Allowed: MIT, Apache-2.0, MPL, GPL/LGPL/AGPL (and GPL derivatives).
- Git: Conventional Commits + SemVer; never commit or push without explicit permission.
- Change Requests (CRs) live in `docs/CHANGE-REQUESTS-TODO.md` (pending) and `docs/CHANGE-REQUESTS-DONE.md` (implemented/reverted), one section per CR, appended by the user. Plan and implement each CR as separate work from the base spec: its own plan (separate plan file, S0-style approvals incl. dependency licenses), its own full cycle (tests/implementation -> static analysis + tests -> dialectical review -> refactor -> static analysis + tests), and its own commits referencing the CR ID (e.g. `feat(cr-1): ...`). Never mix CR work into base-spec steps, tests, or commits.

## GUI (vanilla JS) rules

Lessons from BUG-1 (chapter-reload crash); apply to every change in
`app/search/static/`:

- Render functions must not reference DOM nodes INSIDE containers they
  wipe: persistent chrome (hints, titles, toolbars) lives outside
  re-rendered containers; only regenerated content lives inside them.
- Every `$(id)` access in a render/update path is either guaranteed
  static (outside re-rendered containers) or null-guarded.
- No silent failures: every fetch path ends in a handler that shows an
  error state (`fetchJson` never rejects); network data is guarded
  (`Number(...)`, missing fields) before use.
- Before finishing GUI work: run the e2e behavior suite (see Testing) and
  the manual checklist; register found bugs in `docs/BUGS-TODO.md`.

## Testing

- pytest. Unit + acceptance tests required. Spec golden cases / W-x and W-S-x IDs are the acceptance criteria; name tests after them.
- SEARCH acceptance base (named in the spec as "Baza testowa"): `data/Polish2018Bible-book1-2-ch1-2.xml` (Rdz 1-2, Wj 1-2; 103 verses, gitignored).
- Layout: `tests/unit/`, `tests/acceptance/` (mark `@pytest.mark.acceptance`).
- Unit: Qdrant and all ML models mocked (SPEC-SEARCH D-7).
- Acceptance (required gate): real entrypoints (`python -m app.load` CLI / search HTTP API served by a real `wsgiref` server, exercised with stdlib `urllib`) over a small deterministic fixture corpus (not the full uncommitted XML); real Qdrant (docker-compose), mocked/deterministic ML models (shared fakes in `tests/acceptance/fakes.py`). Assert spec outcomes (exit codes, payload/provenance, skip/rebuild/logs, status/scores/sources, determinism, pagination consistency, per-stage timings).
- Optional `@pytest.mark.real_e2e` (skip unless available): real Qdrant + real models, may use full `data/Polish2018Bible.xml`.
- GUI changes additionally require the e2e behavior suite (`tests/e2e/`, black-box, CR-33 conventions: one test = one rule, happy-path/alternative-path files, no access to app internals) and the manual checklist (`tests/manual/gui-checklist.md`) — see GUI rules above. The suite needs a one-time `npm install` (dev-only `jsdom`, MIT) and node; the pytest wrapper (`tests/unit/test_e2e_suite.py`) runs it when both are present and skips otherwise. The legacy `tests/ui/` suite was removed after the CR-33 migration (its coverage lives in `tests/e2e/migration-matrix.md`).
- All static analysis checks and tests must pass before work is considered done (run after implementation and after refactor).

## Environment gotchas

- No system `python` on this machine. Unit tests: `nix-shell -p python312 python312Packages.pytest nodejs --run "PYTHONPATH=. pytest -q tests/unit"` (nodejs is needed by the JS syntax/DOM checks; they skip when it is absent). nixpkgs `qdrant-client` build is broken, so acceptance/full suite needs a venv (`pip install qdrant-client fastembed pytest`) + Qdrant up (`docker compose up -d`) + `PYTHONPATH=. pytest -q -m acceptance`. The fastembed-registration test skips when fastembed is absent.
- fastembed 0.10 ships `Qdrant/bm25` (sparse) out of the catalog. (Until CR-19 we also registered `BAAI/bge-m3` via `TextEmbedding.add_custom_model` with `additional_files=["onnx/model.onnx_data"]`; that code is gone with the dense path — see git history if it returns.)
- spaCy model must be installed separately: `python -m spacy download pl_core_news_lg`.
- Full-corpus load on CPU takes minutes (sparse BM25 only since CR-19; the removed dense BGE-M3 used to cost ~1s/verse); use the sample XMLs in `data/` for quick end-to-end runs.
- Qdrant HTTP JSON escapes non-ASCII (`\u0142` = `ł`) — normal, not corruption; decode with `ensure_ascii=False`.
