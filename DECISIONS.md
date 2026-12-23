# DECISIONS

Locked implementation decisions (ADR-style). Append-only; never rewrite history.
Ephemeral step plans live outside the repo; durable decisions live here.

**Source-of-truth hierarchy:** `docs/SPEC-*.md` (supreme) > this file (decisions) >
ephemeral plan files (progress only). A plan step may never contradict a recorded ADR;
changing a decision requires an explicit append-only amendment here first.

## ADR-1 | 2026-12-23 | Dense embeddings without torch
fastembed (Apache-2.0, ONNX Runtime) instead of SPEC-LOAD D-6's `sentence-transformers`.
Same model/output (`BAAI/bge-m3`, 1024-dim, cosine). Rationale: no torch (BSD) per project
constraint; S0-approved deviation from D-6's named library. Alternative rejected: torch
stack (D-6 literal) — violates no-torch constraint.

## ADR-2 | 2026-12-23 | Hash canonical forms
`doc_hash` = SHA-256 of entire XML file bytes. `verse_hash` = SHA-256 of
`reference + "\n" + text` (UTF-8). Locked by `tests/unit/test_hashing.py`. Alternative
rejected: hashing more fields/raw fragments — less auditable, no spec benefit.

## ADR-3 | 2026-12-23 | BM25 sparse vectors
`bm25_raw`/`bm25_lemma` via `fastembed.SparseTextEmbedding("Qdrant/bm25")` (IDF),
Qdrant SparseVectorParams modifier=IDF. No extra dependency. Alternative rejected:
hand-rolled BM25/IDF — more code, no spec benefit.

## ADR-4 | 2026-12-23 | Deterministic point IDs
Qdrant point id = uuid5(NAMESPACE_URL, "bible-snp:{verse_hash}"). Makes upserts and
rebuilds idempotent (Z-4). Alternative rejected: random/DB-assigned ids — breaks
repeat-run determinism.

## ADR-5 | 2026-12-23 | Skip path guarantees (Z-2/W-7)
Skip decision uses `doc_hash` before XML parsing and model loading; skip = zero model
calls, zero DB writes. Alternative rejected: always parse first — wastes work and
risks violating Z-2.

## ADR-6 | 2026-12-23 | All-or-nothing load (W-10)
All points (payload+vectors) are built before any DB mutation; collection recreate/ensure
and upsert happen last. Model/parse failure => exit 1, DB untouched. Alternative
rejected: streaming upserts — lower memory, but partial-state risk.

## ADR-7 | 2026-12-23 | Test tiers
Unit: Qdrant + all ML models mocked. Acceptance (required gate): real CLI/entrypoints +
real Qdrant + deterministic fake models + small fixture corpus. Optional `real_e2e`:
real Qdrant + real models. Rationale: deterministic gates without heavy deps (SPEC D-7).

## ADR-8 | 2026-12-23 | Language policy
Code, comments, console/log/error messages in English. Spec-mandated exact user-visible
tokens kept verbatim (e.g. "pominięto" in the skip message). Specs/README stay Polish.

## ADR-9 | 2026-12-23 | CR workflow
Change Requests are appended as sections at the end of the main spec file by the user.
Each CR: separate plan, approvals, cycle, and commits tagged with CR ID; never mixed
with base-spec work.
