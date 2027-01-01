"use strict";

// Search happy path (CR-33): scenarios where the search behaves as the
// user intends. Tests ordered by the spec rules; one test = one rule.

const { openPage } = require("../support/harness");
const { ApiStub } = require("../support/api");
const { Clipboard } = require("../support/clipboard");
const { App } = require("../support/app");
const assert = require("../support/assert");
const { chapter, chapterOk, chapterView, fragment, searchResponse, shapedVerse } = require("../support/data");
const messages = require("../support/messages");

const test = require("node:test");

// Spec: UC-S-1 / W-S-7 / W-S-9 / Z-S-5 (vertical slice)
test("searching shows results and the first hit opens its chapter", async () => {
  const api = new ApiStub();
  // Given: two results in one fragment and the chapter behind them
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [
          fragment({
            verses: [
              shapedVerse({ verse: 3, text: "Deszcz padał nad rzeką." }),
              shapedVerse({ id: "p2", verse: 5, text: "Wiatr wiał od zachodu." }),
            ],
          }),
        ],
      })
    )
  );
  api.onChapter(() => ApiStub.ok(chapterOk()));

  const { app } = await openPage({ api });
  await app.open();

  // When: the user searches for "deszcz"
  await app.searchFor("deszcz");

  // Then: both results are visible, the first is selected, its chapter opens
  assert.assertCount(app.results, 2);
  assert.assertVisible(app.result(1));
  assert.equal(
    app.result(1).className.includes("result--selected"),
    true,
    "the first result is selected (result--selected is the state contract)"
  );
  // the chapter render trails the search by an async chain (fetch after
  // render): wait for the observable, do not guess the number of ticks
  await assert.assertEventually(() => {
    assert.assertContainsText(app.chapterTitle, "Rodzaju");
    assert.assertCount(app.chapterVerses, 2);
  });
});

// Spec: W-S-8 / CR-12 (underline styles come from the server, with tooltips)
test("matched words carry the underline style the server reported", async () => {
  const api = new ApiStub();
  // Given: one result with a full underline on "Deszcz" and a dashed one on "padał"
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [
          fragment({
            verses: [
              shapedVerse({
                text: "Deszcz i padał deszcz",
                underlines: [
                  { start: 0, length: 6, style: "full" },
                  { start: 9, length: 5, style: "dashed" },
                ],
              }),
            ],
          }),
        ],
      })
    )
  );
  api.onChapter(() => ApiStub.ok(chapterOk()));

  const { app } = await openPage({ api });
  await app.open();

  // When: the user searches
  await app.searchFor("deszcz");

  // Then: two marks with their tooltip texts; the legend is shown
  const marks = app.resultMarks;
  assert.assertCount(marks, 2);
  assert.assertText(marks[0], "Deszcz");
  assert.equal(marks[0].title, "dopasowanie dokładne");
  assert.assertText(marks[1], "padał");
  assert.equal(marks[1].title, "dopasowanie po formie podstawowej (odmienione słowo)");
  assert.assertVisible(app.legend);
});

// Spec: BUG-1 / W-S-9 / Z-S-5
test("opening a result moves the selection and keeps the list", async () => {
  const api = new ApiStub();
  // Given: two results in different chapters, both chapters available
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [
          fragment({ verses: [shapedVerse({ verse: 3, text: "Rdz 1" })] }),
          fragment({
            bookNumber: 2,
            verses: [shapedVerse({ id: "p2", bookNumber: 2, verse: 20, text: "Wj 1" })],
          }),
        ],
      })
    )
  );
  api.onChapter((params) =>
    ApiStub.ok(
      chapterOk({ bookNumber: Number(params.get("book")), chapter: Number(params.get("chapter")) })
    )
  );

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");

  // When: the user opens the second result
  await app.openResult(2);

  // Then: the selection moved, the chapter changed, the list stayed
  assert.assertContainsText(app.chapterTitle, "Wyjścia");
  assert.equal(app.result(2).className.includes("result--selected"), true);
  assert.equal(app.result(1).className.includes("result--selected"), false);
  assert.assertCount(app.results, 2);
});

// Spec: BUG-1 (regression: rendering chapters one after another)
test("rendering chapters one after another never breaks the page", async () => {
  const api = new ApiStub();
  // Given: two results in different chapters
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [
          fragment({ verses: [shapedVerse({ verse: 3, text: "Rdz 1" })] }),
          fragment({
            bookNumber: 2,
            verses: [shapedVerse({ id: "p2", bookNumber: 2, verse: 20, text: "Wj 1" })],
          }),
        ],
      })
    )
  );
  api.onChapter((params) =>
    ApiStub.ok(
      chapterOk({ bookNumber: Number(params.get("book")), chapter: Number(params.get("chapter")) })
    )
  );

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");

  // When: the user opens results back and forth across the books
  await app.openResult(2);
  await app.openResult(1);

  // Then: the chapter always matches the last click; the page is intact
  assert.assertContainsText(app.chapterTitle, "Rodzaju");
  assert.assertCount(app.chapterVerses, 2);
});

// Spec: BUG-10 (the backend grouping is rendered as-is)
test("results render in the backend grouping without reordering", async () => {
  const api = new ApiStub();
  // Given: two fragments — Rdz 1 (verses 3, 5) and Wj 1 (verse 20)
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [
          fragment({
            verses: [
              shapedVerse({ verse: 3, text: "a" }),
              shapedVerse({ id: "p2", verse: 5, text: "b" }),
            ],
          }),
          fragment({
            bookNumber: 2,
            verses: [shapedVerse({ id: "p3", bookNumber: 2, verse: 20, text: "c" })],
          }),
        ],
      })
    )
  );

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");

  // Then: two groups with the backend labels; the verse order is untouched
  assert.assertCount(app.resultGroups, 2);
  assert.assertText(app.resultGroups[0], "Rdz 1 · 2 trafienia");
  assert.assertText(app.resultGroups[1], "Wj 1 · 1 trafienie");
  assert.assertCount(app.results, 3);
});

// Spec: ISSUE-2 (Polish plural forms; named table cases)
for (const [name, counts, expected] of [
  ["one verse", { verses: 1, fragments: 1 }, "znaleziono: 1 werset w 1 fragmencie"],
  ["few verses", { verses: 23, fragments: 2 }, "znaleziono: 23 wersety w 2 fragmentach"],
  ["many verses", { verses: 112, fragments: 5 }, "znaleziono: 112 wersetów w 5 fragmentach"],
]) {
  test(`the counter uses the correct plural form: ${name}`, async () => {
    const api = new ApiStub();
    // Given: a search response with the given counters
    api.onSearch(() =>
      ApiStub.ok(
        searchResponse({
          fragments: [fragment({ verses: [shapedVerse({ text: "t" })] })],
          counts,
        })
      )
    );

    const { app } = await openPage({ api });
    await app.open();

    // When: the user searches
    await app.searchFor("deszcz");

    // Then: the counter line uses the exact plural form
    assert.assertText(app.resultCount, expected);
  });
}

// Spec: CR-17 (capped counters are lower bounds; paging uses real numbers)
test("capped counters show the + mark while paging uses the real numbers", async () => {
  const api = new ApiStub();
  // Given: a response at the depth cap: 10 000 verses, 400 pages
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [fragment({ verses: [shapedVerse({ text: "t" })] })],
        counts: { verses: 10000, fragments: 1200 },
        paging: { page: 1, total_pages: 400 },
        countsCapped: true,
      })
    )
  );

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");

  // Then: the counters and the pager carry the + marker
  assert.assertText(app.resultCount, "znaleziono: 10 000+ wersetów w 1 200+ fragmentach");
  assert.assertText(app.pageInfo, "strona 1 z 400+ stron");

  // When: the user goes to the next page
  await app.goToNextPage();

  // Then: the request used the REAL page number
  const searches = api.requestsTo("/api/search");
  assert.equal(searches[1].params.get("page"), "2");
});

// Spec: CR-23 / CR-24 (the mode switch waits for the confirmation)
test("switching the mode updates the selection and waits for confirmation", async () => {
  const api = new ApiStub();
  const { app } = await openPage({ api });
  await app.open();

  // When: the user switches to "formy"
  await app.chooseMode("formy");

  // Then: the mode is selected visually; NO search request was sent
  assert.equal(app.activeMode, "formy");
  assert.equal(api.requestsTo("/api/search").length, 0);
});

// Spec: CR-23 / CR-27 (the options belong to the exact mode)
test("the options are enabled only in the exact mode", async () => {
  const api = new ApiStub();
  const { app } = await openPage({ api });
  await app.open();

  // Then: in the exact mode both options are visible and enabled
  assert.assertEnabled(app.ignoreCaseCheckbox);
  assert.assertEnabled(app.ignoreDiacriticsCheckbox);

  // When: the user switches to "formy"
  await app.chooseMode("formy");

  // Then: both stay visible but disabled, showing the mode's fixed semantics
  assert.assertDisabled(app.ignoreCaseCheckbox);
  assert.assertDisabled(app.ignoreDiacriticsCheckbox);
  assert.equal(app.ignoreCaseCheckbox.checked, true);
  assert.equal(app.ignoreDiacriticsCheckbox.checked, false);
});

// Spec: CR-23 (the confirmed search carries the mode and the options)
test("the confirmed search sends the mode and the options", async () => {
  const api = new ApiStub();
  const { app } = await openPage({ api });
  await app.open();

  // Given: both options ticked in the exact mode
  await app.toggleIgnoreCase();
  await app.toggleIgnoreDiacritics();

  // When: the user searches
  await app.searchFor("deszcz");

  // Then: the request carries the mode and both options
  const params = api.requestsTo("/api/search")[0].params;
  assert.equal(params.get("match"), "exact");
  assert.equal(params.get("ignore_case"), "true");
  assert.equal(params.get("ignore_diacritics"), "true");
});

// Spec: CR-27 (the user's choices survive the formy roundtrip)
test("option choices survive the formy roundtrip", async () => {
  const api = new ApiStub();
  const { app } = await openPage({ api });
  await app.open();

  // Given: both options ticked by the user
  await app.toggleIgnoreCase();
  await app.toggleIgnoreDiacritics();

  // When: the user visits "formy" and comes back to "dokładnie"
  await app.chooseMode("formy");
  await app.chooseMode("dokładnie");

  // Then: both options are enabled again and keep the user's choices
  assert.assertEnabled(app.ignoreCaseCheckbox);
  assert.assertEnabled(app.ignoreDiacriticsCheckbox);
  assert.equal(app.ignoreCaseCheckbox.checked, true);
  assert.equal(app.ignoreDiacriticsCheckbox.checked, true);
});

// Spec: CR-27 (the formy search never sends the exact-only options)
test("a search in the forms mode never sends the exact-only options", async () => {
  const api = new ApiStub();
  const { app } = await openPage({ api });
  await app.open();

  // Given: both options ticked, then the mode switched to "formy"
  await app.toggleIgnoreCase();
  await app.toggleIgnoreDiacritics();
  await app.chooseMode("formy");

  // When: the user searches
  await app.searchFor("deszcz");

  // Then: the request carries match=forms and NEITHER option
  const params = api.requestsTo("/api/search")[0].params;
  assert.equal(params.get("match"), "forms");
  assert.equal(params.get("ignore_case"), null);
  assert.equal(params.get("ignore_diacritics"), null);
});

// Spec: CR-26 (the bible select is fed by /api/bibles; first preselected)
test("the bible select lists the translations and preselects the first", async () => {
  const api = new ApiStub();
  const { app } = await openPage({ api });
  await app.open();

  // Then: two translations; the first one is selected
  assert.assertCount(app.bibleOptions, 2);
  assert.equal(app.bibleSelect.value, "snp");
});

// Spec: CR-24 / CR-26 (changing the bible waits for the confirmation)
test("changing the bible waits for confirmation", async () => {
  const api = new ApiStub();
  const { app } = await openPage({ api });
  await app.open();

  // When: the user picks another bible (without searching)
  await app.chooseBible("bg1875");

  // Then: no search request was sent
  assert.equal(api.requestsTo("/api/search").length, 0);
});

// Spec: CR-26 (search and chapter requests carry the bible)
test("search and chapter requests carry the bible", async () => {
  const api = new ApiStub();
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [fragment({ verses: [shapedVerse({ text: "t" })] })],
      })
    )
  );
  api.onChapter(() => ApiStub.ok(chapterOk()));

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");

  // Then: both requests carry bible=snp (the preselected default)
  assert.equal(api.requestsTo("/api/search")[0].params.get("bible"), "snp");
  await assert.assertEventually(() => {
    const chapters = api.requestsTo("/api/chapter");
    assert.equal(chapters.length >= 1, true);
    assert.equal(chapters[0].params.get("bible"), "snp");
  });
});

// Spec: CR-28 (the relevance label on the results; none in the chapter view)
test("each result shows its relative relevance with a tooltip", async () => {
  const api = new ApiStub();
  // Given: a result with relevance 73
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [fragment({ verses: [shapedVerse({ text: "t", relevance: 73 })] })],
      })
    )
  );

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");

  // Then: the label reads 73% with the explaining tooltip
  assert.assertCount(app.relevanceLabels, 1);
  assert.assertText(app.relevanceLabels[0], "73%");
  assert.equal(app.relevanceLabels[0].title.includes("100%"), true);
});

// Spec: CR-28 (the chapter view stays clean)
test("the chapter view shows no relevance labels", async () => {
  const api = new ApiStub();
  // Given: a reference query answered with a chapter view
  api.onSearch(() => ApiStub.ok(chapterView({ chapter: chapter() })));

  const { app } = await openPage({ api });
  await app.open();

  // When: the user searches by the reference
  await app.searchFor("Rdz 1,3");

  // Then: the chapter renders (the builder's default: 2 verses) with no
  // relevance labels inside
  await assert.assertEventually(() => {
    assert.assertCount(app.chapterVerses, 2);
  });
  assert.equal(app.document.querySelectorAll("#chapter-body .relevance").length, 0);
});

// Spec: CR-31 (the confirmed state in the URL; defaults omitted)
test("a confirmed search writes the state into the URL without defaults", async () => {
  const api = new ApiStub();
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [fragment({ verses: [shapedVerse({ text: "t" })] })],
      })
    )
  );

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");

  // Then: q is present; the defaults (match, page, bible) are omitted
  const params = app.searchParams();
  assert.equal(params.get("q"), "deszcz");
  assert.equal(params.get("match"), null);
  assert.equal(params.get("page"), null);
  assert.equal(params.get("bible"), null);
});

// Spec: CR-31 (paging = a new history entry with the page)
test("paging writes the page into the URL as a new entry", async () => {
  const api = new ApiStub();
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [fragment({ verses: [shapedVerse({ text: "t" })] })],
        paging: { page: 1, total_pages: 2 },
      })
    )
  );

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");
  await app.goToNextPage();

  // Then: the URL carries page=2 and keeps the query
  const params = app.searchParams();
  assert.equal(params.get("page"), "2");
  assert.equal(params.get("q"), "deszcz");
});

// Spec: CR-31 (a result click records sel in the CURRENT entry)
test("selecting a result records it in the current URL entry", async () => {
  const api = new ApiStub();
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
  api.onChapter((params) =>
    ApiStub.ok(
      chapterOk({ bookNumber: Number(params.get("book")), chapter: Number(params.get("chapter")) })
    )
  );

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");

  // When: the user opens the second result
  await app.openResult(2);

  // Then: sel points at it (2,1,20)
  assert.equal(app.searchParams().get("sel"), "2,1,20");
});

// Spec: CR-31 (opening a shared link restores everything)
test("opening a shared link restores the search and the selection", async () => {
  const api = new ApiStub();
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [
          fragment({
            bookNumber: 2,
            verses: [shapedVerse({ id: "p2", bookNumber: 2, verse: 20, text: "b" })],
          }),
        ],
      })
    )
  );
  api.onChapter((params) =>
    ApiStub.ok(
      chapterOk({ bookNumber: Number(params.get("book")), chapter: Number(params.get("chapter")) })
    )
  );

  // Given: a link with the full state (non-default values only)
  const { app } = await openPage({
    api,
    url: "http://localhost:8080/?q=deszcz&match=forms&bible=bg1875&page=2&sel=2,1,20",
  });

  // Then: the search auto-ran with those parameters...
  const search = api.requestsTo("/api/search")[0].params;
  assert.equal(search.get("q"), "deszcz");
  assert.equal(search.get("match"), "forms");
  assert.equal(search.get("bible"), "bg1875");
  assert.equal(search.get("page"), "2");
  // ...the form is filled...
  assert.equal(app.queryValue, "deszcz");
  // ...and the selected verse's chapter opened
  await assert.assertEventually(() => {
    assert.assertContainsText(app.chapterTitle, "Wyjścia");
  });
});

// Spec: CR-31 (Back restores the previous search)
test("going Back restores the previous search", async () => {
  const api = new ApiStub();
  api.onSearch((params) =>
    ApiStub.ok(
      searchResponse({
        fragments: [fragment({ verses: [shapedVerse({ text: params.get("q") })] })],
      })
    )
  );
  api.onChapter(() => ApiStub.ok(chapterOk()));

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");
  await app.searchFor("mgła");

  // When: the user goes Back
  await app.goBack();

  // Then: the form shows the previous query and it was re-searched
  assert.equal(app.queryValue, "deszcz");
  const searches = api.requestsTo("/api/search");
  assert.equal(searches.length, 3);
  assert.equal(searches[2].params.get("q"), "deszcz");
});

// Spec: CR-31 (copy link writes the state URL to the clipboard)
test("copy link writes the current state URL to the clipboard", async () => {
  const api = new ApiStub();
  const clipboard = new Clipboard();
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

  // When: the user copies the link
  await app.copyLink();

  // Then: the clipboard got the absolute URL of the confirmed state and the
  // confirmation is shown
  assert.equal(clipboard.written.length, 1);
  assert.equal(clipboard.written[0].includes("q=deszcz"), true);
  assert.equal(clipboard.written[0].startsWith("http://localhost:8080/"), true);
  assert.assertText(app.copyStatus, messages.copiedConfirmation);
});

// Spec: CR-24 / CR-31 (unconfirmed changes never touch the URL)
test("unconfirmed changes never touch the URL", async () => {
  const api = new ApiStub();
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [fragment({ verses: [shapedVerse({ text: "t" })] })],
      })
    )
  );

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");
  const urlBefore = app.url;

  // When: the user changes the mode and a filter WITHOUT confirming
  await app.chooseMode("formy");
  await app.chooseTestament("Nowy Testament");

  // Then: the URL is unchanged and no new search was sent
  assert.equal(app.url, urlBefore);
  assert.equal(api.requestsTo("/api/search").length, 1);
});

// Spec: BUG-5 / CR-12 (the legend survives a chapter load while dashed
// results are shown; both regression ids pin the same rule)
test("the legend survives opening a chapter while dashed results are shown", async () => {
  const api = new ApiStub();
  // Given: dashed results (the legend shows) across two chapters
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [
          fragment({
            verses: [
              shapedVerse({ text: "a", underlines: [{ start: 0, length: 1, style: "dashed" }] }),
            ],
          }),
          fragment({
            bookNumber: 2,
            verses: [
              shapedVerse({ id: "p2", bookNumber: 2, verse: 20, text: "b" }),
            ],
          }),
        ],
      })
    )
  );
  api.onChapter((params) =>
    ApiStub.ok(
      chapterOk({ bookNumber: Number(params.get("book")), chapter: Number(params.get("chapter")) })
    )
  );

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");
  assert.assertVisible(app.legend);

  // When: the user opens the second result
  await app.openResult(2);

  // Then: the legend is still visible (dashed results are still shown)
  assert.assertVisible(app.legend);
});

// Spec: BUG-5 (no dashed results -> the legend hides)
test("the legend hides when no dashed results remain", async () => {
  const api = new ApiStub();
  // Given: a search with dashed results (the legend shows)...
  let dashed = true;
  api.onSearch(() =>
    ApiStub.ok(
      searchResponse({
        fragments: [
          fragment({
            verses: [
              shapedVerse({
                text: "a",
                underlines: dashed ? [{ start: 0, length: 1, style: "dashed" }] : [],
              }),
            ],
          }),
        ],
      })
    )
  );
  api.onChapter(() => ApiStub.ok(chapterOk()));

  const { app } = await openPage({ api });
  await app.open();
  await app.searchFor("deszcz");
  assert.assertVisible(app.legend);

  // When: a new search has no dashed results
  dashed = false;
  await app.searchFor("inny");

  // Then: the legend is hidden
  assert.assertHidden(app.legend);
});

// Spec: W-S-9 (a reference opens the chapter view with the verse highlighted)
test("a reference opens the chapter view with the verse highlighted", async () => {
  const api = new ApiStub();
  // Given: the query is a reference; the API answers with a chapter view
  api.onSearch(() =>
    ApiStub.ok(chapterView({ chapter: chapter({ verses: [
      { verse: 1, text: "a" },
      { verse: 2, text: "b" },
      { verse: 3, text: "c" },
    ] }), highlight: 3 }))
  );

  const { app } = await openPage({ api });
  await app.open();

  // When: the user searches by the reference
  await app.searchFor("Rdz 1,3");

  // Then: the chapter view shows the verse selected; no result list
  await assert.assertEventually(() => {
    assert.assertVisible(app.selectedVerse);
    assert.assertContainsText(app.selectedVerse, "c");
  });
  assert.assertCount(app.results, 0);
});
