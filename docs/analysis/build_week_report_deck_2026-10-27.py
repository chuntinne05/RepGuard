"""Build the weekly deck (27 Oct 2026) for RepGuard.

Text-first, like the group's progress decks, but with its own visual language:
a four-step section rail, vector icon badges drawn from primitives (no glyph
fonts, no generated images), section-coloured dividers with an agenda, and four
native charts where a table cannot carry the point.

Rebuild with:
    python docs/analysis/build_week_report_deck_2026-10-27.py
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

OUT = Path("docs/presentation/RepGuard_Week_Report_2026-10-27_plain-skin.pptx")

INK = RGBColor(0x14, 0x18, 0x1F)
INK_SOFT = RGBColor(0x2C, 0x32, 0x3B)
MUTED = RGBColor(0x6B, 0x72, 0x80)
LINE = RGBColor(0xE0, 0xE4, 0xEA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

NAVY = RGBColor(0x1E, 0x3A, 0x8A)
TEAL = RGBColor(0x0D, 0x94, 0x88)
AMBER = RGBColor(0xB4, 0x53, 0x09)
PLUM = RGBColor(0x6D, 0x28, 0xD9)
RED = RGBColor(0xB9, 0x1C, 0x1C)

FONT = "Segoe UI"

L = Inches(0.62)
W = Inches(12.09)

SECTIONS = [
    dict(num="01", label="Context", colour=NAVY, icon="target",
         stat="18,064 real answers · 19,656 grid rows",
         agenda=["Problem setting", "What the controlled grid established",
                 "Three consequences, and what they forced"]),
    dict(num="02", label="Three studies", colour=TEAL, icon="stack",
         stat="560 recorded calls · no mock provider",
         agenda=["Study 1 — interventions", "Study 2 — diversity",
                 "Study 3 — equal rights", "The reading-convention diagnosis"]),
    dict(num="03", label="Diagnosis", colour=AMBER, icon="search",
         stat="one asymmetry · three properties",
         agenda=["What a pass/fail signal can certify",
                 "Three properties of the evidence"]),
    dict(num="04", label="Decisions and next step", colour=PLUM, icon="gate",
         stat="six decisions · one pre-registered gate",
         agenda=["What we changed", "One gate, fixed before the run",
                 "Claims, risks, open questions"]),
]

STATE = {"section": 0}


# ---------------------------------------------------------------- colour ----
def tint(colour: RGBColor, alpha: float) -> RGBColor:
    r, g, b = colour[0], colour[1], colour[2]
    return RGBColor(int(r + (255 - r) * (1 - alpha)),
                    int(g + (255 - g) * (1 - alpha)),
                    int(b + (255 - b) * (1 - alpha)))

TEAL_SOFT = tint(TEAL, 0.12)
AMBER_SOFT = tint(AMBER, 0.12)
RED_SOFT = tint(RED, 0.12)
NAVY_SOFT = tint(NAVY, 0.08)


# ---------------------------------------------------------------- text ------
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
           align=PP_ALIGN.LEFT, line_spacing=1.02):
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
        f.name = FONT
        f.size = Pt(over.get("size", size))
        f.bold = over.get("bold", bold)
        f.italic = over.get("italic", False)
        f.color.rgb = over.get("color", color)
    return tf


def textbox(slide, left, top, width, height, lines, **kw):
    box = slide.shapes.add_textbox(left, top, width, height)
    _write(_tf(box), lines, **kw)
    return box


# ---------------------------------------------------------------- shapes ----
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


def icon(slide, left, top, size, kind, colour, *, weight=1.6):
    """Vector icons built from primitives — no icon fonts, no images."""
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
             Inches(Emu(top).inches + s.inches * 0.6),
             Inches(s.inches * 0.1), Inches(s.inches * 0.36),
             fill=colour, rotation=315)
    elif kind == "gate":
        rect(slide, left, top, Inches(s.inches * 0.16), s, fill=colour)
        rect(slide, Inches(Emu(left).inches + s.inches * 0.84), top,
             Inches(s.inches * 0.16), s, fill=colour)
        rect(slide, Inches(Emu(left).inches + s.inches * 0.3),
             Inches(Emu(top).inches + s.inches * 0.42),
             Inches(s.inches * 0.4), Inches(s.inches * 0.16), fill=colour,
             shape=MSO_SHAPE.RIGHT_ARROW)
    elif kind == "chevron":
        rect(slide, left, top, size, size, fill=colour, shape=MSO_SHAPE.CHEVRON)
    elif kind == "dot":
        rect(slide, left, top, size, size, fill=colour, shape=MSO_SHAPE.OVAL)


def badge(slide, left, top, size, kind, colour):
    rect(slide, left, top, size, size, fill=colour, radius=0.18)
    pad = Inches(size.inches * 0.24)
    icon(slide, Inches(Emu(left).inches + pad.inches),
         Inches(Emu(top).inches + pad.inches), Inches(size.inches - 2 * pad.inches),
         kind, WHITE, weight=1.4)


def rail(slide, *, top, left, width, current, colour, labels=None):
    """Four-step progress rail; used on content pages and on dividers."""
    n = len(SECTIONS)
    gap = Inches(0.06)
    seg = Emu(int((width - gap * (n - 1)) / n))
    for i in range(n):
        x = Emu(int(left + i * (seg + gap)))
        active = (i + 1) == current
        rect(slide, x, top, seg, Inches(0.055),
             fill=colour if active else LINE, radius=0.5)
        if labels:
            textbox(slide, x, Inches(Emu(top).inches + 0.12), seg, Inches(0.26),
                    [labels[i]], size=8, color=colour if active else MUTED,
                    bold=active, space=0)


# ---------------------------------------------------------------- layout ----
def title_slide(prs, title, subtitle, meta):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    hline(s, Inches(0.02), left=Inches(0), width=prs.slide_width, color=NAVY,
          weight=3.0)
    textbox(s, L, Inches(1.6), Inches(7.9), Inches(2.4),
            [(title, {"size": 33, "bold": True, "color": INK, "space": 0,
                      "line_spacing": 1.0})])
    textbox(s, L, Inches(4.15), Inches(7.2), Inches(0.8),
            [(subtitle, {"size": 14, "color": MUTED, "space": 0})])
    textbox(s, L, Inches(4.95), Inches(7.2), Inches(1.2),
            [(line, {"size": 12.5, "color": INK_SOFT, "space": 2, "line_spacing": 1.1})
             for line in meta.split("\n")])

    panel = rect(s, Inches(8.9), Inches(1.35), Inches(3.85), Inches(4.9),
                 fill=tint(NAVY, 0.06), line=None, radius=0.03)
    icon(s, Inches(10.35), Inches(1.95), Inches(0.95), "target", NAVY, weight=2.0)
    textbox(s, Inches(9.15), Inches(3.15), Inches(3.35), Inches(1.9),
            [("560", {"size": 40, "bold": True, "color": NAVY, "space": 2,
                      "align": PP_ALIGN.CENTER}),
             ("real inference calls", {"size": 12, "color": INK_SOFT,
                                       "align": PP_ALIGN.CENTER, "space": 2}),
             ("160 + 136 + 264, no mock provider",
              {"size": 10, "color": MUTED, "align": PP_ALIGN.CENTER, "space": 0})])
    icons = ["target", "stack", "search", "gate"]
    for i, kind in enumerate(icons):
        icon(s, Inches(9.4 + i * 0.78), Inches(5.35), Inches(0.36), kind,
             tint(NAVY, 0.45), weight=1.2)
    return s


def divider(prs, index, blurb):
    sec = SECTIONS[index - 1]
    s = prs.slides.add_slide(prs.slide_layouts[6])
    colour = sec["colour"]

    hline(s, Inches(0.02), left=Inches(0), width=prs.slide_width, color=colour,
          weight=3.0)
    textbox(s, L, Inches(0.55), Inches(6.0), Inches(0.3),
            [f"SECTION {sec['num']} OF 04"], size=10, color=colour, bold=True, space=0)
    textbox(s, L, Inches(1.05), Inches(7.3), Inches(1.5),
            [(sec["label"], {"size": 36, "bold": True, "color": INK, "space": 0,
                             "line_spacing": 1.0})])
    textbox(s, L, Inches(2.5), Inches(6.9), Inches(1.1),
            [(blurb, {"size": 13, "color": INK_SOFT, "space": 0, "line_spacing": 1.15})])

    # agenda of this section
    textbox(s, L, Inches(3.68), Inches(6.5), Inches(0.3),
            ["IN THIS SECTION"], size=9, color=MUTED, bold=True, space=0)
    y = 4.04
    for item in sec["agenda"]:
        icon(s, Inches(0.66), Inches(y + 0.09), Inches(0.16), "chevron",
             tint(colour, 0.35))
        textbox(s, Inches(1.02), Inches(y), Inches(6.2), Inches(0.4),
                [(item, {"size": 13, "color": INK_SOFT, "space": 0})])
        y += 0.42

    panel = rect(s, Inches(8.35), Inches(0.95), Inches(4.4), Inches(5.35),
                 fill=tint(colour, 0.08), line=None, radius=0.03)
    textbox(s, Inches(8.55), Inches(1.22), Inches(4.0), Inches(1.85),
            [(sec["num"], {"size": 96, "bold": True, "color": tint(colour, 0.32),
                           "align": PP_ALIGN.CENTER, "space": 0})])
    icon(s, Inches(10.02), Inches(3.15), Inches(1.05), sec["icon"], colour,
         weight=2.2)
    textbox(s, Inches(8.55), Inches(4.5), Inches(4.0), Inches(1.6),
            [("Section", {"size": 9, "color": MUTED, "align": PP_ALIGN.CENTER,
                          "space": 2}),
             (f"{index} of 4", {"size": 13, "bold": True, "color": colour,
                                "align": PP_ALIGN.CENTER, "space": 0})])

    hline(s, Inches(5.72), width=Inches(6.5), color=LINE, weight=0.9)
    textbox(s, L, Inches(5.86), Inches(6.5), Inches(0.3),
            ["AT A GLANCE"], size=9, color=MUTED, bold=True, space=0)
    textbox(s, L, Inches(6.12), Inches(6.9), Inches(0.4),
            [(sec["stat"], {"size": 13, "bold": True, "color": colour, "space": 0})])
    rail(s, top=Inches(6.62), left=L, width=W, current=index, colour=colour,
         labels=[x["label"] for x in SECTIONS])
    return s


def content(prs, section, title, *, note=""):
    sec = SECTIONS[STATE["section"] - 1]
    colour = sec["colour"]
    s = prs.slides.add_slide(prs.slide_layouts[6])
    rail(s, top=Inches(0.3), left=Inches(10.2), width=Inches(2.51),
         current=STATE["section"], colour=colour)
    textbox(s, L, Inches(0.58), Inches(9.0), Inches(0.3), [section], size=10,
            color=colour, bold=True, space=0)
    textbox(s, L, Inches(0.88), Inches(11.1), Inches(0.6), [title], size=23,
            color=INK, bold=True, space=0)
    badge(s, Inches(12.06), Inches(0.72), Inches(0.46), sec["icon"], colour)
    hline(s, Inches(1.44), color=LINE, weight=1.2)
    if note:
        s.notes_slide.notes_text_frame.text = note
    return s


def blocks(slide, items, *, left=L, top=Inches(1.58), width=W, size=13,
           head_size=13.5, gap_head=3, gap_item=6.5, sub_size=7):
    box = slide.shapes.add_textbox(left, top, width, Inches(6.95) - top)
    tf = _tf(box)
    first = True
    for kind, text in items:
        if kind == "H":
            _write(tf, [(text, {"size": head_size, "bold": True, "color": INK,
                                "space": gap_head, "before": sub_size})], first=first)
        elif kind == "B":
            _write(tf, [("\u25aa  " + text, {"size": size, "color": INK_SOFT,
                                             "space": gap_item})], first=first)
        elif kind == "b":
            _write(tf, [("      \u2013  " + text, {"size": size - 0.5,
                                                   "color": MUTED,
                                                   "space": gap_item})], first=first)
        elif kind == "P":
            _write(tf, [(text, {"size": size, "color": INK_SOFT,
                                "space": gap_item})], first=first)
        elif kind == "N":
            _write(tf, [(text, {"size": size - 1, "color": MUTED, "italic": True,
                                "space": gap_item})], first=first)
        else:
            _write(tf, [(text, {"size": size - 0.5, "color": MUTED,
                                "space": gap_item})], first=first)
        first = False
    return box


def note_box(slide, text, *, top, left=L, width=W, height=Inches(0.72),
             label="NOTE", fill=None, accent=NAVY):
    sec = SECTIONS[STATE["section"] - 1]
    box = rect(slide, left, top, width, height,
               fill=fill if fill is not None else tint(sec["colour"], 0.07),
               line=None, radius=0.05)
    tf = _tf(box, anchor=MSO_ANCHOR.MIDDLE)
    tf.margin_left = Inches(0.16)
    tf.margin_right = Inches(0.16)
    _write(tf, [(label, {"size": 8.5, "bold": True, "color": accent, "space": 2}),
                (text, {"size": 11, "color": INK_SOFT, "space": 0,
                        "line_spacing": 1.0})])
    return box


def table(slide, data, *, left=L, top=Inches(1.58), width=W, col_widths=None,
          row_h=0.34, header_h=0.36, size=11, header_size=10.5,
          header_fill=INK, aligns=None, bold_cells=(), color_cells=None,
          zebra=True):
    sec = SECTIONS[STATE["section"] - 1]
    rows, cols = len(data), len(data[0])
    gf = slide.shapes.add_table(rows, cols, left, top, width,
                                Inches(header_h + row_h * (rows - 1)))
    tbl = gf.table
    tbl.first_row = True
    tbl.horz_banding = False
    if col_widths:
        total = sum(col_widths)
        for i, w in enumerate(col_widths):
            tbl.columns[i].width = Emu(int(Inches(width.inches) * w / total))
    tbl.rows[0].height = Inches(header_h)
    for r in range(1, rows):
        tbl.rows[r].height = Inches(row_h)
    for r in range(rows):
        for c in range(cols):
            cell = tbl.cell(r, c)
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = (header_fill if r == 0
                                        else (tint(sec["colour"], 0.04)
                                              if (zebra and r % 2 == 0) else WHITE))
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = (aligns or [PP_ALIGN.LEFT] * cols)[c]
            run = p.add_run()
            run.text = str(data[r][c])
            f = run.font
            f.name = FONT
            f.size = Pt(header_size if r == 0 else size)
            f.bold = (r == 0) or ((r, c) in bold_cells)
            f.color.rgb = WHITE if r == 0 else (color_cells or {}).get((r, c), INK_SOFT)
    return tbl


def chart(slide, kind, categories, series, *, left, top, width, height,
          title="", number_format="0.00", y_max=None, colors=None,
          label_size=8.5, title_size=9.5):
    sec = SECTIONS[STATE["section"] - 1]
    base = sec["colour"]
    if colors is None:
        colors = (tint(base, 0.55), base)
    cd = CategoryChartData()
    cd.categories = categories
    for name, values in series:
        cd.add_series(name, values)
    ch = slide.shapes.add_chart(kind, left, top, width, height, cd).chart
    ch.font.name = FONT
    ch.font.size = Pt(8.5)
    ch.has_title = bool(title)
    if title:
        ch.chart_title.text_frame.text = title
        for p in ch.chart_title.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = Pt(title_size)
                r.font.bold = True
                r.font.color.rgb = INK
                r.font.name = FONT
    ch.has_legend = len(series) > 1
    if ch.has_legend:
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(8)
        ch.legend.font.name = FONT
    plot = ch.plots[0]
    plot.gap_width = 45
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.font.size = Pt(label_size)
    dl.font.name = FONT
    dl.number_format = number_format
    dl.number_format_is_linked = False
    try:
        dl.position = XL_LABEL_POSITION.OUTSIDE_END
    except Exception:
        pass
    va = ch.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = LINE
    va.format.line.color.rgb = LINE
    va.tick_labels.font.size = Pt(8)
    va.tick_labels.font.name = FONT
    va.tick_labels.number_format = number_format
    va.tick_labels.number_format_is_linked = False
    if y_max is not None:
        va.maximum_scale = y_max
    ca = ch.category_axis
    ca.tick_labels.font.size = Pt(8)
    ca.tick_labels.font.name = FONT
    ca.format.line.color.rgb = LINE
    for i, sr in enumerate(ch.series):
        sr.format.fill.solid()
        sr.format.fill.fore_color.rgb = colors[i % len(colors)]
        sr.format.line.fill.background()
    return ch


def footer(slide, page):
    textbox(slide, L, Inches(7.06), Inches(8.6), Inches(0.28),
            ["RepGuard · weekly review · 27.10.2026 · commit f3c7446"],
            size=8.5, color=MUTED, space=0)
    textbox(slide, Inches(11.75), Inches(7.06), Inches(1.0), Inches(0.28),
            [str(page)], size=8.5, color=MUTED, space=0, align=PP_ALIGN.RIGHT)


def chip(slide, left, top, width, height, *, value="", label="", kind=None,
         colour=None, fill=None, value_size=17, label_size=8.5,
         value_color=None, label_color=None, solid=False):
    """A small rounded card: optional icon, a number and a caption."""
    sec = SECTIONS[STATE["section"] - 1]
    colour = colour or sec["colour"]
    if solid:
        fill = colour
        value_color = value_color or WHITE
        label_color = label_color or tint(colour, 0.25)
    else:
        fill = fill if fill is not None else tint(colour, 0.07)
    rect(slide, left, top, width, height, fill=fill, line=None, radius=0.08)
    pad = Inches(0.1)
    text_left = left + pad
    if kind:
        icon(slide, left + pad, top + (height - Inches(0.26)) / 2, Inches(0.26),
             kind, colour, weight=1.3)
        text_left = left + pad + Inches(0.34)
    inner = width - (text_left - left) - pad
    tf = _tf(slide.shapes.add_textbox(text_left, top + Inches(0.07), inner,
                                      height - Inches(0.12)))
    paras = []
    if value:
        paras.append((value, {"size": value_size, "bold": True,
                              "color": value_color or colour, "space": 0}))
    if label:
        paras.append((label, {"size": label_size,
                              "color": label_color or MUTED, "space": 0,
                              "line_spacing": 0.95}))
    _write(tf, paras, first=True)
    return None


def arrow_down(slide, cx, top, height, colour):
    rect(slide, cx - Pt(0.75), top, Pt(1.5), height - Inches(0.12), fill=LINE,
         shape=MSO_SHAPE.RECTANGLE)
    rect(slide, cx - Inches(0.07), top + height - Inches(0.14), Inches(0.14),
         Inches(0.14), fill=colour, shape=MSO_SHAPE.DOWN_ARROW)


def bar_value(slide, left, top, width, label, value, maximum, *, colour=None,
              sub="", height=Inches(0.3)):
    """Horizontal bar with a value, for comparing two or three numbers."""
    sec = SECTIONS[STATE["section"] - 1]
    colour = colour or sec["colour"]
    textbox(slide, left, top - Inches(0.24), width, Inches(0.24),
            [(label, {"size": 9, "color": INK_SOFT, "space": 0})])
    track = rect(slide, left, top, width, height, fill=tint(colour, 0.12),
                 line=None, radius=0.5)
    frac = max(min(value / maximum, 1.0), 0.02)
    rect(slide, left, top, Emu(int(width * frac)), height, fill=colour,
         line=None, radius=0.5)
    textbox(slide, left + Emu(int(width * frac)) + Inches(0.08), top - Inches(0.01),
            Inches(1.0), Inches(0.28),
            [(f"{value:g}", {"size": 11, "bold": True, "color": colour, "space": 0})])
    if sub:
        textbox(slide, left, top + height + Inches(0.02), width, Inches(0.24),
                [(sub, {"size": 8, "color": MUTED, "space": 0})])
    return track


# ------------------------------------------------------------------ build ----
def build() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "RepGuard — weekly progress review, 27.10.2026"
    prs.core_properties.author = "Luong Ngoc Trung · Trinh Tran Trung Tin"

    # ------------------------------------------------------------------ 1 --
    s = title_slide(
        prs,
        "RepGuard: calibrated\nreputation, decisive\nevidence",
        "Evidence-Calibrated Reputation Transfer under Imperfect Feedback "
        "in Multi-Agent LLM Systems",
        "Luong Ngoc Trung, Trinh Tran Trung Tin\n"
        "Supervisor: Assoc. Prof. Dr. Quan Thanh Tho\n27.10.2026")
    s.notes_slide.notes_text_frame.text = (
        "Open with the one line: we stopped trying to make the score better and started asking "
        "what the score can decide. The four sections are the path from that question to next "
        "week's single gate.")

    # ------------------------------------------------------------------ 2 --
    STATE["section"] = 1
    s = divider(prs, 1,
                "What question the project set, what the controlled grid established, "
                "and the three consequences that shaped everything after it.")
    s.notes_slide.notes_text_frame.text = (
        "Section pages carry the agenda so nobody has to guess where we are. Keep them to "
        "fifteen seconds each.")

    # ------------------------------------------------------------------ 3 --
    s = content(prs, "RepGuard · problem", "Problem setting",
                note="The definition page: no numbers yet, only the vocabulary the rest of the "
                     "deck uses. If somebody is lost later, it is because this page went too fast.")
    blocks(s, [
        ("H", "Definition"),
        ("B", "Reputation is a belief about how much a teammate's answer should count, learned "
              "from previous episodes rather than from the question being asked now."),
        ("B", "An episode is (question, answer, task metadata, observed feedback). True "
              "correctness is never observed — only the feedback about it is."),
        ("B", "Influence is what reputation is for: the weight agent i receives when the team "
              "answers a new question."),
        ("H", "The two axes"),
        ("B", "Q — feedback reliability. Was the recorded outcome actually trustworthy? Feedback "
              "can be noisy, one-sided, or produced by an evaluator with its own bias."),
        ("B", "T — task relevance. Is that episode evidence about this question? A correct answer "
              "on biology is weak evidence about law."),
        ("B", "ECRT prices both before history becomes influence: evidence weight = reliability × "
              "relevance × outcome mass, accumulated as a Beta posterior so that uncertainty "
              "survives the aggregation."),
        ("H", "Why this is a research question and not an engineering detail"),
        ("B", "Each existing line of work fixes one axis: credibility scoring fixes reliability, "
              "skill-conditioned trust fixes relevance, dynamic trust fixes time. A system that "
              "confuses the two is exploitable in three moves — farm cheap history, launder it "
              "across skills, cash it in on a high-value task."),
        ("H", "Notation used in this deck"),
        ("B", "b_it — observed feedback for agent i on episode t; z_it — true correctness, hidden "
              "from every non-oracle method; τ(h, q*) — relevance of episode h to the current "
              "question; μ_i(q*) — posterior mean competence, always reported with its credible "
              "interval rather than as a point."),
        ("N", "This deck is not asking whether a new score can be built. It asks what either axis "
              "can actually deliver once the evidence is measured honestly."),
    ], size=11.6)
    footer(s, 3)

    # ------------------------------------------------------------------ 4 --
    s = content(prs, "RepGuard · controlled grid", "What the grid established",
                note="Left: the numbers. Right: the figure worth projecting, because it shows "
                     "calibration falling while accuracy stays flat. The single most important "
                     "number on the slide is +0.02 pp.")
    blocks(s, [
        ("H", "Setup"),
        ("B", "18,064 real answers from four Ollama models — Qwen3 8B, Gemma2, Llama3 8B, "
              "Qwen3 0.6B — over all 14 MMLU-Pro subjects, on a hash-based history / calibration / "
              "policy / test split with zero missing, duplicate or invalid rows."),
        ("B", "182 source–target pairs × 4 feedback regimes × 3 seeds × 9 methods = 19,656 rows. "
              "Every method is scored on the same questions and the same model answers; only the "
              "observed feedback is manipulated."),
        ("H", "Result"),
        ("B", "Calibration moved: stronger noise cost GlobalBeta 0.0290 Brier (CI [0.0200, "
              "0.0385]), and under directional false positives our method cut Brier by up to "
              "0.052 against the fair baseline."),
        ("B", "Decisions did not: ECRT − FixedBorrow = +0.02 pp (CI [−0.04, +0.10]), the ranking "
              "of agents was identical in 129 of 129 same-or-related cells, and with real judge "
              "feedback only 37 or 41 final answers changed out of 2,416 questions."),
        ("H", "Two results that made the framing concrete"),
        ("B", "Only one specialist survives a paired confirmation gate — Qwen3 8B on physics, "
              "+13.39 pp (CI [+7.48, +19.29]). Every other subject has an interval containing "
              "zero, so “pick the specialist” is not an available move in this pool."),
        ("B", "Routing by subject from history scored 47.19% against 47.76% for one global model "
              "(CI [−1.90, +0.75]): the label was too coarse, even though at least one model was "
              "correct on 68.34% of questions."),
    ], width=Inches(6.5), size=11.4)
    chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED,
          ["same + 50% noise", "same + directional FP"],
          [("FixedBorrow", (0.2495, 0.2763)), ("ECRT", (0.2304, 0.2243))],
          left=Inches(7.4), top=Inches(1.52), width=Inches(5.31), height=Inches(2.15),
          title="Brier, lower is better: calibration does improve", number_format="0.0000",
          y_max=0.32)
    chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED,
          ["same + 50% noise", "same + directional FP"],
          [("FixedBorrow", (47.89, 49.69)), ("ECRT", (47.83, 49.68))],
          left=Inches(7.4), top=Inches(3.92), width=Inches(5.31), height=Inches(2.02),
          title="Team accuracy, same two conditions: it does not", number_format="0.00",
          y_max=60, colors=(tint(RED, 0.5), RED))
    textbox(s, Inches(7.4), Inches(6.04), Inches(5.31), Inches(0.8),
            [("The gap between the two figures is the empirical fact this project now builds on, "
              "and the reason our primary endpoint is no longer calibration error.",
              {"size": 10, "color": MUTED, "italic": True, "space": 0,
               "line_spacing": 1.0})])
    footer(s, 4)

    # ------------------------------------------------------------------ 5 --
    s = content(prs, "RepGuard · consequences", "Three consequences, and what they forced",
                note="This is where the story turns from diagnosis to method: read the three "
                     "headlines, then name the study that tested each one.")
    blocks(s, [
        ("H", "1 · Ask for decisions, not scores"),
        ("B", "Picking one of four options leaves little room to differ: two agents either give "
              "the same answer or they do not. An intervention — repair the expression, change the "
              "source, re-plan — has more degrees of freedom, so a decision-level gain has "
              "somewhere to appear. Study 1 and Study 3 test exactly that."),
        ("H", "2 · Give every baseline equal rights"),
        ("B", "Format, tools and call budget must match before a comparison is worth reporting. Our "
              "own numbers show the cost of forgetting it: with a handicapped baseline a repair arm "
              "looks four points better than the strong single agent, and with equal rights it does "
              "not."),
        ("H", "3 · Estimate the signal, not the agent"),
        ("B", "Reliability has to be estimated conditionally — on the channel, the task and the "
              "verification state — because an unconditional accuracy per agent is the wrong "
              "quantity when the feedback itself is censored. That is the formulation in section "
              "03, and next week's gate is built to test it."),
        ("N", "Stated differently: the first two consequences are about how we measure, the third "
              "about what we measure. All three come out of the grid, not out of taste."),
    ], size=12.4)
    footer(s, 5)

    # ------------------------------------------------------------------ 6 --
    STATE["section"] = 2
    s = divider(prs, 2,
                "560 real inference calls in three days: interventions, diversity, and "
                "equal-right baselines. Each study answers one of the three consequences.")
    s.notes_slide.notes_text_frame.text = (
        "Say the total: 160 + 136 + 264 calls, all recorded, no mock provider. Then the same "
        "order for every study: setup, result, reading.")

    # ------------------------------------------------------------------ 7 --
    s = content(prs, "Study 1 · 18.10.2026", "Four strategies, one answer set",
                note="The point is not that six is low. Four different strategies produced the "
                     "same six answers, so nothing is left to select.")
    blocks(s, [
        ("H", "Setup"),
        ("B", "24 development contexts from the financial pilot. Four independent interventions: "
              "self-review, evidence grounding, explicit planning, and a plain re-answer under a "
              "different contract."),
        ("B", "One pinned 14B model on a single L4, greedy decoding, gold never mounted on the GPU, "
              "no mock provider. 160 recorded responses, audited by checksum."),
    ], width=Inches(6.4))
    # four branches converging on one answer, then the control that broke it
    labels = ["self-review", "evidence", "plan", "re-answer"]
    kinds = ["target", "search", "stack", "gate"]
    for i, (lab, kind) in enumerate(zip(labels, kinds)):
        chip(s, Inches(7.35 + i * 1.36), Inches(1.52), Inches(1.24), Inches(0.86),
             value="6", label=lab, kind=kind, value_size=16)
    arrow_down(s, Inches(10.0), Inches(2.45), Inches(0.34), TEAL)
    chip(s, Inches(7.35), Inches(2.84), Inches(5.36), Inches(0.62),
         value="Oracle over the four = 6",
         label="a ceiling that selects with gold, and still cannot exceed the branches",
         value_size=11, label_size=8.5, colour=AMBER, fill=AMBER_SOFT)
    chip(s, Inches(7.35), Inches(3.56), Inches(5.36), Inches(0.62),
         value="PoT control = 14",
         label="outside the intervention set, with no history and no selection",
         value_size=11, label_size=8.5, colour=NAVY, solid=True)
    blocks(s, [
        ("H", "Reading"),
        ("B", "The four branches did not disagree; they coincided. An oracle over them adds "
              "nothing, so there is no selection problem left to learn — the failure is upstream "
              "of any policy."),
        ("B", "The control we had not intended to compete with scored more than twice as high. That "
              "single row changed how we designed everything after it."),
    ], top=Inches(3.85), width=Inches(6.4))
    footer(s, 7)

    # ------------------------------------------------------------------ 8 --
    s = content(prs, "Study 1 · diagnosis", "Why that bank had no headroom",
                note="Be explicit that 17 is a post-hoc reading, not a new score. It shows the "
                     "ceiling came from the contract we imposed, not from the model.")
    blocks(s, [
        ("H", "Diagnosis, post-hoc and with zero new calls"),
        ("B", "The generation contract fixed the arithmetic shape the model could express, so every "
              "branch converged on the same program family and inherited the same errors."),
        ("B", "Reading the stored outputs under a corrected convention: strict 14 → 16 after "
              "removing redundant whitespace → 17 after fixing the output convention."),
        ("B", "The history-guided policy also reaches 17, with one rescue and one harm, at 13.6% "
              "more measured compute than the direct control — a cost, not a reputation gain."),
        ("H", "What we concluded"),
        ("B", "Do not train a selector on this bank: the ceiling belongs to the construction of the "
              "action set, so the honest move is to rebuild the set rather than search harder over "
              "it."),
        ("B", "Every later study ships a plain, strong single-agent baseline with the same "
              "permissions — the rule that eventually exposed Study 3."),
    ], width=Inches(6.55))
    chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED,
          ["strict", "+ whitespace", "+ readout"],
          [("Correct / 24", (14, 16, 17))],
          left=Inches(7.45), top=Inches(1.6), width=Inches(5.26), height=Inches(2.95),
          title="Same stored outputs, three reading conventions", number_format="0",
          y_max=24, colors=(TEAL,))
    note_box(s, "If asked whether this was a wasted day: it removed a whole hypothesis class for "
                "160 calls, and produced the baseline discipline the rest of the week depends on.",
             top=Inches(4.78), left=Inches(7.45), width=Inches(5.26), height=Inches(1.15),
             label="NOTE")
    footer(s, 8)

    # ------------------------------------------------------------------ 9 --
    s = content(prs, "Study 2 · 19.10.2026", "Answers differ, failures do not",
                note="The useful negative result: two model families agreeing on eleven of sixteen "
                     "cases means they fail together, so composing them recovers nothing.")
    blocks(s, [
        ("H", "Setup"),
        ("B", "136 recorded responses on the same cases: two review rounds on top of a direct "
              "answer, a merge branch over the two reviews, a second backbone family under "
              "identical catalogue, executor and cap, and a 27B model with native thinking as a "
              "capacity probe."),
        ("B", "A separate 16-case control repeats the 27B run with thinking disabled, so that "
              "configuration and capacity are not confused with each other."),
    ], width=Inches(6.4))
    # two backbones that fail together, then what composition added
    chip(s, Inches(7.35), Inches(1.52), Inches(2.2), Inches(0.8), value="8B",
         label="11 / 16 correct", kind="stack", value_size=15)
    chip(s, Inches(10.5), Inches(1.52), Inches(2.2), Inches(0.8), value="14B",
         label="11 / 16 correct", kind="stack", value_size=15)
    band = rect(s, Inches(9.62), Inches(1.52), Inches(0.8), Inches(0.8),
                fill=RED_SOFT, line=None, radius=0.1)
    textbox(s, Inches(9.56), Inches(1.68), Inches(0.92), Inches(0.5),
            [("11/16", {"size": 10, "bold": True, "color": RED,
                        "align": PP_ALIGN.CENTER, "space": 0}),
             ("identical", {"size": 7.5, "color": RED, "align": PP_ALIGN.CENTER,
                            "space": 0})])
    for i, (val, lab, col) in enumerate([
            ("17", "direct / self-review", TEAL),
            ("16", "compose: 0 rescue, 1 harm", AMBER),
            ("17", "union of all branches", TEAL)]):
        chip(s, Inches(7.35 + i * 1.82), Inches(2.52), Inches(1.7), Inches(0.72),
             value=val, label=lab, colour=col, value_size=15, label_size=8)
    chip(s, Inches(7.35), Inches(3.42), Inches(2.6), Inches(0.62), value="11 / 16",
         label="27B, native thinking · 4 length stops", colour=RED,
         value_size=13, label_size=8)
    chip(s, Inches(10.11), Inches(3.42), Inches(2.6), Inches(0.62),
         value="13 / 16", label="27B, thinking disabled · 0 stops", colour=TEAL,
         value_size=13, label_size=8)
    blocks(s, [
        ("H", "Reading"),
        ("B", "Complementarity at the answer level is not complementarity at the failure level: two "
              "families that agree on eleven of sixteen cases cannot rescue each other, so a merge "
              "step adds cost without adding coverage."),
        ("B", "The 27B row is a configuration effect before it is a capacity statement — same cases, "
              "same prompt, thinking disabled: the four length stops disappear and the score "
              "rises."),
    ], top=Inches(3.95), width=Inches(6.4))
    footer(s, 9)

    # ----------------------------------------------------------------- 10 --
    s = content(prs, "Study 3 · 20.10.2026", "The advantage that disappeared",
                note="Say the headline first: the oracle over the intervention set scored below the "
                     "simplest baseline. Then explain why the baseline had to be re-run.")
    blocks(s, [
        ("H", "Setup"),
        ("B", "24 TAT-QA TRAIN contexts, scored with the original evaluator rather than a "
              "round-five reimplementation; gold and scale annotations never enter the prompt."),
        ("B", "Four scoped workflows — keep, repair evidence, repair operation or unit, merge both — "
              "plus two self-review rounds. 144 responses, all branches given the same source "
              "catalogue, executor, output cap and review prompt."),
        ("B", "Because the scoped self-review branch was damaged by the generation contract, a "
              "further 120 calls re-ran the strongest single-agent baseline without that "
              "restriction, on two model families."),
    ], width=Inches(6.4))
    # two permission lanes: the same comparison, with and without equal rights
    textbox(s, Inches(7.35), Inches(1.42), Inches(5.36), Inches(0.26),
            [("Scoped contract", {"size": 9, "bold": True, "color": AMBER, "space": 0})])
    scoped = [("19", "PoT"), ("15", "KEEP"), ("15", "E"), ("16", "O"), ("15", "EO")]
    for i, (val, lab) in enumerate(scoped):
        chip(s, Inches(7.35 + i * 1.08), Inches(1.68), Inches(1.0), Inches(0.66),
             value=val, label=lab, colour=AMBER, value_size=14, label_size=8)
    chip(s, Inches(7.35), Inches(2.44), Inches(5.36), Inches(0.42),
         value="oracle over the four = 16  <  19", label="", value_size=10.5,
         colour=RED, fill=RED_SOFT)
    textbox(s, Inches(7.35), Inches(3.0), Inches(5.36), Inches(0.26),
            [("Equal-right baseline, 120 extra calls", {"size": 9, "bold": True,
                                                        "color": TEAL, "space": 0})])
    equal = [("19", "Qwen plain"), ("20", "Qwen self 1"), ("20", "Qwen self 2"),
             ("16", "Gemma plain")]
    for i, (val, lab) in enumerate(equal):
        chip(s, Inches(7.35 + i * 1.36), Inches(3.26), Inches(1.24), Inches(0.66),
             value=val, label=lab, colour=TEAL, value_size=14, label_size=8)
    blocks(s, [
        ("H", "Reading"),
        ("B", "The oracle of the intervention set is below the simplest baseline: 16 against 19. "
              "When the ceiling is lower than the floor you already have, no learner can help."),
        ("B", "One scoped-only success where the gate asked for two, so the gate fails and no learner "
              "is fitted. The self-review branch also returned the same constants twice, which the "
              "protocol records rather than hides."),
    ], top=Inches(3.95), width=Inches(6.4))
    footer(s, 10)

    # ----------------------------------------------------------------- 11 --
    s = content(prs, "Study 3 · cross-family control",
                "What the extra 120 calls settled",
                note="Explain the reason for the extra calls, then read the last row: the second "
                     "family contributes no case of its own, so the union equals the best fixed "
                     "branch.")
    blocks(s, [
        ("H", "Why 120 more calls"),
        ("B", "A comparison is only informative if the competing branch fairly represents the "
              "strongest single-agent baseline. Under a restricted contract the scoped branch could "
              "not be that representative, so it was re-run without the restriction on two model "
              "families."),
        ("H", "Result"),
        ("B", "Qwen: 19 for a plain answer, 20 after one review round, 20 after two. Gemma4: 16, "
              "16, 16 — the second family gains nothing from review, which is itself informative "
              "about where its errors sit."),
        ("B", "Union of the pool = 20, best fixed branch = 20, cases contributed uniquely by the "
              "second family = 0. There is no complementary evidence to exploit across families."),
        ("H", "What we concluded"),
        ("B", "Do not add a third family to this pool: a family that gains nothing from review is "
              "not complementary evidence, it is a second opinion with the same blind spot."),
        ("B", "Record the union as a diagnostic of the pool, never as a method — it uses gold at "
              "selection time, so it belongs in a footnote about ceilings."),
    ], width=Inches(6.6))
    # union equals the best fixed branch: three bars, one of them zero
    bar_value(s, Inches(7.75), Inches(1.86), Inches(3.4), "Union of the pool", 20, 20,
              colour=TEAL, sub="n = 24 contexts")
    bar_value(s, Inches(7.75), Inches(2.72), Inches(3.4), "Best fixed branch", 20, 20,
              colour=NAVY, sub="Qwen, two review rounds")
    bar_value(s, Inches(7.75), Inches(3.58), Inches(3.4), "Unique to the second family",
              0, 20, colour=RED, sub="Gemma4 contributes no case")
    note_box(s, "A cross-family probe is a post-hoc adequacy check, not independent confirmation: "
                "the cases had already been seen. It answers “is our baseline strong enough”, not "
                "“does the method generalise”.",
             top=Inches(4.45), left=Inches(7.55), width=Inches(5.16), height=Inches(1.05),
             label="NOTE")
    footer(s, 11)

    # ----------------------------------------------------------------- 12 --
    s = content(prs, "Study 3 · diagnosis", "The gap was in our reading convention",
                note="The uncomfortable slide and the most useful one. Zero new calls: re-reading "
                     "stored outputs under a corrected convention brings every branch to twenty, "
                     "and we refuse to report that twenty as a result.")
    blocks(s, [
        ("H", "What we checked"),
        ("B", "Before concluding anything from Study 3 we re-read the stored outputs, changing "
              "nothing about how they were produced, to ask whether all branches were scored under "
              "the same convention."),
        ("H", "What we found"),
        ("B", "Five averaging questions were rejected because the contract allowed only fixed "
              "constants as a divisor, although the arithmetic was already correct."),
        ("B", "Expressing the divisor as len([...]) made 23 stored responses readable; the value of "
              "each program was unchanged, so nothing was learnt from the model in the process."),
        ("B", "The only negative interaction came from an all-or-nothing scope rule that discarded a "
              "correct repair because its companion patch exceeded permissions."),
        ("H", "Rule adopted"),
        ("B", "A fair comparison hands every branch the same contract, and contract fixes are "
              "applied to all baselines at once rather than to the branch we hope will win. The cost "
              "of the rule is that our own best number had to come down."),
    ], width=Inches(6.35))
    chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED,
          ["KEEP", "E", "O", "EO", "Self 1", "Self 2"],
          [("as recorded", (15, 15, 16, 15, 15, 15)),
           ("corrected convention", (20, 20, 20, 20, 20, 20))],
          left=Inches(7.2), top=Inches(1.6), width=Inches(5.51), height=Inches(2.8),
          title="Correct / 24 before and after the reading fix", number_format="0",
          colors=(tint(TEAL, 0.5), TEAL), y_max=24)
    note_box(s, "Official scores stay as recorded — 15, 15, 16, 15, 15, 15. The twenty is a "
                "diagnosis of our harness, and we may not report it as a result.",
             top=Inches(4.62), left=Inches(7.2), width=Inches(5.51), height=Inches(1.1),
             label="WHAT WE REFUSE TO COUNT")
    footer(s, 12)

    # ----------------------------------------------------------------- 13 --
    STATE["section"] = 3
    s = divider(prs, 3,
                "Three studies, one object of blame: what a pass/fail signal can certify, and "
                "the quantity that has to be estimated instead.")
    s.notes_slide.notes_text_frame.text = (
        "Transition: from here the argument is no longer about ECRT. It is about what a pass/fail "
        "feedback channel can support at all.")

    # ----------------------------------------------------------------- 14 --
    s = content(prs, "Diagnosis · formulation", "What a pass/fail signal can certify",
                note="One asymmetry carries the whole formulation. Ask the audience directly: given "
                     "that the basic tests passed, what do you now know? Nothing certain.")
    blocks(s, [
        ("H", "The asymmetry"),
        ("B", "Let B = 1 mean the generated program passes the basic tests, F = 1 that it passes "
              "the full extended suite. Then B = 0 implies F = 0, but B = 1 does not imply F = 1."),
        ("B", "The label therefore carries information in one direction only. Auditing a B = 0 case "
              "costs a label and teaches nothing; auditing a B = 1 case is the only place where the "
              "answer is still open."),
        ("H", "The quantity to estimate"),
        ("B", "P(F = 1 | B = 1, agent, task, verification state) — full-suite success among "
              "survivors, conditioned on who answered and on what was already verified. It is not "
              "the same object as P(F = 1 | agent), which a global accuracy would estimate."),
        ("B", "The difference is not cosmetic. An agent with many public-test failures can still be "
              "the most reliable one among survivors, and a clean record can collapse exactly "
              "there — a mechanism that can reorder the team, not merely shave a calibration "
              "score."),
        ("H", "What follows for the evaluation"),
        ("B", "The mandatory baseline is an uncertainty-driven audit restricted to survivors, with "
              "the same filter and the same learner as the method; without that restriction a "
              "method can appear to win by auditing cases whose outcome it already knows."),
        ("B", "The audit budget is counted in revealed labels, not wall-clock compute, because "
              "labels are what an audit actually spends."),
    ], size=12.2)
    footer(s, 14)

    # ----------------------------------------------------------------- 15 --
    s = content(prs, "Diagnosis · synthesis", "Three properties of the evidence",
                note="Land the conclusion: all three failures are properties of the evidence, so no "
                     "amount of modelling the estimator would have fixed them.")
    blocks(s, [
        ("H", "Coarse"),
        ("B", "A pass/fail label does not separate a strong agent from a weak one. We had met this "
              "shape of failure once already: routing by subject beat nothing, because a subject "
              "label could not tell two similar models apart. A label with four levels of resolution "
              "cannot support a decision that needs dozens."),
        ("H", "Censored"),
        ("B", "Passing a basic check does not certify a correct solution — it only fails to rule one "
              "out. The label is informative in one direction, and the cases where it is silent are "
              "exactly the ones a reputation model is supposed to resolve. Study 3 shows the price "
              "of forgetting this: a branch can look wrong under the contract and be right under the "
              "arithmetic."),
        ("H", "Saturated"),
        ("B", "When every branch converges on the same answers, no learner can add value. Four "
              "repair strategies collapsing onto six identical results is not a modelling problem; "
              "it is a ceiling in the experiment. The honest response is to rebuild the action bank, "
              "not to search for a smarter selector over six identical outputs."),
        ("N", "Consequence for the next step: a feedback channel whose reliability can be estimated, "
              "and an audit budget spent where it can change a decision. Both are testable in a "
              "week, which is why the next section is one gate rather than a programme."),
    ], size=12.2)
    footer(s, 15)

    # ----------------------------------------------------------------- 16 --
    STATE["section"] = 4
    s = divider(prs, 4,
                "What we froze, what we refuse to claim, and the single gate that decides whether "
                "this direction continues.")
    s.notes_slide.notes_text_frame.text = (
        "The last section is the ask: three decisions already taken, and three questions that are "
        "the supervisor's to answer.")

    # ----------------------------------------------------------------- 17 --
    s = content(prs, "Decisions", "What we changed, and what we refuse to do",
                note="Two of these are refusals. Refusals keep a log honest and are easier to defend "
                     "than a method claim we cannot support.")
    blocks(s, [
        ("H", "Taken this week"),
        ("B", "No reputation method is claimed as the contribution of the thesis. 560 real calls "
              "and three failed gates are the evidence for that sentence, and the studies remain "
              "useful whichever way the next gate falls."),
        ("B", "No further history collection on an action bank that has saturated; more history "
              "cannot create headroom the bank does not have."),
        ("B", "Contract, format and readout gains are never credited to reputation, and every branch "
              "receives the same contract in the same run."),
        ("B", "The axis stays reputation under imperfect feedback: the thesis does not become a "
              "benchmark paper, a repair paper, or a failure log."),
        ("B", "The next test uses nested suites and an audit that targets decisions, instead of "
              "another round of calibration-only optimisation."),
        ("N", "The financial corpus remains an application track. Saturated oracle-context banks are "
              "never used as evidence about reputation, in either direction."),
    ], width=Inches(7.0), size=12.2)
    table(s, [
        ["ID", "Basis"],
        ["D1", "the reported results"],
        ["D2", "no headroom remains"],
        ["D3", "comparisons must be fair"],
        ["D4", "scope discipline"],
        ["D5", "blame the signal, then fix it"],
        ["D6", "evidence hygiene"],
    ], left=Inches(8.0), top=Inches(1.6), width=Inches(4.71),
        col_widths=[0.6, 2.7], row_h=0.33, size=9.5, header_size=9,
        aligns=[PP_ALIGN.CENTER, PP_ALIGN.LEFT])
    footer(s, 17)

    # ----------------------------------------------------------------- 18 --
    s = content(prs, "Next step · 28.10 – 02.11", "One gate, fixed before the run",
                note="We commit to this question in advance because it is falsifiable within a "
                     "week: either the regime exists in the pool, or the direction closes and the "
                     "negative result is written up.")
    note_box(s, "In the current pool, does passing the basic tests mispredict the full suite "
                "strongly enough to change which teammate we trust? If no such regime exists, we "
                "stop and report that — we do not fit a learner to a signal with no information.",
             top=Inches(1.55), height=Inches(0.7), label="GATE")
    data = [
        ["Date", "Work", "Stop condition"],
        ["28–29 Oct", "Software preflight in an isolated sandbox: official evaluator, canonical "
                      "solutions, input-domain contracts, deserialisation, special oracles, "
                      "timeouts. Not scored as pass@1.",
         "Fail → repair the harness, no model study"],
        ["29–30 Oct", "Locked pilot: generate real code and run both suites. Measure the "
                      "false-positive rate of passing feedback, the complementarity left after "
                      "simple public-test filters, and a strong baseline with the same tools and "
                      "calls.",
         "Requires a regime where B = 1 does not imply F = 1"],
        ["31 Oct", "If the gate passes: freeze history, audit and validation, then compare global "
                   "and skill reputation, raw feedback, feedback-only calibration, the previous "
                   "ECRT, a contextual action-value learner, and uniform, uncertainty and "
                   "disagreement audits at an equal label budget.",
         "The effect must beat the strongest control, not RawPass"],
        ["01 Nov", "Ablations, cost ledger and retained negative results; the confirmation sample "
                   "size is fixed before any score is opened.",
         "Power-check first: 0 harm in 24 still bounds harm at 11.73%"],
        ["02 Nov", "Weekly report and log updates: research_log, experiment_registry, "
                   "paper_claims, open_questions.",
         "No claim without a table or a figure"],
    ]
    table(s, data, top=Inches(2.4), col_widths=[1.2, 6.95, 3.4], row_h=0.65,
          header_h=0.32, size=9.5, header_size=9.5,
          aligns=[PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.LEFT])
    footer(s, 18)

    # ----------------------------------------------------------------- 19 --
    s = content(prs, "Claims", "What we may say, and what has already been said",
                note="Say this before anyone asks; naming the prior art ourselves is what makes the "
                     "left column credible.")
    blocks(s, [
        ("H", "Supported by our own artefacts"),
        ("B", "A reproducible harness: hashes, append-only ledgers, no mock solver, gold held off "
              "the GPU for every run reported here."),
        ("B", "A quantified characterisation: reputation built on pass/fail feedback fails at the "
              "level of the signal, observed in two independent settings."),
        ("B", "Root-cause traces down to the evaluation contract, rather than an appeal to model "
              "weakness or label noise."),
        ("B", "A pre-registered gate with an explicit stop rule, written so that a null outcome is "
              "informative rather than embarrassing."),
    ], width=Inches(5.9), size=12)
    blocks(s, [
        ("H", "Already claimed elsewhere — ours first"),
        ("B", "“A passing test is not proof of correctness” — EvalPlus, NeurIPS 2023."),
        ("B", "Multi-agent generation with testing — AgentCoder 2023, CANDOR 2025."),
        ("B", "Diagnosis followed by repair — DARC 2026; claim decomposition — MoCA-Agent 2026."),
        ("B", "Value-of-information audit, Bayesian reputation and conditional trust: all have "
              "precedent, and count only if they beat a contextual action-value learner with the "
              "same information."),
        ("B", "Stop-or-continue policies over feedback: a router precedent exists in 2026."),
        ("B", "Reputation red-teaming and cross-skill laundering as a stress test — not ours "
              "either."),
        ("N", "Two claims we may not make at all: that twenty of twenty-four beats fifteen (a "
              "post-hoc readout with zero new calls), and that equal accuracy means safety (the 95% "
              "bound on harm at 0 of 24 is still 11.73%)."),
    ], left=Inches(6.9), width=Inches(5.81), size=11.2)
    footer(s, 19)

    # ----------------------------------------------------------------- 20 --
    s = content(prs, "Risks", "What could break the plan",
                note="The questions are the real ask of the meeting; write the answers into "
                     "open_questions.md before the pilot starts.")
    blocks(s, [
        ("H", "Risks, ordered by how much time they can cost"),
        ("B", "Drifting from reputation into a code-repair benchmark (high). EvalPlus is only the "
              "setting that produces imperfect feedback; if the deck starts arguing about Python, "
              "the thesis has changed subject."),
        ("B", "Re-running the abandoned DART variants under a new name (high). Every variant of "
              "5 October must be read before code is written, because most already failed for "
              "reasons we would repeat."),
        ("B", "Thirty-two tasks whose MBPP200 overlap is unmapped (medium). Until the overlap is "
              "mapped this is a development sample, not a test split."),
        ("B", "Too few samples for any non-inferiority claim (medium). Power-check first; zero harm "
              "in 24 bounds harm at 11.73%."),
        ("B", "Remaining time in the term (high). Measurement paper with replication first, "
              "prototype after evidence."),
    ], width=Inches(6.3), size=12)
    blocks(s, [
        ("H", "Three questions for the advisor"),
        ("B", "If the EvalPlus pilot fails its gate, is a measurement paper — characterising when "
              "historical reputation cannot help — acceptable as the main contribution?"),
        ("B", "Should the financial corpus remain a parallel application track, or should every "
              "remaining call go to coding feedback?"),
        ("B", "How much independent confirmation does the committee require before a negative "
              "result is accepted as a result?"),
        ("N", "Whichever way they are answered, the reply goes into open_questions.md before the "
              "pilot starts, so the next review is judged against what we promised here."),
    ], left=Inches(7.2), width=Inches(5.51), size=11.6)
    footer(s, 20)

    # ----------------------------------------------------------------- 21 --
    s = prs.slides.add_slide(prs.slide_layouts[6])
    hline(s, Inches(0.02), left=Inches(0), width=prs.slide_width, color=NAVY, weight=3.0)
    textbox(s, Inches(0.62), Inches(1.05), Inches(11.0), Inches(1.5),
            [("Calibration was never the obstacle.", {"size": 30, "bold": True,
                                                      "color": INK, "space": 4}),
             ("Evidence was.", {"size": 30, "bold": True, "color": INK, "space": 0})])
    blocks(s, [
        ("P", "Three studies, run on real model output and audited to the level of the evaluation "
              "contract, converged on the same object of blame: a signal that is coarse, censored "
              "and saturated. None of the three failures could have been repaired by a better "
              "reputation rule, which is why the next experiment asks what the signal can certify "
              "before it asks which method should consume it."),
        ("P", "The gate on 29 October is written to fail fast. If no such regime exists in the "
              "current pool, that is a result we will report rather than a result we will work "
              "around — and the artefacts are in the repository, so the claim is checkable by "
              "someone who does not trust us."),
    ], left=Inches(0.62), top=Inches(2.75), width=Inches(8.6), size=13, gap_item=9)
    panel = rect(s, Inches(9.5), Inches(2.7), Inches(3.2), Inches(2.3),
                 fill=tint(NAVY, 0.07), line=None, radius=0.04)
    icon(s, Inches(10.78), Inches(2.95), Inches(0.64), "target", NAVY, weight=1.8)
    textbox(s, Inches(9.65), Inches(3.75), Inches(2.9), Inches(1.1),
            [("18,064 answers → 19,656 rows → 560 calls → one gate on 29 October",
              {"size": 10.5, "color": INK_SOFT, "align": PP_ALIGN.CENTER, "space": 0,
               "line_spacing": 1.05})])
    textbox(s, Inches(0.62), Inches(5.6), Inches(8.0), Inches(0.9),
            [("Thank you — questions welcome", {"size": 14, "bold": True, "color": INK,
                                               "space": 3}),
             ("trung.luongngoc@hcmut.edu.vn", {"size": 11.5, "color": MUTED, "space": 0})])
    s.notes_slide.notes_text_frame.text = (
        "Close on the one sentence and stop. If it is framed as a failure, answer that it is a "
        "structured negative result: three explanations removed, one object to measure next, and a "
        "dated gate that can be judged on its own terms.")
    footer(s, 21)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    return OUT


if __name__ == "__main__":
    path = build()
    print(f"wrote {path} ({path.stat().st_size / 1024:.1f} KB)")
