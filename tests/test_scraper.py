"""Tests for scraper module — parser functions only (no network)."""
from __future__ import annotations

from src.scraper import _parse_detail_page, _parse_list_page

LIST_HTML = """
<article class="product_pod">
  <h3><a href="book-one_1/index.html" title="Book One">Book One</a></h3>
  <p class="price_color">£10.99</p>
  <p class="instock availability">In stock</p>
  <p class="star-rating Three"></p>
</article>
<article class="product_pod">
  <h3><a href="book-two_2/index.html" title="Book Two">Book Two</a></h3>
  <p class="price_color">£25.00</p>
  <p class="instock availability">In stock</p>
  <p class="star-rating Five"></p>
</article>
"""

DETAIL_HTML = """
<ul class="breadcrumb">
  <li><a href="/">Home</a></li>
  <li><a href="/catalogue/category/books_1/index.html">Books</a></li>
  <li><a href="/catalogue/category/books/fiction_10/index.html">Fiction</a></li>
  <li class="active">Book One</li>
</ul>
<div id="product_description"></div>
<p>An excellent book about excellence.</p>
<table class="table table-striped">
  <tr><th>UPC</th><td>abc123def456</td></tr>
  <tr><th>Price (excl. tax)</th><td>£10.99</td></tr>
</table>
"""


def test_parse_list_page_extracts_books() -> None:
    books = _parse_list_page(
        LIST_HTML, "https://books.toscrape.com/catalogue/page-1.html"
    )
    assert len(books) == 2
    assert books[0].title == "Book One"
    assert books[0].price == 10.99
    assert books[0].rating == 3
    assert books[0].url.endswith("book-one_1/index.html")
    assert books[1].rating == 5


def test_parse_detail_page_extracts_metadata() -> None:
    details = _parse_detail_page(DETAIL_HTML)
    assert details["upc"] == "abc123def456"
    assert details["category"] == "Fiction"
    assert "excellent" in details["description"]


def test_parse_list_page_handles_missing_fields() -> None:
    books = _parse_list_page("<div>nothing here</div>", "https://example.com/")
    assert books == []
