"use strict";

// Test harness: loads the REAL index.html + real app.js into jsdom, with a
// recorded/queued fetch stub (same pattern as the Python test fakes).
// Used by the tests in this directory (node --test).

const fs = require("node:fs");
const path = require("node:path");
const { JSDOM } = require("jsdom");

const STATIC_DIR = path.resolve(__dirname, "..", "..", "app", "search", "static");
const SERVER_ERROR = "Baza danych jest niedostępna. Spróbuj ponownie.";

// ---- Payload builders (mirror the D-S-1 API shapes) -----------------------

function chapterPayload(bookNumber, bookName, abbr, chapter, verses) {
  return { book_number: bookNumber, book_name: bookName, book_abbr: abbr, chapter, verses };
}

function shapedVerse(pointId, bookNumber, chapter, verse, text, underlines, relevance) {
  return {
    point_id: pointId,
    book_number: bookNumber,
    chapter,
    verse,
    reference: `${abbr(bookNumber)} ${chapter},${verse}`,
    text,
    underlines: underlines || [],
    relevance: relevance === undefined ? 100 : relevance, // CR-28
  };
}

function abbr(bookNumber) {
  return { 1: "Rdz", 2: "Wj" }[bookNumber] || "??";
}

function resultsPayload(items, counts, paging, countsCapped) {
  return {
    status: "ok",
    type: "results",
    items,
    counts: counts || { verses: 2, fragments: 1 },
    paging: paging || { page: 1, total_pages: 1 },
    ...(countsCapped ? { counts_capped: true } : {}),
  };
}

function resultItem(bookNumber, chapter, verses) {
  return {
    book_number: bookNumber,
    book_name: bookNumber === 1 ? "Księga Rodzaju" : "Księga Wyjścia",
    book_abbr: abbr(bookNumber),
    chapter,
    label: `${abbr(bookNumber)} ${chapter} · ${verses.length} trafienia`,
    continued: false,
    hit_count: verses.length,
    verses,
  };
}

// ---- Deferred promise (for stale-response tests) --------------------------

class Deferred {
  constructor() {
    this.promise = new Promise((resolve) => {
      this.resolve = resolve;
    });
  }
}

// ---- GUI loader -----------------------------------------------------------

// responses: array consumed in order by fetch; entries:
//   { status: 200, json: {...} }          -> HTTP 200 with a JSON body
//   { status: 500 }                       -> HTTP 500 (error state)
//   { status: 200, deferred: Deferred }   -> json() resolves when the
//                                            test resolves the deferred
// options:
//   url:       initial document URL (default "http://localhost:8080/";
//              CR-31: a URL with params exercises the restore path)
//   clipboard: object set as navigator.clipboard before app.js runs
async function loadGui(responses, options) {
  options = options || {};
  const html = fs.readFileSync(path.join(STATIC_DIR, "index.html"), "utf8");
  const appJs = fs.readFileSync(path.join(STATIC_DIR, "app.js"), "utf8");
  const dom = new JSDOM(html, {
    url: options.url || "http://localhost:8080/",
    pretendToBeVisual: true,
    runScripts: "dangerously",
  });
  const { window } = dom;
  const document = window.document;

  // jsdom has no layout: scrolling is a no-op.
  window.HTMLElement.prototype.scrollIntoView = function scrollIntoView() {};

  // CR-31: the Clipboard API is not implemented in jsdom; tests install
  // their own fake (or leave it missing to exercise the fallback).
  if (options.clipboard !== undefined) {
    Object.defineProperty(window.navigator, "clipboard", {
      value: options.clipboard,
      configurable: true,
    });
  }

  const queue = (responses || []).map((entry) => ({ ...entry }));
  const calls = [];

  window.fetch = function fakeFetch(url) {
    url = String(url);
    // /api/books and /api/bibles fire at init (loadBooks/loadBibles) and are
    // not under test: serve canned payloads so they neither consume nor
    // pollute the recorded queue.
    if (url.startsWith("/api/books")) {
      return Promise.resolve({ status: 200, json: () => Promise.resolve({ status: "ok", books: [] }) });
    }
    if (url.startsWith("/api/bibles")) {
      return Promise.resolve({
        status: 200,
        json: () =>
          Promise.resolve({
            status: "ok",
            bibles: [
              { id: "snp", name: "Biblia SNP 2018" },
              { id: "bg1875", name: "Biblia Gdańska 1875" },
            ],
          }),
      });
    }
    calls.push(url);
    const next = queue.length > 0 ? queue.shift() : { status: 500 };
    if (next.reject) return Promise.reject(new TypeError("NetworkError"));
    const status = next.status || 200;
    if (status >= 500) return Promise.resolve({ status, json: () => Promise.reject(new Error("body")) });
    return Promise.resolve({
      status,
      json: () =>
        next.deferred ? next.deferred.promise : Promise.resolve(next.json || {}),
    });
  };

  // Inject the real scripts as page scripts: they run in the jsdom realm,
  // so `document` and the registered listeners work like in a browser.
  // common.js first (CR-32: $ / fetchJson / select builders live there).
  const commonJs = fs.readFileSync(path.join(STATIC_DIR, "common.js"), "utf8");
  const commonScript = document.createElement("script");
  commonScript.textContent = commonJs;
  document.body.appendChild(commonScript);
  const script = document.createElement("script");
  script.textContent = appJs;
  document.body.appendChild(script);
  // Let init() run EXACTLY once: wait for jsdom's natural DOMContentLoaded
  // (the document is still parsing at injection time); dispatch manually
  // only when that event has already passed.
  if (document.readyState === "loading") {
    await new Promise((resolve) =>
      document.addEventListener("DOMContentLoaded", resolve, { once: true })
    );
  } else {
    document.dispatchEvent(new window.Event("DOMContentLoaded"));
  }
  // Let the init-time fetches (books, bibles) settle so state.bible is set
  // before the test interacts with the GUI (CR-26).
  await new Promise((resolve) => setTimeout(resolve, 0));

  return { window, document, calls, queue };
}

// ---- Compare-page loader (CR-32) ------------------------------------------

// Same harness as loadGui but with compare.html + compare.js. The init
// ALWAYS fetches /api/bibles + /api/books: canned payloads are prepended
// automatically (canned overrides the recorded queue for those paths).
async function loadCompareGui(responses, options) {
  options = options || {};
  const html = fs.readFileSync(path.join(STATIC_DIR, "compare.html"), "utf8");
  const commonJs = fs.readFileSync(path.join(STATIC_DIR, "common.js"), "utf8");
  const compareJs = fs.readFileSync(path.join(STATIC_DIR, "compare.js"), "utf8");
  const dom = new JSDOM(html, {
    url: options.url || "http://localhost:8080/compare.html",
    pretendToBeVisual: true,
    runScripts: "dangerously",
  });
  const { window } = dom;
  const document = window.document;

  window.HTMLElement.prototype.scrollIntoView = function scrollIntoView() {};
  if (options.clipboard !== undefined) {
    Object.defineProperty(window.navigator, "clipboard", {
      value: options.clipboard,
      configurable: true,
    });
  }

  const queue = (responses || []).map((entry) => ({ ...entry }));
  const calls = [];

  window.fetch = function fakeFetch(url) {
    url = String(url);
    if (url.startsWith("/api/bibles")) {
      return Promise.resolve({
        status: 200,
        json: () =>
          Promise.resolve({
            status: "ok",
            bibles: [
              { id: "snp", name: "Biblia SNP 2018" },
              { id: "bg1875", name: "Biblia Gdańska 1875" },
            ],
          }),
      });
    }
    if (url.startsWith("/api/books")) {
      return Promise.resolve({
        status: 200,
        json: () =>
          Promise.resolve({
            status: "ok",
            books: [
              { number: 1, name: "Księga Rodzaju", abbr: "Rdz", chapters: 2, testament: "Stary Testament" },
              { number: 2, name: "Księga Wyjścia", abbr: "Wj", chapters: 2, testament: "Stary Testament" },
            ],
          }),
      });
    }
    calls.push(url);
    const next = queue.length > 0 ? queue.shift() : { status: 500 };
    const status = next.status || 200;
    if (status >= 500) return Promise.resolve({ status, json: () => Promise.reject(new Error("body")) });
    return Promise.resolve({
      status,
      json: () => (next.deferred ? next.deferred.promise : Promise.resolve(next.json || {})),
    });
  };

  const commonScript = document.createElement("script");
  commonScript.textContent = commonJs;
  document.body.appendChild(commonScript);
  const script = document.createElement("script");
  script.textContent = compareJs;
  document.body.appendChild(script);
  if (document.readyState === "loading") {
    await new Promise((resolve) =>
      document.addEventListener("DOMContentLoaded", resolve, { once: true })
    );
  } else {
    document.dispatchEvent(new window.Event("DOMContentLoaded"));
  }
  await new Promise((resolve) => setTimeout(resolve, 0));

  return { window, document, calls, queue };
}

module.exports = {
  SERVER_ERROR,
  Deferred,
  chapterPayload,
  shapedVerse,
  resultsPayload,
  resultItem,
  loadGui,
  loadCompareGui,
};
