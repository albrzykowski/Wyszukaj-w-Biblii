"use strict";

// App (CR-33): user actions and observable state for the application's
// pages. The only layer allowed to know CSS selectors/ids; tests speak in
// user actions (searchFor, openResult, goBack) and read observable state
// (visible/text/count). Every method models something a user can do.
// jsdom variant: no layout engine, so "visible" = present and not [hidden]
// (the documented degradation of the fallback variant).

const { flush } = require("./flush");

class App {
  constructor(window) {
    this.window = window;
    this.document = window.document;
  }

  // ---- Search page: user actions -----------------------------------------

  async open() {
    // The page is opened by the harness (openPage); this waits for the
    // initial state to settle. Kept as a step so tests read like Playwright.
    await flush(this.window);
  }

  async searchFor(text) {
    this.document.getElementById("query-input").value = text;
    this.document.getElementById("search-button").click();
    await flush(this.window);
  }

  // n is 1-based over the results VISIBLE to the user, top to bottom.
  async openResult(n) {
    this.result(n).click();
    await flush(this.window);
  }

  async goToNextPage() {
    this.document.getElementById("next-page").click();
    await flush(this.window);
  }

  async goToPreviousPage() {
    this.document.getElementById("prev-page").click();
    await flush(this.window);
  }

  async retry() {
    this.document.getElementById("retry-button").click();
    await flush(this.window);
  }

  async chooseBible(id) {
    const select = this.document.getElementById("bible-filter");
    select.value = id;
    select.dispatchEvent(new this.window.Event("change", { bubbles: true }));
    await flush(this.window);
  }

  async chooseTestament(label) {
    const select = this.document.getElementById("testament-filter");
    const option = [...select.options].find((o) => o.textContent === label);
    select.value = option ? option.value : "";
    select.dispatchEvent(new this.window.Event("change", { bubbles: true }));
    await flush(this.window);
  }

  async chooseMode(name) {
    const button = [...this.document.querySelectorAll(".mode")].find(
      (b) => b.textContent === name
    );
    button.click();
    await flush(this.window);
  }

  async toggleIgnoreCase() {
    this._toggleCheckbox("ignore-case");
  }

  async toggleIgnoreDiacritics() {
    this._toggleCheckbox("ignore-diacritics");
  }

  async copyLink() {
    this.document.getElementById("copy-link").click();
    await flush(this.window);
  }

  async goBack() {
    this.window.history.back();
    await new Promise((resolve) => setTimeout(resolve, 20)); // popstate is async
    await flush(this.window);
  }

  _toggleCheckbox(id) {
    const checkbox = this.document.getElementById(id);
    checkbox.checked = !checkbox.checked;
    checkbox.dispatchEvent(new this.window.Event("change", { bubbles: true }));
  }

  // ---- Search page: observable state -------------------------------------

  // CR-37: info-page navigation links (static chrome).
  get helpLink() {
    return this.document.querySelector('a[href="/help"]');
  }

  get biblesLink() {
    return this.document.querySelector('a[href="/bibles"]');
  }

  get queryValue() {
    return this.document.getElementById("query-input").value;
  }

  get results() {
    return [...this.document.querySelectorAll(".result")];
  }

  result(n) {
    return this.results[n - 1];
  }

  get resultGroups() {
    return [...this.document.querySelectorAll(".result-group")];
  }

  get resultMarks() {
    return [...this.document.querySelectorAll(".result mark")];
  }

  get relevanceLabels() {
    return [...this.document.querySelectorAll(".result .relevance")];
  }

  get activeMode() {
    const active = this.document.querySelector(".mode--active");
    return active ? active.textContent : null;
  }

  get ignoreCaseCheckbox() {
    return this.document.getElementById("ignore-case");
  }

  get ignoreDiacriticsCheckbox() {
    return this.document.getElementById("ignore-diacritics");
  }

  get bibleSelect() {
    return this.document.getElementById("bible-filter");
  }

  get bibleOptions() {
    return [...this.document.querySelectorAll("#bible-filter option")];
  }

  get resultsTitle() {
    return this.document.getElementById("results-title");
  }

  get resultCount() {
    return this.document.getElementById("result-count");
  }

  get chapterTitle() {
    return this.document.getElementById("chapter-title");
  }

  get chapterVerses() {
    return [...this.document.querySelectorAll("#chapter-body .verse")];
  }

  get selectedVerse() {
    return this.document.querySelector(".verse--selected");
  }

  get status() {
    return this.document.getElementById("status");
  }

  get statusMessage() {
    return this.document.getElementById("status-message");
  }

  get statusSuggestions() {
    return this.document.getElementById("status-suggestions");
  }

  get retryButton() {
    return this.document.getElementById("retry-button");
  }

  get pager() {
    return this.document.getElementById("pager");
  }

  get pageInfo() {
    return this.document.getElementById("page-info");
  }

  get copyStatus() {
    return this.document.getElementById("copy-status");
  }

  get copyFallback() {
    return this.document.getElementById("copy-fallback");
  }

  get copyUrlField() {
    return this.document.getElementById("copy-url");
  }

  // ---- Observable URL state (CR-31/32: parsed, order-independent) --------

  get url() {
    return this.window.location.href;
  }

  searchParams() {
    return new URL(this.window.location.href).searchParams;
  }
}

// CompareApp (CR-33): user actions and observable state for the
// comparison page (CR-32).
class CompareApp {
  constructor(window) {
    this.window = window;
    this.document = window.document;
  }

  async open() {
    await flush(this.window);
  }

  async chooseBibles(id1, id2) {
    for (const [id, value] of [["bible1", id1], ["bible2", id2]]) {
      const select = this.document.getElementById(id);
      select.value = value;
      select.dispatchEvent(new this.window.Event("change", { bubbles: true }));
    }
    await flush(this.window);
  }

  async chooseBook(number) {
    const select = this.document.getElementById("book-select");
    select.value = String(number);
    select.dispatchEvent(new this.window.Event("change", { bubbles: true }));
    await flush(this.window);
  }

  async chooseChapter(number) {
    const select = this.document.getElementById("chapter-select");
    select.value = String(number);
    select.dispatchEvent(new this.window.Event("change", { bubbles: true }));
    await flush(this.window);
  }

  async submit() {
    this.document.getElementById("compare-button").click();
    await flush(this.window);
  }

  async goBack() {
    this.window.history.back();
    await new Promise((resolve) => setTimeout(resolve, 20)); // popstate is async
    await flush(this.window);
  }

  get bible1Value() {
    return this.document.getElementById("bible1").value;
  }

  get bible2Value() {
    return this.document.getElementById("bible2").value;
  }

  get bookValue() {
    return this.document.getElementById("book-select").value;
  }

  get chapterOptions() {
    return [...this.document.querySelectorAll("#chapter-select option")];
  }

  get chapterValue() {
    return this.document.getElementById("chapter-select").value;
  }

  get title() {
    return this.document.getElementById("compare-title");
  }

  get head1() {
    return this.document.getElementById("head1");
  }

  get head2() {
    return this.document.getElementById("head2");
  }

  get rows() {
    return [...this.document.querySelectorAll("#compare-body tr")];
  }

  row(n) {
    return this.rows[n - 1];
  }

  get statusMessage() {
    return this.document.getElementById("compare-status-message");
  }

  get status() {
    return this.document.getElementById("compare-status");
  }

  get searchLinkHref() {
    return this.document.getElementById("nav-search").getAttribute("href");
  }

  // CR-37: the Bibles page is linked from the compare page; Help is not.
  get biblesLink() {
    return this.document.querySelector('a[href="/bibles"]');
  }

  get helpLink() {
    return this.document.querySelector('a[href="/help"]');
  }

  get url() {
    return this.window.location.href;
  }

  searchParams() {
    return new URL(this.window.location.href).searchParams;
  }
}

// CR-37: the info pages (/bibles, /help) are static content — the only
// observable state is the heading and the navigation links.
class InfoPage {
  constructor(window) {
    this.window = window;
    this.document = window.document;
  }

  async open() {
    await flush(this.window);
  }

  get heading() {
    const h1 = this.document.querySelector("h1");
    return h1 ? h1.textContent : null;
  }

  get sections() {
    return [...this.document.querySelectorAll("h2")].map((h) => h.textContent);
  }

  linkTo(path) {
    return this.document.querySelector('a[href="' + path + '"]');
  }
}

module.exports = { App, CompareApp, InfoPage };
