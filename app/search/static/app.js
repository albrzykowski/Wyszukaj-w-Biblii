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
var UNDERLINE_STYLE = {
  full: { className: "full", title: "dopasowanie dokładne" },
  dashed: { className: "dashed", title: "dopasowanie po formie podstawowej (odmienione słowo)" },
};

// ---- State (Z-S-5: always visible, preserved across actions) -------------

var state = {
  bible: "", // CR-26: translation id; set from /api/bibles (the API has no default)
  query: "",
  match: "exact", // CR-23: the GUI always sends `match` (no API default)
  ignoreCase: false,
  ignoreDiacritics: false,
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
};

// ---- Helpers -------------------------------------------------------------

function $(id) {
  return document.getElementById(id);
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
  query.set("bible", params.bible); // CR-26: required by the API, no default
  query.set("match", params.match); // CR-23: required, no API default
  // CR-23/CR-27: both options are exclusive to the exact mode — the user's
  // choice is kept for "dokładnie" but never sent with "formy" (the API
  // would reject the request with 400).
  if (params.match === "exact" && params.ignoreCase) query.set("ignore_case", "true");
  if (params.match === "exact" && params.ignoreDiacritics) query.set("ignore_diacritics", "true");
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
      // W-S-8 (BUG-3), CR-12: the class and tooltip explain the match style.
      var style = UNDERLINE_STYLE[u.style] || UNDERLINE_STYLE.full;
      mark.className = style.className;
      mark.textContent = text.slice(start, end);
      mark.title = style.title;
      fragment.appendChild(mark);
      cursor = end;
    });
  if (cursor < text.length) fragment.appendChild(document.createTextNode(text.slice(cursor)));
  return fragment;
}

function hasReducedCertainty(resultsData) {
  return (resultsData.items || []).some(function (item) {
    return (item.verses || []).some(function (verse) {
      return (verse.underlines || []).some(function (u) {
        return u.style === "dashed";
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

// Polish thousands separator (space), deterministic across runtimes.
function formatNumber(count) {
  return String(count).replace(/\B(?=(\d{3})+(?!\d))/g, " ");
}

function renderResults(data) {
  var list = $("results-list");
  var fragment = document.createDocumentFragment();
  var count = data.counts || { verses: 0, fragments: 0 };
  // CR-17: when the ranking hit its depth, both counters and the pager are
  // lower bounds — show the "+" marker, but keep real numbers for paging.
  var lowerBound = data.counts_capped === true ? "+" : "";
  $("results-title").textContent = "WYNIKI · " + formatNumber(count.verses) + lowerBound;
  $("result-count").textContent =
    "znaleziono: " +
    formatNumber(count.verses) +
    lowerBound +
    " " +
    formatPlural(count.verses, "werset", "wersety", "wersetów") +
    " w " +
    formatNumber(count.fragments) +
    lowerBound +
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
      header.appendChild(reference);

      // CR-28: relative relevance label (best hit of the query = 100%);
      // guarded against a missing field in a malformed payload.
      var percent = Number(verse.relevance);
      if (isFinite(percent)) {
        var relevance = document.createElement("span");
        relevance.className = "relevance";
        relevance.textContent = percent + "%";
        relevance.title = "względna trafność trafienia; najlepszy wynik tego zapytania = 100%";
        header.appendChild(relevance);
      }

      // CR-21: no badges — the underline style explains the match reason.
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
  $("page-info").textContent =
    "strona " + data.paging.page + " z " + formatNumber(data.paging.total_pages) + lowerBound +
    (lowerBound ? " stron" : "");
  $("prev-page").disabled = data.paging.page <= 1;
  $("next-page").disabled = data.paging.page >= data.paging.total_pages;

  // Legend only when dashed underlines are present (W-S-8, CR-12; CR-21
  // removed the dotted style together with the ASCII asymmetry).
  if (hasReducedCertainty(data)) {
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
    var num = document.createElement("sup");
    num.textContent = verse.verse;
    p.appendChild(num);
    p.appendChild(document.createTextNode(verse.text));
    fragment.appendChild(p);
  });

  body.textContent = "";
  body.appendChild(fragment);
  state.chapterKey = "b" + chapter.book_number + "-c" + chapter.chapter;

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
  // CR-26: chapter reads always target the selected bible's collection.
  return fetchJson(
    "/api/chapter?bible=" + encodeURIComponent(state.bible) +
      "&book=" + book + "&chapter=" + chapter
  ).then(function (data) {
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
// BUG-5, CR-12) stays as long as displayed results contain dashed
// underlines; an error/retry status is invalidated by a SUCCESSFUL chapter
// load (ISSUE-8); suggestion statuses stay until the next search.
function hideStatusIfTransient() {
  var options = state.statusOptions;
  if (!options) {
    hideStatus();
    return;
  }
  if (options.legend) {
    if (!document.querySelector(".result mark.dashed")) {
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

// ---- URL sync (CR-31: shareable URLs, vanilla History API) ---------------

// Serializes the CONFIRMED state (last executed search) + selected verse.
// Returns null before the first search (nothing to share yet).
function stateToParams() {
  var q = state.lastQuery;
  if (!q) return null;
  return {
    q: q.query,
    bible: q.bible,
    match: q.match,
    ignoreCase: q.ignoreCase,
    ignoreDiacritics: q.ignoreDiacritics,
    testament: q.testament,
    book: q.book,
    page: q.page,
    sel: state.selected
      ? state.selected.book + "," + state.selected.chapter + "," + state.selected.verse
      : null,
  };
}

function buildSearchUrl(params) {
  // Defaults are omitted: match=exact, page=1, no filters, no sel; the
  // first bible from /api/bibles counts as the default (CR-26/CR-31).
  var query = new URLSearchParams();
  query.set("q", params.q);
  if (params.bible && params.bible !== state.defaultBible) query.set("bible", params.bible);
  if (params.match && params.match !== "exact") query.set("match", params.match);
  if (params.ignoreCase) query.set("ignore_case", "true");
  if (params.ignoreDiacritics) query.set("ignore_diacritics", "true");
  if (params.testament) query.set("testament", params.testament);
  if (params.book) query.set("book", String(params.book));
  if (params.page && params.page !== 1) query.set("page", String(params.page));
  if (params.sel) query.set("sel", params.sel);
  return "/?" + query.toString();
}

function parseIntParam(value, fallback) {
  // NaN/invalid defense (CR-31): anything but a positive integer -> fallback.
  if (value === null || !/^\d+$/.test(value) || parseInt(value, 10) < 1) return fallback;
  return parseInt(value, 10);
}

function parseSel(value) {
  // "book,chapter,verse" with all three positive integers, else null.
  if (!value) return null;
  var parts = value.split(",");
  if (parts.length !== 3 || parts.some(function (p) { return !/^\d+$/.test(p); })) {
    return null;
  }
  var numbers = parts.map(function (p) { return parseInt(p, 10); });
  if (numbers.some(function (n) { return n < 1; })) return null;
  return { book: numbers[0], chapter: numbers[1], verse: numbers[2] };
}

function syncModeButtons() {
  document.querySelectorAll(".mode").forEach(function (el) {
    el.classList.toggle("mode--active", el.dataset.match === state.match);
  });
}

// Applies the state from URL params; runs the search when `q` is present
// (opening a shared link auto-searches; an empty URL = start page).
// Used on load AND on popstate (Back/Forward re-fetches: the simplest
// full restore of form, results, page, chapter and verse).
function applyUrlState(params) {
  var q = params.get("q");
  if (!q || !q.trim()) {
    if (state.lastQuery) resetToStartState();
    return;
  }
  state.query = q;
  $("query-input").value = q;

  var match = params.get("match");
  if (match === "exact" || match === "forms") {
    state.match = match;
    syncModeButtons();
    syncCaseOptions();
  }
  var bible = params.get("bible");
  if (bible && $("bible-filter").querySelector('option[value="' + bible + '"]')) {
    state.bible = bible;
    $("bible-filter").value = bible;
  }
  if (params.get("ignore_case") === "true") {
    state.ignoreCase = true;
    $("ignore-case").checked = true;
  }
  if (params.get("ignore_diacritics") === "true") {
    state.ignoreDiacritics = true;
    $("ignore-diacritics").checked = true;
  }
  var testament = params.get("testament");
  if (testament === "Stary Testament" || testament === "Nowy Testament") {
    state.testament = testament;
    $("testament-filter").value = testament;
  }
  var book = params.get("book");
  if (book && /^\d+$/.test(book)) {
    state.book = book;
    $("book-filter").value = book;
  }
  var page = parseIntParam(params.get("page"), 1);
  state.selected = parseSel(params.get("sel")); // NaN/invalid -> null
  state.page = page;
  state.scrollMemory = {};
  loadPage(page);
}

function resetToStartState() {
  // Back/Forward to the entry without parameters: the start page.
  state.query = "";
  state.selected = null;
  state.lastQuery = null;
  state.page = 1;
  state.scrollMemory = {};
  $("query-input").value = "";
  clearResultsList();
  $("results-title").textContent = "WYNIKI";
  $("result-count").textContent = "";
  $("pager").hidden = true;
  $("copy-link").disabled = true;
  hideStatus();
}

function pushCurrentUrl() {
  // Szukaj/Enter and pagination: a NEW history entry (Back/Forward walks
  // between searches and pages).
  var params = stateToParams();
  if (params) window.history.pushState({ cr31: true }, "", buildSearchUrl(params));
}

function replaceCurrentUrl() {
  // Result click: sel updates the CURRENT entry (no history pollution);
  // a copied link always leads to the selected verse.
  var params = stateToParams();
  if (params) window.history.replaceState({ cr31: true }, "", buildSearchUrl(params));
}

// ---- Copy link (CR-31) ----------------------------------------------------

function showCopyStatus(text) {
  $("copy-status").textContent = text;
}

function showCopyFallback(url) {
  // No silent failure: no Clipboard API (insecure context, e.g. HTTP on
  // LAN) or a rejected write -> a field with the URL for manual copying.
  var box = $("copy-fallback");
  var input = $("copy-url");
  box.hidden = false;
  input.value = url;
  input.focus();
  input.select();
  try {
    if (document.execCommand("copy")) showCopyStatus("Skopiowano link do schowka.");
  } catch (error) {
    // selection stays: manual Ctrl+C is the last resort
  }
}

function copyLink() {
  var params = stateToParams();
  if (!params) return; // disabled before the first search
  var url = new URL(buildSearchUrl(params), window.location.origin).href;
  var clipboard = window.navigator.clipboard;
  if (clipboard && clipboard.writeText) {
    clipboard
      .writeText(url)
      .then(function () { showCopyStatus("Skopiowano link do schowka."); })
      .catch(function () { showCopyFallback(url); });
  } else {
    showCopyFallback(url);
  }
}

// ---- Main flow -----------------------------------------------------------

function loadPage(page) {
  var params = {
    bible: state.bible,
    query: state.query,
    match: state.match,
    ignoreCase: state.ignoreCase,
    ignoreDiacritics: state.ignoreDiacritics,
    testament: state.testament,
    book: state.book,
    page: page,
  };
  state.lastQuery = params;
  $("copy-link").disabled = false; // CR-31: there is a state to share now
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
  replaceCurrentUrl(); // CR-31: sel in the current entry, no history pollution
  ensureChapter(book, chapter, verse);
}

// ---- Events --------------------------------------------------------------

function syncCaseOptions() {
  // CR-27: both option checkboxes stay VISIBLE in both modes (the initial
  // `hidden` from the CR-23 markup is lifted here). In "formy" they are
  // disabled and show the mode's fixed semantics — case-insensitive
  // (checked) and diacritics-significant (unchecked). In "dokładnie" both
  // are active and keep the user's choice (formy -> dokładnie loses
  // nothing). Changing the mode never triggers a search (CR-24).
  var exact = state.match === "exact";
  var caseInput = $("ignore-case");
  var diacriticsInput = $("ignore-diacritics");
  $("case-option").hidden = false;
  $("diacritics-option").hidden = false;
  caseInput.disabled = !exact;
  diacriticsInput.disabled = !exact;
  caseInput.checked = exact ? state.ignoreCase : true;
  diacriticsInput.checked = exact ? state.ignoreDiacritics : false;
  $("case-option").classList.toggle("case-option--disabled", !exact);
  $("diacritics-option").classList.toggle("case-option--disabled", !exact);
}

function bindEvents() {
  $("search-form").addEventListener("submit", function (event) {
    event.preventDefault();
    submitSearch();
  });

  // CR-24: parameter changes only update the state — the search is
  // confirmed explicitly with the "Szukaj" button (or Enter).
  document.querySelectorAll(".mode").forEach(function (button) {
    button.addEventListener("click", function () {
      if (button.classList.contains("mode--active")) return;
      document.querySelectorAll(".mode").forEach(function (el) {
        el.classList.remove("mode--active");
      });
      button.classList.add("mode--active");
      state.match = button.dataset.match;
      syncCaseOptions();
    });
  });

  $("ignore-case").addEventListener("change", function () {
    state.ignoreCase = this.checked;
  });

  $("ignore-diacritics").addEventListener("change", function () {
    state.ignoreDiacritics = this.checked;
  });

  $("testament-filter").addEventListener("change", function () {
    state.testament = this.value; // applied on confirmation (CR-24)
  });

  $("bible-filter").addEventListener("change", function () {
    state.bible = this.value; // applied on confirmation (CR-24, CR-26)
  });

  // CR-31: copy the shareable URL of the confirmed state.
  $("copy-link").addEventListener("click", copyLink);
  $("copy-copy").addEventListener("click", function () {
    // Fallback button: the URL field is already selected.
    $("copy-url").focus();
    $("copy-url").select();
    try {
      if (document.execCommand("copy")) showCopyStatus("Skopiowano link do schowka.");
    } catch (error) {
      // selection stays: manual Ctrl+C is the last resort
    }
  });

  // CR-31: Back/Forward restore the full state from the URL (re-fetch).
  window.addEventListener("popstate", function () {
    applyUrlState(new URLSearchParams(window.location.search));
  });

  $("book-filter").addEventListener("change", function () {
    state.book = this.value; // applied on confirmation (CR-24)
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
}

function goToPage(page) {
  state.scrollMemory[state.page] = window.scrollY;
  loadPage(page);
  pushCurrentUrl(); // CR-31: pagination is a new history entry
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
  pushCurrentUrl(); // CR-31: the confirmed search is a new history entry
}

function loadBibles() {
  // CR-26: the Bible select is fed by the backend (single source: the
  // registry). The first option is preselected — the API has no default,
  // so the GUI always sends a valid `bible` once the list has loaded.
  // Returns the promise: CR-31 applies the URL state only after the
  // options exist (bible validation + auto-search need them).
  return fetchJson("/api/bibles").then(function (data) {
    if (data.status !== "ok") return;
    var select = $("bible-filter");
    var fragment = document.createDocumentFragment();
    (data.bibles || []).forEach(function (bible) {
      var option = document.createElement("option");
      option.value = bible.id;
      option.textContent = bible.name;
      fragment.appendChild(option);
    });
    select.appendChild(fragment);
    if (!state.bible && select.options.length > 0) {
      state.bible = select.options[0].value;
      state.defaultBible = state.bible; // CR-31: omitted in URLs as the default
      select.value = state.bible;
    }
  });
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
  syncCaseOptions();
  // CR-31: the URL state is applied after the bible options exist (the
  // API requires `bible`; an unknown value must be ignorable).
  loadBibles().then(function () {
    applyUrlState(new URLSearchParams(window.location.search));
  });
  loadBooks();
}

document.addEventListener("DOMContentLoaded", init);
