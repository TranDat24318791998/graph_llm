"""Crop one figure from each of two cited papers into the report's image folder.

Run from the repository root, after the papers are in ``refs/pdf/`` (see
``refs/README.md``):

    uv run --no-project --with pymupdf python report/tools/crop_cited_figures.py

Each figure sits at the top of its page, above its caption. The script takes the
area between the running header and the caption, trims the white margin, and
writes a 300-dpi PNG. The report credits the source in each caption.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pymupdf

PAPER_DIRECTORY = Path("refs/pdf")
OUTPUT_DIRECTORY = Path("report/images")
SEARCH_DPI = 150
OUTPUT_DPI = 300
WHITE_THRESHOLD = 245
MARGIN_POINTS = 2


@dataclass(frozen=True)
class CitedFigure:
    """Where one figure is in its paper and the name of the image to write."""

    bib_key: str
    page_number: int
    top_y: float
    caption_y: float
    output_name: str


FIGURES = (
    CitedFigure("fatemi2024talklikeagraph", 2, 40, 139, "cited_talklikeagraph_fig1"),
    CitedFigure("dihan2025mapeval", 2, 62, 325, "cited_mapeval_fig1"),
)


def trimmed_clip(page: pymupdf.Page, search: pymupdf.Rect) -> pymupdf.Rect:
    """Return the part of the search area that is not white, with a small margin."""
    pixmap = page.get_pixmap(clip=search, dpi=SEARCH_DPI, colorspace=pymupdf.csGRAY)
    width, height, samples = pixmap.width, pixmap.height, pixmap.samples
    rows = [y for y in range(height) if min(samples[y * width : (y + 1) * width]) < WHITE_THRESHOLD]
    columns = [x for x in range(width) if min(samples[x::width]) < WHITE_THRESHOLD]
    points_per_pixel = 72 / SEARCH_DPI
    return pymupdf.Rect(
        search.x0 + columns[0] * points_per_pixel - MARGIN_POINTS,
        search.y0 + rows[0] * points_per_pixel - MARGIN_POINTS,
        search.x0 + columns[-1] * points_per_pixel + MARGIN_POINTS,
        search.y0 + rows[-1] * points_per_pixel + MARGIN_POINTS,
    )


def main() -> None:
    """Write one PNG per cited figure and print its size in points."""
    for figure in FIGURES:
        document = pymupdf.open(PAPER_DIRECTORY / f"{figure.bib_key}.pdf")
        page = document[figure.page_number - 1]
        search = pymupdf.Rect(30, figure.top_y, page.rect.width - 30, figure.caption_y - 1)
        clip = trimmed_clip(page, search)
        page.get_pixmap(clip=clip, dpi=OUTPUT_DPI).save(
            OUTPUT_DIRECTORY / f"{figure.output_name}.png"
        )
        print(figure.output_name, f"{clip.width:.0f} x {clip.height:.0f} pt")


if __name__ == "__main__":
    main()
