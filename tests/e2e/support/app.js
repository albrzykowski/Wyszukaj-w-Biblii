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

  get results() {
    return [...this.document.querySelectorAll(".result")];
  }

  result(n) {
    return this.results[n - 1];
  }

  get resultMarks() {
    return [...this.document.querySelectorAll(".result mark")];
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

  get legend() {
    return this.document.getElementById("legend");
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

module.exports = { App };
