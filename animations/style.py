"""Shared look: colours, fonts and small text helpers for the method scenes."""

from __future__ import annotations

import os
import unicodedata

import manimpango
import numpy as np
from manim import (
    DOWN,
    GREY_B,
    GREY_D,
    LEFT,
    ORIGIN,
    RIGHT,
    UP,
    WHITE,
    ImageMobject,
    Text,
    VGroup,
    config,
    interpolate_color,
    ManimColor,
)
from manim.constants import RESAMPLING_ALGORITHMS

DIGIT_C = ManimColor("#58C4DD")  # digit reading
CARDINAL_C = ManimColor("#FF9A3C")  # cardinal reading
WINDOW_C = ManimColor("#F4D35E")  # the common window W
BLANK_C = GREY_B
CONTEXT_C = GREY_B
CELL_BG = ManimColor("#15171c")
GOOD_C = ManimColor("#7BD389")
BAD_C = ManimColor("#F25F5C")

_FONTS = set(manimpango.list_fonts())
FONT_ENV = "MASKED_ASR_ANIM_FONT"  # optional override, e.g. to check the layout with another font on the host

# The first installed family is used. Every family here covers Thai and Latin and is a sans face.
# - The macOS fonts come first, so the Mac renders do not change.
# - Then the fonts the Docker image has (fonts-thai-tlwg, fonts-dejavu): Waree is a sans face with Thai, Latin,
#   the minus sign − and ≤ ≥; Loma has no −. For the few symbols Waree lacks (Δ ε → ←), fontconfig falls back to
#   DejaVu Sans. DejaVu Sans itself has no Thai, so it is last.
# With none installed, Pango picks its own default, which is a serif face in the image (DejaVu Serif): that is what
# the chain avoids. The layout does not rely on one font's widths: see `fit_width` and its callers.
THAI_FONT_CHAIN = ("Sukhumvit Set", "Thonburi", "Noto Sans Thai", "Tahoma", "Waree", "Loma", "DejaVu Sans")
MONO_FONT_CHAIN = ("Menlo", "DejaVu Sans Mono", "Courier New")


def _first_installed(chain: tuple[str, ...]) -> str:
    return next((f for f in chain if f in _FONTS), "")


THAI_FONT = os.environ.get(FONT_ENV) or _first_installed(THAI_FONT_CHAIN)
MONO_FONT = _first_installed(MONO_FONT_CHAIN)

READING_COLOR = {"digit": DIGIT_C, "cardinal": CARDINAL_C}

FRAME_MARGIN = 0.18  # the left and right margin every line of text keeps from the frame edge


def txt(s: str, size: float = 26, color=WHITE, mono: bool = False, **kw) -> Text:
    return Text(s, font=MONO_FONT if mono else THAI_FONT, font_size=size, color=color, **kw)


def frame_right(margin: float = FRAME_MARGIN) -> float:
    """The largest x a text may reach."""
    return config.frame_width / 2 - margin


def fit_width(mob, max_width: float, edge=LEFT):
    """Scale `mob` down (never up) to at most `max_width` wide, keeping `edge` in place.

    The text widths depend on the font Pango finds (Sukhumvit Set on the Mac, Waree in the Docker image), so a
    layout measured for one font can overflow with another. Scaling to the measured width keeps every line inside
    its column with any font. Only the size changes; the text does not.
    """
    if mob.width > max_width > 0:
        mob.scale(max_width / mob.width, about_edge=edge)
    return mob


def fit_right(mob, right: float | None = None):
    """Scale `mob` down about its left edge so that its right edge stays at or left of `right` (default: the frame)."""
    right = frame_right() if right is None else right
    return fit_width(mob, right - mob.get_left()[0], LEFT)


def fit_frame(mob, margin: float = FRAME_MARGIN):
    """Keep `mob` inside the frame horizontally: scale it down if it is wider, then shift it in."""
    fit_width(mob, config.frame_width - 2 * margin, ORIGIN)  # about its centre
    hw = config.frame_width / 2 - margin
    if mob.get_right()[0] > hw:
        mob.shift(LEFT * (mob.get_right()[0] - hw))
    if mob.get_left()[0] < -hw:
        mob.shift(RIGHT * (-hw - mob.get_left()[0]))
    return mob


def is_mark(ch: str) -> bool:
    return unicodedata.category(ch) == "Mn"


def glyph(ch: str) -> str:
    """A Thai combining mark shown alone sits on the carrier อ, as in Thai spelling books."""
    return "อ" + ch if is_mark(ch) else ch


def footer(lines: list[str], size: float = 14) -> VGroup:
    g = VGroup(*[txt(s, size=size, color=GREY_B) for s in lines]).arrange(DOWN, aligned_edge=LEFT, buff=0.06)
    fit_width(g, config.frame_width - 2 * FRAME_MARGIN)  # one size for all footer lines
    g.to_corner(DOWN + LEFT, buff=FRAME_MARGIN)
    return g


def title_block(title: str, subtitle: str | None = None) -> VGroup:
    buff = 0.25
    t = fit_width(txt(title, size=32), config.frame_width - buff - FRAME_MARGIN)
    g = VGroup(t)
    if subtitle:
        g.add(fit_width(txt(subtitle, size=18, color=GREY_B), config.frame_width - buff - FRAME_MARGIN))
    g.arrange(DOWN, aligned_edge=LEFT, buff=0.1).to_corner(UP + LEFT, buff=buff)
    return g


def heatmap(values: np.ndarray, color, width: float, height: float, gamma: float = 0.5) -> ImageMobject:
    """A crisp image of `values` in [0, 1] (rows x cols), from CELL_BG to `color`."""
    v = np.clip(np.asarray(values, dtype=float), 0.0, 1.0) ** gamma
    lo = np.array(CELL_BG.to_rgb())
    hi = np.array(ManimColor(color).to_rgb())
    rgb = lo[None, None, :] * (1 - v[..., None]) + hi[None, None, :] * v[..., None]
    img = np.concatenate([(rgb * 255).astype(np.uint8), np.full(v.shape + (1,), 255, np.uint8)], axis=-1)
    im = ImageMobject(img)
    im.set_resampling_algorithm(RESAMPLING_ALGORITHMS["nearest"])
    im.stretch_to_fit_width(width)
    im.stretch_to_fit_height(height)
    return im


def strip(colors: list, width: float, height: float) -> ImageMobject:
    """A 1-row image with one colour per frame."""
    rgb = np.array([[ManimColor(c).to_rgb() for c in colors]])
    img = np.concatenate([(rgb * 255).astype(np.uint8), np.full(rgb.shape[:2] + (1,), 255, np.uint8)], axis=-1)
    im = ImageMobject(img)
    im.set_resampling_algorithm(RESAMPLING_ALGORITHMS["nearest"])
    im.stretch_to_fit_width(width)
    im.stretch_to_fit_height(height)
    return im


def fmt(x: float, nd: int = 3) -> str:
    s = f"{x:+.{nd}f}"
    return s.replace("-", "−")


def num(x: float, nd: int = 3) -> str:
    return f"{x:.{nd}f}".replace("-", "−")


__all__ = [
    "DIGIT_C", "CARDINAL_C", "WINDOW_C", "BLANK_C", "CONTEXT_C", "CELL_BG", "GOOD_C", "BAD_C", "GREY_D",
    "READING_COLOR", "THAI_FONT", "MONO_FONT", "THAI_FONT_CHAIN", "MONO_FONT_CHAIN", "FONT_ENV", "FRAME_MARGIN",
    "txt", "glyph", "is_mark", "footer", "title_block", "heatmap", "strip", "frame_right", "fit_width", "fit_right",
    "fit_frame", "fmt", "num", "interpolate_color", "config", "LEFT", "RIGHT",
]
