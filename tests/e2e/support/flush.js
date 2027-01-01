"use strict";

// Deterministic macrotask flush — NOT a timing-based sleep: it lets the
// already-resolved promises (fetch stubs, event handlers) settle before
// the next user action, the same way a real browser's task queue would.
// Own module (no imports) to keep the dependency graph cycle-free.

function flush(window) {
  return new Promise((resolve) => window.setTimeout(resolve, 0));
}

module.exports = { flush };
