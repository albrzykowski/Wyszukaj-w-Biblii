# Macierz pokrycia migracji testów UI (CR-33)

Mapa: 44 stare testy (`tests/ui/`) → testy nowego zestawu (`tests/e2e/`).
Statusy: `pokryte (wycinek)` · `pokryte` · `w trakcie` · `pokryte` ·
`potwierdzone` (po celowym zepsuciu zachowania) · `świadomie wyłączone`
(tylko z uzasadnieniem). **Stan końcowy (2027-01-01): stary zestaw
`tests/ui/` USUNIĘTY za zgodą użytkownika po zakończeniu migracji;
ten plik pozostaje mapą pokrycia reguł zestawu e2e.**

Reguły: 1 test = 1 reguła; nazwa = obserwowalne zachowanie (bez prefiksów
ID); identyfikatory w komentarzu nad testem; pliki wg funkcjonalności +
klasy scenariusza (happy/alternative, CR-33 reguła 10 po amendamencie).

## search/happy-path.test.js

| # | Reguła(y) | Stary test | Nowy test | Status |
|---|-----------|------------|-----------|--------|
| 1 | UC-S-1 / W-S-7 / W-S-9 / Z-S-5 | `result_click_loads_chapter_and_moves_selection` (część: auto-select) | `searching shows results and the first hit opens its chapter` | pokryte (wycinek) |
| 2 | W-S-8 / CR-12 | `underlines_render_full_and_dashed_marks_from_offsets` | `matched words carry the underline style the server reported` | pokryte (wycinek) |
| 3 | W-S-8 (BUG-3) | `bug3_underline_marks_have_title_tooltips` | jw. (tooltipy w tym samym teście — ta sama reguła prezentacji) | pokryte (wycinek) |
| 4 | CR-12 | `cr12_dashed_underline_renders_with_tooltip` | jw. | pokryte (wycinek) |
| 5 | BUG-1 / W-S-9 / Z-S-5 | `result_click_loads_chapter_and_moves_selection` (część: klik) | `opening a result moves the selection and keeps the list` | pokryte |
| 6 | BUG-1 | `bug1_regression_render_chapter_twice_then_back` | `rendering chapters one after another never breaks the page` | pokryte |
| 7 | BUG-10 | `bug10_render_keeps_backend_grouping` | `results render in the backend grouping without reordering` | pokryte |
| 8 | ISSUE-2 | `issue2_counter_uses_polish_plural_forms` | `the counter uses the correct Polish plural form` (przypadki tablicowe z nazwami) | pokryte |
| 9 | CR-17 | `cr17_capped_counters_show_lower_bound_marker` | `capped counters show the + lower bound while paging uses real numbers` | pokryte |
| 10 | CR-23 / CR-24 | `cr23_match_switch_updates_state_query_and_option_visibility` (część a) | `switching the mode updates the selection and waits for confirmation` | pokryte |
| 11 | CR-23 | `cr23_...` (część b) | `the options are enabled only in the exact mode` | pokryte |
| 12 | CR-23 | `cr23_...` (część c) | `the confirmed search sends the mode and the options` | pokryte |
| 13 | CR-27 | `cr27_user_choice_survives_roundtrip_through_forms_mode` | `option choices survive the formy roundtrip` | pokryte |
| 14 | CR-27 | `cr27_forms_search_omits_exact_only_options` | `a search in the forms mode never sends the exact-only options` | pokryte |
| 15 | CR-26 | `cr26_bible_select_populated_and_first_preselected` | `the bible select lists the translations and preselects the first` | pokryte |
| 16 | CR-24 / CR-26 | `cr26_bible_change_updates_state_without_request` | `changing the bible waits for confirmation` | pokryte |
| 17 | CR-26 | `cr26_search_and_chapter_requests_carry_bible` | `search and chapter requests carry the bible` | pokryte |
| 18 | CR-28 | `cr28_relevance_label_with_tooltip_on_results_only` | `each result shows its relative relevance; the chapter view does not` | pokryte |
| 19 | CR-31 | `cr31_search_pushes_url_with_defaults_omitted` | `a confirmed search writes the state into the URL without defaults` | pokryte |
| 20 | CR-31 | `cr31_pagination_pushes_page_and_options` | `paging writes the page into the URL as a new entry` | pokryte |
| 21 | CR-31 | `cr31_result_click_replaces_sel_without_history_growth` | `selecting a result records it in the current URL entry` | pokryte |
| 22 | CR-31 | `cr31_opening_link_restores_state_and_runs_search` | `opening a shared link restores the search and the selection` | pokryte |
| 23 | CR-31 | `cr31_popstate_restores_previous_search` | `going Back restores the previous search` | pokryte |
| 24 | CR-31 | `cr31_copy_link_clipboard_success_and_fallback` (część: sukces) | `copy link writes the current state URL to the clipboard` | pokryte |
| 25 | CR-24 / CR-31 | `cr31_unconfirmed_changes_do_not_touch_url` | `unconfirmed changes never touch the URL` | pokryte |
| 26 | BUG-5 / CR-12 | `bug5_legend_survives_chapter_click_with_dashed_results` + `cr12_legend_shows_for_dashed_results_and_survives_chapter_click` (ta sama reguła — oba ID w komentarzu) | `the legend survives opening a chapter while dashed results are shown` | pokryte |
| 27 | BUG-5 | `bug5_status_hides_after_chapter_click_without_dashed_results` | `the legend hides when no dashed results remain` | pokryte |
| 28 | W-S-9 | `chapter_view_single_column_with_highlight` | `a reference opens the chapter view with the verse highlighted` (układ: osobny test wizualny lub pominięty — decyzja przy przepisywaniu) | pokryte |

## search/alternative-path.test.js

| # | Reguła(y) | Stary test | Nowy test | Status |
|---|-----------|------------|-----------|--------|
| 29 | W-S-12 | `chapter_error_shows_message_and_retry_refetches` | `a failed chapter load keeps the view and retry repeats it` | pokryte |
| 30 | BUG-1 | `stale_chapter_response_does_not_overwrite_newer` | `a late response for an older chapter does not overwrite the newer one` | pokryte (wycinek) |
| 31 | W-S-11 | `no_matches_clears_list_and_shows_suggestions` | `a query with no matches shows the empty state with hints` | pokryte (wycinek) |
| 32 | W-S-12 | `invalid_ref_shows_message_without_chapter_change` | `an invalid reference shows the message and keeps the chapter` | pokryte |
| 33 | ISSUE-8 | `issue8_successful_chapter_load_clears_stale_error` | `a successful chapter load clears a stale error message` | pokryte |
| 34 | CR-28 | `cr28_missing_relevance_renders_no_label` | `a response without the relevance field renders no label` | pokryte |
| 35 | CR-31 | `cr31_bad_params_are_ignored` | `malformed URL parameters are ignored` | pokryte |
| 36 | CR-31 | `cr31_copy_link_fallback_on_rejection_and_missing_api` → podział (reguła 12) | `a rejected clipboard write shows the fallback field` + `a missing Clipboard API shows the fallback field` | pokryte (2 testy; jsdom: kontrakt wywołania zamiast realnego schowka — zapis w tym wierszu) |
| 37 | BUG-1 (obrona) | `click_with_missing_dataset_is_ignored` | — | świadomie wyłączone: uszkodzone data-* atrybuty nie mogą powstać przez UI ani odpowiedź API (CR-33: nie wstrzykuje się sztucznego DOM); obrona pozostaje w kodzie |

## compare/happy-path.test.js

| # | Reguła(y) | Stary test | Nowy test | Status |
|---|-----------|------------|-----------|--------|
| 38 | CR-32 | `cr32_table_renders_rows_and_placeholders` | `the comparison table renders verse by verse with placeholders` | pokryte |
| 39 | CR-24 / CR-32 | `cr32_selection_changes_do_not_fire_requests` | `selection changes wait for the confirmation` | pokryte |
| 40 | CR-32 / CR-31 | `cr32_url_restore_runs_the_comparison` | `opening a shared link restores the comparison` | pokryte |
| 41 | CR-32 / CR-31 | `cr32_pushstate_and_popstate` | `a confirmed comparison updates the URL and Back restores it` | pokryte |
| 42 | CR-32 / CR-31 | `cr32_search_link_restores_search_query_string` | `the search link carries the saved search query string` | pokryte |
| 43 | BUG-12 | `bug9_chapter_list_ready_on_load_and_submit_works` | `the chapter list is ready right after the page loads` | pokryte |

## compare/alternative-path.test.js

| # | Reguła(y) | Stary test | Nowy test | Status |
|---|-----------|------------|-----------|--------|
| 44 | W-S-12 | `cr32_error_keeps_table_and_shows_message` | `a failed comparison keeps the table and shows the message` | pokryte |
| 45 | BUG-12 | `bug9_incomplete_selection_shows_message_no_request` | `an incomplete selection shows a message, never a silent no-op` | pokryte |

## Podsumowanie

- 44 stare testy: **6 pokryte (wycinek)** · **37 pokryte** ·
  **1 świadomie wyłączone** (nr 37, z uzasadnieniem) · merged: 2→1 (nr 26).
- Nowe testy ponad mapę (dopełnienia, np. błędne parametry URL porównania)
  dopisują się do macierzy z adnotacją „ponad stare zestawy".
