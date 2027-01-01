"use strict";

// ApiStub (CR-33): the HTTP boundary of the UI tests, jsdom variant.
// Tests register handlers per endpoint; the stub keeps a request journal
// with PARSED query params (order-independent comparisons in tests),
// supports held (deferred) responses for out-of-order scenarios, and
// fails the test when an unhandled endpoint gets called. Installed by
// monkey-patching window.fetch BEFORE the page scripts run.

class Deferred {
  constructor() {
    this.promise = new Promise((resolve) => {
      this.resolve = resolve;
    });
  }
}

class ApiStub {
  constructor() {
    this.requests = []; // journal: { path, params: URLSearchParams }
    this.unhandled = []; // paths requested with no handler
    this.handlers = new Map();
  }

  static ok(body) {
    return { status: 200, body };
  }

  static serverError() {
    return { status: 500, body: null };
  }

  on(path, handler) {
    this.handlers.set(path, handler);
    return this;
  }

  onSearch(handler) {
    return this.on("/api/search", handler);
  }

  onChapter(handler) {
    return this.on("/api/chapter", handler);
  }

  onBibles(handler) {
    return this.on("/api/bibles", handler);
  }

  onBooks(handler) {
    return this.on("/api/books", handler);
  }

  onCompare(handler) {
    return this.on("/api/compare", handler);
  }

  // A releasable response: the handler blocks on wait() until the test
  // calls release(response) — explicit late/out-of-order delivery.
  hold() {
    const deferred = new Deferred();
    return {
      wait: () => deferred.promise,
      release: (response) => deferred.resolve(response),
    };
  }

  // Installs the stub into the jsdom window BEFORE the page scripts run.
  // Defaults for the init-time calls (/api/bibles, /api/books) apply ONLY
  // when the test has not registered its own handler already (the test
  // registers before openPage -> install must not overwrite it).
  install(window) {
    const { defaultBibles, defaultBooks } = require("./data");
    if (!this.handlers.has("/api/bibles")) {
      this.onBibles(() => ApiStub.ok(defaultBibles()));
    }
    if (!this.handlers.has("/api/books")) {
      this.onBooks(() => ApiStub.ok(defaultBooks()));
    }

    window.fetch = (url) => {
      url = String(url);
      const urlObj = new URL(url, "http://localhost:8080");
      const entry = { path: urlObj.pathname, params: urlObj.searchParams };
      this.requests.push(entry);
      const handler = this.handlers.get(urlObj.pathname);
      if (!handler) {
        this.unhandled.push(urlObj.pathname);
        return Promise.resolve({ status: 500, json: () => Promise.reject(new Error("aborted")) });
      }
      return Promise.resolve(handler(entry.params)).then((response) => ({
        status: response.status,
        json: () =>
          response.status >= 400
            ? Promise.reject(new Error("body"))
            : Promise.resolve(response.body),
      }));
    };
  }

  // Called at the end of a test: an unhandled API request fails the test
  // (CR-33: no request may silently go missing).
  failOnUnhandled() {
    if (this.unhandled.length > 0) {
      const unique = [...new Set(this.unhandled)].join(", ");
      throw new Error(`Unhandled API requests: ${unique}`);
    }
  }

  requestsTo(path) {
    return this.requests.filter((request) => request.path === path);
  }
}

module.exports = { ApiStub, Deferred };
