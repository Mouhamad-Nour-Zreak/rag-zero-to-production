from rag.clean import clean_pages
from rag.load import Page


def make(*texts, source="paper.pdf"):
    return [Page(text=text, source=source, number=n) for n, text in enumerate(texts, start=1)]


def texts(pages):
    return [page.text for page in pages]


def test_repeated_headers_and_page_numbers_are_removed():
    pages = make("TITLE 1\nfirst text\n1", "TITLE 2\nsecond text\n2", "TITLE 3\nthird text\n3")
    assert texts(clean_pages(pages)) == ["first text", "second text", "third text"]


def test_a_first_line_that_does_not_repeat_is_kept():
    pages = make("Our method\nis fast.", "It is also small.")
    assert clean_pages(pages) == pages


def test_references_are_removed_but_the_appendix_stays():
    pages = make(
        "Conclusion text.\nReferences\n[1] A paper.",
        "[2] Another paper.",
        "[3] Last paper.\nA Training Details\nWe used Adam.",
    )
    cleaned = clean_pages(pages)
    assert texts(cleaned) == ["Conclusion text.", "A Training Details\nWe used Adam."]
    assert [page.number for page in cleaned] == [1, 3]


def test_references_in_one_paper_do_not_affect_the_next():
    pages = make("Text.\nReferences\n[1] X.", source="a.pdf") + make("Body text.", source="b.pdf")
    assert texts(clean_pages(pages)) == ["Text.", "Body text."]


def test_chart_labels_go_but_the_whole_caption_stays():
    caption = "Fig. 1. Search time vs. recall. Lower is better.\nMeasured on one CPU."
    page = f"The paragraph ends here.\n0,2\n0,4\nQuery time, ms\n\n{caption}"
    assert texts(clean_pages(make(page))) == [f"The paragraph ends here.\n{caption}"]


def test_a_sentence_about_a_figure_is_not_a_caption():
    pages = make("These results are clear\nFigure 2 compares both models.")
    assert clean_pages(pages) == pages


def test_a_heading_above_a_figure_is_kept():
    pages = make("B Human Evaluation\nFigure 4: The interface.")
    assert clean_pages(pages) == pages


def test_divider_lines_go_but_equation_symbols_stay():
    pages = make("Abstract text.\n—————— ——————\n1 Introduction\n∑\nx + y")
    assert texts(clean_pages(pages)) == ["Abstract text.\n1 Introduction\n∑\nx + y"]
