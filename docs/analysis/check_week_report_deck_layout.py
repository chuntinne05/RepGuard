"""Static layout check for the generated deck.

Renders nothing; estimates wrapped-line counts with the real Segoe UI metrics so
text overflow and table growth are caught before the file reaches PowerPoint.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import ImageFont
from pptx import Presentation
from pptx.util import Emu

DECK = Path("docs/presentation/RepGuard_Week_Report_2026-10-27.pptx")
FONT_REG = r"C:\Windows\Fonts\segoeui.ttf"
FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"

SLIDE_W_IN = 13.333
SLIDE_H_IN = 7.5
SAFE_BOTTOM = 6.86  # footer band starts at 6.94


def _font(pt: float, bold: bool):
    px = max(int(round(pt * 96 / 72)), 6)
    try:
        return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, px)
    except Exception:
        return ImageFont.load_default()


def wrap_lines(text: str, width_in: float, pt: float, bold: bool) -> int:
    """Greedy word wrap using measured advance widths, in inches."""
    f = _font(pt, bold)
    avail = width_in * 96  # points at 96 dpi == px
    total = 0
    for para in text.split("\n"):
        words = para.split(" ")
        line = ""
        lines = 1
        for w in words:
            trial = (line + " " + w).strip()
            if f.getlength(trial) <= avail or not line:
                line = trial
            else:
                lines += 1
                line = w
        total += lines
    return max(total, 1)


def run() -> int:
    prs = Presentation(str(DECK))
    problems: list[str] = []

    for idx, slide in enumerate(prs.slides, start=1):
        boxes = []
        for shp in slide.shapes:
            left = Emu(shp.left).inches
            top = Emu(shp.top).inches
            width = Emu(shp.width).inches
            height = Emu(shp.height).inches
            boxes.append((shp, left, top, width, height))

            if left + width > SLIDE_W_IN + 0.02:
                problems.append(f"s{idx}: shape right edge {left + width:.2f}in > slide")
            if top + height > SLIDE_H_IN + 0.02:
                problems.append(f"s{idx}: shape bottom {top + height:.2f}in > slide")

            if shp.has_table:
                tbl = shp.table
                est_total = 0.0
                for r, row in enumerate(tbl.rows):
                    row_need = 0.0
                    for c, cell in enumerate(row.cells):
                        col_w = Emu(tbl.columns[c].width).inches - 0.16
                        text = cell.text_frame.text or " "
                        sizes = []
                        for p in cell.text_frame.paragraphs:
                            for run in p.runs:
                                if run.font.size is not None:
                                    sizes.append(run.font.size.pt)
                        pt = max(sizes) if sizes else 11
                        bold = r == 0
                        n = wrap_lines(text, col_w, pt, bold)
                        row_need = max(row_need, n * pt * 1.22 / 72 + 0.09)
                    est_total += max(row_need, Emu(row.height).inches)
                if top + est_total > SAFE_BOTTOM:
                    problems.append(
                        f"s{idx}: TABLE grows to {top + est_total:.2f}in "
                        f"(top {top:.2f}, est {est_total:.2f}) — overlaps footer/next block"
                    )
                # table vs later shapes on the same slide
                for other, l2, t2, w2, h2 in boxes[:-1]:
                    if other is shp:
                        continue
                    if t2 > top + 0.05 and l2 < left + width and l2 + w2 > left:
                        if t2 < top + est_total - 0.05:
                            problems.append(
                                f"s{idx}: TABLE bottom {top + est_total:.2f}in overlaps "
                                f"shape at {t2:.2f}in"
                            )

            if shp.has_text_frame and shp.text_frame.text.strip():
                tf = shp.text_frame
                need = 0.0
                for p in tf.paragraphs:
                    text = "".join(r.text for r in p.runs)
                    if not text.strip():
                        need += 0.12
                        continue
                    sizes = [r.font.size.pt for r in p.runs if r.font.size is not None]
                    pt = max(sizes) if sizes else 14
                    bold = any(r.font.bold for r in p.runs)
                    n = wrap_lines(text, width - 0.24, pt, bold)
                    spacing = p.space_after.pt if p.space_after is not None else 0
                    need += n * pt * 1.2 / 72 + spacing / 72
                need += 0.12
                if need > height + 0.18:
                    problems.append(
                        f"s{idx}: TEXT overflow {need:.2f}in in {height:.2f}in box "
                        f"(“{tf.text[:42].strip()}…”)"
                    )

    if problems:
        print(f"{len(problems)} warning(s):")
        for p in problems:
            print(" -", p)
    else:
        print("layout OK: no overflow / collision detected")
    print(f"slides: {len(prs.slides.__iter__.__self__._sldIdLst)}")
    return 0


if __name__ == "__main__":
    sys.exit(run())
