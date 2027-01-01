"""CR-18 acceptance: real CLI conversion -> byte-exact Beblia XML."""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

import pytest

from app.load.xml_parser import parse_bible_xml
from tests.convert_fixtures import make_mybible_module, make_mysword_module

pytestmark = pytest.mark.acceptance

REPO_ROOT = Path(__file__).resolve().parents[2]


def _cli(*args: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT)}
    return subprocess.run(
        [sys.executable, "-m", "app.convert", *args],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_cr18_acceptance_mysword_cli_byte_exact(tmp_path: Path) -> None:
    # Given
    src = make_mysword_module(
        tmp_path / "BG-sample.bbl.mybible",
        [
            (
                31,
                1,
                1,
                "<TS>Obadiasz<Ts><RF q=*>Ref<Rf>Kowal <b>mówił</b> &amp; <br/>"
                "  &nbsp; widział.",
            ),
            (
                63,
                1,
                1,
                "Ziemia <i>karmiła</i><RF q=†>1 Kor 3:8<Rf> nas."
                " <Oto przychodzi zima: ciepło>",
            ),
            (64, 1, 1, "Spokój <CM> Spokój <CM>"),
        ],
        description="BG Sample 1875",
    )
    dst = tmp_path / "out.xml"
    # When
    run = _cli(f"--input={src}", f"--output={dst}")
    # Then
    assert run.returncode == 0, run.stderr
    assert "Converted 3 books, 3 chapters, 3 verses." in run.stdout
    assert "Removed markup blocks: 3" in run.stdout
    assert "Stripped markers: 2" in run.stdout
    assert "Deduplicated verses: 1" in run.stdout

    # Given
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    expected = (
        "\ufeff"
        '<?xml version="1.0" encoding="UTF-8"?>\r\n'
        '<bible language="BG Sample 1875" '
        f'status="Konwersja z modułu MyBible: BG-sample.bbl.mybible, suma SHA-256: {digest}" '
        'link="">\r\n'
        '\t<testament name="Old">\r\n'
        '\t\t<book number="31">\r\n'
        '\t\t\t<chapter number="1">\r\n'
        '\t\t\t\t<verse number="1">Kowal mówił &amp; widział.</verse>\r\n'
        '\t\t\t</chapter>\r\n'
        '\t\t</book>\r\n'
        '\t</testament>\r\n'
        '\t<testament name="New">\r\n'
        '\t\t<book number="63">\r\n'
        '\t\t\t<chapter number="1">\r\n'
        "\t\t\t\t<verse number=\"1\">Ziemia karmiła nas. "
        "&lt;Oto przychodzi zima: ciepło&gt;</verse>\r\n"
        '\t\t\t</chapter>\r\n'
        '\t\t</book>\r\n'
        '\t\t<book number="64">\r\n'
        '\t\t\t<chapter number="1">\r\n'
        '\t\t\t\t<verse number="1">Spokój</verse>\r\n'
        '\t\t\t</chapter>\r\n'
        '\t\t</book>\r\n'
        '\t</testament>\r\n'
        '</bible>\r\n'
    )
    assert dst.read_bytes() == expected.encode("utf-8")

    records = parse_bible_xml(dst)
    assert [(r.book_number, r.chapter, r.verse, r.text) for r in records] == [
        (31, 1, 1, "Kowal mówił & widział."),
        (63, 1, 1, "Ziemia karmiła nas. <Oto przychodzi zima: ciepło>"),
        (64, 1, 1, "Spokój"),
    ]

    # Given
    second = tmp_path / "out2.xml"
    # When
    assert _cli(f"--input={src}", f"--output={second}").returncode == 0
    # Then
    assert second.read_bytes() == dst.read_bytes()


def test_cr18_acceptance_mybible_cli_and_error_exit(tmp_path: Path) -> None:
    # Given
    src = make_mybible_module(
        tmp_path / "mb.mybible",
        [(310, 1, 1, "<b>Obadjasz</b> &lt; <u>1</u>")],
        [(310, "Ob", "Abdiasz"), (680, "3 Mach", "Trzecia Księga Machabejska")],
        description="MyBible Sample",
    )
    dst = tmp_path / "out.xml"
    # When
    run = _cli(f"--input={src}", f"--output={dst}")
    # Then
    assert run.returncode == 0, run.stderr
    assert "Rejected books: 680 (3 Mach / Trzecia Księga Machabejska)" in run.stdout
    assert '<verse number="1">Obadjasz &lt; 1</verse>' in dst.read_text(encoding="utf-8-sig")

    # Given
    bad = tmp_path / "bad.mybible"
    bad.write_bytes(b"not sqlite")
    # When
    failed = _cli(f"--input={bad}", f"--output={tmp_path / 'bad.xml'}")
    # Then
    assert failed.returncode == 1
    assert "error:" in failed.stderr


@pytest.mark.real_e2e
def test_cr18_real_bg1875_module(tmp_path: Path) -> None:
    # Given
    src = REPO_ROOT / "data" / "BG1875.bbl.mybible"
    if not src.is_file():
        pytest.skip("data/BG1875.bbl.mybible not available")
    dst = tmp_path / "bg1875.xml"
    # When
    run = _cli(f"--input={src}", f"--output={dst}")
    # Then
    assert run.returncode == 0, run.stderr
    assert "Converted 66 books, 1189 chapters, 31171 verses." in run.stdout
    assert "Removed markup blocks: 8546" in run.stdout
    records = parse_bible_xml(dst)
    by_ref = {(r.book_number, r.chapter, r.verse): r.text for r in records}
    assert by_ref[(1, 1, 1)]  # CR-35: no scripture quoted in tests
    assert by_ref[(43, 3, 16)]
    assert "<RF" not in dst.read_text(encoding="utf-8-sig")
    assert "<TS" not in dst.read_text(encoding="utf-8-sig")


@pytest.mark.real_e2e
def test_cr18_real_wujek1599_module(tmp_path: Path) -> None:
    # Given
    src = REPO_ROOT / "data" / "Biblia Jakuba Wujka_1599_-_v.bbl.mybible"
    if not src.is_file():
        pytest.skip("data/Biblia Jakuba Wujka_1599_-_v.bbl.mybible not available")
    dst = tmp_path / "wujek1599.xml"
    # When
    run = _cli(f"--input={src}", f"--output={dst}")
    # Then
    assert run.returncode == 0, run.stderr
    assert "Converted 66 books, 1189 chapters, 31102 verses." in run.stdout
    assert "Removed markup blocks: 0" in run.stdout
    assert "Warnings: 0" in run.stdout
    records = parse_bible_xml(dst)
    by_ref = {(r.book_number, r.chapter, r.verse): r.text for r in records}
    assert by_ref[(1, 1, 1)]  # CR-35: no scripture quoted in tests
    assert by_ref[(43, 3, 16)]


@pytest.mark.real_e2e
def test_cr18_real_bt5_module(tmp_path: Path) -> None:
    # Given
    src = REPO_ROOT / "data" / "Biblia Tysiaclecia Wyd V V1_1.bbl.mybible"
    if not src.is_file():
        pytest.skip("data/Biblia Tysiaclecia Wyd V V1_1.bbl.mybible not available")
    dst = tmp_path / "bt5.xml"
    # When
    run = _cli(f"--input={src}", f"--output={dst}")
    # Then
    assert run.returncode == 0, run.stderr
    assert "Converted 66 books, 1189 chapters, 31102 verses." in run.stdout
    assert "Warnings: 0" in run.stdout
    records = parse_bible_xml(dst)
    by_ref = {(r.book_number, r.chapter, r.verse): r.text for r in records}
    assert by_ref[(1, 1, 1)]  # CR-35: no scripture quoted in tests
    assert by_ref[(43, 3, 16)]
    content = dst.read_text(encoding="utf-8-sig")
    assert "<br>" not in content
    assert "\xa0" not in content


@pytest.mark.real_e2e
def test_cr18_real_poznanska_and_pubg_modules(tmp_path: Path) -> None:
    # Given / When / Then
    for name, expected_language, expected_blocks in (
        ("Biblia_Poznanska.bbl.mybible", "Biblia poznanska - z apokryfami v.1.5", 0),
        ("pubg.bbl.mybible", "Uwspółcześniona Biblia Gdańska", 116),
    ):
        src = REPO_ROOT / "data" / name
        if not src.is_file():
            pytest.skip(f"data/{name} not available")
        dst = tmp_path / f"{name}.xml"
        run = _cli(f"--input={src}", f"--output={dst}")
        assert run.returncode == 0, run.stderr
        assert "Converted 66 books, 1189 chapters, 31102 verses." in run.stdout
        assert f"Removed markup blocks: {expected_blocks}" in run.stdout
        assert "Warnings: 0" in run.stdout
        assert f'language="{expected_language}"' in dst.read_text(encoding="utf-8-sig")
        assert len(parse_bible_xml(dst)) == 31102


@pytest.mark.real_e2e
def test_cr18_real_warszawska_module(tmp_path: Path) -> None:
    # Given
    src = REPO_ROOT / "data" / "Biblia Warszawska.bbl.mybible"
    if not src.is_file():
        pytest.skip("data/Biblia Warszawska.bbl.mybible not available")
    dst = tmp_path / "bw.xml"
    # When
    run = _cli(f"--input={src}", f"--output={dst}")
    # Then
    assert run.returncode == 0, run.stderr
    assert "Converted 66 books, 1189 chapters, 31014 verses." in run.stdout
    assert "Stripped markers: 805" in run.stdout
    assert "Deduplicated verses: 714" in run.stdout
    assert "Warnings: 88" in run.stdout
    records = parse_bible_xml(dst)
    by_ref = {(r.book_number, r.chapter, r.verse): r.text for r in records}
    # duplicated module text collapsed around <CM>; CR-35: the content check
    # is a hash, so no scripture is quoted in the test source
    import hashlib

    assert (
        hashlib.sha256(by_ref[(1, 9, 9)].encode()).hexdigest()
        == "a08977bccc9bb2b79ba4b9087559c39e67dbc4742a9cec67c549f83c0ae20068"
    )
    assert (66, 22, 21) not in by_ref or "Amen" in by_ref[(66, 22, 21)]
    # chapter made only of empty verses keeps its place (empty chapter element,
    # BW Ml 4 — same precedent as Ml 4 in the SNP corpus)
    assert '<chapter number="4">\r\n\t\t\t</chapter>' in dst.read_bytes().decode("utf-8-sig")


@pytest.mark.real_e2e
def test_cr18_real_warszawsko_praska_module(tmp_path: Path) -> None:
    # Given
    src = REPO_ROOT / "data" / "Biblia Warszawsko-Praska.bbl.mybible"
    if not src.is_file():
        pytest.skip("data/Biblia Warszawsko-Praska.bbl.mybible not available")
    dst = tmp_path / "bwp.xml"
    # When
    run = _cli(f"--input={src}", f"--output={dst}")
    # Then
    assert run.returncode == 0, run.stderr
    assert "Converted 66 books, 1189 chapters, 31102 verses." in run.stdout
    assert "Warnings: 0" in run.stdout
    records = parse_bible_xml(dst)
    by_ref = {(r.book_number, r.chapter, r.verse): r.text for r in records}
    # literal angle brackets survive in a real module; CR-35: no scripture
    # quoted — the check is structural (the verse starts with '<')
    assert by_ref[(66, 16, 15)].startswith("<")
    assert "&lt;Oto" in dst.read_bytes().decode("utf-8-sig")


@pytest.mark.real_e2e
def test_cr18_real_nbg_module(tmp_path: Path) -> None:
    # Given
    src = REPO_ROOT / "data" / "nbgpolishbible.bbl.mybible"
    if not src.is_file():
        pytest.skip("data/nbgpolishbible.bbl.mybible not available")
    dst = tmp_path / "nbg.xml"
    # When
    run = _cli(f"--input={src}", f"--output={dst}")
    # Then
    assert run.returncode == 0, run.stderr
    assert "Converted 66 books, 1189 chapters, 31162 verses." in run.stdout
    assert "Warnings: 2" in run.stdout
    assert "Book 29: 4 chapters, expected 3 (different versification)" in run.stdout
    assert "Book 39: 3 chapters, expected 4 (different versification)" in run.stdout
    records = parse_bible_xml(dst)
    by_ref = {(r.book_number, r.chapter, r.verse): r.text for r in records}
    assert by_ref[(1, 1, 1)]  # CR-35: no scripture quoted in tests
    assert by_ref[(29, 4, 21)]  # Joel 4 exists in the Hebrew versification
