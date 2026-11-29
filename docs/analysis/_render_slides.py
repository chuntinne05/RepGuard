"""Render slides (including groups and pictures) to PNG for visual inspection.

Usage: python docs/analysis/_render_slides.py <pptx> <outdir> [page ...]
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Emu

FONT_REG = r"C:\Windows\Fonts\segoeui.ttf"
FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
_cache: dict = {}
DPI = 1279 / 6.294  # will be recomputed per deck


def font(pt, bold):
    key = (round(pt, 1), bold)
    if key not in _cache:
        px = max(int(round(pt * DPI / 72)), 5)
        try:
            _cache[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, px)
        except Exception:
            _cache[key] = ImageFont.load_default()
    return _cache[key]


def rgb(color_obj, default=None):
    try:
        c = color_obj.rgb
        return (c[0], c[1], c[2])
    except Exception:
        return default


def wrap(text, width_px, f):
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


def draw_text(d, shp, left, top, width):
    y = top + 2
    for p in shp.text_frame.paragraphs:
        text = "".join(r.text for r in p.runs)
        if not text.strip():
            y += 5
            continue
        sizes = [r.font.size.pt for r in p.runs if r.font.size is not None]
        pt = max(sizes) if sizes else 12
        bold = any(r.font.bold for r in p.runs)
        cols = [rgb(r.font.color) for r in p.runs
                if r.font.color and r.font.color.type is not None]
        f = font(pt, bold)
        align = p.alignment
        for line in wrap(text, width - 4, f):
            tw = f.getlength(line)
            x = left + 2
            if align is not None and int(align) == 2:
                x = left + (width - tw) / 2
            d.text((x, y), line, font=f, fill=cols[0] if cols else (0, 0, 0))
            y += pt * DPI / 72 * 1.2


def draw(img, d, shp, ox=0.0, oy=0.0):
    left = (Emu(shp.left).inches + ox) * DPI
    top = (Emu(shp.top).inches + oy) * DPI
    width = Emu(shp.width).inches * DPI
    height = Emu(shp.height).inches * DPI

    if shp.has_chart:
        d.rectangle([left, top, left + width, top + height],
                    outline=(178, 188, 200), width=2)
        for i in range(1, 4):
            yy = top + height * i / 4
            d.line([left, yy, left + width, yy], fill=(236, 240, 245))
        title = ""
        if shp.chart.has_title:
            title = shp.chart.chart_title.text_frame.text
        f = font(9, True)
        d.text((left + 4, top - 12), title, font=f, fill=(30, 78, 121))
        names = " / ".join(x.name for x in shp.chart.series)
        values = sorted({v for x in shp.chart.series for v in x.values if v is not None})
        d.text((left + 4, top + height - 14),
               "CHART · " + names + " · " + ", ".join(f"{v:g}" for v in values),
               font=font(8, False), fill=(130, 140, 152))
        return

    if shp.shape_type == MSO_SHAPE_TYPE.GROUP:
        for child in shp.shapes:
            draw(img, d, child, ox + Emu(shp.left).inches, oy + Emu(shp.top).inches)
        return

    if shp.shape_type == MSO_SHAPE_TYPE.PICTURE:
        try:
            im = Image.open(io.BytesIO(shp.image.blob)).convert("RGBA")
            im = im.resize((max(int(width), 1), max(int(height), 1)))
            img.paste(im, (int(left), int(top)), im)
        except Exception:
            d.rectangle([left, top, left + width, top + height], outline=(200, 0, 0))
        return

    if shp.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE:
        name = ""
        try:
            name = str(shp.auto_shape_type).split(".")[-1].split(" ")[0]
        except Exception:
            pass
        fill = None
        try:
            if shp.fill.type == 1:
                fill = rgb(shp.fill.fore_color)
        except Exception:
            pass
        outline = None
        try:
            if shp.line.color and shp.line.color.type is not None:
                outline = rgb(shp.line.color)
        except Exception:
            pass
        if name in ("OVAL", "DONUT"):
            d.ellipse([left, top, left + width, top + height], fill=fill, outline=outline)
        elif name == "CHEVRON":
            d.polygon([(left, top), (left + width * .55, top), (left + width, top + height / 2),
                       (left + width * .55, top + height), (left, top + height),
                       (left + width * .45, top + height / 2)], fill=fill, outline=outline)
        elif fill is not None or outline is not None:
            d.rectangle([left, top, left + width, top + height], fill=fill, outline=outline)
        if shp.has_text_frame and shp.text_frame.text.strip():
            draw_text(d, shp, left, top, width)
        return

    # freeforms, connectors and anything else that carries a fill
    fill = None
    try:
        if shp.fill.type == 1:
            fill = rgb(shp.fill.fore_color)
    except Exception:
        pass
    if fill is not None:
        d.rectangle([left, top, left + width, top + height], fill=fill)
    if shp.has_text_frame and shp.text_frame.text.strip():
        draw_text(d, shp, left, top, width)


def main() -> None:
    global DPI
    path = Path(sys.argv[1])
    outdir = Path(sys.argv[2])
    want = [int(x) for x in sys.argv[3:]] or None
    prs = Presentation(str(path))
    w_in = Emu(prs.slide_width).inches
    h_in = Emu(prs.slide_height).inches
    DPI = 1279 / w_in
    outdir.mkdir(parents=True, exist_ok=True)
    for i, slide in enumerate(prs.slides, 1):
        if want and i not in want:
            continue
        img = Image.new("RGB", (int(w_in * DPI), int(h_in * DPI)), "white")
        d = ImageDraw.Draw(img)
        for shp in slide.shapes:
            draw(img, d, shp)
        img.save(outdir / f"p{i:02d}.png")
    print(f"rendered to {outdir} ({len(want) if want else len(prs.slides._sldIdLst)} pages)")


if __name__ == "__main__":
    main()
