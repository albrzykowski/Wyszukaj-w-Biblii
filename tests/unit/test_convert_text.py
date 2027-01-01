import pytest

from app.convert.errors import ConversionError
from app.convert.text import clean_text


def test_cr18_mybible_formatting_tags_and_entities() -> None:
    # Given
    raw = "  <b>Słowo</b> &amp; <i>light</i><br/>  &nbsp;  <sup>1</sup>\n <span>x</span> "
    # When / Then
    assert clean_text(raw, "mybible").text == "Słowo & light 1 x"


def test_cr18_mybible_supports_u_tag() -> None:
    # Given / When / Then
    assert clean_text("<u>Potém</u>", "mybible").text == "Potém"


def test_cr18_mysword_drops_footnote_content_and_case_flipped_close() -> None:
    # Given
    raw = (
        "Wtedy ziemia <RF q=*>* 12:4.<Rf> wydała plon, "
        "że żniwa <RF q=†>† 12:5.<Rf> przyszły."
    )
    # When
    result = clean_text(raw, "mysword")
    # Then
    assert result.text == "Wtedy ziemia wydała plon, że żniwa przyszły."
    assert result.dropped_blocks == 2


def test_cr18_mysword_drops_module_headings_and_keeps_formatting() -> None:
    # Given
    raw = "<TS>Pierwsze rozdziały.<br/>GENESIS.<Ts>Na <b>polu</b> wyrosła zboże."
    # When
    result = clean_text(raw, "mysword")
    # Then
    assert result.text == "Na polu wyrosła zboże."
    assert result.dropped_blocks == 1


def test_cr18_mysword_strips_layout_markers_keeping_content() -> None:
    # When
    result = clean_text("a <CM> b <CL> c <CI> d", "mysword")
    # Then
    assert result.text == "a b c d"
    assert result.markers == 2  # <CI> is a spacing tag, not a marker


def test_cr18_literal_angle_brackets_are_kept_as_text() -> None:
    # Given
    raw = "<Oto przychodzi zima: Cieszy się każdy, kto spał>. Amen."
    # When
    result = clean_text(raw, "mysword")
    # Then
    assert result.text == "<Oto przychodzi zima: Cieszy się każdy, kto spał>. Amen."


def test_cr18_tag_shaped_unknown_tag_still_aborts() -> None:
    # Given / When / Then
    with pytest.raises(ConversionError, match="<Uwaga>"):
        clean_text("text <Uwaga> dalszy", "mysword")


def test_cr18_mysword_accepts_xml_style_drop_close() -> None:
    # Given / When / Then
    assert clean_text("a<RF q=*>ref</RF>b", "mysword") == clean_text(
        "a<RF q=*>ref<Rf>b", "mysword"
    )


def test_cr18_unknown_tag_aborts_with_sample() -> None:
    # When / Then
    with pytest.raises(ConversionError, match="<table>"):
        clean_text("text <table>bad</table>", "mysword")
    # When / Then
    with pytest.raises(ConversionError, match="<a href"):
        clean_text("text <a href='x'>link</a>", "mybible")


@pytest.mark.parametrize(
    "raw",
    [
        "<RF q=*>unclosed",
        "stray<Rf>",
        "plain < without tag",
        "text < malformed",
    ],
)
def test_cr18_malformed_markup_aborts(raw: str) -> None:
    # Given / When / Then
    with pytest.raises(ConversionError):
        clean_text(raw, "mysword")
