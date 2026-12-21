# SPDX-FileCopyrightText: 2026 Daryll Swer
# SPDX-License-Identifier: MIT
"""The published sheet reference replaced by the archive's visual model."""

SHEET_SLUG = "as141253-ipv6-architecture-example"
SHEET_SOURCE_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vQ32t5C9BW-rV36gUo93uYcLw9GMPqg7BMks8u17dlLhWmIUzIdCe4iexLBQKdnDwykAom929K2dTxR/pubhtml"
SHEET_MARKDOWN_HREF = f"../../../data/sheets/{SHEET_SLUG}/visual.html"
SHEET_PAGES_HREF = f"../../sheets/{SHEET_SLUG}/visual.html"


def is_sheet_source_url(url: str) -> bool:
    """Match the resolved published URL, allowing its existing trailing-slash variant."""
    return url.rstrip("/") == SHEET_SOURCE_URL
