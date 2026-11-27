"""The CTC trellis: characters (rows) over frames (columns), with the forced path.

Cell brightness is the head's posterior of that row's character at that frame,
exp(log_probs[t, id]), as extracted. The path is the recorded forced alignment:
a filled dot where it emits a character, a hollow grey dot between two rows
where it emits a blank (the trellis's blank state between those characters).
"""

from __future__ import annotations

import numpy as np
from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    Brace,
    Circle,
    Dot,
    Line,
    Rectangle,
    VGroup,
    VMobject,
    Group,
)

from scene_data import Cand, ClipData, frame_states
from style import BLANK_C, CONTEXT_C, READING_COLOR, WINDOW_C, glyph, heatmap, is_mark, txt


class Trellis(Group):
    def __init__(self, d: ClipData, cand: Cand, cell_w: float, cell_h: float, context: int | None = None,
                 label_size: float | None = None, tick_every: int = 10, center=(0.0, 0.0)):
        super().__init__()
        self.d, self.cand = d, cand
        d0, d1 = d.display
        r0, r1 = cand.trellis_rows
        if context is not None:
            r0 = max(r0, cand.span_start - context)
            r1 = min(r1, cand.span_end + context)
        self.r0, self.r1, self.d0, self.d1 = r0, r1, d0, d1
        n_rows, n_cols = r1 - r0, d1 - d0
        self.cw, self.ch = cell_w, cell_h
        color = READING_COLOR[cand.reading]
        self.color = color

        lp = np.array(cand.trellis_logprob, dtype=float)
        tr0 = cand.trellis_rows[0]
        mat = np.exp(lp[r0 - tr0 : r1 - tr0])
        self.image = heatmap(mat, color, n_cols * cell_w, n_rows * cell_h)
        self.image.move_to([center[0], center[1], 0])  # built in place: the geometry helpers use fixed coordinates
        self.add(self.image)
        self.left_x = self.image.get_left()[0]
        self.top_y = self.image.get_top()[1]
        self.bottom_y = self.image.get_bottom()[1]

        frame_box = Rectangle(width=n_cols * cell_w, height=n_rows * cell_h, stroke_width=1,
                              stroke_color=CONTEXT_C, stroke_opacity=0.5).move_to(self.image)
        self.add(frame_box)

        # Row labels: span characters in the reading's colour, context in grey.
        size = label_size or max(9.0, min(24.0, cell_h * 105))
        labels = VGroup()
        for k in range(r0, r1):
            in_span = cand.span_start <= k < cand.span_end
            ch = cand.chars[k]
            carrier = is_mark(ch)
            lab = txt(glyph(ch), size=size, color=color if in_span else CONTEXT_C)
            if carrier and len(lab) == 2:
                lab[0].set_opacity(0.3)  # the dim อ only carries the mark
            base = lab[0] if len(lab) else lab
            lab.shift([self.left_x - 0.12 - lab.get_right()[0], self.row_y(k) - base.get_center()[1], 0])
            labels.add(lab)
        self.labels = labels
        self.add(labels)
        span_rows = VGroup(*[labels[k - r0] for k in range(max(r0, cand.span_start), min(r1, cand.span_end))])
        self.span_brace = Brace(span_rows, LEFT, buff=0.05, color=color)
        self.span_brace_label = txt("span", size=14, color=color).next_to(self.span_brace, LEFT, buff=0.05)
        self.add(self.span_brace, self.span_brace_label)

        # Frame ticks.
        ticks = VGroup()
        first = (d0 + tick_every - 1) // tick_every * tick_every
        for t in range(first, d1, tick_every):
            x = self.col_x(t)
            ticks.add(Line([x, self.bottom_y, 0], [x, self.bottom_y - 0.06, 0], stroke_width=1, color=CONTEXT_C))
            ticks.add(txt(str(t), size=11, color=CONTEXT_C, mono=True).move_to([x, self.bottom_y - 0.15, 0]))
        self.ticks = ticks
        self.add(ticks)

        # The path.
        states = frame_states(cand, range(d0, d1))
        pts, dots = [], VGroup()
        r = min(cell_w, cell_h) * 0.34
        for t, (kind, k) in zip(range(d0, d1), states):
            x = self.col_x(t)
            if kind == "char":
                y = self.row_y(k)
                clipped = not (r0 <= k < r1)
                dot = Dot([x, y, 0], radius=r, color=color, fill_opacity=0.35 if clipped else 1.0)
            else:
                y = self.boundary_y(k)
                dot = Circle(radius=r * 0.8, stroke_width=1.2, stroke_color=BLANK_C).move_to([x, y, 0])
            pts.append([x, y, 0])
            dots.add(dot)
        line = VMobject(stroke_width=1.6, stroke_color=color, stroke_opacity=0.8)
        line.set_points_as_corners(pts)
        self.path_line, self.path_dots = line, dots

    # geometry -------------------------------------------------------------
    def col_x(self, t: float) -> float:
        return self.left_x + (t - self.d0 + 0.5) * self.cw

    def col_edge_x(self, t: float) -> float:
        return self.left_x + (t - self.d0) * self.cw

    def row_y(self, k: int) -> float:
        k = min(max(k, self.r0 - 0.5), self.r1 - 0.5)
        return self.top_y - (k - self.r0 + 0.5) * self.ch

    def boundary_y(self, k_next: int) -> float:
        k = min(max(k_next, self.r0), self.r1)
        return self.top_y - (k - self.r0) * self.ch

    def window_box(self, window, color=WINDOW_C, top=None, bottom=None) -> Rectangle:
        x0, x1 = self.col_edge_x(window[0]), self.col_edge_x(window[1])
        top = self.top_y if top is None else top
        bottom = self.bottom_y if bottom is None else bottom
        return Rectangle(width=x1 - x0, height=top - bottom, stroke_color=color, stroke_width=2.5,
                         fill_color=color, fill_opacity=0.08).move_to([(x0 + x1) / 2, (top + bottom) / 2, 0])


__all__ = ["Trellis", "DOWN", "UP", "RIGHT"]
