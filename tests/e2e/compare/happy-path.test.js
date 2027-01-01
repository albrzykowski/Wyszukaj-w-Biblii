"use strict";

// Compare happy path (CR-33): the comparison page behaving as the user
// intends (CR-32). One test = one rule; ordered by the spec rules.

const { openPage } = require("../support/harness");
const { ApiStub } = require("../support/api");
const { CompareApp } = require("../support/app");
const assert = require("../support/assert");
const { compareResponse, compareVerse } = require("../support/data");

const test = require("node:test");

function openComparePage({ api, url } = {}) {
  return openPage({
    api,
    file: "compare.html",
    scripts: ["common.js", "compare.js"],
    url: url || "http://localhost:8080/compare.html",
  });
}

// Spec: CR-32 (the table: verse by verse, placeholders, no diff markers)
test("the comparison table renders verse by verse with placeholders", async () => {
  const api = new ApiStub();
  // Given: a comparison with a shared verse and two one-sided verses
  api.onCompare(() =>
    ApiStub.ok(
      compareResponse({
        verses: [
          compareVerse(1, { text1: "Ziemia była cicha.", text2: "Ziemia była głośna." }),
          compareVerse(2, { text1: "Wiatr dmuchał." }),
          compareVerse(3, { text2: "Deszcz padał." }),
        ],
      })
    )
  );

  const { app } = await openComparePage({ api });
  await app.open();
  await app.chooseBibles("snp", "bg1875");
  await app.chooseBook(1);
  await app.chooseChapter(1);

  // When: the user confirms with "Pokaż"
  await app.submit();

  // Then: one row per verse, both texts side by side, headers with the names
  assert.assertCount(app.rows, 3);
  const shared = app.row(1).querySelectorAll("td");
  assert.assertText(shared[0], "1");
  assert.assertText(shared[1], "Ziemia była cicha.");
  assert.assertText(shared[2], "Ziemia była głośna.");
  // a verse missing in one translation shows the placeholder
  assert.assertText(app.row(2).querySelectorAll("td")[2], "— brak —");
  assert.assertText(app.row(3).querySelectorAll("td")[1], "— brak —");
  assert.assertText(app.head1, "Biblia SNP 2018");
  assert.assertText(app.head2, "Biblia Gdańska 1875");
});

// Spec: CR-24 / CR-32 (selection changes wait for the confirmation)
test("selection changes wait for the confirmation", async () => {
  const api = new ApiStub();
  api.onCompare(() => ApiStub.ok(compareResponse()));

  const { app } = await openComparePage({ api });
  await app.open();

  // When: the user changes the selections without confirming
  await app.chooseBibles("bg1875", "snp");
  await app.chooseBook(2);

  // Then: no comparison request was sent; the chapter list rebuilt
  assert.equal(api.requestsTo("/api/compare").length, 0);
  assert.assertCount(app.chapterOptions, 40); // Wj has 40 chapters

  // When: the user confirms
  await app.chooseChapter(1);
  await app.submit();

  // Then: exactly one comparison request with the selected values
  assert.equal(api.requestsTo("/api/compare").length, 1);
  const params = api.requestsTo("/api/compare")[0].params;
  assert.equal(params.get("bible1"), "bg1875");
  assert.equal(params.get("bible2"), "snp");
  assert.equal(params.get("book"), "2");
});

// Spec: CR-32 / CR-31 (opening a shared link restores the comparison)
test("opening a shared link restores the comparison", async () => {
  const api = new ApiStub();
  api.onCompare(() => ApiStub.ok(compareResponse({ bible1: "bg1875", bible2: "snp" })));

  // Given: a link with the full comparison state
  const { app } = await openComparePage({
    api,
    url: "http://localhost:8080/compare.html?bible1=bg1875&bible2=snp&book=2&chapter=2",
  });

  // Then: the comparison auto-ran with those parameters; the selects match
  const params = api.requestsTo("/api/compare")[0].params;
  assert.equal(params.get("bible1"), "bg1875");
  assert.equal(params.get("bible2"), "snp");
  assert.equal(params.get("book"), "2");
  assert.equal(params.get("chapter"), "2");
  assert.equal(app.bible1Value, "bg1875");
  assert.equal(app.bible2Value, "snp");
  assert.equal(app.bookValue, "2");
  assert.equal(app.chapterValue, "2");
});

// Spec: CR-32 / CR-31 (the URL + Back)
test("a confirmed comparison updates the URL and Back restores it", async () => {
  const api = new ApiStub();
  api.onCompare(() => ApiStub.ok(compareResponse()));

  const { app } = await openComparePage({ api });
  await app.open();
  await app.chooseBook(1);
  await app.chooseChapter(1);
  await app.submit();

  // Then: the URL carries the comparison state
  let params = app.searchParams();
  assert.equal(params.get("bible1"), "snp");
  assert.equal(params.get("chapter"), "1");

  // When: the user compares another chapter, then goes Back
  await app.chooseChapter(2);
  await app.submit();
  params = app.searchParams();
  assert.equal(params.get("chapter"), "2");
  await app.goBack();

  // Then: the previous comparison is restored (re-fetched)
  assert.equal(app.searchParams().get("chapter"), "1");
  assert.equal(app.chapterValue, "1");
  assert.equal(api.requestsTo("/api/compare").length, 3);
});

// Spec: CR-32 / CR-31 (the search link carries the saved query string)
test("the search link carries the saved search query string", async () => {
  const api = new ApiStub();
  const { window, app } = await openComparePage({ api });

  // Given: the search page saved its query string when leaving
  window.sessionStorage.setItem("wyszukaj:search-query", "?q=deszcz&match=forms");

  // When: the link is refreshed from the storage
  window.restoreSearchLink();

  // Then: the link leads to the search page with the state to restore
  assert.equal(app.searchLinkHref, "/?q=deszcz&match=forms");
});

// Spec: BUG-12 (the chapter list is ready right after the page loads)
test("the chapter list is ready right after the page loads", async () => {
  const api = new ApiStub();
  api.onCompare(() => ApiStub.ok(compareResponse()));

  const { app } = await openComparePage({ api });
  await app.open();

  // Then: the first book is preselected with its chapter list ready; the
  // comparison works without touching the book select
  assert.equal(app.bookValue, "1");
  assert.assertCount(app.chapterOptions, 50); // Rdz has 50 chapters

  await app.submit();
  assert.equal(api.requestsTo("/api/compare").length, 1);
});
