# AGENTS.md

Bible search engine (Polish, SNP 2018 translation). **Spec-driven repo: `docs/SPEC-*.md` are the only source of truth and supersede assumptions.** Read both specs before writing any code. Specs, README, and `DECISIONS.md` are in Polish; keep them that way. `docs/` is read-only for the agent (never modify); Change Requests (CRs) are appended as new sections at the end of a spec file by the user. Locked implementation decisions are recorded in `DECISIONS.md` (append-only); ephemeral step plans live outside the repo. Source-of-truth hierarchy: `docs/SPEC-*.md` > `DECISIONS.md` > plan files.

## Status

- Only `docs/SPEC-LOAD.md` (index building) and `docs/SPEC-SEARCH.md` (query API) exist. No `app/` package, no config, no CI yet.
- Implement one spec at a time. Follow its W-x/Z-x/D-x IDs as acceptance criteria.

## Architecture (from specs, verify when code lands)

- Two independent components: `app.load` (CLI that builds the Qdrant index) and the search API (Litestar, `POST /search`). The index is read-only for search.
- Storage: single Qdrant collection `bible_snp`. Each point = one verse with three vectors: `dense` (BGE-M3, 1024-dim, cosine, HNSW), `bm25_raw`, `bm25_lemma` (sparse, IDF weights), plus payload fields listed in SPEC-LOAD D-1.
- Models: `BAAI/bge-m3` (dense), spaCy `pl_core_news_lg` (lemmatization, both load and query side), `BAAI/bge-reranker-v2-m3` (hybrid reranking). Stack: Python 3.12, `qdrant-client`, Docker Compose.
- Book metadata (66 books: number → Polish name → abbreviation) is hardcoded in `app/load/books.py` (SPEC-LOAD D-4).
- Corpus: `data/Polish2018Bible.xml` (Beblia SNP 2018); not committed. XML hierarchy: `bible > testament > book > chapter > verse`.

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

- pytest. Unit + acceptance tests required. Spec "golden cases" / W-Z-UC IDs are the acceptance criteria; name tests after them.
- Layout: `tests/unit/`, `tests/acceptance/` (mark `@pytest.mark.acceptance`).
- Unit: Qdrant and all ML models mocked (SPEC-SEARCH D-7).
- Acceptance (required gate): real entrypoints (`python -m app.load` CLI / Litestar `POST /search`) over a small deterministic fixture corpus (not the full uncommitted XML); real Qdrant (docker-compose), mocked/deterministic ML models. Assert spec outcomes (exit codes, payload/provenance, skip/rebuild/logs, status/scores/sources, determinism).
- Optional `@pytest.mark.real_e2e` (skip unless available): real Qdrant + real models, may use full `data/Polish2018Bible.xml`.
- All static analysis checks and tests must pass before work is considered done (run after implementation and after refactor).
