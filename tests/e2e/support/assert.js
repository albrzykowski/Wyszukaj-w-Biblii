"use strict";

// Minimal semantic assertions for the jsdom fallback (CR-33). The browser-
// level matchers (toBeVisible, toHaveText...) belong to Playwright, which
// is the postponed target tool; these wrap node:assert for the few
// observables the contract needs. Deliberately SMALL — no assertion
// framework, no per-detail helpers.

const assert = require("node:assert/strict");

function assertVisible(element, message) {
  assert.ok(element, message || "expected an element");
  assert.equal(
    element.hidden,
    false,
    message || "expected the element to be visible (not [hidden])"
  );
}

function assertHidden(element, message) {
  if (!element) return; // absent = not visible
  assert.equal(
    element.hidden,
    true,
    message || "expected the element to be hidden ([hidden])"
  );
}

function assertText(element, expected, message) {
  assert.ok(element, message || "expected an element");
  assert.equal(
    element.textContent,
    expected,
    message || "expected the element text to match exactly"
  );
}

function assertContainsText(element, expected, message) {
  assert.ok(element, message || "expected an element");
  assert.ok(
    element.textContent.includes(expected),
    message || `expected the element text to contain "${expected}"`
  );
}

function assertCount(elements, expected, message) {
  assert.equal(
    elements.length,
    expected,
    message || `expected ${expected} element(s), got ${elements.length}`
  );
}

function assertDisabled(element, message) {
  assert.ok(element, message || "expected an element");
  assert.equal(
    element.disabled,
    true,
    message || "expected the control to be disabled"
  );
}

function assertEnabled(element, message) {
  assert.ok(element, message || "expected an element");
  assert.equal(
    element.disabled,
    false,
    message || "expected the control to be enabled"
  );
}

function assertEventually(check, message, { timeoutMs = 2000 } = {}) {
  // Bounded polling until the condition holds — the jsdom fallback's
  // equivalent of Playwright's auto-retrying assertions (the async chain
  // search -> render -> fetch -> render settles over several task ticks).
  // NOT a fixed sleep: it finishes as soon as the condition holds and
  // fails with the last error when the budget runs out.
  return new Promise((resolve, reject) => {
    const startedAt = Date.now();
    const tick = () => {
      try {
        check();
        resolve();
      } catch (error) {
        if (Date.now() - startedAt >= timeoutMs) {
          error.message = (message ? message + ": " : "") + error.message;
          reject(error);
          return;
        }
        setTimeout(tick, 10);
      }
    };
    tick();
  });
}

module.exports = {
  ...assert, // the raw node:assert (equal, deepEqual, ...) stays available
  assertVisible,
  assertHidden,
  assertText,
  assertContainsText,
  assertCount,
  assertDisabled,
  assertEnabled,
  assertEventually,
};
