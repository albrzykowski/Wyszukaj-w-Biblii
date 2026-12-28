import pytest

from app.convert.errors import ConversionError
from app.convert.text import clean_text


def test_cr18_mybible_formatting_tags_and_entities() -> None:
    raw = "  <b>Słowo</b> &amp; <i>light</i><br/>  &nbsp;  <sup>1</sup>\n <span>x</span> "
    assert clean_text(raw, "mybible").text == "Słowo & light 1 x"


def test_cr18_mybible_supports_u_tag() -> None:
    assert clean_text("<u>Potém</u>", "mybible").text == "Potém"


def test_cr18_mysword_drops_footnote_content_and_case_flipped_close() -> None:
    raw = (
        "Albowiem tak Bóg <RF q=*>* 1 Jan 4:9.<Rf> umiłował świat, "
        "że Syna <RF q=†>† Mark 16:16.<Rf> dał."
    )
    result = clean_text(raw, "mysword")
    assert result.text == "Albowiem tak Bóg umiłował świat, że Syna dał."
    assert result.dropped_blocks == 2


def test_cr18_mysword_drops_module_headings_and_keeps_formatting() -> None:
    raw = "<TS>Pierwsze Księgi.<br/>GENESIS.<Ts>Na <b>początku</b> stworzył Bóg."
    result = clean_text(raw, "mysword")
    assert result.text == "Na początku stworzył Bóg."
    assert result.dropped_blocks == 1


def test_cr18_mysword_strips_layout_markers_keeping_content() -> None:
    result = clean_text("a <CM> b <CL> c <CI> d", "mysword")
    assert result.text == "a b c d"
    assert result.markers == 2  # <CI> is a spacing tag, not a marker


def test_cr18_literal_angle_brackets_are_kept_as_text() -> None:
    raw = "<Oto przychodzę jak złodziej: Błogosławiony każdy, kto czuwa>. Amen."
    result = clean_text(raw, "mysword")
    assert result.text == "<Oto przychodzę jak złodziej: Błogosławiony każdy, kto czuwa>. Amen."


def test_cr18_tag_shaped_unknown_tag_still_aborts() -> None:
    with pytest.raises(ConversionError, match="<Uwaga>"):
        clean_text("text <Uwaga> dalszy", "mysword")


def test_cr18_mysword_accepts_xml_style_drop_close() -> None:
    assert clean_text("a<RF q=*>ref</RF>b", "mysword") == clean_text(
        "a<RF q=*>ref<Rf>b", "mysword"
    )


def test_cr18_unknown_tag_aborts_with_sample() -> None:
    with pytest.raises(ConversionError, match="<table>"):
        clean_text("text <table>bad</table>", "mysword")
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
    with pytest.raises(ConversionError):
        clean_text(raw, "mysword")
