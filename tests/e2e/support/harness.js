"use strict";

// Test harness (CR-33, fallback variant: jsdom instead of a real browser —
// Playwright is the target tool, postponed until nix-ld is enabled on this
// NixOS machine). Loads the REAL page (html + real scripts) into jsdom with
// the ApiStub wired BEFORE the scripts run. Black-box contract: tests use
// App + assertions; they never reach into the DOM internals themselves.

const fs = require("node:fs");
const path = require("node:path");
const { JSDOM } = require("jsdom");

const { App, CompareApp, InfoPage } = require("./app");
const { flush } = require("./flush");
const STATIC_DIR = path.resolve(__dirname, "..", "..", "..", "app", "search", "static");


// Opens one page of the REAL application. file: the html file; scripts:
// the scripts the page loads (in order); url: the initial document URL
// (a URL with query params exercises the restore paths, CR-31/32).
async function openPage({
  file = "index.html",
  scripts = ["common.js", "app.js"],
  url = "http://localhost:8080/",
  api,
  clipboard,
}) {
  const html = fs.readFileSync(path.join(STATIC_DIR, file), "utf8");
  const dom = new JSDOM(html, {
    url,
    pretendToBeVisual: true,
    runScripts: "dangerously",
  });
  const { window } = dom;
  window.HTMLElement.prototype.scrollIntoView = function scrollIntoView() {};
  window.scrollTo = function scrollTo() {}; // jsdom: no layout, no scrolling
  if (clipboard) clipboard.install(window);
  api.install(window);

  for (const script of scripts) {
    const tag = window.document.createElement("script");
    tag.textContent = fs.readFileSync(path.join(STATIC_DIR, script), "utf8");
    window.document.body.appendChild(tag);
  }
  if (window.document.readyState === "loading") {
    await new Promise((resolve) =>
      window.document.addEventListener("DOMContentLoaded", resolve, { once: true })
    );
  } else {
    window.document.dispatchEvent(new window.Event("DOMContentLoaded"));
  }
  await flush(window);
  // The page object matches the page: the comparison page gets CompareApp.
  const app =
    file === "compare.html"
      ? new CompareApp(window)
      : file === "bibles.html" || file === "help.html"
        ? new InfoPage(window)
        : new App(window);
  return { window, document: window.document, app, flush: () => flush(window) };
}

module.exports = { openPage, flush };
