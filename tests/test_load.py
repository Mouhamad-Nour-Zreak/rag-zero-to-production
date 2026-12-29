import pytest

from rag import load
from rag.clean import clean_text
from rag.load import Page, load_file, load_folder


def test_clean_text_joins_words_split_across_lines():
    assert clean_text("dense retrie-\nval works") == "dense retrieval works"


def test_clean_text_keeps_paragraphs_and_removes_noise():
    assert clean_text("  ﬁrst   line \n\n\n\n second\x00 ") == "first line\n\nsecond"


def test_clean_text_repairs_leaked_glyph_names():
    assert clean_text("/T_he li/t_tle e/f_f_icient model") == "The little efficient model"


def test_text_file_keeps_its_name(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("مرحبا RAG", encoding="utf-8")
    assert load_file(path) == [Page(text="مرحبا RAG", source="notes.txt", number=None)]


def test_pdf_page_numbers_survive_an_empty_page(tmp_path, monkeypatch):
    class FakePage:
        def __init__(self, text):
            self.text = text

        def extract_text(self):
            return self.text

    class FakeReader:
        def __init__(self, path):
            self.pages = [FakePage("one"), FakePage("  "), FakePage("three")]

    monkeypatch.setattr(load, "PdfReader", FakeReader)
    pages = load_file(tmp_path / "paper.pdf")
    assert [(page.text, page.number) for page in pages] == [("one", 1), ("three", 3)]


def test_folder_is_sorted_and_skips_other_files(tmp_path):
    (tmp_path / "b.txt").write_text("second")
    (tmp_path / "a.md").write_text("first")
    (tmp_path / "image.png").write_bytes(b"not text")
    assert [page.source for page in load_folder(tmp_path)] == ["a.md", "b.txt"]


def test_unsupported_file_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="Unsupported"):
        load_file(tmp_path / "slides.pptx")
