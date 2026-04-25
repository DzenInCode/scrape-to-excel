"""Async scraper for books.toscrape.com — adapt the two parser functions for your site."""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL = "https://books.toscrape.com/"
DEFAULT_HEADERS = {
    "User-Agent": "scrape-to-excel/0.1 (+https://github.com/DzenInCode/scrape-to-excel)"
}

RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


@dataclass
class Book:
    title: str
    price: float
    rating: int
    availability: str
    url: str
    upc: str = ""
    description: str = ""
    category: str = ""

    def to_row(self) -> dict[str, object]:
        return {
            "Title": self.title,
            "Price (£)": self.price,
            "Rating (1-5)": self.rating,
            "Availability": self.availability,
            "Category": self.category,
            "UPC": self.upc,
            "Description": self.description,
            "URL": self.url,
        }


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=8))
async def _fetch(client: httpx.AsyncClient, url: str) -> str:
    response = await client.get(url)
    response.raise_for_status()
    return response.text


def _parse_list_page(html: str, page_url: str) -> list[Book]:
    soup = BeautifulSoup(html, "lxml")
    books: list[Book] = []
    for article in soup.select("article.product_pod"):
        link = article.select_one("h3 a")
        title = link.get("title", "") if link else ""
        rel_url = link.get("href", "") if link else ""
        url = urljoin(page_url, rel_url)

        price_tag = article.select_one("p.price_color")
        price_text = price_tag.text.strip().lstrip("£") if price_tag else "0"
        try:
            price = float(price_text)
        except ValueError:
            price = 0.0

        avail_tag = article.select_one("p.availability")
        availability = avail_tag.text.strip() if avail_tag else ""

        rating = 0
        rating_tag = article.select_one("p.star-rating")
        if rating_tag:
            for word, num in RATING_MAP.items():
                if word in rating_tag.get("class", []):
                    rating = num
                    break

        books.append(
            Book(
                title=title,
                price=price,
                rating=rating,
                availability=availability,
                url=url,
            )
        )
    return books


def _parse_detail_page(html: str) -> dict[str, str]:
    soup = BeautifulSoup(html, "lxml")
    desc_tag = soup.select_one("#product_description ~ p")
    description = desc_tag.text.strip() if desc_tag else ""

    info: dict[str, str] = {}
    for row in soup.select("table.table-striped tr"):
        th = row.find("th")
        td = row.find("td")
        if th and td:
            info[th.text.strip()] = td.text.strip()

    breadcrumb = soup.select("ul.breadcrumb li a")
    category = breadcrumb[-1].text.strip() if len(breadcrumb) >= 3 else ""

    return {
        "description": description,
        "upc": info.get("UPC", ""),
        "category": category,
    }


async def _enrich(
    client: httpx.AsyncClient,
    book: Book,
    semaphore: asyncio.Semaphore,
) -> None:
    async with semaphore:
        try:
            html = await _fetch(client, book.url)
        except httpx.HTTPError as exc:
            logger.warning("detail %s failed: %s", book.url, exc)
            return
        details = _parse_detail_page(html)
        book.description = details["description"]
        book.upc = details["upc"]
        book.category = details["category"]


async def scrape(
    *,
    base_url: str = DEFAULT_BASE_URL,
    max_pages: int = 5,
    concurrency: int = 5,
    timeout: float = 10.0,
) -> list[Book]:
    """Scrape book listings + details. Returns the enriched list of Book records."""
    semaphore = asyncio.Semaphore(concurrency)
    books: list[Book] = []

    async with httpx.AsyncClient(headers=DEFAULT_HEADERS, timeout=timeout) as client:
        for page_num in range(1, max_pages + 1):
            page_url = urljoin(base_url, f"catalogue/page-{page_num}.html")
            try:
                html = await _fetch(client, page_url)
            except httpx.HTTPError as exc:
                logger.warning("list page %d failed: %s", page_num, exc)
                continue

            page_books = _parse_list_page(html, page_url)
            if not page_books:
                logger.info("page %d empty, stopping pagination", page_num)
                break
            books.extend(page_books)
            logger.info("page %d: %d books", page_num, len(page_books))

        await asyncio.gather(*(_enrich(client, b, semaphore) for b in books))

    return books
