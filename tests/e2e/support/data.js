"use strict";

// Data builders (CR-33): deterministic API responses with named fields.
// Every call returns a FRESH object (rule 6) — tests never share or mutate
// state. Texts follow CR-35 (neutral vocabulary); book names, numbers and
// abbreviations are the product's data model, not illustrative words.

const BOOKS = {
  1: { name: "Księga Rodzaju", abbr: "Rdz", chapters: 50, testament: "Stary Testament" },
  2: { name: "Księga Wyjścia", abbr: "Wj", chapters: 40, testament: "Stary Testament" },
  40: { name: "Ewangelia wg św. Mateusza", abbr: "Mt", chapters: 28, testament: "Nowy Testament" },
};

function abbrFor(bookNumber) {
  return (BOOKS[bookNumber] || {}).abbr || "??";
}

function verse(number, text) {
  return { verse: number, text };
}

function chapter({
  bookNumber = 1,
  chapter: chapterNumber = 1,
  verses = [verse(1, "Ziemia była cicha."), verse(2, "Wiatr dmuchał nad wodą.")],
} = {}) {
  const book = BOOKS[bookNumber];
  return {
    book_number: bookNumber,
    book_name: book.name,
    book_abbr: book.abbr,
    chapter: chapterNumber,
    verses: verses.map((v) => ({ ...v })),
  };
}

function shapedVerse({ id = "p1", bookNumber = 1, chapter = 1, verse: verseNumber = 1, text, underlines = [] } = {}) {
  return {
    point_id: id,
    book_number: bookNumber,
    chapter,
    verse: verseNumber,
    reference: `${abbrFor(bookNumber)} ${chapter},${verseNumber}`,
    text,
    underlines: underlines.map((u) => ({ ...u })),
  };
}

function fragment({ bookNumber = 1, chapter: chapterNumber = 1, verses = [] } = {}) {
  const book = BOOKS[bookNumber];
  return {
    book_number: bookNumber,
    book_name: book.name,
    book_abbr: book.abbr,
    chapter: chapterNumber,
    continued: false,
    hit_count: verses.length,
    label: `${book.abbr} ${chapterNumber} · ${verses.length} trafienia`,
    verses: verses.map((v) => ({ ...v })),
  };
}

function searchResponse({ fragments = [], counts, paging, countsCapped = false } = {}) {
  const verses = fragments.reduce((sum, f) => sum + f.verses.length, 0);
  return {
    status: "ok",
    type: "results",
    items: fragments.map((f) => ({ ...f })),
    counts: counts || { verses, fragments: fragments.length },
    paging: paging || { page: 1, total_pages: 1 },
    ...(countsCapped ? { counts_capped: true } : {}),
  };
}

function noMatches() {
  return { status: "no_matches", suggestions: ["usuń filtry", "sprawdź pisownię"] };
}

function invalidRef() {
  return {
    status: "invalid_ref",
    message: "Nie ma takiego miejsca w tej księdze.",
    suggestions: ["sprawdź numer rozdziału", "wybierz księgę z listy"],
  };
}

function chapterView({ chapter: chapterData, highlight = null, notice = null } = {}) {
  return {
    status: "ok",
    type: "chapter_view",
    chapter: chapterData,
    highlight,
    notice,
  };
}

// The /api/chapter response envelope: {"status": "ok", "chapter": {...}}.
function chapterOk(options) {
  return { status: "ok", chapter: chapter(options) };
}

function defaultBibles() {
  return {
    status: "ok",
    bibles: [
      { id: "snp", name: "Biblia SNP 2018" },
      { id: "bg1875", name: "Biblia Gdańska 1875" },
    ],
  };
}

function defaultBooks() {
  return {
    status: "ok",
    books: Object.entries(BOOKS).map(([number, book]) => ({
      number: Number(number),
      name: book.name,
      abbr: book.abbr,
      chapters: book.chapters,
      testament: book.testament,
    })),
  };
}

module.exports = {
  BOOKS,
  verse,
  chapter,
  chapterOk,
  shapedVerse,
  fragment,
  searchResponse,
  noMatches,
  invalidRef,
  chapterView,
  defaultBibles,
  defaultBooks,
};
