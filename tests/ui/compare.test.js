"use strict";

// Compare-page DOM tests (CR-32; node --test tests/ui/). Same harness
// pattern as gui.test.js: the REAL compare.html + common.js + compare.js.

const test = require("node:test");
const assert = require("node:assert/strict");

const { loadCompareGui } = require("./helpers.js");

function comparePayload(overrides) {
  return {
    status: "ok",
    compare: {
      book_number: 1,
      book_name: "Księga Rodzaju",
      book_abbr: "Rdz",
      chapter: 1,
      bible1: "snp",
      bible2: "bg1875",
      verses: [
        { verse: 1, text1: "Ziemia była cicha.", text2: "Ziemia była głośna.", in1: true, in2: true },
        { verse: 2, text1: "Wiatr dmuchał.", text2: null, in1: true, in2: false },
        { verse: 3, text1: null, text2: "Deszcz padał.", in1: false, in2: true },
      ],
      ...(overrides || {}),
    },
  };
}

// 1. The table: one row per verse, side-by-side texts, placeholder for
//    a verse missing in one translation (no diff markers).
test("cr32_table_renders_rows_and_placeholders", async () => {
  // Given
  const gui = await loadCompareGui([{ status: 200, json: comparePayload() }]);

  // When
  gui.document.getElementById("bible1").value = "snp";
  gui.document.getElementById("bible2").value = "bg1875";
  gui.document.getElementById("book-select").value = "1";
  gui.document
    .getElementById("book-select")
    .dispatchEvent(new gui.window.Event("change", { bubbles: true }));
  gui.document.getElementById("chapter-select").value = "1";
  gui.document.getElementById("compare-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));

  // Then
  const rows = gui.document.querySelectorAll("#compare-body tr");
  assert.equal(rows.length, 3);
  const cells = rows[0].querySelectorAll("td");
  assert.equal(cells[0].textContent, "1");
  assert.equal(cells[1].textContent, "Ziemia była cicha.");
  assert.equal(cells[2].textContent, "Ziemia była głośna.");
  // missing verse -> placeholder cell (muted), not an empty cell
  assert.equal(rows[1].querySelectorAll("td")[2].textContent, "— brak —");
  assert.equal(rows[1].querySelectorAll("td")[2].className, "missing");
  assert.equal(rows[2].querySelectorAll("td")[1].textContent, "— brak —");
  // column headers carry the bible names
  assert.equal(gui.document.getElementById("head1").textContent, "Biblia SNP 2018");
  assert.equal(gui.document.getElementById("head2").textContent, "Biblia Gdańska 1875");
  // the request went to /api/compare with both bibles
  const call = gui.calls.find((c) => c.includes("/api/compare"));
  assert.equal(call.includes("bible1=snp"), true);
  assert.equal(call.includes("bible2=bg1875"), true);
});

// 2. CR-24 on the compare page: changing selects does NOT fire a request;
//    only "Pokaż" does.
test("cr32_selection_changes_do_not_fire_requests", async () => {
  // Given
  const gui = await loadCompareGui([{ status: 200, json: comparePayload() }]);

  // When
  gui.document.getElementById("bible2").value = "snp";
  gui.document
    .getElementById("bible2")
    .dispatchEvent(new gui.window.Event("change", { bubbles: true }));
  gui.document.getElementById("book-select").value = "2";
  gui.document
    .getElementById("book-select")
    .dispatchEvent(new gui.window.Event("change", { bubbles: true }));
  await new Promise((resolve) => setTimeout(resolve, 0));

  // Then
  assert.equal(gui.calls.filter((c) => c.includes("/api/compare")).length, 0);
  // the chapter list rebuilt for the new book (2 chapters)
  assert.equal(gui.document.getElementById("chapter-select").options.length, 2);

  // When
  gui.document.getElementById("chapter-select").value = "1";
  gui.document.getElementById("compare-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.calls.filter((c) => c.includes("/api/compare")).length, 1);
});

// 3. Opening a shared link restores the comparison from the URL.
test("cr32_url_restore_runs_the_comparison", async () => {
  // Given
  const url = "http://localhost:8080/compare.html?bible1=bg1875&bible2=snp&book=2&chapter=2";
  const gui = await loadCompareGui([{ status: 200, json: comparePayload() }], { url });

  // Then
  const call = gui.calls.find((c) => c.includes("/api/compare"));
  assert.equal(call, "/api/compare?bible1=bg1875&bible2=snp&book=2&chapter=2");
  assert.equal(gui.document.getElementById("bible1").value, "bg1875");
  assert.equal(gui.document.getElementById("book-select").value, "2");
  assert.equal(gui.document.getElementById("chapter-select").value, "2");
});

// 4. A confirmed comparison pushes the URL; popstate restores it.
test("cr32_pushstate_and_popstate", async () => {
  // Given
  const gui = await loadCompareGui([
    { status: 200, json: comparePayload() }, // first comparison
    { status: 200, json: comparePayload({ chapter: 2 }) }, // second
    { status: 200, json: comparePayload() }, // back -> first again
  ]);

  // When
  gui.document.getElementById("book-select").value = "1";
  gui.document
    .getElementById("book-select")
    .dispatchEvent(new gui.window.Event("change", { bubbles: true }));
  gui.document.getElementById("chapter-select").value = "1";
  gui.document.getElementById("compare-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.window.location.search.includes("bible1=snp"), true);
  assert.equal(gui.window.location.search.includes("chapter=1"), true);

  // When
  gui.document.getElementById("chapter-select").value = "2";
  gui.document.getElementById("compare-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.window.location.search.includes("chapter=2"), true);

  // When
  gui.window.history.back();
  await new Promise((resolve) => setTimeout(resolve, 20));

  // Then
  assert.equal(gui.window.location.search.includes("chapter=1"), true);
  assert.equal(gui.document.getElementById("chapter-select").value, "1");
  assert.equal(gui.calls.filter((c) => c.includes("/api/compare")).length, 3);
});

// 5. The "Szukaj" link carries the saved search query string (sessionStorage).
test("cr32_search_link_restores_search_query_string", async () => {
  // Given
  const gui = await loadCompareGui([]);
  gui.window.sessionStorage.setItem("wyszukaj:search-query", "?q=deszcz&match=forms");

  // When
  gui.window.restoreSearchLink();

  // Then
  const href = gui.document.getElementById("nav-search").getAttribute("href");
  assert.equal(href, "/?q=deszcz&match=forms"); // BUG-13: "/" not "/index.html"
});

// 6. A failed comparison keeps the table and shows the message (W-S-12).
test("cr32_error_keeps_table_and_shows_message", async () => {
  // Given
  const gui = await loadCompareGui([
    { status: 200, json: comparePayload() }, // successful comparison
    { status: 500 }, // the next one fails
  ]);
  // When
  gui.document.getElementById("book-select").value = "1";
  gui.document
    .getElementById("book-select")
    .dispatchEvent(new gui.window.Event("change", { bubbles: true }));
  gui.document.getElementById("chapter-select").value = "1";
  gui.document.getElementById("compare-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.document.querySelectorAll("#compare-body tr").length, 3);

  // When
  gui.document.getElementById("compare-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));

  // Then
  assert.equal(gui.document.getElementById("compare-status").hidden, false);
  assert.equal(gui.document.getElementById("compare-status-message").textContent.length > 0, true);
  assert.equal(gui.document.querySelectorAll("#compare-body tr").length, 3); // preserved
});

// 7. BUG-9 regression: the chapter list is ready right after the page loads
//    (the browser selects the first book without a change event) and
//    "Pokaż" works without touching the book select.
test("bug9_chapter_list_ready_on_load_and_submit_works", async () => {
  // Given
  const gui = await loadCompareGui([{ status: 200, json: comparePayload() }]);

  // Then
  const chapters = gui.document.getElementById("chapter-select");
  assert.equal(chapters.options.length, 2); // Rdz: chapters: 2 in the fixture
  assert.equal(gui.window.state.book, "1");
  assert.equal(chapters.value, "1"); // first chapter preselected

  // When
  gui.document.getElementById("compare-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));

  // Then
  assert.equal(gui.calls.filter((c) => c.includes("/api/compare")).length, 1);
  assert.equal(gui.document.querySelectorAll("#compare-body tr").length, 3);
});

// BUG-9: an incomplete selection shows a message — never a silent no-op.
test("bug9_incomplete_selection_shows_message_no_request", async () => {
  // Given
  const gui = await loadCompareGui([]); // no compare response queued

  // clear the chapter select to simulate "no chapter chosen"
  // When
  gui.document.getElementById("chapter-select").textContent = "";
  gui.document.getElementById("chapter-select").value = "";
  gui.document.getElementById("book-select").value = "";
  gui.document.getElementById("compare-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));

  // Then
  assert.equal(gui.document.getElementById("compare-status").hidden, false);
  assert.equal(
    gui.document.getElementById("compare-status-message").textContent,
    "Wybierz księgę i rozdział."
  );
  assert.equal(gui.calls.filter((c) => c.includes("/api/compare")).length, 0);
});
