"""CLI entry point for scrape-to-excel."""
from __future__ import annotations

import asyncio
import logging

import click
import pandas as pd

from src.exporter import export
from src.scraper import DEFAULT_BASE_URL, scrape


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.option("--output", "-o", default="books.xlsx", show_default=True,
              help="Output xlsx path.")
@click.option("--base-url", default=DEFAULT_BASE_URL, show_default=True,
              help="Site root URL.")
@click.option("--max-pages", default=5, show_default=True, type=int,
              help="Max list pages to scrape.")
@click.option("--concurrency", default=5, show_default=True, type=int,
              help="Parallel detail-page requests.")
@click.option("--log-level", default="INFO", show_default=True,
              type=click.Choice(["DEBUG", "INFO", "WARNING", "ERROR"]))
def main(
    output: str,
    base_url: str,
    max_pages: int,
    concurrency: int,
    log_level: str,
) -> None:
    """Scrape a site to xlsx (defaults: books.toscrape.com → books.xlsx)."""
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    books = asyncio.run(
        scrape(base_url=base_url, max_pages=max_pages, concurrency=concurrency)
    )
    if not books:
        click.echo("No items scraped — check the URL or selectors.", err=True)
        raise SystemExit(1)
    df = pd.DataFrame([b.to_row() for b in books])
    path = export(df, output)
    click.echo(f"Wrote {len(df)} rows to {path}")


if __name__ == "__main__":
    main()
