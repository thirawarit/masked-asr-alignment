"""Shared look: colours, fonts and small text helpers for the method scenes."""

from __future__ import annotations

import unicodedata

import manimpango
import numpy as np
from manim import (
    DOWN,
    GREY_B,
    GREY_D,
    LEFT,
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
# Thai needs a font with Thai glyphs; Pango falls back by itself if this one is missing (e.g. in Docker).
THAI_FONT = next((f for f in ("Sukhumvit Set", "Thonburi", "Noto Sans Thai", "Tahoma") if f in _FONTS), "")
MONO_FONT = next((f for f in ("Menlo", "DejaVu Sans Mono", "Courier New") if f in _FONTS), "")

READING_COLOR = {"digit": DIGIT_C, "cardinal": CARDINAL_C}


def txt(s: str, size: float = 26, color=WHITE, mono: bool = False, **kw) -> Text:
    return Text(s, font=MONO_FONT if mono else THAI_FONT, font_size=size, color=color, **kw)


def is_mark(ch: str) -> bool:
    return unicodedata.category(ch) == "Mn"


def glyph(ch: str) -> str:
    """A Thai combining mark shown alone sits on the carrier อ, as in Thai spelling books."""
    return "อ" + ch if is_mark(ch) else ch


def footer(lines: list[str], size: float = 14) -> VGroup:
    g = VGroup(*[txt(s, size=size, color=GREY_B) for s in lines]).arrange(DOWN, aligned_edge=LEFT, buff=0.06)
    g.to_corner(DOWN + LEFT, buff=0.18)
    return g


def title_block(title: str, subtitle: str | None = None) -> VGroup:
    t = txt(title, size=32)
    g = VGroup(t)
    if subtitle:
        g.add(txt(subtitle, size=18, color=GREY_B))
    g.arrange(DOWN, aligned_edge=LEFT, buff=0.1).to_corner(UP + LEFT, buff=0.25)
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
    "READING_COLOR", "THAI_FONT", "MONO_FONT", "txt", "glyph", "is_mark", "footer", "title_block", "heatmap", "strip",
    "fmt", "num", "interpolate_color", "config", "LEFT", "RIGHT",
]
