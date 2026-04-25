"""Export pandas DataFrame to a styled Excel workbook."""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

logger = logging.getLogger(__name__)

HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_FILL = PatternFill(start_color="305496", end_color="305496", fill_type="solid")
HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center")

MIN_COL_WIDTH = 10
MAX_COL_WIDTH = 60


def export(df: pd.DataFrame, output: str | Path, sheet_name: str = "Data") -> Path:
    """Write a DataFrame to xlsx with styled header, frozen panes, autosized columns.

    Returns the output path.
    """
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name=sheet_name, index=False)
        ws = writer.sheets[sheet_name]

        for col_idx, _ in enumerate(df.columns, 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.font = HEADER_FONT
            cell.fill = HEADER_FILL
            cell.alignment = HEADER_ALIGNMENT

        ws.freeze_panes = "A2"

        for col_idx, col_name in enumerate(df.columns, 1):
            max_len = max(
                len(str(col_name)),
                int(df[col_name].astype(str).map(len).max() or 0),
            )
            width = max(MIN_COL_WIDTH, min(max_len + 2, MAX_COL_WIDTH))
            ws.column_dimensions[get_column_letter(col_idx)].width = width

    logger.info("wrote %d rows to %s", len(df), output)
    return output
