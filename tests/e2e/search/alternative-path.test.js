"use strict";

// Search alternative paths (CR-33): everything off the happy path —
// empty states, errors, failures and recovery, out-of-order responses,
// degraded fallbacks. One test = one rule.

const { openPage } = require("../support/harness");
const { ApiStub } = require("../support/api");
const { Clipboard } = require("../support/clipboard");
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

// Spec: W-S-12 (a failed CHAPTER load keeps the view; retry repeats it)
test("a failed chapter load keeps the view and retry repeats it", async () => {
  const api = new ApiStub();
  // Given: the search works; the chapter request fails
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [fragment({ verses: [shapedVerse({ verse: 3, text: "a" })] })],
      })
    )
  );
  api.onChapter(() => ApiStub.serverError());

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");

  // Then: the error shows with a retry; the results stay
  assert.assertText(app.statusMessage, messages.serverError);
  assert.assertVisible(app.retryButton);
  assert.assertCount(app.results, 1);

  // When: the database recovers and the user retries
  api.onChapter(() => ApiStub.ok(chapterOk()));
  await app.retry();

  // Then: the chapter renders; the retry repeated the SAME request
  await assert.assertEventually(() => {
    assert.assertCount(app.chapterVerses, 2);
  });
  const chapters = api.requestsTo("/api/chapter");
  assert.equal(chapters.length, 2);
  assert.equal(chapters[1].params.toString(), chapters[0].params.toString());
});

// Spec: W-S-2 (an invalid reference keeps the chapter untouched)
test("an invalid reference shows the message and keeps the chapter", async () => {
  const api = new ApiStub();
  // Given: a reference search opened a chapter...
  let invalid = false;
  api.onSearch(() =>
    invalid
      ? ApiStub.ok({
          status: "invalid_ref",
          message: messages.invalidRef,
          suggestions: ["sprawdź numer rozdziału", "wybierz księgę z listy"],
        })
      : ApiStub.ok(
          searchResponse({
            fragments: [fragment({ verses: [shapedVerse({ verse: 3, text: "a" })] })],
          })
        )
  );
  api.onChapter(() => ApiStub.ok(chapterOk()));

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");
  await assert.assertEventually(() => {
    assert.assertContainsText(app.chapterTitle, "Rodzaju");
  });

  // When: the user searches with an invalid reference
  invalid = true;
  await app.searchFor("Rdz 200,1");

  // Then: the message with hints shows; the chapter stays as it was
  assert.assertText(app.statusMessage, messages.invalidRef);
  assert.assertContainsText(app.statusSuggestions, "sprawdź numer rozdziału");
  assert.assertContainsText(app.chapterTitle, "Rodzaju");
});

// Spec: ISSUE-8 (a success clears a stale error message)
test("a successful chapter load clears a stale error message", async () => {
  const api = new ApiStub();
  // Given: two results; the FIRST chapter fails, the second works
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [
          fragment({ verses: [shapedVerse({ verse: 3, text: "a" })] }),
          fragment({
            bookNumber: 2,
            verses: [shapedVerse({ id: "p2", bookNumber: 2, verse: 20, text: "b" })],
          }),
        ],
      })
    )
  );
  let firstChapter = true;
  api.onChapter((params) => {
    if (params.get("book") === "1" && firstChapter) return ApiStub.serverError();
    return ApiStub.ok(chapterOk({ bookNumber: Number(params.get("book")) }));
  });

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");
  assert.assertText(app.statusMessage, messages.serverError); // the stale error

  // When: the user opens the second result and its chapter loads
  firstChapter = false;
  await app.openResult(2);

  // Then: the error message is gone
  assert.assertHidden(app.status);
});

// Spec: CR-28 (a response without the relevance field renders no label)
test("a response without the relevance field renders no label", async () => {
  const api = new ApiStub();
  // Given: a degraded (but possible) API response missing the relevance field
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [fragment({ verses: [shapedVerse({ text: "t", relevance: null })] })],
      })
    )
  );

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");

  // Then: no label and no "NaN" anywhere in the results
  assert.assertCount(app.relevanceLabels, 0);
  assert.equal(app.document.getElementById("results-list").textContent.includes("NaN"), false);
});

// Spec: CR-31 (malformed URL parameters are ignored)
test("malformed URL parameters are ignored", async () => {
  const api = new ApiStub();
  // Given: a link with a broken page number, a broken sel and an unknown bible
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [fragment({ verses: [shapedVerse({ verse: 3, text: "a" })] })],
      })
    )
  );
  api.onChapter(() => ApiStub.ok(chapterOk()));

  const { app } = await openPage({
    api,
    url: "http://localhost:8080/?q=deszcz&page=abc&sel=x,y&bible=nieznany&book=zz",
  });

  // Then: the search ran with page=1 and the default bible; the malformed
  // sel fell back to the first-hit selection (the URL itself is left as
  // typed — the app does not rewrite it on load)
  const search = api.requestsTo("/api/search")[0].params;
  assert.equal(search.get("page"), "1");
  assert.equal(search.get("bible"), "snp");
});

// Spec: CR-31 (a rejected clipboard write shows the fallback; jsdom checks
// the call contract — a real clipboard needs the Playwright run)
test("a rejected clipboard write shows the fallback field", async () => {
  const api = new ApiStub();
  const clipboard = new Clipboard({ fails: true });
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [fragment({ verses: [shapedVerse({ text: "t" })] })],
      })
    )
  );

  const { app } = await openPage({ api, clipboard });
  await app.open();
  await app.searchFor("deszcz");

  // When: the user copies the link and the write is denied
  await app.copyLink();

  // Then: the fallback field shows the URL; nothing crashed
  assert.assertVisible(app.copyFallback);
  assert.equal(app.copyUrlField.value.includes("q=deszcz"), true);
});

// Spec: CR-31 (no Clipboard API at all shows the fallback; jsdom contract)
test("a missing Clipboard API shows the fallback field", async () => {
  const api = new ApiStub();
  const clipboard = new Clipboard({ present: false });
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [fragment({ verses: [shapedVerse({ text: "t" })] })],
      })
    )
  );

  const { app } = await openPage({ api, clipboard });
  await app.open();
  await app.searchFor("deszcz");

  // When: the user copies the link without any Clipboard API
  await app.copyLink();

  // Then: the fallback field shows the URL; nothing crashed
  assert.assertVisible(app.copyFallback);
  assert.equal(app.copyUrlField.value.includes("q=deszcz"), true);
});
