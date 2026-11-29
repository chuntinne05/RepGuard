"""Template skin for the RepGuard weekly deck (HCMUT graduation-thesis template).

This module provides the *same* function API as the plain builder, but paints the
deck in the template's visual language: navy header band carrying the page title,
four-cell footer band, and the small mosaic motif at the bottom right.

It is imported by docs/analysis/build_week_report_deck_templated.py, which reuses
the slide content of the plain builder unchanged.
"""

from __future__ import annotations

from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.chart.data import CategoryChartData
from pptx.util import Emu, Inches, Pt

# ------------------------------------------------------- template palette ----
NAVY = RGBColor(0x1E, 0x4E, 0x79)          # template header/footer band
NAVY_DEEP = RGBColor(0x17, 0x3C, 0x5E)
INK = RGBColor(0x1A, 0x1A, 0x1A)
INK_SOFT = RGBColor(0x33, 0x33, 0x33)
MUTED = RGBColor(0x70, 0x78, 0x84)
LINE = RGBColor(0xD9, 0xDE, 0xE4)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

# sections stay distinguishable, but inside the template's single-hue system
TEAL = NAVY
AMBER = RGBColor(0x2E, 0x6D, 0xA4)
PLUM = RGBColor(0x14, 0x35, 0x53)
RED = RGBColor(0xB3, 0x2D, 0x2D)

FONT = "Calibri"          # template theme font
FONT_TITLE = "Calibri"

L = Inches(0.55)
W = Inches(12.23)
HEADER_H = 0.82           # inches
FOOTER_TOP = 6.88         # inches
BAR_NAVY = NAVY


def tint(colour: RGBColor, alpha: float) -> RGBColor:
    r, g, b = colour[0], colour[1], colour[2]
    return RGBColor(int(r + (255 - r) * (1 - alpha)),
                    int(g + (255 - g) * (1 - alpha)),
                    int(b + (255 - b) * (1 - alpha)))


# ----------------------------------------------------------------- text ------
def _tf(shape, *, anchor=MSO_ANCHOR.TOP):
    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.0)
    tf.margin_bottom = Inches(0.0)
    return tf


def _write(tf, lines, *, size=13, color=INK_SOFT, bold=False, space=4, first=True,
           align=PP_ALIGN.LEFT, line_spacing=1.02, font=None):
    for i, item in enumerate(lines):
        text, over = (item, {}) if isinstance(item, str) else item
        p = tf.paragraphs[0] if (first and i == 0) else tf.add_paragraph()
        p.alignment = over.get("align", align)
        p.space_after = Pt(over.get("space", space))
        p.space_before = Pt(over.get("before", 0))
        p.line_spacing = over.get("line_spacing", line_spacing)
        run = p.add_run()
        run.text = text
        f = run.font
        f.name = over.get("font", font or FONT)
        f.size = Pt(over.get("size", size))
        f.bold = over.get("bold", bold)
        f.italic = over.get("italic", False)
        f.color.rgb = over.get("color", color)
    return tf


def textbox(slide, left, top, width, height, lines, **kw):
    box = slide.shapes.add_textbox(left, top, width, height)
    _write(_tf(box), lines, **kw)
    return box


# --------------------------------------------------------------- shapes ------
def rect(slide, left, top, width, height, *, fill=None, line=None, radius=0.06,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, weight=0.75, rotation=None):
    shp = slide.shapes.add_shape(shape, left, top, width, height)
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(weight)
    if rotation is not None:
        shp.rotation = rotation
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            shp.adjustments[0] = radius
        except Exception:
            pass
    shp.shadow.inherit = False
    return shp


def hline(slide, top, *, left=L, width=W, color=LINE, weight=1.0):
    ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, Pt(weight))
    ln.fill.solid()
    ln.fill.fore_color.rgb = color
    ln.line.fill.background()
    ln.shadow.inherit = False
    return ln


def icon(slide, left, top, size, kind, colour, *, weight=1.4):
    s = size
    if kind == "target":
        rect(slide, left, top, s, s, fill=None, line=colour, weight=weight,
             shape=MSO_SHAPE.OVAL)
        rect(slide, Inches(Emu(left).inches + s.inches * 0.33),
             Inches(Emu(top).inches + s.inches * 0.33), Inches(s.inches * 0.34),
             Inches(s.inches * 0.34), fill=colour, shape=MSO_SHAPE.OVAL)
    elif kind == "stack":
        w, h = s.inches * 0.72, s.inches * 0.2
        x0 = Emu(left).inches + s.inches * 0.14
        for i in range(3):
            rect(slide, Inches(x0 + i * s.inches * 0.08),
                 Inches(Emu(top).inches + s.inches * (0.2 + i * 0.26)),
                 Inches(w), Inches(h), fill=None, line=colour, weight=weight)
    elif kind == "search":
        rect(slide, left, top, Inches(s.inches * 0.68), Inches(s.inches * 0.68),
             fill=None, line=colour, weight=weight, shape=MSO_SHAPE.OVAL)
        rect(slide, Inches(Emu(left).inches + s.inches * 0.62),
             Inches(Emu(top).inches + s.inches * 0.6), Inches(s.inches * 0.1),
             Inches(s.inches * 0.36), fill=colour, rotation=315)
    elif kind == "gate":
        rect(slide, left, top, Inches(s.inches * 0.16), s, fill=colour)
        rect(slide, Inches(Emu(left).inches + s.inches * 0.84), top,
             Inches(s.inches * 0.16), s, fill=colour)
        rect(slide, Inches(Emu(left).inches + s.inches * 0.3),
             Inches(Emu(top).inches + s.inches * 0.42), Inches(s.inches * 0.4),
             Inches(s.inches * 0.16), fill=colour, shape=MSO_SHAPE.RIGHT_ARROW)
    elif kind == "chevron":
        rect(slide, left, top, size, size, fill=colour, shape=MSO_SHAPE.CHEVRON)
    elif kind == "dot":
        rect(slide, left, top, size, size, fill=colour, shape=MSO_SHAPE.OVAL)


def badge(slide, left, top, size, kind, colour):
    rect(slide, left, top, size, size, fill=colour, radius=0.18)
    pad = Inches(size.inches * 0.24)
    icon(slide, Inches(Emu(left).inches + pad.inches),
         Inches(Emu(top).inches + pad.inches), Inches(size.inches - 2 * pad.inches),
         kind, WHITE, weight=1.2)


def mosaic(slide, *, right=Inches(13.333), bottom=Inches(7.5), rows=3, cols=9,
           cell=Inches(0.17), gap=Inches(0.05), colour=NAVY):
    """The template's bottom-right mosaic of small blocks."""
    shades = [tint(colour, 0.55), tint(colour, 0.25), colour, tint(colour, 0.75),
              tint(colour, 0.4), tint(colour, 0.15)]
    x0 = right - cols * (cell + gap)
    y0 = bottom - rows * (cell + gap)
    k = 0
    for r in range(rows):
        for c in range(cols):
            if (r + c) % 3 == 2:
                continue
            w = cell if (k % 4) else Emu(int(cell * 1.7))
            rect(slide, Emu(int(x0 + c * (cell + gap))),
                 Emu(int(y0 + r * (cell + gap))), w, cell,
                 fill=shades[k % len(shades)], radius=0.0, shape=MSO_SHAPE.RECTANGLE)
            k += 1



def background(slide, path, *, width=Inches(13.333), height=Inches(7.5)):
    """Full-bleed picture, pushed behind everything else."""
    pic = slide.shapes.add_picture(str(path), Inches(0), Inches(0),
                                   width=width, height=height)
    sp_tree = pic._element.getparent()
    sp_tree.remove(pic._element)
    sp_tree.insert(2, pic._element)
    return pic


# --------------------------------------------------- template furniture ------
def header_band(slide, title, *, kicker="", page_badge=None, icon_kind=None):
    rect(slide, Inches(0), Inches(0), Inches(13.333), Inches(HEADER_H),
         fill=BAR_NAVY, shape=MSO_SHAPE.RECTANGLE)
    textbox(slide, L, Inches(0.14), Inches(9.4), Inches(0.58),
            [(title, {"size": 23, "bold": False, "color": WHITE, "space": 0,
                      "font": FONT_TITLE, "line_spacing": 1.0})])
    if kicker:
        textbox(slide, Inches(8.5), Inches(0.16), Inches(3.95), Inches(0.28),
                [(kicker, {"size": 9.5, "color": tint(WHITE, 0.75), "space": 0,
                           "align": PP_ALIGN.RIGHT})])
    if icon_kind:
        badge(slide, Inches(12.72), Inches(0.2), Inches(0.4), icon_kind, NAVY_DEEP)


def footer_band(slide, page, *, total=21):
    rect(slide, Inches(0), Inches(FOOTER_TOP), Inches(13.333), Inches(0.62),
         fill=BAR_NAVY, shape=MSO_SHAPE.RECTANGLE)
    cells = [
        (0.16, 3.70, "Luong Ngoc Trung · Trinh Tran Trung Tin", PP_ALIGN.LEFT),
        (4.15, 3.60, "RepGuard · weekly review", PP_ALIGN.CENTER),
        (8.30, 2.15, "27.10.2026", PP_ALIGN.CENTER),
        (10.70, 2.45, f"{page}/{total}", PP_ALIGN.RIGHT),
    ]
    for left, width, text, align in cells:
        textbox(slide, Inches(left), Inches(FOOTER_TOP + 0.17), Inches(width),
                Inches(0.3),
                [(text, {"size": 8.5, "color": WHITE, "space": 0, "align": align})])
    for x in (4.03, 8.12, 10.58):
        rect(slide, Inches(x), Inches(FOOTER_TOP + 0.11), Pt(0.75), Inches(0.4),
             fill=tint(WHITE, 0.55), shape=MSO_SHAPE.RECTANGLE)
