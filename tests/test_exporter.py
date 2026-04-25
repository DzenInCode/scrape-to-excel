"""Tests for exporter module."""
from __future__ import annotations

import pandas as pd
from openpyxl import load_workbook

from src.exporter import export


def test_export_writes_styled_xlsx(tmp_path) -> None:
    df = pd.DataFrame({
        "Title": ["Foo", "Bar Baz"],
        "Price": [9.99, 19.50],
    })
    output = tmp_path / "out.xlsx"
    export(df, output)
    assert output.exists()

    wb = load_workbook(output)
    ws = wb.active
    assert ws.cell(row=1, column=1).font.bold is True
    assert ws.freeze_panes == "A2"
    assert ws.cell(row=2, column=1).value == "Foo"
    assert ws.cell(row=3, column=2).value == 19.50


def test_export_creates_parent_dir(tmp_path) -> None:
    df = pd.DataFrame({"a": [1]})
    output = tmp_path / "nested" / "dir" / "out.xlsx"
    export(df, output)
    assert output.exists()
