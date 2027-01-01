"use strict";

// Clipboard (CR-33 support layer): the clipboard boundary for the jsdom
// fallback. A real browser clipboard is impossible in jsdom, so the tests
// verify the CONTRACT (what the app hands to navigator.clipboard and how
// it reacts to rejection/absence) — recorded in the migration matrix.

class Clipboard {
  constructor({ present = true, fails = false } = {}) {
    this.written = []; // texts the app tried to copy
    this.present = present; // false = no Clipboard API at all
    this.fails = fails; // true = writeText rejects (permission denied)
  }

  install(window) {
    if (!this.present) return;
    const self = this;
    Object.defineProperty(window.navigator, "clipboard", {
      configurable: true,
      value: {
        writeText(text) {
          if (self.fails) return Promise.reject(new TypeError("permission denied"));
          self.written.push(text);
          return Promise.resolve();
        },
      },
    });
  }
}

module.exports = { Clipboard };
