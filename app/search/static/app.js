/* Bible search GUI (SPEC-SEARCH W-S-1..13, D-S-6/7/8).
 * Vanilla JS, no frameworks (D-S-8). The backend returns ready-made list
 * items (fragments, badges, underlines); this file only renders them
 * (W-S-7) and keeps the UI state visible and persistent (Z-S-5).
 * UI texts are Polish; code and comments are English (project rule).
 */
"use strict";

// ---- Constants -----------------------------------------------------------

// Results per page comes from the server response (paging.total_pages),
// so no constant is needed here.
var BADGE_CLASS = { oba: "oba", sens: "sens", "słowa": "words" };

// ---- State (Z-S-5: always visible, preserved across actions) -------------

var state = {
  query: "",
  mode: "oba",
  testament: "", // "" = both
  book: "", // "" = all books
  page: 1,
  totalPages: 1,
  selected: null, // { book, chapter, verse } of the selected result
  chapterKey: null, // "b{book}-c{chapter}" of the chapter on the right
  chapterRequest: 0, // counter guarding against stale chapter responses
  lastQuery: null, // last request params, for "spróbuj ponownie" (W-S-12)
  retryAction: null, // repeats the failed request (search or chapter)
  scrollMemory: {}, // page -> scroll offset of the results list
  findState: null, // { matches: [ids], index: number }
};

// ---- Helpers -------------------------------------------------------------

function $(id) {
  return document.getElementById(id);
}

// ASCII folding for client-side "szukaj w rozdziale" (W-S-9). Mirrors the
// server-side mapping (D-S-5); the book table itself is NOT copied here.
var FOLD_MAP = {
  "ą": "a", "ć": "c", "ę": "e", "ł": "l", "ń": "n",
  "ó": "o", "ś": "s", "ź": "z", "ż": "z",
};

function fold(text) {
  return text
    .toLowerCase()
    .replace(/[ąćęłńóśźż]/g, function (ch) {
      return FOLD_MAP[ch];
    });
}

function verseId(book, chapter, verse) {
  return "b" + book + "-c" + chapter + "-v" + verse;
}

// ---- API -----------------------------------------------------------------

var SERVER_ERROR_MESSAGE = "Baza danych jest niedostępna. Spróbuj ponownie.";

// Never rejects: network failures and bad payloads come back as the
// "error" application state so every caller can show them (W-S-12).
function fetchJson(url) {
  return fetch(url)
    .then(function (response) {
      if (response.status >= 400) {
        // Invalid request (400, ISSUE-1/3/4) or server crash (500): both
        // surface as the "error" state with the server's message.
        return response
          .json()
          .catch(function () {
            return null;
          })
          .then(function (body) {
            return { status: "error", message: (body && body.message) || SERVER_ERROR_MESSAGE };
          });
      }
      return response.json();
    })
    .catch(function () {
      return { status: "error", message: SERVER_ERROR_MESSAGE };
    });
}

function searchUrl(params) {
  var query = new URLSearchParams();
  query.set("q", params.query);
  if (params.mode) query.set("mode", params.mode);
  if (params.testament) query.set("testament", params.testament);
  if (params.book) query.set("book", params.book);
  query.set("page", String(params.page || 1));
  return "/api/search?" + query.toString();
}

// ---- Rendering helpers ---------------------------------------------------

// Build the verse text with <mark> underlines from server offsets (W-S-8).
function renderUnderlined(text, underlines) {
  var fragment = document.createDocumentFragment();
  var cursor = 0;
  (underlines || [])
    .slice()
    .sort(function (a, b) {
      return a.start - b.start;
    })
    .forEach(function (u) {
      var start = u.start;
      var end = start + u.length;
      if (start < cursor || start > text.length) return;
      if (start > cursor) fragment.appendChild(document.createTextNode(text.slice(cursor, start)));
      var mark = document.createElement("mark");
      mark.className = u.style === "dotted" ? "dotted" : "full";
      mark.textContent = text.slice(start, end);
      // W-S-8 (BUG-3): the tooltip explains the style in one sentence.
      mark.title = u.style === "dotted" ? "dopasowanie po uproszczeniu (mniej pewne)" : "dopasowanie dokładne";
      fragment.appendChild(mark);
      cursor = end;
    });
  if (cursor < text.length) fragment.appendChild(document.createTextNode(text.slice(cursor)));
  return fragment;
}

function hasDotted(resultsData) {
  return (resultsData.items || []).some(function (item) {
    return (item.verses || []).some(function (verse) {
      return (verse.underlines || []).some(function (u) {
        return u.style === "dotted";
      });
    });
  });
}

// ---- Status area (W-S-8 legend, W-S-11, W-S-12) --------------------------

function showStatus(options) {
  state.statusOptions = options;
  var status = $("status");
  var message = $("status-message");
  var suggestions = $("status-suggestions");
  var retry = $("retry-button");
  status.hidden = false;
  $("legend").hidden = !options.legend;
  message.textContent = options.message || "";
  message.className = "status-message" + (options.error ? " status-message--error" : "");
  suggestions.hidden = !options.suggestions || options.suggestions.length === 0;
  suggestions.textContent = "";
  (options.suggestions || []).forEach(function (text) {
    var li = document.createElement("li");
    li.textContent = text;
    suggestions.appendChild(li);
  });
  retry.hidden = !options.retry;
}

function hideStatus() {
  state.statusOptions = null;
  $("status").hidden = true;
}

// True when the status area currently shows nothing but the legend.
function showingLegendOnly() {
  var options = state.statusOptions;
  return Boolean(options && options.legend && !options.message && !options.retry);
}

// ---- Results rendering (W-S-7) -------------------------------------------

// Polish plural forms for the counter line (ISSUE-2), same rules as the
// backend's fragment labels.
function formatPlural(count, one, few, many) {
  if (count % 10 === 1 && count % 100 !== 11) return one;
  if (count % 10 >= 2 && count % 10 <= 4 && (count % 100 < 12 || count % 100 > 14)) return few;
  return many;
}

function renderResults(data) {
  var list = $("results-list");
  var fragment = document.createDocumentFragment();
  var count = data.counts || { verses: 0, fragments: 0 };
  $("results-title").textContent = "WYNIKI · " + count.verses;
  $("result-count").textContent =
    "znaleziono: " +
    count.verses +
    " " +
    formatPlural(count.verses, "werset", "wersety", "wersetów") +
    " w " +
    count.fragments +
    " " +
    formatPlural(count.fragments, "fragmencie", "fragmentach", "fragmentach");

  (data.items || []).forEach(function (item) {
    var group = document.createElement("div");
    group.className = "result-group";
    group.textContent = item.label;
    fragment.appendChild(group);

    item.verses.forEach(function (verse) {
      var article = document.createElement("article");
      article.className = "result";
      article.dataset.verse = verseId(verse.book_number, verse.chapter, verse.verse);
      article.dataset.book = verse.book_number;
      article.dataset.chapter = verse.chapter;
      article.dataset.verseNumber = verse.verse;

      var header = document.createElement("div");
      header.className = "result-header";
      var reference = document.createElement("span");
      reference.className = "reference";
      reference.textContent = verse.reference;
      var badge = document.createElement("span");
      badge.className = "badge badge--" + (BADGE_CLASS[verse.badge] || "oba");
      badge.textContent = verse.badge;
      header.appendChild(reference);
      header.appendChild(badge);

      var text = document.createElement("p");
      text.appendChild(renderUnderlined(verse.text, verse.underlines));

      article.appendChild(header);
      article.appendChild(text);
      fragment.appendChild(article);
    });
  });

  list.textContent = "";
  list.appendChild(fragment);

  // Pager (W-S-13).
  var pager = $("pager");
  pager.hidden = data.paging.total_pages <= 1;
  state.totalPages = data.paging.total_pages;
  $("page-info").textContent = "strona " + data.paging.page + " z " + data.paging.total_pages;
  $("prev-page").disabled = data.paging.page <= 1;
  $("next-page").disabled = data.paging.page >= data.paging.total_pages;

  // Legend only when dotted underlines are present (W-S-8).
  if (hasDotted(data)) {
    showStatus({ legend: true });
  } else if (showingLegendOnly()) {
    hideStatus();
  } else {
    $("legend").hidden = true;
  }
}

// ---- Chapter rendering (W-S-9) -------------------------------------------

function renderChapter(chapter, highlightVerse) {
  var body = $("chapter-body");
  var fragment = document.createDocumentFragment();
  $("chapter-title").textContent = chapter.book_name + " · rozdział " + chapter.chapter;
  // BUG-1 root cause: this element used to live INSIDE #chapter-body, so the
  // first render destroyed it and every later render crashed here (stale
  // chapter). Guard kept for stale cached HTML without the moved element.
  var hint = $("chapter-hint");
  if (hint) hint.hidden = true;

  chapter.verses.forEach(function (verse) {
    var p = document.createElement("p");
    p.className = "verse";
    p.id = verseId(chapter.book_number, chapter.chapter, verse.verse);
    p.dataset.text = verse.text; // original text for "szukaj w rozdziale"
    var num = document.createElement("sup");
    num.textContent = verse.verse;
    p.appendChild(num);
    p.appendChild(document.createTextNode(verse.text));
    fragment.appendChild(p);
  });

  body.textContent = "";
  body.appendChild(fragment);
  state.chapterKey = "b" + chapter.book_number + "-c" + chapter.chapter;
  state.findState = null;
  clearFindMarks();
  // Re-run an open "szukaj w rozdziale" against the new chapter.
  if (!$("find-bar").hidden && $("find-input").value) {
    runFind($("find-input").value);
  }

  if (highlightVerse) {
    var verse = document.getElementById(
      verseId(chapter.book_number, chapter.chapter, highlightVerse)
    );
    if (verse) {
      verse.classList.add("verse--selected");
      verse.scrollIntoView({ block: "center" });
    }
  }
}

function ensureChapter(book, chapter, highlightVerse) {
  var key = "b" + book + "-c" + chapter;
  if (key === state.chapterKey) {
    highlightInChapter(book, chapter, highlightVerse);
    return Promise.resolve();
  }
  // Tag the request: only the newest one may render (a slow response for
  // an older chapter must not overwrite a newer one — BUG-1).
  var requestId = ++state.chapterRequest;
  return fetchJson("/api/chapter?book=" + book + "&chapter=" + chapter).then(function (data) {
    if (requestId !== state.chapterRequest) return; // a newer request won
    if (data.status === "ok") {
      hideStatusIfTransient();
      renderChapter(data.chapter, highlightVerse);
    } else if (data.status === "error") {
      // W-S-12: keep the current chapter, offer a retry of THIS fetch.
      state.retryAction = function () {
        ensureChapter(book, chapter, highlightVerse);
      };
      showStatus({ message: data.message, error: true, retry: true });
    } else {
      // invalid_ref etc.: message + hints; chapter stays as it was.
      showStatus({ message: data.message, suggestions: data.suggestions });
    }
  });
}

// Hide the status area when its content is obsolete. The legend (W-S-8,
// BUG-5) stays as long as the displayed results contain dotted underlines;
// an error/retry status is invalidated by a SUCCESSFUL chapter load
// (ISSUE-8); suggestion statuses stay until the next search.
function hideStatusIfTransient() {
  var options = state.statusOptions;
  if (!options) {
    hideStatus();
    return;
  }
  if (options.legend) {
    if (!document.querySelector(".result mark.dotted")) {
      hideStatus();
    }
    return;
  }
  if (options.error || options.retry) {
    hideStatus(); // ISSUE-8: success invalidates the failure message
    return;
  }
  if (!options.suggestions) {
    hideStatus();
  }
}

function highlightInChapter(book, chapter, verseNumber) {
  document.querySelectorAll(".verse--selected").forEach(function (el) {
    el.classList.remove("verse--selected");
  });
  if (!verseNumber) return;
  var verse = document.getElementById(verseId(book, chapter, verseNumber));
  if (verse) {
    verse.classList.add("verse--selected");
    verse.scrollIntoView({ block: "center", behavior: "smooth" });
  }
}

function clearSelection() {
  document.querySelectorAll(".result--selected").forEach(function (el) {
    el.classList.remove("result--selected");
  });
  document.querySelectorAll(".verse--selected").forEach(function (el) {
    el.classList.remove("verse--selected");
  });
}

// ---- Find in chapter (W-S-9, client-side, ASCII-normalized) --------------

// Rebuild a verse's text content from its stored original text (BUG-6):
// drop EVERYTHING after the leading <sup> number and append the freshly
// built node — idempotent, so repeated find/clear cycles cannot
// duplicate text.
function setVerseText(verse, build) {
  var replacement = build(verse.dataset.text);
  while (verse.childNodes.length > 1) {
    verse.removeChild(verse.lastChild);
  }
  verse.appendChild(replacement);
}

function clearFindMarks() {
  document.querySelectorAll("#chapter-body .verse").forEach(function (verse) {
    if (verse.querySelector("mark.find-hit")) {
      setVerseText(verse, function (text) {
        return document.createTextNode(text);
      });
    }
  });
  $("find-info").textContent = "";
}

function runFind(phrase) {
  clearFindMarks();
  state.findState = null;
  var needle = fold(phrase || "").trim();
  if (!needle) return;
  var matches = [];
  document.querySelectorAll("#chapter-body .verse").forEach(function (verse) {
    var text = verse.dataset.text;
    var haystack = fold(text);
    var positions = [];
    var index = haystack.indexOf(needle);
    while (index !== -1) {
      positions.push(index);
      index = haystack.indexOf(needle, index + needle.length);
    }
    if (positions.length === 0) return;
    setVerseText(verse, function () {
      var fragment = document.createDocumentFragment();
      var cursor = 0;
      positions.forEach(function (start) {
        if (start > cursor) fragment.appendChild(document.createTextNode(text.slice(cursor, start)));
        var mark = document.createElement("mark");
        mark.className = "find-hit";
        mark.textContent = text.slice(start, start + needle.length);
        fragment.appendChild(mark);
        cursor = start + needle.length;
      });
      if (cursor < text.length) fragment.appendChild(document.createTextNode(text.slice(cursor)));
      return fragment;
    });
    matches.push(verse.id);
  });
  if (matches.length === 0) {
    $("find-info").textContent = "brak wyników";
    return;
  }
  state.findState = { matches: matches, index: -1 };
  jumpToNextFind();
}

function jumpToNextFind() {
  var state_ = state.findState;
  if (!state_ || state_.matches.length === 0) return;
  state_.index = (state_.index + 1) % state_.matches.length;
  $("find-info").textContent =
    state_.index + 1 + " z " + state_.matches.length;
  var verse = document.getElementById(state_.matches[state_.index]);
  if (verse) verse.scrollIntoView({ block: "center", behavior: "smooth" });
}

// ---- Main flow -----------------------------------------------------------

function loadPage(page) {
  var params = {
    query: state.query,
    mode: state.mode,
    testament: state.testament,
    book: state.book,
    page: page,
  };
  state.lastQuery = params;
  return fetchJson(searchUrl(params)).then(handleSearchResponse);
}

function handleSearchResponse(data) {
  if (data.status === "error") {
    // W-S-12: previous results stay on screen; offer a retry.
    state.retryAction = function () {
      loadPage(state.lastQuery.page);
    };
    showStatus({ message: data.message, error: true, retry: true });
    return;
  }
  if (data.status === "invalid_ref") {
    // W-S-2 step 5: message + hint, no result list; chapter unchanged.
    clearResultsList();
    showStatus({ message: data.message, suggestions: data.suggestions });
    return;
  }
  if (data.status === "no_matches") {
    // W-S-11: empty list, hints, chapter unchanged.
    clearResultsList();
    $("results-title").textContent = "WYNIKI";
    $("result-count").textContent = "";
    $("pager").hidden = true;
    showStatus({ message: "nic nie znaleziono", suggestions: data.suggestions });
    return;
  }

  hideStatus();
  if (data.type === "chapter_view") {
    // W-S-9: single-column view, no results list.
    setSingleColumn(true);
    clearResultsList();
    $("result-count").textContent = "";
    $("pager").hidden = true;
    renderChapter(data.chapter, data.highlight);
    if (data.notice) {
      showStatus({ message: data.notice });
    }
    return;
  }

  // type === "results"
  setSingleColumn(false);
  renderResults(data);
  state.page = data.paging.page;
  var first = (data.items || [])[0];
  var firstVerse = first && first.verses[0];
  if (!state.selected && firstVerse) {
    // UC-S-1: the right column shows the first hit's chapter with the verse highlighted.
    state.selected = {
      book: firstVerse.book_number,
      chapter: firstVerse.chapter,
      verse: firstVerse.verse,
    };
  }
  markSelectedOnPage();
  if (state.selected) {
    ensureChapter(
      state.selected.book,
      state.selected.chapter,
      state.selected.verse
    ).then(restoreScroll);
  } else {
    restoreScroll();
  }
}

// Re-mark the selected result if it is on this page (Z-S-5).
function markSelectedOnPage() {
  if (!state.selected) return;
  var selector =
    ".result[data-book='" + state.selected.book + "']" +
    "[data-chapter='" + state.selected.chapter + "']" +
    "[data-verse-number='" + state.selected.verse + "']";
  var element = document.querySelector(selector);
  if (element) element.classList.add("result--selected");
}

function clearResultsList() {
  $("results-list").textContent = "";
}

function setSingleColumn(single) {
  $("columns").classList.toggle("columns--single", single);
}

function restoreScroll() {
  // Restore scroll position for this page (Z-S-5).
  var saved = state.scrollMemory[state.page];
  if (saved !== undefined) {
    window.scrollTo(0, saved);
  }
}

function onResultClick(result) {
  var book = Number(result.dataset.book);
  var chapter = Number(result.dataset.chapter);
  var verse = Number(result.dataset.verseNumber);
  if (!book || !chapter || !verse) {
    // Malformed dataset would send "book=NaN" to the API (BUG-1 defense).
    console.warn("ignoring result click: incomplete data attributes", result.dataset);
    return;
  }
  clearSelection();
  result.classList.add("result--selected");
  state.selected = { book: book, chapter: chapter, verse: verse };
  ensureChapter(book, chapter, verse);
}

// ---- Events --------------------------------------------------------------

function bindEvents() {
  $("search-form").addEventListener("submit", function (event) {
    event.preventDefault();
    submitSearch();
  });

  document.querySelectorAll(".mode").forEach(function (button) {
    button.addEventListener("click", function () {
      if (button.classList.contains("mode--active")) return;
      // ISSUE-9 (decision a): the mode is part of the query (W-S-1).
      // With results on screen but an empty box there is nothing to
      // re-query — keep the mode that produced them (no silent change).
      if (!$("query-input").value.trim()) {
        if (state.query) return;
        // Fresh page without a query: pre-selecting the mode is safe.
        document.querySelectorAll(".mode").forEach(function (el) {
          el.classList.remove("mode--active");
        });
        button.classList.add("mode--active");
        state.mode = button.dataset.mode;
        return;
      }
      document.querySelectorAll(".mode").forEach(function (el) {
        el.classList.remove("mode--active");
      });
      button.classList.add("mode--active");
      state.mode = button.dataset.mode;
      submitSearch(); // re-query from page 1 (W-S-1)
    });
  });

  $("testament-filter").addEventListener("change", function () {
    state.testament = this.value;
    submitSearch(); // filters are part of the query; page resets (W-S-10)
  });

  $("book-filter").addEventListener("change", function () {
    state.book = this.value;
    submitSearch();
  });

  $("prev-page").addEventListener("click", function () {
    if (state.page > 1) goToPage(state.page - 1);
  });
  $("next-page").addEventListener("click", function () {
    if (state.page < state.totalPages) goToPage(state.page + 1);
  });

  $("retry-button").addEventListener("click", function () {
    if (state.retryAction) state.retryAction();
  });

  // Event delegation: results are re-rendered per page.
  $("results-list").addEventListener("click", function (event) {
    var result = event.target.closest(".result");
    if (result) onResultClick(result);
  });

  $("find-toggle").addEventListener("click", function () {
    var bar = $("find-bar");
    bar.hidden = !bar.hidden;
    if (!bar.hidden) {
      $("find-input").focus();
    } else {
      clearFindMarks();
    }
  });
  $("find-input").addEventListener("input", function () {
    runFind(this.value);
  });
  $("find-input").addEventListener("keydown", function (event) {
    if (event.key === "Enter") {
      event.preventDefault();
      jumpToNextFind();
    }
  });
}

function goToPage(page) {
  state.scrollMemory[state.page] = window.scrollY;
  loadPage(page);
}

function submitSearch() {
  var input = $("query-input").value;
  if (!input.trim()) return;
  // A new query keeps filters (Z-S-5) and returns to page 1 (W-S-13).
  state.query = input;
  state.page = 1;
  state.selected = null;
  state.scrollMemory = {};
  loadPage(1);
}

function loadBooks() {
  // The book filter is fed by the backend (single source of the book table).
  fetchJson("/api/books").then(function (data) {
    if (data.status !== "ok") return;
    var select = $("book-filter");
    var fragment = document.createDocumentFragment();
    var byTestament = { "Stary Testament": [], "Nowy Testament": [] };
    data.books.forEach(function (book) {
      byTestament[book.testament].push(book);
    });
    [["Stary Testament", "Stary Testament"], ["Nowy Testament", "Nowy Testament"]].forEach(
      function (pair) {
        var group = document.createElement("optgroup");
        group.label = pair[0];
        byTestament[pair[1]].forEach(function (book) {
          var option = document.createElement("option");
          option.value = String(book.number);
          option.textContent = book.name;
          group.appendChild(option);
        });
        fragment.appendChild(group);
      }
    );
    select.appendChild(fragment);
  });
}

function init() {
  bindEvents();
  loadBooks();
}

document.addEventListener("DOMContentLoaded", init);
