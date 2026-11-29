"""Build the RepGuard weekly deck in the HCMUT thesis template's visual language.

The slide content is reused verbatim from the plain builder; only the furniture
changes: navy header band with the page title, four-cell footer band, mosaic
motif, Calibri, single-hue accents.

Run:
    python docs/analysis/build_week_report_deck_templated.py
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

import _skin_template as skin  # noqa: E402

TOTAL = 21
PLAIN = HERE / "build_week_report_deck_2026-10-27.py"
OUT = Path("docs/presentation/RepGuard_Week_Report_2026-10-27.pptx")
TMP = OUT.with_name("_tmp_build.pptx")

spec = importlib.util.spec_from_file_location("plain_deck", PLAIN)
plain = importlib.util.module_from_spec(spec)          # type: ignore[arg-type]
spec.loader.exec_module(plain)                          # type: ignore[union-attr]

# ---- re-colour the shared helpers so tables/charts/notes follow the template --
plain.NAVY = skin.NAVY
plain.TEAL = skin.TEAL
plain.AMBER = skin.AMBER
plain.PLUM = skin.PLUM
plain.RED = skin.RED
plain.INK = skin.INK
plain.INK_SOFT = skin.INK_SOFT
plain.MUTED = skin.MUTED
plain.LINE = skin.LINE
plain.FONT = skin.FONT
plain.TEAL_SOFT = skin.tint(skin.TEAL, 0.12)
plain.AMBER_SOFT = skin.tint(skin.AMBER, 0.12)
plain.RED_SOFT = skin.tint(skin.RED, 0.12)
plain.NAVY_SOFT = skin.tint(skin.NAVY, 0.08)

ICONS = ["target", "stack", "search", "gate"]
for sec, icon in zip(plain.SECTIONS, ICONS):
    sec["colour"] = skin.NAVY
    sec["icon"] = icon

CONTENT_SLIDES: list[int] = []


def _icon_for(section: str) -> str:
    low = section.lower()
    if "study" in low:
        return "stack"
    if "diagnos" in low:
        return "search"
    if any(k in low for k in ("decision", "next step", "claim", "risk")):
        return "gate"
    return "target"


# ------------------------------------------------------------------ cover ---
COVER_BG = Path("docs/presentation/assets/background_cover.jpeg")


def title_slide(prs, title, subtitle, meta):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    if COVER_BG.exists():
        skin.background(s, COVER_BG)
    skin.textbox(s, Inches(1.9), Inches(1.32), Inches(9.5), Inches(0.36),
                 [("GRADUATE THESIS", {"size": 13, "color": skin.NAVY,
                                       "align": PP_ALIGN.CENTER, "space": 0})])
    skin.textbox(s, Inches(1.3), Inches(1.72), Inches(10.7), Inches(1.75),
                 [(title, {"size": 30, "color": skin.NAVY, "bold": False,
                           "align": PP_ALIGN.CENTER, "space": 0,
                           "line_spacing": 1.05})])
    skin.textbox(s, Inches(1.3), Inches(3.58), Inches(10.7), Inches(0.7),
                 [(subtitle, {"size": 13, "color": skin.MUTED,
                              "align": PP_ALIGN.CENTER, "space": 0,
                              "line_spacing": 1.05})])

    lines = [x.strip() for x in meta.split("\n") if x.strip()]
    student = lines[0] if lines else ""
    supervisor = lines[1] if len(lines) > 1 else ""
    date = lines[2] if len(lines) > 2 else ""
    skin.textbox(s, Inches(1.3), Inches(4.55), Inches(10.7), Inches(1.9), [
        (supervisor, {"size": 13.5, "color": skin.INK, "align": PP_ALIGN.CENTER,
                      "space": 4}),
        ("Student: " + student, {"size": 13.5, "color": skin.INK,
                                 "align": PP_ALIGN.CENTER, "space": 10}),
        ("Faculty of Computer Science and Engineering",
         {"size": 11.5, "color": skin.INK_SOFT, "align": PP_ALIGN.CENTER, "space": 2}),
        ("Ho Chi Minh City University of Technology",
         {"size": 11.5, "color": skin.INK_SOFT, "align": PP_ALIGN.CENTER, "space": 2}),
        ("Vietnam National University Ho Chi Minh City",
         {"size": 11.5, "color": skin.INK_SOFT, "align": PP_ALIGN.CENTER, "space": 22}),
        (date, {"size": 13.5, "color": skin.INK, "align": PP_ALIGN.CENTER, "space": 0}),
    ])
    skin.textbox(s, Inches(12.1), Inches(6.98), Inches(0.8), Inches(0.3),
                 [("1", {"size": 9, "color": skin.MUTED, "align": PP_ALIGN.RIGHT,
                         "space": 0})])
    return s


# ---------------------------------------------------------------- divider ---
def divider(prs, index, blurb):
    sec = plain.SECTIONS[index - 1]
    s = prs.slides.add_slide(prs.slide_layouts[6])
    skin.header_band(s, f"Section {sec['num']} · {sec['label']}",
                     kicker=f"{index} of 4", icon_kind=sec["icon"])

    skin.textbox(s, Inches(0.6), Inches(1.28), Inches(7.1), Inches(1.3),
                 [(blurb, {"size": 17, "color": skin.NAVY, "space": 0,
                           "line_spacing": 1.12})])
    skin.rect(s, Inches(0.62), Inches(2.72), Inches(1.1), Pt(2.2), fill=skin.NAVY,
              shape=MSO_SHAPE.RECTANGLE)

    skin.textbox(s, Inches(0.6), Inches(3.05), Inches(6.5), Inches(0.3),
                 [("IN THIS SECTION", {"size": 9, "color": skin.MUTED, "space": 0})])
    y = 3.45
    for item in sec["agenda"]:
        skin.icon(s, Inches(0.65), Inches(y + 0.09), Inches(0.15), "chevron",
                  skin.tint(skin.NAVY, 0.45))
        skin.textbox(s, Inches(1.0), Inches(y), Inches(6.2), Inches(0.4),
                     [(item, {"size": 13.5, "color": skin.INK_SOFT, "space": 0})])
        y += 0.46

    skin.rect(s, Inches(8.05), Inches(1.15), Inches(4.72), Inches(4.95),
              fill=skin.tint(skin.NAVY, 0.06), radius=0.02)
    skin.textbox(s, Inches(8.25), Inches(1.35), Inches(4.3), Inches(1.7),
                 [(sec["num"], {"size": 88, "color": skin.tint(skin.NAVY, 0.28),
                                "align": PP_ALIGN.CENTER, "space": 0})])
    skin.icon(s, Inches(9.95), Inches(3.2), Inches(0.95), sec["icon"], skin.NAVY,
              weight=1.8)
    skin.textbox(s, Inches(8.25), Inches(4.45), Inches(4.3), Inches(1.3),
                 [("AT A GLANCE", {"size": 9, "color": skin.MUTED,
                                   "align": PP_ALIGN.CENTER, "space": 4}),
                  (sec["stat"], {"size": 12.5, "color": skin.NAVY, "bold": True,
                                 "align": PP_ALIGN.CENTER, "space": 0})])

    skin.footer_band(s, len(prs.slides._sldIdLst), total=TOTAL)
    return s


def skin_plain_sections():
    return [x["label"] for x in plain.SECTIONS]


# ---------------------------------------------------------------- content ---
def content(prs, section, title, *, note=""):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    skin.header_band(s, title, kicker=section, icon_kind=_icon_for(section))
    if note:
        s.notes_slide.notes_text_frame.text = note
    index = len(prs.slides._sldIdLst)
    CONTENT_SLIDES.append(index)
    return s


def footer(slide, page):
    skin.footer_band(slide, page, total=TOTAL)


plain.title_slide = title_slide
plain.divider = divider
plain.content = content
plain.footer = footer
plain.OUT = TMP
plain.build()

# ------------------------------------------------- post-pass: lift content ---
prs = Presentation(str(TMP))
for page in CONTENT_SLIDES:
    slide = prs.slides[page - 1]
    for shp in slide.shapes:
        top = Emu(shp.top).inches
        if 1.2 <= top < 6.5:
            shp.top = Inches(top - 0.5)

# closing page: same artwork family as the cover, and drop the drawn mosaic
last = prs.slides[len(prs.slides._sldIdLst) - 1]
for shp in list(last.shapes):
    if Emu(shp.top).inches > 6.6 and Emu(shp.left).inches > 10.5 \
            and shp.shape_type == 1:
        shp._element.getparent().remove(shp._element)
if COVER_BG.exists():
    skin.background(last, COVER_BG)

OUT.parent.mkdir(parents=True, exist_ok=True)
try:
    prs.save(OUT)
    target = OUT
except PermissionError:
    target = OUT.with_name(OUT.stem + "_new" + OUT.suffix)
    prs.save(target)
    print(f"!! {OUT.name} is locked (open in PowerPoint?) - wrote {target.name} instead")
TMP.unlink(missing_ok=True)
print(f"wrote {target} ({target.stat().st_size / 1024:.1f} KB), "
      f"{len(prs.slides._sldIdLst)} slides")
