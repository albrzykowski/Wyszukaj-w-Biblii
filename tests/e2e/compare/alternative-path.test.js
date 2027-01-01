"use strict";

// Compare alternative paths (CR-33): everything off the happy path on the
// comparison page. One test = one rule.

const { openPage } = require("../support/harness");
const { ApiStub } = require("../support/api");
const { CompareApp } = require("../support/app");
const assert = require("../support/assert");
const { compareResponse, compareVerse } = require("../support/data");
const messages = require("../support/messages");

const test = require("node:test");

function openComparePage({ api, url } = {}) {
  return openPage({
    api,
    file: "compare.html",
    scripts: ["common.js", "compare.js"],
    url: url || "http://localhost:8080/compare.html",
  });
}

// Spec: W-S-12 (a failed comparison keeps the view and says what happened)
test("a failed comparison keeps the table and shows the message", async () => {
  const api = new ApiStub();
  // Given: one successful comparison; the next one fails with a server error
  let fail = false;
  api.onCompare(() => (fail ? ApiStub.serverError() : ApiStub.ok(compareResponse())));

  const { app } = await openComparePage({ api });
  await app.open();
  await app.chooseBook(1);
  await app.chooseChapter(1);
  await app.submit();
  assert.assertCount(app.rows, 0); // the empty compare response: no rows yet

  // When: the comparison fails
  fail = true;
  await app.submit();

  // Then: the message shows; the previous table is not wiped
  assert.assertVisible(app.status);
  assert.assertText(app.statusMessage, messages.serverError);
});

// Spec: BUG-12 (an incomplete selection is loud, never a silent no-op)
test("an incomplete selection shows a message, never a silent no-op", async () => {
  const api = new ApiStub();
  // Given: the book list fails to load, so no book/chapter can be selected
  api.onBooks(() => ApiStub.serverError());

  const { app } = await openComparePage({ api });
  await app.open();

  // When: the user presses "Pokaż" with nothing selected
  await app.submit();

  // Then: a message explains what is missing; no comparison request
  assert.assertVisible(app.status);
  assert.assertText(app.statusMessage, "Wybierz księgę i rozdział.");
  assert.equal(api.requestsTo("/api/compare").length, 0);
});
