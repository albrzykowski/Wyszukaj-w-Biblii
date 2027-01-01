/* Comparison page (CR-32): verse-by-verse table of two translations.
 * Vanilla JS, no frameworks (D-S-8). The backend merges the two chapters
 * from the bibles' own collections — Qdrant is the only source of truth.
 * UI texts are Polish; code and comments are English (project rule).
 */
"use strict";

// ---- State (Z-S-5: always visible, preserved across actions) -------------

var state = {
  bible1: "", // confirmed selections (CR-24: applied on "Pokaż")
  bible2: "",
  book: "",
  chapter: "",
  bibles: [], // {id, name} from /api/bibles (validation + column headers)
  books: [], // from /api/books (chapter counts for the chapter select)
  lastQuery: null, // confirmed compare params (URL sync + retry)
};

// ---- Data loading ----------------------------------------------------------

function loadBiblesForCompare() {
  return fetchJson("/api/bibles").then(function (data) {
    if (data.status !== "ok") return;
    state.bibles = data.bibles || [];
    fillBibleSelect($("bible1"), state.bibles);
    fillBibleSelect($("bible2"), state.bibles);
    // defaults: the first two translations (no API default exists)
    if (state.bibles.length > 0 && !state.bible1) {
      state.bible1 = state.bibles[0].id;
      $("bible1").value = state.bible1;
    }
    if (state.bibles.length > 1 && !state.bible2) {
      state.bible2 = state.bibles[1].id;
      $("bible2").value = state.bible2;
    }
  });
}

function loadBooksForCompare() {
  return fetchJson("/api/books").then(function (data) {
    if (data.status !== "ok") return;
    state.books = data.books || [];
    fillBookSelect($("book-select"), state.books);
    // BUG-9: the browser selects the first book WITHOUT a change event,
    // so the chapter list must be built here, not only in the handler.
    if (!state.book && state.books.length > 0) {
      state.book = String(state.books[0].number);
      fillChapterSelect(state.book, null);
    }
  });
}

function chapterCountFor(bookNumber) {
  for (var i = 0; i < state.books.length; i++) {
    if (String(state.books[i].number) === String(bookNumber)) {
      return Number(state.books[i].chapters) || 0;
    }
  }
  return 0;
}

function bibleName(bibleId) {
  for (var i = 0; i < state.bibles.length; i++) {
    if (state.bibles[i].id === bibleId) return state.bibles[i].name;
  }
  return bibleId;
}

function fillChapterSelect(bookNumber, selected) {
  // Rebuilt per book (W-S-2 step 5: counts from the books table).
  var select = $("chapter-select");
  var count = chapterCountFor(bookNumber);
  var fragment = document.createDocumentFragment();
  for (var number = 1; number <= count; number++) {
    var option = document.createElement("option");
    option.value = String(number);
    option.textContent = "Rozdział: " + number;
    fragment.appendChild(option);
  }
  select.textContent = "";
  select.appendChild(fragment);
  if (selected && selected >= 1 && selected <= count) {
    select.value = String(selected);
  }
}

// ---- Comparison -----------------------------------------------------------

function compareUrl(params) {
  var query = new URLSearchParams();
  query.set("bible1", params.bible1);
  query.set("bible2", params.bible2);
  query.set("book", String(params.book));
  query.set("chapter", String(params.chapter));
  return "/api/compare?" + query.toString();
}

function fetchCompare(params) {
  return fetchJson(compareUrl(params));
}

// ---- Rendering (BUG-1 rules: only #compare-body is wiped) -----------------

function cell(text, className) {
  var td = document.createElement("td");
  td.className = className;
  td.textContent = text;
  return td;
}

function textCell(text, present) {
  if (!present) return cell("— brak —", "missing");
  return cell(text, "verse-text");
}

function renderCompare(compare) {
  $("compare-title").textContent =
    compare.book_name + " · rozdział " + compare.chapter;
  $("head1").textContent = bibleName(compare.bible1);
  $("head2").textContent = bibleName(compare.bible2);

  var body = $("compare-body");
  var fragment = document.createDocumentFragment();
  (compare.verses || []).forEach(function (row) {
    var tr = document.createElement("tr");
    tr.appendChild(cell(String(row.verse), "verse-number"));
    tr.appendChild(textCell(row.text1, row.in1));
    tr.appendChild(textCell(row.text2, row.in2));
    fragment.appendChild(tr);
  });
  body.textContent = "";
  body.appendChild(fragment);
  $("compare-table").hidden = false;
  $("compare-hint").hidden = true;
  if (!(compare.verses || []).length) {
    showStatus("Ten rozdział jest pusty w obu przekładach.");
  }
}

function showStatus(message) {
  var status = $("compare-status");
  status.hidden = false;
  $("compare-status-message").textContent = message;
}

function hideStatus() {
  $("compare-status").hidden = true;
}

function showCompare(params) {
  state.lastQuery = params;
  return fetchCompare(params).then(function (data) {
    if (data.status === "ok") {
      hideStatus();
      renderCompare(data.compare);
      return;
    }
    // W-S-12: the failed comparison leaves the current table; the message
    // names the problem (400 validations arrive with the server's text).
    showStatus(data.message || "Nie udało się pobrać porównania.");
  });
}

// ---- URL sync (CR-31 pattern on the comparison page) ----------------------

function parseCompareParams(params) {
  // Returns the confirmed-compare params or null (nothing to show).
  // Unknown/invalid values are ignored (NaN defense, CR-31 rule).
  var bible1 = params.get("bible1");
  var bible2 = params.get("bible2");
  var book = params.get("book");
  var chapter = params.get("chapter");
  var validBible = function (id) {
    return state.bibles.some(function (bible) {
      return bible.id === id;
    });
  };
  if (!validBible(bible1) || !validBible(bible2)) return null;
  if (!book || !/^\d+$/.test(book)) return null;
  var chapterNumber = parseInt(chapter, 10);
  if (!chapter || !/^\d+$/.test(chapter) || chapterNumber < 1) return null;
  if (chapterNumber > chapterCountFor(book)) return null;
  return { bible1: bible1, bible2: bible2, book: book, chapter: chapterNumber };
}

function applyUrlState(params) {
  var parsed = parseCompareParams(params);
  if (!parsed) return; // no/invalid params: the empty start state stays
  state.bible1 = parsed.bible1;
  state.bible2 = parsed.bible2;
  state.book = parsed.book;
  state.chapter = parsed.chapter;
  $("bible1").value = parsed.bible1;
  $("bible2").value = parsed.bible2;
  $("book-select").value = parsed.book;
  fillChapterSelect(parsed.book, parsed.chapter);
  showCompare(parsed);
}

function pushCurrentCompareUrl() {
  if (!state.lastQuery) return;
  var query = new URLSearchParams({
    bible1: state.lastQuery.bible1,
    bible2: state.lastQuery.bible2,
    book: String(state.lastQuery.book),
    chapter: String(state.lastQuery.chapter),
  });
  window.history.pushState({ cr32: true }, "", "/compare.html?" + query.toString());
}

// ---- Navigation (CR-32: the "Szukaj" link restores the search state) ------

function restoreSearchLink() {
  // index.html saved its query string when leaving (CR-31 state); opening
  // it again re-runs the search from the URL (re-fetch accepted).
  // BUG-13: the search page is served at "/" — /index.html has no route.
  var saved = null;
  try {
    saved = sessionStorage.getItem("wyszukaj:search-query");
  } catch (error) {
    saved = null; // storage unavailable: plain link
  }
  $("nav-search").setAttribute("href", "/" + (saved || ""));
}

// ---- Events ----------------------------------------------------------------

function bindEvents() {
  $("compare-form").addEventListener("submit", function (event) {
    event.preventDefault();
    // CR-24: the selection is confirmed explicitly with "Pokaż".
    // BUG-9: an incomplete selection shows a message, never a silent no-op.
    if (!$("book-select").value || !$("chapter-select").value) {
      showStatus("Wybierz księgę i rozdział.");
      return;
    }
    if (!$("bible1").value || !$("bible2").value) {
      showStatus("Wybierz dwa przekłady.");
      return;
    }
    state.bible1 = $("bible1").value;
    state.bible2 = $("bible2").value;
    state.book = $("book-select").value;
    state.chapter = $("chapter-select").value;
    showCompare({
      bible1: state.bible1,
      bible2: state.bible2,
      book: state.book,
      chapter: parseInt(state.chapter, 10),
    });
    pushCurrentCompareUrl();
  });

  $("book-select").addEventListener("change", function () {
    // CR-24: state only — the chapter list rebuilds, no request.
    state.book = this.value;
    state.chapter = "";
    fillChapterSelect(this.value, null);
  });

  $("bible1").addEventListener("change", function () {
    state.bible1 = this.value; // applied on confirmation (CR-24)
  });

  $("bible2").addEventListener("change", function () {
    state.bible2 = this.value; // applied on confirmation (CR-24)
  });

  $("chapter-select").addEventListener("change", function () {
    state.chapter = this.value; // applied on confirmation (CR-24)
  });

  window.addEventListener("popstate", function () {
    applyUrlState(new URLSearchParams(window.location.search));
  });
}

function init() {
  bindEvents();
  restoreSearchLink();
  // The URL state is applied after both selects have their options
  // (validation against the loaded lists).
  Promise.all([loadBiblesForCompare(), loadBooksForCompare()]).then(function () {
    applyUrlState(new URLSearchParams(window.location.search));
  });
}

document.addEventListener("DOMContentLoaded", init);
