"use strict";

// GUI DOM tests (node --test tests/ui/). Named after the bug/requirement
// they pin; see plan js-regression-protections.md and docs/BUGS-DONE.md (BUG-1).

const test = require("node:test");
const assert = require("node:assert/strict");

const {
  SERVER_ERROR,
  Deferred,
  chapterPayload,
  shapedVerse,
  resultsPayload,
  resultItem,
  loadGui,
} = require("./helpers.js");

const RDZ_1 = chapterPayload(1, "Księga Rodzaju", "Rdz", 1, [
  { verse: 1, text: "Ziemia była spokojna i cicha." },
  { verse: 3, text: "Wtedy wiatr powiedział: Niech przyjdzie deszcz!" },
]);
const WJ_1 = chapterPayload(2, "Księga Wyjścia", "Wj", 1, [
  { verse: 1, text: "Oto imiona sąsiadów." },
  { verse: 20, text: "Cień był nad chłopcem." },
]);

// 1. BUG-1 regression: rendering chapters one after another must never
//    throw (the hint element used to be destroyed by the first render).
test("bug1_regression_render_chapter_twice_then_back", async () => {
  // Given
  const gui = await loadGui([]);

  // When
  gui.window.renderChapter(RDZ_1, null);
  // Then
  assert.equal(gui.document.getElementById("chapter-title").textContent.includes("Rodzaju"), true);

  // When
  gui.window.renderChapter(WJ_1, null); // used to crash on the missing hint
  // Then
  assert.equal(gui.document.getElementById("chapter-title").textContent.includes("Wyjścia"), true);

  // When
  gui.window.renderChapter(RDZ_1, null);
  // Then
  assert.equal(gui.document.getElementById("chapter-title").textContent.includes("Rodzaju"), true);
  assert.equal(gui.document.querySelectorAll("#chapter-body .verse").length, 2);
});

// 2. Result-click flow: chapter follows the click; selection moves; list stays.
test("result_click_loads_chapter_and_moves_selection", async () => {
  // Given
  const gui = await loadGui([
    { status: 200, json: { status: "ok", chapter: RDZ_1 } }, // first hit's chapter
    { status: 200, json: { status: "ok", chapter: WJ_1 } }, // clicked result's chapter
  ]);
  const verses = [
    shapedVerse("p1", 1, 1, 3, "deszcz pierwszy"),
    shapedVerse("p2", 2, 1, 20, "tekst Wj"),
  ];
  // When
  gui.window.handleSearchResponse(
    resultsPayload([resultItem(1, 1, verses.slice(0, 1)), resultItem(2, 1, verses.slice(1))])
  );
  await new Promise((resolve) => setTimeout(resolve, 0)); // let the chapter fetch render

  // Then
  const results = gui.document.querySelectorAll(".result");
  assert.equal(results.length, 2);
  assert.equal(results[0].classList.contains("result--selected"), true); // first auto-selected
  assert.equal(gui.document.getElementById("chapter-title").textContent.includes("Rodzaju"), true);

  // When
  results[1].dispatchEvent(new gui.window.MouseEvent("click", { bubbles: true }));
  await new Promise((resolve) => setTimeout(resolve, 0)); // let the chapter fetch render

  // Then
  assert.equal(results[1].classList.contains("result--selected"), true);
  assert.equal(results[0].classList.contains("result--selected"), false);
  assert.equal(gui.document.getElementById("chapter-title").textContent.includes("Wyjścia"), true);
  assert.equal(gui.document.querySelectorAll(".result").length, 2); // list preserved (Z-S-5)
});

// 3. Chapter-fetch error: message + retry that re-issues the SAME request.
test("chapter_error_shows_message_and_retry_refetches", async () => {
  // Given
  const gui = await loadGui([
    { status: 500 }, // first chapter fetch fails
    { status: 200, json: { status: "ok", chapter: WJ_1 } }, // retry succeeds
  ]);

  // When
  await gui.window.ensureChapter(2, 1, 20);

  // Then
  const status = gui.document.getElementById("status");
  assert.equal(status.hidden, false);
  assert.equal(gui.document.getElementById("status-message").textContent, SERVER_ERROR);
  assert.equal(gui.document.getElementById("retry-button").hidden, false);
  // W-S-12: the failed chapter leaves the current view unchanged.
  assert.equal(gui.document.getElementById("chapter-title").textContent, "Rozdział");

  // When
  gui.document.getElementById("retry-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));

  // Then
  assert.equal(gui.document.getElementById("chapter-title").textContent.includes("Wyjścia"), true);
  assert.equal(gui.calls.length, 2);
  assert.equal(gui.calls[0], "/api/chapter?bible=snp&book=2&chapter=1");
  assert.equal(gui.calls[1], "/api/chapter?bible=snp&book=2&chapter=1");
});

// 4. Stale-response protection: the older response must not win.
test("stale_chapter_response_does_not_overwrite_newer", async () => {
  // Given
  const first = new Deferred();
  const second = new Deferred();
  const gui = await loadGui([
    { status: 200, deferred: first },
    { status: 200, deferred: second },
  ]);

  // When
  const promiseA = gui.window.ensureChapter(1, 1, null); // older request
  const promiseB = gui.window.ensureChapter(2, 1, null); // newer request

  second.resolve({ status: "ok", chapter: WJ_1 });
  await promiseB;
  first.resolve({ status: "ok", chapter: RDZ_1 }); // arrives late
  await promiseA;

  // Then
  assert.equal(gui.document.getElementById("chapter-title").textContent.includes("Wyjścia"), true);
});

// 5a. no_matches: empty list + suggestions; error keeps previous results.
test("no_matches_clears_list_and_shows_suggestions", async () => {
  // Given
  const gui = await loadGui([]);
  // When
  gui.window.handleSearchResponse(
    resultsPayload([resultItem(1, 1, [shapedVerse("p1", 1, 1, 1, "t")])])
  );
  // Then
  assert.equal(gui.document.querySelectorAll(".result").length, 1);

  // When
  gui.window.handleSearchResponse({
    status: "no_matches",
    suggestions: ["zmień tryb dopasowania"],
  });

  // Then
  assert.equal(gui.document.querySelectorAll(".result").length, 0);
  assert.equal(gui.document.getElementById("status-message").textContent, "nic nie znaleziono");
  assert.equal(gui.document.getElementById("status-suggestions").textContent.includes("tryb"), true);
});

// 5b. invalid_ref: message + suggestions, chapter untouched.
test("invalid_ref_shows_message_without_chapter_change", async () => {
  // Given
  const gui = await loadGui([{ status: 200, json: { status: "ok", chapter: RDZ_1 } }]);
  // When
  gui.window.handleSearchResponse({ status: "ok", type: "chapter_view", chapter: RDZ_1, highlight: null });

  // When
  gui.window.handleSearchResponse({
    status: "invalid_ref",
    message: "Nie ma takiego miejsca w tej księdze.",
    suggestions: ["sprawdź numer rozdziału"],
  });
  // Then
  assert.equal(gui.document.getElementById("status-message").textContent.includes("miejsca"), true);
  assert.equal(gui.document.getElementById("chapter-title").textContent.includes("Rodzaju"), true);
});

// 5c. chapter_view: single-column layout + highlight.
test("chapter_view_single_column_with_highlight", async () => {
  // Given
  const gui = await loadGui([]);
  // When
  gui.window.handleSearchResponse({
    status: "ok",
    type: "chapter_view",
    chapter: RDZ_1,
    highlight: 3,
  });
  // Then
  assert.equal(gui.document.getElementById("columns").classList.contains("columns--single"), true);
  const selected = gui.document.querySelectorAll(".verse--selected");
  assert.equal(selected.length, 1);
  assert.equal(selected[0].id, "b1-c1-v3");
});

// 6. Underlines: server offsets become mark.full / mark.dashed, in order.
test("underlines_render_full_and_dashed_marks_from_offsets", async () => {
  // Given
  const gui = await loadGui([]);
  const text = "Wiatr przyniósł deszcz";
  const verse = shapedVerse("p1", 1, 1, 3, text, [
    { start: 0, length: 5, style: "dashed" },
    { start: 16, length: 6, style: "full" },
  ]);
  // When
  gui.window.handleSearchResponse(resultsPayload([resultItem(1, 1, [verse])]));

  // Then
  const marks = gui.document.querySelectorAll(".result mark");
  assert.equal(marks.length, 2);
  assert.equal(marks[0].className, "dashed");
  assert.equal(marks[0].textContent, "Wiatr");
  assert.equal(marks[1].className, "full");
  assert.equal(marks[1].textContent, "deszcz");
});

// 7. NaN guard: a click on malformed data is ignored (no request, no selection).
test("click_with_missing_dataset_is_ignored", async () => {
  // Given
  const gui = await loadGui([]);
  const list = gui.document.getElementById("results-list");
  const broken = gui.document.createElement("article");
  broken.className = "result"; // no data-* attributes
  list.appendChild(broken);

  // When
  broken.dispatchEvent(new gui.window.MouseEvent("click", { bubbles: true }));

  // Then
  assert.equal(gui.calls.length, 0);
  assert.equal(broken.classList.contains("result--selected"), false);
});

// BUG-3: underlines carry a tooltip explaining the style (W-S-8).
test("bug3_underline_marks_have_title_tooltips", async () => {
  // Given
  const gui = await loadGui([]);
  const text = "Wiatr przyniósł deszcz";
  const verse = shapedVerse("p1", 1, 1, 3, text, [
    { start: 0, length: 5, style: "dashed" },
    { start: 16, length: 6, style: "full" },
  ]);
  // When
  gui.window.handleSearchResponse(resultsPayload([resultItem(1, 1, [verse])]));

  // Then
  const marks = gui.document.querySelectorAll(".result mark");
  assert.equal(marks[0].title, "dopasowanie po formie podstawowej (odmienione słowo)");
  assert.equal(marks[1].title, "dopasowanie dokładne");
});

// BUG-5: the legend survives chapter loads while dashed results are shown.
test("bug5_legend_survives_chapter_click_with_dashed_results", async () => {
  // Given
  const RDZ = chapterPayload(1, "Księga Rodzaju", "Rdz", 1, [{ verse: 1, text: "a" }]);
  const WJ = chapterPayload(2, "Księga Wyjścia", "Wj", 1, [{ verse: 20, text: "b" }]);
  const dashed = shapedVerse("p1", 1, 1, 3, "deszcz", [
    { start: 0, length: 9, style: "dashed" },
  ]);
  const plain = shapedVerse("p2", 2, 1, 20, "tekst");
  const gui = await loadGui([
    { status: 200, json: { status: "ok", chapter: RDZ } }, // first hit's chapter
    { status: 200, json: { status: "ok", chapter: WJ } }, // clicked result's chapter
  ]);
  // When
  gui.window.handleSearchResponse(
    resultsPayload([resultItem(1, 1, [dashed]), resultItem(2, 1, [plain])])
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.document.getElementById("status").hidden, false); // legend shown

  // When
  gui.document.querySelectorAll(".result")[1].dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));

  // Dashed results are still displayed, so the legend must stay (W-S-8).
  // Then
  assert.equal(gui.document.querySelectorAll(".result mark.dashed").length > 0, true);
  assert.equal(gui.document.getElementById("status").hidden, false);
  assert.equal(gui.document.getElementById("legend").hidden, false);
});

// BUG-5: without reduced-certainty results the status area still hides.
test("bug5_status_hides_after_chapter_click_without_dashed_results", async () => {
  // Given
  const RDZ = chapterPayload(1, "Księga Rodzaju", "Rdz", 1, [{ verse: 1, text: "a" }]);
  const WJ = chapterPayload(2, "Księga Wyjścia", "Wj", 1, [{ verse: 20, text: "b" }]);
  const gui = await loadGui([
    { status: 200, json: { status: "ok", chapter: RDZ } },
    { status: 200, json: { status: "ok", chapter: WJ } },
  ]);
  // When
  gui.window.showStatus({ legend: true }); // legend-only, no dashed results
  gui.window.handleSearchResponse(
    resultsPayload([resultItem(1, 1, [shapedVerse("p1", 1, 1, 3, "tekst")])])
  );
  await new Promise((resolve) => setTimeout(resolve, 0));

  gui.document.querySelectorAll(".result")[0].dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));

  // Then
  assert.equal(gui.document.getElementById("status").hidden, true);
});

// CR-12: the third (dashed) underline style renders with its own tooltip.
test("cr12_dashed_underline_renders_with_tooltip", async () => {
  // Given
  const gui = await loadGui([]);
  const text = "po czym zagrzebał";
  const verse = shapedVerse("p1", 2, 12, 12, text, [
    { start: 3, length: 4, style: "dashed" },
  ]);
  // When
  gui.window.handleSearchResponse(resultsPayload([resultItem(2, 12, [verse])]));

  // Then
  const marks = gui.document.querySelectorAll(".result mark");
  assert.equal(marks.length, 1);
  assert.equal(marks[0].className, "dashed");
  assert.equal(marks[0].textContent, "czym");
  assert.equal(marks[0].title, "dopasowanie po formie podstawowej (odmienione słowo)");
});

// CR-12 (W-S-8, BUG-5 pattern): dashed-only results show the legend, and it
// survives a chapter reload; results without reduced-certainty marks hide it.
test("cr12_legend_shows_for_dashed_results_and_survives_chapter_click", async () => {
  // Given
  const RDZ = chapterPayload(1, "Księga Rodzaju", "Rdz", 2, [{ verse: 3, text: "a" }]);
  const WJ = chapterPayload(2, "Księga Wyjścia", "Wj", 12, [{ verse: 12, text: "b" }]);
  const dashed = shapedVerse("p1", 1, 2, 3, "czego", [
    { start: 0, length: 5, style: "dashed" },
  ]);
  const plain = shapedVerse("p2", 2, 12, 12, "czym", [
    { start: 0, length: 4, style: "full" },
  ]);
  const gui = await loadGui([
    { status: 200, json: { status: "ok", chapter: RDZ } },
    { status: 200, json: { status: "ok", chapter: WJ } },
  ]);
  // When
  gui.window.handleSearchResponse(
    resultsPayload([resultItem(1, 2, [dashed]), resultItem(2, 12, [plain])])
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.document.getElementById("legend").hidden, false);
  assert.equal(gui.document.getElementById("legend").textContent.includes("kreskowane"), true);

  // When
  gui.document.querySelectorAll(".result")[1].dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.document.querySelectorAll(".result mark.dashed").length, 1);
  assert.equal(gui.document.getElementById("status").hidden, false);
});

// CR-17: capped counters show the "+" lower-bound marker while paging uses
// the real numbers.
test("cr17_capped_counters_show_lower_bound_marker", async () => {
  // Given
  const gui = await loadGui([]);
  const verse = shapedVerse("p1", 1, 1, 1, "deszcz");
  // When
  gui.window.handleSearchResponse(
    resultsPayload(
      [resultItem(1, 1, [verse])],
      { verses: 10000, fragments: 1200 },
      { page: 1, total_pages: 400 },
      true
    )
  );

  // Then
  assert.equal(
    gui.document.getElementById("result-count").textContent,
    "znaleziono: 10 000+ wersetów w 1 200+ fragmentach"
  );
  assert.equal(gui.document.getElementById("results-title").textContent, "WYNIKI · 10 000+");
  assert.equal(gui.document.getElementById("page-info").textContent, "strona 1 z 400+ stron");
  assert.equal(gui.window.state.totalPages, 400);

  // When
  gui.window.handleSearchResponse(
    resultsPayload([resultItem(1, 1, [verse])], { verses: 23, fragments: 2 }, { page: 1, total_pages: 2 })
  );
  // Then
  assert.equal(
    gui.document.getElementById("result-count").textContent,
    "znaleziono: 23 wersety w 2 fragmentach"
  );
  assert.equal(gui.document.getElementById("page-info").textContent, "strona 1 z 2");
});

// ISSUE-2: the counter line uses correct Polish plural forms.
test("issue2_counter_uses_polish_plural_forms", async () => {
  // Given
  const gui = await loadGui([]);
  const mk = (pid, v) => shapedVerse(pid, 1, 1, v, "t");

  // When
  gui.window.handleSearchResponse(
    resultsPayload([resultItem(1, 1, [mk("p1", 1)])], { verses: 1, fragments: 1 })
  );
  // Then
  assert.equal(
    gui.document.getElementById("result-count").textContent,
    "znaleziono: 1 werset w 1 fragmencie"
  );

  // When
  gui.window.handleSearchResponse(
    resultsPayload(
      [resultItem(1, 1, [mk("p1", 1), mk("p2", 2), mk("p3", 3)])],
      { verses: 23, fragments: 2 }
    )
  );
  // Then
  assert.equal(
    gui.document.getElementById("result-count").textContent,
    "znaleziono: 23 wersety w 2 fragmentach"
  );

  // When
  gui.window.handleSearchResponse(
    resultsPayload([resultItem(1, 1, [mk("p1", 1)])], { verses: 112, fragments: 5 })
  );
  // Then
  assert.equal(
    gui.document.getElementById("result-count").textContent,
    "znaleziono: 112 wersetów w 5 fragmentach"
  );
});

// ISSUE-8: a successful chapter load clears a stale error message.
test("issue8_successful_chapter_load_clears_stale_error", async () => {
  // Given
  const WJ = chapterPayload(2, "Księga Wyjścia", "Wj", 1, [{ verse: 20, text: "b" }]);
  const gui = await loadGui([{ status: 200, json: { status: "ok", chapter: WJ } }]);

  // An earlier failure left the error + retry status on screen.
  // When
  gui.window.showStatus({ message: SERVER_ERROR, error: true, retry: true });

  // The user clicks a result; this time the chapter loads successfully.
  // When
  await gui.window.ensureChapter(2, 1, 20);

  // Then
  assert.equal(gui.document.getElementById("chapter-title").textContent.includes("Wyjścia"), true);
  assert.equal(gui.document.getElementById("status").hidden, true); // error gone
});

// BUG-10 (unit level: tests/ui only renders): the backend groups by chapter
// (see tests/unit/test_search_shaping.py); here: the render does not
// duplicate or reorder verses from pre-grouped items.
test("bug10_render_keeps_backend_grouping", async () => {
  // Given
  const gui = await loadGui([]);
  // When
  gui.window.handleSearchResponse(
    resultsPayload(
      [
        resultItem(1, 1, [shapedVerse("p1", 1, 1, 3, "a"), shapedVerse("p2", 1, 1, 5, "b")]),
        resultItem(2, 1, [shapedVerse("p3", 2, 1, 20, "c")]),
      ],
      { verses: 3, fragments: 2 },
      { page: 1, total_pages: 1 }
    )
  );

  // Then
  assert.equal(gui.document.querySelectorAll(".result-group").length, 2);
  assert.equal(gui.document.querySelectorAll(".result").length, 3);
});

// CR-23: two-position match switch drives state.match; both option
// checkboxes are visible only for the exact mode; requests go via the
// button (CR-24).
test("cr23_match_switch_updates_state_query_and_option_visibility", async () => {
  // Given
  const gui = await loadGui([]);
  gui.document.getElementById("query-input").value = "deszcz";

  // Then
  const buttons = gui.document.querySelectorAll(".mode");
  assert.equal(buttons.length, 2);
  assert.equal(buttons[0].dataset.match, "exact");
  assert.equal(buttons[0].classList.contains("mode--active"), true);
  // both options active on exact by default (CR-27: visible in both modes)
  assert.equal(gui.document.getElementById("case-option").hidden, false);
  assert.equal(gui.document.getElementById("diacritics-option").hidden, false);
  assert.equal(gui.document.getElementById("ignore-case").disabled, false);
  assert.equal(gui.document.getElementById("ignore-diacritics").disabled, false);

  // switch to forms: state.match updates; options stay VISIBLE but disabled
  // (CR-27) with the mode's fixed semantics; NO request (CR-24)
  // When
  buttons[1].dispatchEvent(new gui.window.MouseEvent("click", { bubbles: true }));
  await new Promise((resolve) => setTimeout(resolve, 0));

  // Then
  assert.equal(gui.window.state.match, "forms");
  assert.equal(buttons[1].classList.contains("mode--active"), true);
  assert.equal(gui.document.getElementById("case-option").hidden, false);
  assert.equal(gui.document.getElementById("diacritics-option").hidden, false);
  assert.equal(gui.document.getElementById("ignore-case").disabled, true);
  assert.equal(gui.document.getElementById("ignore-diacritics").disabled, true);
  assert.equal(gui.document.getElementById("ignore-case").checked, true);
  assert.equal(gui.document.getElementById("ignore-diacritics").checked, false);
  assert.equal(
    gui.document.getElementById("case-option").classList.contains("case-option--disabled"),
    true
  );
  assert.equal(gui.calls.filter((c) => c.includes("/api/search")).length, 0);

  // confirm: one request with the forms mode, no options
  // When
  gui.document.getElementById("search-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  const searchCalls = gui.calls.filter((c) => c.includes("/api/search"));
  // Then
  assert.equal(searchCalls.length, 1);
  assert.equal(searchCalls[0].includes("match=forms"), true);
  assert.equal(searchCalls[0].includes("ignore_case"), false);
  assert.equal(searchCalls[0].includes("ignore_diacritics"), false);

  // back to exact: checkboxes become active again; values are sent on confirm
  // When
  buttons[0].dispatchEvent(new gui.window.MouseEvent("click", { bubbles: true }));
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.document.getElementById("case-option").hidden, false);
  assert.equal(gui.document.getElementById("diacritics-option").hidden, false);
  assert.equal(gui.document.getElementById("ignore-case").disabled, false);
  assert.equal(gui.document.getElementById("ignore-diacritics").disabled, false);
  // When
  gui.document.getElementById("ignore-case").checked = true;
  gui.document
    .getElementById("ignore-case")
    .dispatchEvent(new gui.window.Event("change", { bubbles: true }));
  gui.document.getElementById("ignore-diacritics").checked = true;
  gui.document
    .getElementById("ignore-diacritics")
    .dispatchEvent(new gui.window.Event("change", { bubbles: true }));
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.calls.filter((c) => c.includes("/api/search")).length, 1);
  // When
  gui.document.getElementById("search-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  const last = gui.calls.filter((c) => c.includes("/api/search")).pop();
  // Then
  assert.equal(last.includes("ignore_case=true"), true);
  assert.equal(last.includes("ignore_diacritics=true"), true);
});

// CR-24: parameter changes only update the state — NO requests; the search
// is confirmed explicitly with the "Szukaj" button.
test("cr24_parameter_changes_do_not_trigger_search", async () => {
  // Given
  const gui = await loadGui([]);
  gui.document.getElementById("query-input").value = "deszcz";

  // switch to forms: state updates, no request
  // When
  const buttons = gui.document.querySelectorAll(".mode");
  buttons[1].dispatchEvent(new gui.window.MouseEvent("click", { bubbles: true }));
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.window.state.match, "forms");
  // checkboxes and filters: state only, no request
  // When
  gui.document.getElementById("ignore-case").checked = true;
  gui.document
    .getElementById("ignore-case")
    .dispatchEvent(new gui.window.Event("change", { bubbles: true }));
  gui.document.getElementById("testament-filter").value = "Nowy Testament";
  gui.document
    .getElementById("testament-filter")
    .dispatchEvent(new gui.window.Event("change", { bubbles: true }));
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.window.state.ignoreCase, true);
  assert.equal(gui.window.state.testament, "Nowy Testament");
  assert.equal(gui.calls.filter((c) => c.includes("/api/search")).length, 0);
  // option visibility synced per mode (CR-27: visible but disabled in formy)
  assert.equal(gui.document.getElementById("case-option").hidden, false);
  assert.equal(gui.document.getElementById("diacritics-option").hidden, false);
  assert.equal(gui.document.getElementById("ignore-case").disabled, true);
  assert.equal(gui.document.getElementById("ignore-diacritics").disabled, true);

  // confirm: one request with ALL parameters, page 1; the exact-only
  // options are NOT sent with forms (CR-27 guard, the API would 400)
  // When
  gui.document.getElementById("search-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  const calls = gui.calls.filter((c) => c.includes("/api/search"));
  // Then
  assert.equal(calls.length, 1);
  assert.equal(calls[0].includes("match=forms"), true);
  assert.equal(calls[0].includes("ignore_case"), false);
  assert.equal(calls[0].includes("testament=Nowy+Testament"), true);
  assert.equal(calls[0].includes("page=1"), true);
});

// CR-26: the Bible select is populated from /api/bibles; the first option
// is preselected (the API has no default bible).
test("cr26_bible_select_populated_and_first_preselected", async () => {
  // Given
  const gui = await loadGui([]);

  // Then
  const select = gui.document.getElementById("bible-filter");
  assert.equal(select.options.length, 2);
  assert.equal(select.value, "snp");
  assert.equal(select.options[0].textContent, "Biblia SNP 2018");
  assert.equal(select.options[1].textContent, "Biblia Gdańska 1875");
  assert.equal(gui.window.state.bible, "snp");
});

// CR-26 + CR-24: changing the bible only updates the state — no request.
test("cr26_bible_change_updates_state_without_request", async () => {
  // Given
  const gui = await loadGui([]);

  // When
  gui.document.getElementById("bible-filter").value = "bg1875";
  gui.document
    .getElementById("bible-filter")
    .dispatchEvent(new gui.window.Event("change", { bubbles: true }));
  await new Promise((resolve) => setTimeout(resolve, 0));

  // Then
  assert.equal(gui.window.state.bible, "bg1875");
  assert.equal(gui.calls.filter((c) => c.includes("/api/search")).length, 0);
});

// CR-26: search AND chapter requests always carry bible=.
test("cr26_search_and_chapter_requests_carry_bible", async () => {
  // Given
  const gui = await loadGui([
    { status: 200, json: resultsPayload([resultItem(1, 1, [shapedVerse("p1", 1, 1, 3, "t")])]) },
    { status: 200, json: { status: "ok", chapter: RDZ_1 } }, // first hit's chapter
  ]);
  // When
  gui.document.getElementById("query-input").value = "deszcz";
  gui.document.getElementById("search-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));

  // Then
  const search = gui.calls.find((c) => c.includes("/api/search"));
  const chapter = gui.calls.find((c) => c.includes("/api/chapter"));
  assert.equal(search.includes("bible=snp"), true);
  assert.equal(chapter.includes("bible=snp"), true);

  // after switching to bg1875 and confirming, the next search carries it
  // When
  gui.document.getElementById("bible-filter").value = "bg1875";
  gui.document
    .getElementById("bible-filter")
    .dispatchEvent(new gui.window.Event("change", { bubbles: true }));
  gui.queue.push({ status: 200, json: resultsPayload([]) });
  gui.document.getElementById("search-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  const second = gui.calls.filter((c) => c.includes("/api/search")).pop();
  // Then
  assert.equal(second.includes("bible=bg1875"), true);
});

// CR-28: every verse in the results list carries a relative relevance
// label with a tooltip; the chapter view has none.
test("cr28_relevance_label_with_tooltip_on_results_only", async () => {
  // Given
  const gui = await loadGui([]);
  const verse = shapedVerse("p1", 1, 1, 3, "tekst", [], 73);
  // When
  gui.window.handleSearchResponse(resultsPayload([resultItem(1, 1, [verse])]));

  // Then
  const label = gui.document.querySelector(".result .relevance");
  assert.equal(label.textContent, "73%");
  assert.equal(label.title.includes("100%"), true);

  // chapter view (right column) stays clean
  // When
  gui.window.handleSearchResponse({
    status: "ok",
    type: "chapter_view",
    chapter: RDZ_1,
    highlight: 3,
  });
  // Then
  assert.equal(gui.document.querySelectorAll("#chapter-body .relevance").length, 0);
});

// CR-28: a missing/invalid relevance field renders no label (no "NaN%").
test("cr28_missing_relevance_renders_no_label", async () => {
  // Given
  const gui = await loadGui([]);
  const verse = shapedVerse("p1", 1, 1, 3, "tekst");
  delete verse.relevance;
  // When
  gui.window.handleSearchResponse(resultsPayload([resultItem(1, 1, [verse])]));

  // Then
  assert.equal(gui.document.querySelector(".result .relevance"), null);
});

// CR-27: the user's option choices survive dokładnie -> formy -> dokładnie.
test("cr27_user_choice_survives_roundtrip_through_forms_mode", async () => {
  // Given
  const gui = await loadGui([]);
  gui.document.getElementById("ignore-case").checked = true;
  gui.document
    .getElementById("ignore-case")
    .dispatchEvent(new gui.window.Event("change", { bubbles: true }));
  gui.document.getElementById("ignore-diacritics").checked = true;
  gui.document
    .getElementById("ignore-diacritics")
    .dispatchEvent(new gui.window.Event("change", { bubbles: true }));
  const buttons = gui.document.querySelectorAll(".mode");

  // to formy: checkboxes show the mode's fixed semantics, state untouched
  // When
  buttons[1].dispatchEvent(new gui.window.MouseEvent("click", { bubbles: true }));
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.window.state.ignoreCase, true);
  assert.equal(gui.window.state.ignoreDiacritics, true);
  assert.equal(gui.document.getElementById("ignore-case").checked, true); // fixed display
  assert.equal(gui.document.getElementById("ignore-diacritics").checked, false);

  // back to dokładnie: both active again, user's choice restored
  // When
  buttons[0].dispatchEvent(new gui.window.MouseEvent("click", { bubbles: true }));
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.document.getElementById("ignore-case").disabled, false);
  assert.equal(gui.document.getElementById("ignore-diacritics").disabled, false);
  assert.equal(gui.document.getElementById("ignore-case").checked, true);
  assert.equal(gui.document.getElementById("ignore-diacritics").checked, true);
  assert.equal(
    gui.document.getElementById("case-option").classList.contains("case-option--disabled"),
    false
  );
});

// CR-27: a search in "formy" never sends the exact-only options, even when
// the user set them in "dokładnie" (the API would reject with HTTP 400).
test("cr27_forms_search_omits_exact_only_options", async () => {
  // Given
  const gui = await loadGui([{ status: 200, json: resultsPayload([]) }]);
  gui.document.getElementById("ignore-case").checked = true;
  gui.document
    .getElementById("ignore-case")
    .dispatchEvent(new gui.window.Event("change", { bubbles: true }));
  gui.document.getElementById("ignore-diacritics").checked = true;
  gui.document
    .getElementById("ignore-diacritics")
    .dispatchEvent(new gui.window.Event("change", { bubbles: true }));
  gui.document.querySelectorAll(".mode")[1].dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  // When
  gui.document.getElementById("query-input").value = "deszcz";
  gui.document.getElementById("search-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));

  const call = gui.calls.find((c) => c.includes("/api/search"));
  // Then
  assert.equal(call.includes("match=forms"), true);
  assert.equal(call.includes("ignore_case"), false);
  assert.equal(call.includes("ignore_diacritics"), false);
});

// ---- CR-31: shareable URLs -------------------------------------------------

const RESULTS_ONE = () =>
  resultsPayload([resultItem(1, 1, [shapedVerse("p1", 1, 1, 3, "deszcz")])]);
const RESULTS_TWO = () =>
  resultsPayload([
    resultItem(1, 1, [shapedVerse("p1", 1, 1, 3, "a")]),
    resultItem(2, 1, [shapedVerse("p2", 2, 1, 20, "b")]),
  ]);

// Szukaj pushes a new history entry with the confirmed state; defaults omitted.
test("cr31_search_pushes_url_with_defaults_omitted", async () => {
  // Given
  const gui = await loadGui([{ status: 200, json: RESULTS_ONE() }]);
  gui.document.getElementById("query-input").value = "deszcz";
  // When
  gui.document.getElementById("search-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.window.location.search, "?q=deszcz");
  assert.equal(gui.calls.filter((c) => c.includes("/api/search")).length, 1);
  // copy button enabled after the first confirmed search
  assert.equal(gui.document.getElementById("copy-link").disabled, false);
});

// Pagination pushes page=2; mode/params land in the URL when non-default.
test("cr31_pagination_pushes_page_and_options", async () => {
  // Given
  const gui = await loadGui([
    { status: 200, json: resultsPayload([resultItem(1, 1, [shapedVerse("p1", 1, 1, 3, "a")])],
      { verses: 9, fragments: 2 }, { page: 1, total_pages: 2 }) },
    { status: 200, json: { status: "ok", chapter: RDZ_1 } }, // first hit's chapter
    { status: 200, json: resultsPayload([resultItem(1, 2, [shapedVerse("p2", 1, 2, 4, "b")])],
      { verses: 9, fragments: 2 }, { page: 2, total_pages: 2 }) },
  ]);
  // When
  gui.document.getElementById("query-input").value = "deszcz";
  gui.document.getElementById("ignore-case").checked = true;
  gui.document
    .getElementById("ignore-case")
    .dispatchEvent(new gui.window.Event("change", { bubbles: true }));
  gui.document.getElementById("search-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.window.location.search.includes("ignore_case=true"), true);
  assert.equal(gui.window.location.search.includes("page=1"), false); // default omitted

  // When
  gui.window.state.totalPages = 2;
  gui.document.getElementById("next-page").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.window.location.search.includes("page=2"), true);
  assert.equal(gui.calls.filter((c) => c.includes("page=2")).length >= 1, true);
});

// Result click: replaceState adds sel WITHOUT growing the history.
test("cr31_result_click_replaces_sel_without_history_growth", async () => {
  // Given
  const gui = await loadGui([
    { status: 200, json: RESULTS_TWO() }, // search results
    { status: 200, json: { status: "ok", chapter: RDZ_1 } }, // first hit's chapter
    { status: 200, json: { status: "ok", chapter: WJ_1 } }, // clicked result's chapter
  ]);
  gui.document.getElementById("query-input").value = "deszcz";
  const before = gui.window.history.length;
  // When
  gui.document.getElementById("search-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  const afterSearch = gui.window.history.length;

  gui.document.querySelectorAll(".result")[1].dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.window.location.search.includes("sel=2%2C1%2C20"), true);
  assert.equal(gui.window.history.length, afterSearch); // replace, not push
  assert.equal(afterSearch, before + 1); // only the search pushed
});

// Opening a shared link: form filled, auto-search, sel selects the verse.
test("cr31_opening_link_restores_state_and_runs_search", async () => {
  // Given
  const url = "http://localhost:8080/?q=deszcz&match=forms&bible=bg1875&page=2&sel=2,1,20";
  const gui = await loadGui([
    { status: 200, json: resultsPayload([resultItem(2, 1, [shapedVerse("p2", 2, 1, 20, "b")])],
      { verses: 9, fragments: 1 }, { page: 2, total_pages: 2 }) },
    { status: 200, json: { status: "ok", chapter: WJ_1 } },
  ], { url });

  // Then
  const search = gui.calls.find((c) => c.includes("/api/search"));
  assert.equal(search.includes("q=deszcz"), true);
  assert.equal(search.includes("match=forms"), true);
  assert.equal(search.includes("bible=bg1875"), true);
  assert.equal(search.includes("page=2"), true);
  assert.equal(gui.window.state.match, "forms");
  assert.equal(gui.window.state.bible, "bg1875");
  assert.equal(gui.window.state.selected && gui.window.state.selected.verse, 20);

  // When
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  const chapterCall = gui.calls.find((c) => c.includes("/api/chapter"));
  assert.equal(chapterCall.includes("bible=bg1875"), true);
  assert.equal(chapterCall.includes("book=2"), true);
});

// Malformed numeric params are ignored (NaN defense), the search still runs.
test("cr31_bad_params_are_ignored", async () => {
  // Given
  const url = "http://localhost:8080/?q=deszcz&page=abc&sel=x,y&book=zz&bible=nieznany";
  const gui = await loadGui([{ status: 200, json: RESULTS_ONE() }], { url });

  // Then
  const search = gui.calls.find((c) => c.includes("/api/search"));
  assert.equal(search.includes("page=1"), true); // fallback to page 1
  assert.equal(search.includes("bible=nieznany"), false); // unknown -> default
  // malformed sel dropped -> the first hit is auto-selected (UC-S-1)
  assert.equal(gui.window.state.selected.book, 1);
  assert.equal(gui.window.state.selected.chapter, 1);
  assert.equal(gui.window.state.selected.verse, 3);
  assert.equal(gui.window.state.book, ""); // non-numeric book ignored
});

// Back/Forward: popstate restores the previous search (re-fetch).
test("cr31_popstate_restores_previous_search", async () => {
  // Given
  const gui = await loadGui([
    { status: 200, json: RESULTS_ONE() }, // search A
    { status: 200, json: { status: "ok", chapter: RDZ_1 } },
    { status: 200, json: resultsPayload([resultItem(2, 1, [shapedVerse("p2", 2, 1, 20, "b")])]) }, // search B
    { status: 200, json: { status: "ok", chapter: WJ_1 } },
    { status: 200, json: RESULTS_ONE() }, // back -> search A again
    { status: 200, json: { status: "ok", chapter: RDZ_1 } },
  ]);
  // When
  gui.document.getElementById("query-input").value = "deszcz";
  gui.document.getElementById("search-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));

  gui.document.getElementById("query-input").value = "mgła";
  gui.document.getElementById("search-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui.window.location.search.includes("q=mg%C5%82a"), true);

  // When
  gui.window.history.back();
  await new Promise((resolve) => setTimeout(resolve, 20)); // popstate is async

  // Then
  assert.equal(gui.window.location.search.includes("q=deszcz"), true);
  assert.equal(gui.document.getElementById("query-input").value, "deszcz");
  const searches = gui.calls.filter((c) => c.includes("/api/search"));
  assert.equal(searches.length, 3); // A, B, and A restored
  assert.equal(searches[2].includes("q=deszcz"), true);
});

// "Kopiuj link": clipboard success -> confirmation; failure -> fallback.
test("cr31_copy_link_clipboard_success_and_fallback", async () => {
  // Given
  const written = [];
  const gui = await loadGui(
    [{ status: 200, json: RESULTS_ONE() }],
    { clipboard: { writeText: (text) => { written.push(text); return Promise.resolve(); } } }
  );
  // When
  gui.document.getElementById("query-input").value = "deszcz";
  gui.document.getElementById("search-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));

  gui.document.getElementById("copy-link").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));

  // Then
  assert.equal(written.length, 1);
  assert.equal(written[0].includes("q=deszcz"), true);
  assert.equal(written[0].startsWith("http://localhost:8080/"), true);
  assert.equal(gui.document.getElementById("copy-status").textContent.includes("Skopiowano"), true);
  assert.equal(gui.document.getElementById("copy-fallback").hidden, true);
});

test("cr31_copy_link_fallback_on_rejection_and_missing_api", async () => {
  // Given
  const gui = await loadGui(
    [{ status: 200, json: RESULTS_ONE() }],
    { clipboard: { writeText: () => Promise.reject(new TypeError("denied")) } }
  );
  gui.document.getElementById("query-input").value = "deszcz";
  gui.document.getElementById("search-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));

  gui.document.getElementById("copy-link").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));

  // no silent failure: the fallback field shows the URL, nothing throws
  // Then
  assert.equal(gui.document.getElementById("copy-fallback").hidden, false);
  assert.equal(gui.document.getElementById("copy-url").value.includes("q=deszcz"), true);

  // and with NO Clipboard API at all (insecure context): same fallback
  // Given
  const gui2 = await loadGui([{ status: 200, json: RESULTS_ONE() }]);
  gui2.document.getElementById("query-input").value = "deszcz";
  // When
  gui2.document.getElementById("search-button").dispatchEvent(
    new gui2.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  gui2.document.getElementById("copy-link").dispatchEvent(
    new gui2.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  // Then
  assert.equal(gui2.document.getElementById("copy-fallback").hidden, false);
  assert.equal(gui2.document.getElementById("copy-url").value.includes("q=deszcz"), true);
});

// CR-24 + CR-31: unconfirmed changes never touch the URL.
test("cr31_unconfirmed_changes_do_not_touch_url", async () => {
  // Given
  const gui = await loadGui([{ status: 200, json: RESULTS_ONE() }]);
  gui.document.getElementById("query-input").value = "deszcz";
  // When
  gui.document.getElementById("search-button").dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 0));
  const urlBefore = gui.window.location.search;

  // unconfirmed: mode switch, filters, checkbox — no URL change (CR-24)
  // When
  gui.document.querySelectorAll(".mode")[1].dispatchEvent(
    new gui.window.MouseEvent("click", { bubbles: true })
  );
  gui.document.getElementById("testament-filter").value = "Nowy Testament";
  gui.document
    .getElementById("testament-filter")
    .dispatchEvent(new gui.window.Event("change", { bubbles: true }));
  await new Promise((resolve) => setTimeout(resolve, 0));

  // Then
  assert.equal(gui.window.location.search, urlBefore);
  assert.equal(gui.calls.filter((c) => c.includes("/api/search")).length, 1);
});
