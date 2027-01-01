/* Shared helpers for both pages (CR-32): the JSON fetcher that never
 * rejects (W-S-12) and the select builders fed by the backend (single
 * source: the registries). Vanilla JS, no frameworks (D-S-8).
 * UI texts are Polish; code and comments are English (project rule).
 */
"use strict";

var SERVER_ERROR_MESSAGE = "Baza danych jest niedostępna. Spróbuj ponownie.";

function $(id) {
  return document.getElementById(id);
}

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

// Fills a select with bible options ({id, name}) from /api/bibles (CR-26).
function fillBibleSelect(select, bibles) {
  var fragment = document.createDocumentFragment();
  (bibles || []).forEach(function (bible) {
    var option = document.createElement("option");
    option.value = bible.id;
    option.textContent = bible.name;
    fragment.appendChild(option);
  });
  select.appendChild(fragment);
}

// Fills a select with book options grouped by testament (W-S-2).
function fillBookSelect(select, books) {
  var byTestament = { "Stary Testament": [], "Nowy Testament": [] };
  (books || []).forEach(function (book) {
    if (byTestament[book.testament]) byTestament[book.testament].push(book);
  });
  var fragment = document.createDocumentFragment();
  ["Stary Testament", "Nowy Testament"].forEach(function (testament) {
    var group = document.createElement("optgroup");
    group.label = testament;
    byTestament[testament].forEach(function (book) {
      var option = document.createElement("option");
      option.value = String(book.number);
      option.textContent = book.name;
      group.appendChild(option);
    });
    fragment.appendChild(group);
  });
  select.appendChild(fragment);
}
