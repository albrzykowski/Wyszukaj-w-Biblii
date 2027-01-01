"use strict";

// Info pages (/bibles, /help) — CR-37: the English info pages, reachable
// from the navigation. One test = one rule.

const { openPage } = require("../support/harness");
const { ApiStub } = require("../support/api");
const { App } = require("../support/app");
const assert = require("../support/assert");

const test = require("node:test");

// Spec: CR-37 (the Help link is visible on the search page only)
test("the Help link is visible on the search page", async () => {
  const api = new ApiStub();
  const { app } = await openPage({ api });
  await app.open();

  // Then: the link exists and points at /help
  assert.assertVisible(app.helpLink);
  assert.equal(app.helpLink.getAttribute("href"), "/help");
});

// Spec: CR-37 (the Help link is absent on the compare page)
test("the compare page has no Help link", async () => {
  const api = new ApiStub();
  const { app } = await openPage({ file: "compare.html", url: "http://localhost:8080/compare", api });
  await app.open();

  // Then: no Help link, but the Bibles link is there
  assert.equal(app.helpLink, null);
  assert.assertVisible(app.biblesLink);
});

// Spec: CR-37 (the Bibles page is linked from both pages)
test("the Bibles link is visible on the search page and the compare page", async () => {
  const api = new ApiStub();
  const { app } = await openPage({ api });
  await app.open();
  assert.assertVisible(app.biblesLink);

  const { app: compare } = await openPage({
    file: "compare.html",
    url: "http://localhost:8080/compare",
    api,
  });
  await compare.open();
  assert.assertVisible(compare.biblesLink);
});

// Spec: CR-37 (the Bibles page shows the translated BIBLES.md content)
test("the Bibles page lists all nine translations with their collections", async () => {
  const api = new ApiStub();
  const { app } = await openPage({ file: "bibles.html", url: "http://localhost:8080/bibles", api });
  await app.open();

  // Then: the heading and the per-translation rows are there
  assert.equal(app.heading, "Bible translations in this project");
  const rows = app.document.querySelectorAll(".info-table tbody tr");
  assert.assertCount([...rows], 18); // 9 translations + 9 Details rows
  assert.equal(app.document.body.textContent.includes("bible_snp"), true);
});

// Spec: CR-37 (the Help page explains searching in plain language)
test("the Help page explains the search modes and the operators", async () => {
  const api = new ApiStub();
  const { app } = await openPage({ file: "help.html", url: "http://localhost:8080/help", api });
  await app.open();

  assert.equal(app.heading, "How to search");
  const text = app.document.body.textContent;
  for (const term of ["exactly", "forms", "AND", "OR", "NOT", "10,000"]) {
    assert.equal(text.includes(term), true, `the guide mentions "${term}"`);
  }
});
