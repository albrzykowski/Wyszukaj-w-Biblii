"use strict";

// Search happy path (CR-33): scenarios where the search behaves as the
// user intends. Tests ordered by the spec rules; one test = one rule.

const { openPage } = require("../support/harness");
const { ApiStub } = require("../support/api");
const { App } = require("../support/app");
const assert = require("../support/assert");
const { chapterOk, fragment, searchResponse, shapedVerse } = require("../support/data");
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
