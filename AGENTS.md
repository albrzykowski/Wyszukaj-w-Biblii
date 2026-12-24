# AGENTS.md

Bible search engine (Polish, SNP 2018 translation). **Spec-driven repo: `docs/SPEC-*.md` are the only source of truth and supersede assumptions.** Read both specs before writing any code. Specs, README, and `DECISIONS.md` are in Polish; keep them that way. `docs/` is read-only for the agent (never modify); Change Requests (CRs) are appended as new sections at the end of a spec file by the user. Locked implementation decisions are recorded in `DECISIONS.md` (append-only); ephemeral step plans live outside the repo. Source-of-truth hierarchy: `docs/SPEC-*.md` > `DECISIONS.md` > plan files.

## Status

- SPEC-LOAD implemented (base + CR-1 `text_ascii`/`bm25_ascii` + CR-2 batching/parallelism/progress): `app/load/`, CLI `python -m app.load`.
- SPEC-SEARCH rewritten by user (v0.2): hybrid search + **GUI** (vanilla JS); ID scheme differs from LOAD: `W-S-x`/`Z-S-x`/`D-S-x`. Not implemented yet.
- SPEC-SEARCH contains inline `/* ... */` comments — user's working notes/open questions (some marked "do usunięcia"); do not treat them as settled requirements, ask before implementing on their basis.
- Tooling exists: `pyproject.toml` (v0.6.0), `docker-compose.yml` (Qdrant), `shell.nix`. No CI.
- Implement one spec/CR at a time; W-x/Z-x/D-x IDs and CR sections are the acceptance criteria.

## Architecture (from specs, verify when code lands)

- Three components: `app.load` (CLI, builds the index), search API (Litestar; two endpoints: `search` and `chapter` — D-S-1), and a vanilla-JS GUI (no frameworks; template: `docs/szablon-gui-wyszukiwarki-html.html`, D-S-6). The index is read-only for search.
- Storage: single Qdrant collection `bible_snp`. Each point = one verse with four vectors: `dense` (BGE-M3, 1024-dim, cosine, HNSW), `bm25_raw`, `bm25_lemma`, `bm25_ascii` (sparse, IDF weights), plus payload fields listed in SPEC-LOAD D-1 (incl. `text_ascii` from CR-1).
- Models: `BAAI/bge-m3` (dense, must match load-side model/version — Z-S-4), spaCy `pl_core_news_lg` (lemmatization, both sides), BGE cross-encoder reranker (top 50; only in `sens`/`oba` modes — never in `slowa` mode, W-S-6). Stack: Python 3.12, `qdrant-client`, Docker Compose.
- Search behavior (SPEC-SEARCH): default mode `oba` (Z-S-6); RRF fusion computed by Qdrant (D-S-2); ASCII asymmetry from CR-1 — exact hits first, `bm25_ascii` fallback only when hits < `ASCII_FALLBACK_THRESHOLD` = 10 (W-S-3/W-S-5, D-S-7); reference recognition is deterministic, backend-side (frontend must NOT copy the book table, W-S-2/DRY); results grouped into chapter fragments with mode badges + underlines (W-S-7/W-S-8).
- Book metadata (66 books: number → Polish name → abbreviation) is hardcoded in `app/load/books.py` (SPEC-LOAD D-4).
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
- No new dependencies/libraries without explicit permission. When asking to add a dependency, include its license. Allowed: MIT, Apache-2.0, MPL, GPL/LGPL/AGPL (and GPL derivatives).
- Git: Conventional Commits + SemVer; never commit or push without explicit permission.
- Change Requests (CRs) appear as an extra section at the end of the main spec file. Plan and implement each CR as separate work from the base spec: its own plan (separate plan file, S0-style approvals incl. dependency licenses), its own full cycle (tests/implementation -> static analysis + tests -> dialectical review -> refactor -> static analysis + tests), and its own commits referencing the CR ID (e.g. `feat(cr-1): ...`). Never mix CR work into base-spec steps, tests, or commits.

## Testing

- pytest. Unit + acceptance tests required. Spec golden cases / W-x and W-S-x IDs are the acceptance criteria; name tests after them.
- SEARCH acceptance base (named in the spec as "Baza testowa"): `data/Polish2018Bible-book1-2-ch1-2.xml` (Rdz 1-2, Wj 1-2; 103 verses, gitignored).
- Layout: `tests/unit/`, `tests/acceptance/` (mark `@pytest.mark.acceptance`).
- Unit: Qdrant and all ML models mocked (SPEC-SEARCH D-7).
- Acceptance (required gate): real entrypoints (`python -m app.load` CLI / Litestar `POST /search`) over a small deterministic fixture corpus (not the full uncommitted XML); real Qdrant (docker-compose), mocked/deterministic ML models. Assert spec outcomes (exit codes, payload/provenance, skip/rebuild/logs, status/scores/sources, determinism).
- Optional `@pytest.mark.real_e2e` (skip unless available): real Qdrant + real models, may use full `data/Polish2018Bible.xml`.
- All static analysis checks and tests must pass before work is considered done (run after implementation and after refactor).

## Environment gotchas

- No system `python` on this machine. Unit tests: `nix-shell -p python312 python312Packages.pytest --run "PYTHONPATH=. pytest -q tests/unit"`. nixpkgs `qdrant-client` build is broken, so acceptance/full suite needs a venv (`pip install qdrant-client fastembed pytest`) + Qdrant up (`docker compose up -d`) + `PYTHONPATH=. pytest -q -m acceptance`. The fastembed-registration test skips when fastembed is absent.
- fastembed 0.10 does not ship `BAAI/bge-m3`; we register it via `TextEmbedding.add_custom_model`. `additional_files=["onnx/model.onnx_data"]` is REQUIRED — without it onnxruntime fails with `External data path escapes model directory` (see `app/load/embeddings.py`, which also sets `HF_HUB_DISABLE_SHARED_BLOBS=1` at import).
- spaCy model must be installed separately: `python -m spacy download pl_core_news_lg`.
- Full-corpus load on CPU takes hours (BGE-M3 ~1s/verse); use the sample XMLs in `data/` for quick end-to-end runs.
- Qdrant HTTP JSON escapes non-ASCII (`\u0142` = `ł`) — normal, not corruption; decode with `ensure_ascii=False`.
