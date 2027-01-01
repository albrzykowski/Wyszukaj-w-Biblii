"use strict";

// Expected UI texts (CR-33 rules 5 and 8): the tests OWN their expectations.
// Deliberately NOT imported from the application code — a test importing
// production constants would confirm itself. Texts in Polish (UI language).

module.exports = {
  serverError: "Baza danych jest niedostępna. Spróbuj ponownie.",
  noMatches: "nic nie znaleziono",
  invalidRef: "Nie ma takiego miejsca w tej księdze.",
  noMatchesSuggestions: ["usuń filtry", "sprawdź pisownię"],
  retryLabel: "spróbuj ponownie",
  resultsTitle: "WYNIKI",
  fullUnderlineTooltip: "dopasowanie dokładne",
  dashedUnderlineTooltip: "dopasowanie po formie podstawowej (odmienione słowo)",
  copiedConfirmation: "Skopiowano link do schowka.",
  missingVersePlaceholder: "— brak —",
  chapterHint: "Wpisz zapytanie albo odniesienie (np. „J 3,16”).",
};
