"use strict";

// Search alternative paths (CR-33): everything off the happy path —
// empty states, errors, failures and recovery, out-of-order responses,
// degraded fallbacks. One test = one rule.

const { openPage } = require("../support/harness");
const { ApiStub } = require("../support/api");
const { App } = require("../support/app");
const assert = require("../support/assert");
const { chapterOk, fragment, searchResponse, shapedVerse } = require("../support/data");
const messages = require("../support/messages");

const test = require("node:test");

// Spec: W-S-12 (a failed search shows an error; retry repeats the request)
test("a failed search shows an error and retry repeats the same request", async () => {
  const api = new ApiStub();
  // Given: the search fails with a server error
  api.onSearch(() => ApiStub.serverError());

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");

  // Then: the error message with a retry offer; no results
  assert.assertText(app.statusMessage, messages.serverError);
  assert.assertVisible(app.retryButton);
  assert.assertCount(app.results, 0);

  // When: the service recovers and the user retries
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [fragment({ verses: [shapedVerse({ text: "Deszcz padał." })] })],
      })
    )
  );
  await app.retry();

  // Then: the results appear and the retry repeated the same query
  assert.assertCount(app.results, 1);
  const searches = api.requestsTo("/api/search");
  assert.equal(searches.length, 2);
  assert.equal(searches[1].params.get("q"), "deszcz");
});

// Spec: BUG-1 (a slow response for an older chapter must not win)
test("a late response for an older chapter does not overwrite the newer one", async () => {
  const api = new ApiStub();
  // Given: three results across three chapters; the FIRST chapter's
  // response is held back, the others answer immediately
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [
          fragment({ verses: [shapedVerse({ verse: 3, text: "Rdz 1" })] }),
          fragment({
            bookNumber: 2,
            verses: [shapedVerse({ id: "p2", bookNumber: 2, verse: 20, text: "Wj 1" })],
          }),
          fragment({
            chapter: 2,
            verses: [shapedVerse({ id: "p3", chapter: 2, verse: 4, text: "Rdz 2" })],
          }),
        ],
      })
    )
  );
  const held = api.hold();
  api.onChapter(async (params) => {
    if (params.get("book") === "1" && params.get("chapter") === "1") {
      return held.wait();
    }
    return ApiStub.ok(
      chapterOk({
        bookNumber: Number(params.get("book")),
        chapter: Number(params.get("chapter")),
      })
    );
  });

  const { app, flush } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");

  // When: the user opens the second result (its chapter answers at once),
  // then the stale first response finally arrives
  await app.openResult(2);
  assert.assertContainsText(app.chapterTitle, "Wyjścia");
  held.release(ApiStub.ok(chapterOk()));
  await flush(); // let the late response arrive and be (wrongly) processed

  // Then: the newer chapter still wins
  assert.assertContainsText(app.chapterTitle, "Wyjścia");
  assert.equal(
    app.chapterTitle.textContent.includes("Rodzaju"),
    false,
    "the stale chapter must not replace the newer one"
  );
});

// Spec: W-S-11 (no matches is a state, not an error)
test("a query with no matches shows the empty state with hints", async () => {
  const api = new ApiStub();
  // Given: the search answers with no matches
  api.onSearch(() => ApiStub.ok({ status: "no_matches", suggestions: messages.noMatchesSuggestions }));

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");

  // Then: the message with suggestions; no results, no pager
  assert.assertText(app.statusMessage, messages.noMatches);
  assert.assertContainsText(app.statusSuggestions, "usuń filtry");
  assert.assertCount(app.results, 0);
  assert.assertHidden(app.pager);
});
