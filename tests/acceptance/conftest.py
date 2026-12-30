"""Shared acceptance-test constants and fixtures.

Acceptance tests run against a DEDICATED collection so they never touch
the real `bible_snp` index (running the test suite must not wipe a loaded
instance — see docs/BUGS-DONE.md lessons and README).
"""

TEST_COLLECTION = "bible_snp_test"
