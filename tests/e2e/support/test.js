"use strict";

// Test fixtures (CR-33): { app, api } bound to the page. The API stub is
// installed BEFORE the page opens; an unhandled API request fails the test
// during fixture teardown (no request may silently go missing).

const { test: base, expect } = require("@playwright/test");
const { ApiStub } = require("./api");
const { App } = require("./app");

const test = base.extend({
  api: async ({ page }, use) => {
    const api = new ApiStub(page);
    await api.install();
    await use(api);
    api.failOnUnhandled();
  },
  app: async ({ page }, use) => {
    await use(new App(page));
  },
});

module.exports = { test, expect };
