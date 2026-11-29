"""Rough PNG preview of the deck (no PowerPoint/LibreOffice needed).

Draws shape fills, wrapped text, table grids and ovals/arrows so icons are
checkable. Charts are drawn as labelled placeholders. QA only — not a deliverable.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Emu

DECK = Path("docs/presentation/RepGuard_Week_Report_2026-10-27.pptx")
OUTDIR = Path("docs/presentation/preview")
DPI = 96
FONT_REG = r"C:\Windows\Fonts\segoeui.ttf"
FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
_cache: dict = {}

OVAL = {"OVAL", "DONUT"}
CHEVRON = {"CHEVRON"}
ARROWS = {"RIGHT_ARROW", "LEFT_ARROW", "UP_ARROW", "DOWN_ARROW"}


def font(pt: float, bold: bool):
    key = (round(pt, 1), bold)
    if key not in _cache:
        px = max(int(round(pt * DPI / 72)), 6)
        try:
            _cache[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, px)
        except Exception:
            _cache[key] = ImageFont.load_default()
    return _cache[key]


def rgb(color_obj, default=(0, 0, 0)):
    try:
        c = color_obj.rgb
        return (c[0], c[1], c[2])
    except Exception:
        return default


def wrap(text: str, width_px: float, f) -> list[str]:
    out = []
    for para in text.split("\n"):
        if not para:
            out.append("")
            continue
        line = ""
        for w in para.split(" "):
            trial = (line + " " + w).strip()
            if f.getlength(trial) <= width_px or not line:
                line = trial
            else:
                out.append(line)
                line = w
        out.append(line)
    return out


def draw_text_block(draw, shape, left, top, width, height):
    tf = shape.text_frame
    y = top + 3
    for p in tf.paragraphs:
        text = "".join(r.text for r in p.runs)
        sizes = [r.font.size.pt for r in p.runs if r.font.size is not None]
        pt = max(sizes) if sizes else 14
        bold = any(r.font.bold for r in p.runs)
        colors = [rgb(r.font.color) for r in p.runs
                  if r.font.color and r.font.color.type is not None]
        color = colors[0] if colors else (20, 24, 31)
        f = font(pt, bold)
        align = p.alignment
        for line in wrap(text, width - 6, f):
            tw = f.getlength(line)
            x = left + 3
            if align is not None and int(align) == 2:
                x = left + (width - tw) / 2
            elif align is not None and int(align) == 3:
                x = left + width - tw - 3
            draw.text((x, y), line, font=f, fill=color)
            y += pt * DPI / 72 * 1.18
        y += (p.space_after.pt if p.space_after is not None else 0) * DPI / 72


def render(slide, idx: int):
    W, H = int(13.333 * DPI), int(7.5 * DPI)
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)

    for shp in slide.shapes:
        left = Emu(shp.left).inches * DPI
        top = Emu(shp.top).inches * DPI
        width = Emu(shp.width).inches * DPI
        height = Emu(shp.height).inches * DPI

        if shp.has_chart:
            d.rectangle([left, top, left + width, top + height],
                        outline=(190, 196, 204), width=2)
            for i in range(1, 5):
                yy = top + height * i / 5
                d.line([left, yy, left + width, yy], fill=(238, 241, 245))
            title = shp.chart.chart_title.text_frame.text if shp.chart.has_title else ""
            f = font(9.5, True)
            d.text((left + (width - f.getlength(title)) / 2, top - 15), title, font=f,
                   fill=(20, 24, 31))
            names = [s.name for s in shp.chart.series]
            vals = sorted({v for s in shp.chart.series for v in s.values if v is not None})
            f2 = font(8.5, False)
            d.text((left + 5, top + 5), "CHART · " + " / ".join(names), font=f2,
                   fill=(120, 130, 145))
            d.text((left + 5, top + height - 16),
                   "values: " + ", ".join(f"{v:g}" for v in vals), font=f2,
                   fill=(120, 130, 145))
            continue

        if shp.has_table:
            tbl = shp.table
            y = top
            for r, row in enumerate(tbl.rows):
                rh = Emu(row.height).inches * DPI
                x = left
                maxh = rh
                cells = []
                for c, cell in enumerate(row.cells):
                    cw = Emu(tbl.columns[c].width).inches * DPI
                    try:
                        fill = rgb(cell.fill.fore_color, (255, 255, 255))
                    except Exception:
                        fill = (255, 255, 255)
                    sizes = [rn.font.size.pt for p in cell.text_frame.paragraphs
                             for rn in p.runs if rn.font.size is not None]
                    pt = max(sizes) if sizes else 11
                    colr = (255, 255, 255) if r == 0 else (44, 50, 59)
                    for p in cell.text_frame.paragraphs:
                        for rn in p.runs:
                            if rn.font.color and rn.font.color.type is not None:
                                colr = rgb(rn.font.color, colr)
                    cells.append((x, cw, fill, cell.text_frame.text, pt, r == 0, colr))
                    x += cw
                for (x0, cw, fill, text, pt, bold, colr) in cells:
                    f = font(pt, bold)
                    maxh = max(maxh, len(wrap(text, cw - 12, f)) * pt * DPI / 72 * 1.2 + 8)
                for (x0, cw, fill, text, pt, bold, colr) in cells:
                    d.rectangle([x0, y, x0 + cw, y + maxh], fill=fill,
                                outline=(224, 228, 234))
                    f = font(pt, bold)
                    ty = y + 4
                    for line in wrap(text, cw - 12, f):
                        d.text((x0 + 6, ty), line, font=f, fill=colr)
                        ty += pt * DPI / 72 * 1.2
                y += maxh
            continue

        if shp.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE:
            name = ""
            try:
                name = str(shp.auto_shape_type).split(".")[-1].split(" ")[0]
            except Exception:
                pass
            try:
                fill = rgb(shp.fill.fore_color, None)
            except Exception:
                fill = None
            outline = None
            try:
                if shp.line.color and shp.line.color.type is not None:
                    outline = rgb(shp.line.color, None)
            except Exception:
                pass
            if name in OVAL:
                d.ellipse([left, top, left + width, top + height], fill=fill,
                          outline=outline, width=2 if outline else 0)
            elif name in CHEVRON:
                d.polygon([(left, top), (left + width * 0.55, top),
                           (left + width, top + height / 2),
                           (left + width * 0.55, top + height),
                           (left, top + height),
                           (left + width * 0.45, top + height / 2)],
                          fill=fill, outline=outline)
            elif name in ARROWS:
                d.polygon([(left, top + height * 0.3), (left + width * 0.55, top + height * 0.3),
                           (left + width * 0.55, top), (left + width, top + height / 2),
                           (left + width * 0.55, top + height),
                           (left + width * 0.55, top + height * 0.7),
                           (left, top + height * 0.7)], fill=fill, outline=outline)
            else:
                d.rounded_rectangle([left, top, left + width, top + height], radius=5,
                                    fill=fill, outline=outline,
                                    width=2 if outline else 1)
            if shp.has_text_frame and shp.text_frame.text.strip():
                draw_text_block(d, shp, left + 4, top + 3, width - 8, height - 6)
            continue

        if shp.has_text_frame and shp.text_frame.text.strip():
            draw_text_block(d, shp, left + 3, top, width - 6, height)

    out = OUTDIR / f"slide_{idx:02d}.png"
    img.save(out)
    return out


def main() -> None:
    OUTDIR.mkdir(parents=True, exist_ok=True)
    prs = Presentation(str(DECK))
    for i, slide in enumerate(prs.slides, start=1):
        render(slide, i)
    print(f"rendered {len(prs.slides._sldIdLst)} slides to {OUTDIR}")


if __name__ == "__main__":
    main()
