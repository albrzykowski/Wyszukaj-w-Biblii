"""Static guard for the GUI stylesheet (BUG-7).

jsdom does not apply CSS, so no DOM test can verify hiding behavior; the
guard asserts the stylesheet keeps the rule that lets the `hidden`
attribute beat the author display rules (.status/.pager define
display:flex, which would otherwise override the UA stylesheet's
[hidden] rule).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

STYLES = Path(__file__).resolve().parents[2] / "app" / "search" / "static" / "styles.css"


@pytest.fixture(scope="module")
def css_text() -> str:
    return STYLES.read_text(encoding="utf-8")


def test_bug7_hidden_attribute_rule_exists(css_text: str) -> None:
    # Given
    # The rule must set display: none with !important (restoring the UA
    # default the author display rules broke).
    # When
    rule = re.search(r"\[hidden\]\s*\{[^}]*display:\s*none\s*!important[^}]*\}", css_text)
    # Then
    assert rule is not None, "styles.css must contain [hidden] { display: none !important }"


def test_hidden_rule_precedes_the_display_flex_rules(css_text: str) -> None:
    # Given / When / Then
    # The guard rule must be at the TOP of the stylesheet (before the
    # .status/.pager/.find-bar display rules) — CSS order documents intent;
    # !important makes the position irrelevant technically, the top keeps it
    # from being lost in later edits.
    assert css_text.index("[hidden]") < css_text.index(".status {")


def test_cr34_underline_styles_are_gone(css_text: str) -> None:
    # Given / When / Then
    # CR-34: one solid underline for every mode — the per-mode classes and
    # the legend styles must not come back.
    assert not re.search(r"mark\.(full|dashed)\b", css_text)
    assert ".status-legend" not in css_text


def test_cr27_disabled_option_rules_exist(css_text: str) -> None:
    # Given / When
    # jsdom does not apply CSS; guard the CR-27 disabled-option styling:
    # grayed-out label + not-allowed cursor for the label and the checkbox.
    # Then
    assert re.search(r"\.case-option--disabled\s*\{[^}]*cursor:\s*not-allowed", css_text)
    assert re.search(r"\.case-option input:disabled\s*\{[^}]*cursor:\s*not-allowed", css_text)


def test_cr28_relevance_rule_exists(css_text: str) -> None:
    # Given / When / Then
    # jsdom does not apply CSS; guard the CR-28 relevance label styling.
    assert re.search(r"\.relevance\s*\{[^}]*margin-left:\s*auto", css_text)


def test_cr29_selected_verse_label_is_gone(css_text: str) -> None:
    # Given / When
    # CR-29: the "wynik wybrany" pseudo-element label covered the verse text
    # below; the frame alone marks the selection. Guard against its return
    # (e.g. by re-copying the D-S-6 template).
    # Then
    assert "wynik wybrany" not in css_text
    assert not re.search(r"\.verse--selected::after", css_text)
