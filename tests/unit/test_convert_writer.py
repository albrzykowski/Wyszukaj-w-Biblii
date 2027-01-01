from app.convert.writer import OutputBook, OutputChapter, OutputVerse, write_bible_xml


def test_cr18_writer_exact_beblia_byte_conventions(tmp_path) -> None:
    # Given
    dst = tmp_path / "out.xml"
    books = [
        OutputBook(31, [OutputChapter(1, [OutputVerse(1, "A & B < C > D")])]),
        OutputBook(62, [OutputChapter(1, [OutputVerse(1, 'quote "')])]),
    ]
    # When
    write_bible_xml(
        dst,
        language='Test "Lang"',
        status="Konwersja z modułu MyBible: a.mybible, suma SHA-256: abc",
        books=books,
    )
    # Then
    expected = (
        "\ufeff"
        '<?xml version="1.0" encoding="UTF-8"?>\r\n'
        '<bible language="Test &quot;Lang&quot;" '
        'status="Konwersja z modułu MyBible: a.mybible, suma SHA-256: abc" link="">\r\n'
        '\t<testament name="Old">\r\n'
        '\t\t<book number="31">\r\n'
        '\t\t\t<chapter number="1">\r\n'
        '\t\t\t\t<verse number="1">A &amp; B &lt; C &gt; D</verse>\r\n'
        '\t\t\t</chapter>\r\n'
        '\t\t</book>\r\n'
        '\t</testament>\r\n'
        '\t<testament name="New">\r\n'
        '\t\t<book number="62">\r\n'
        '\t\t\t<chapter number="1">\r\n'
        '\t\t\t\t<verse number="1">quote "</verse>\r\n'
        '\t\t\t</chapter>\r\n'
        '\t\t</book>\r\n'
        '\t</testament>\r\n'
        '</bible>\r\n'
    )
    assert dst.read_bytes() == expected.encode("utf-8")


def test_cr18_writer_is_deterministic(tmp_path) -> None:
    # Given
    books = [OutputBook(31, [OutputChapter(1, [OutputVerse(1, "text")])])]
    first, second = tmp_path / "a.xml", tmp_path / "b.xml"
    # When
    for dst in (first, second):
        write_bible_xml(dst, language="T", status="S", books=books)
    # Then
    assert first.read_bytes() == second.read_bytes()
