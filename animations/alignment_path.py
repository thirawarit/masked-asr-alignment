"""Scene 1: the CTC forced-alignment path for both candidate readings of one span.

Real data: TVSpeech run 20261126-tvspeech-full-10b351a. The paths are recomputed
by extract_alignment.py with the project's align/ code and match the recorded
scores. Two scenes:

- AlignmentPathDigitYear: NpKmGZ0nZWg_1160672_1170560 s1, spoken digit by digit
  (ปีห้าสี่); both trellises stacked on the same frames.
- AlignmentPathCardinalYear: 5c6hg2Vn43M_1431872_1435648 s0, spoken as a
  cardinal (ปีพันเก้าร้อยเก้าสิบเจ็ด); one trellis after the other.

Render: uv run --frozen manim render -ql animations/alignment_path.py AlignmentPathDigitYear
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from manim import (  # noqa: E402
    DOWN,
    LEFT,
    RIGHT,
    UP,
    UR,
    Create,
    FadeIn,
    FadeOut,
    LaggedStart,
    Scene,
    VGroup,
    Write,
    Circle,
    Dot,
    linear,
)

from scene_data import load_clip  # noqa: E402
from style import (  # noqa: E402
    BLANK_C,
    CONTEXT_C,
    FRAME_MARGIN,
    READING_COLOR,
    WINDOW_C,
    config,
    fit_width,
    footer,
    frame_right,
    num,
    title_block,
    txt,
)
from trellis import Trellis  # noqa: E402

GRID_LEFT = -5.2  # left edge of the trellis area (labels sit to its left)
GRID_RIGHT = 3.4  # right edge; the stats column sits to the right
STATS_X = 3.65


def _source_footer(d) -> VGroup:
    return footer([
        f"Real data: {d.dataset} run {d.run_id} (commit {d.run_git_commit[:7]}), clip {d.clip_id} {d.span_id}.",
        "Paths recomputed with align.ctc.force_align (fp32) and checked against scores.jsonl; "
        "cell brightness = CTC posterior of the row's character.",
    ])


def _legend(color) -> VGroup:
    a = VGroup(Dot(radius=0.05, color=color), txt("character frame", size=13, color=CONTEXT_C)).arrange(RIGHT, buff=0.08)
    b = VGroup(Circle(radius=0.04, stroke_width=1.2, stroke_color=BLANK_C),
               txt("blank frame (between two rows)", size=13, color=CONTEXT_C)).arrange(RIGHT, buff=0.08)
    return VGroup(a, b).arrange(RIGHT, buff=0.3)


def _stats(d, cand) -> VGroup:
    r = cand.recorded
    color = READING_COLOR[cand.reading]
    rows = [
        txt(f"{cand.reading} reading", size=20, color=color),
        txt(cand.span_text, size=22, color=color),
        txt(f"span characters: {r['n_chars']}", size=15),
        txt(f"frames in W: {r['n_frames']}", size=15),
        txt(f"blank frames in W: {r['n_blank']}", size=15),
        txt(f"best-path log-prob over W: {num(r['sum_logprob'], 2)}", size=15),
        txt(f"mean per frame: {num(r['span_score'], 3)}", size=15, color=color),
    ]
    # The column runs from STATS_X to the frame edge, whatever the font's widths.
    return fit_width(VGroup(*rows).arrange(DOWN, aligned_edge=LEFT, buff=0.08), frame_right() - STATS_X)


class _AlignmentPathBase(Scene):
    CLIP_KEY = ""
    STACKED = True  # both trellises on one frame axis; otherwise one after the other
    CONTEXT = 2  # context characters shown on each side of the span

    def _n_rows(self, c) -> int:
        return (min(c.trellis_rows[1], c.span_end + self.CONTEXT)
                - max(c.trellis_rows[0], c.span_start - self.CONTEXT))

    def construct(self):
        d = load_clip(self.CLIP_KEY)
        label = "silver label" if d.dataset == "tvspeech" else "no label"
        title = title_block(
            "CTC forced alignment: both readings of one span",
            f"{d.dataset} {d.clip_id} {d.span_id} · {d.result.format} · {label}: {d.result.label} · "
            f"transcript span '{d.cardinal.recorded['span_text']}'",
        )
        foot = _source_footer(d)
        self.play(FadeIn(title, shift=DOWN * 0.1), run_time=0.8)
        self.add(foot)
        legend = _legend(READING_COLOR["digit"]).next_to(title, DOWN, buff=0.1, aligned_edge=LEFT)
        self.play(FadeIn(legend), run_time=0.5)

        d0, d1 = d.display
        n_cols = d1 - d0
        cw = (GRID_RIGHT - GRID_LEFT) / n_cols
        cands = [d.digit, d.cardinal]
        top, bottom = 2.05, -2.75
        cx = (GRID_LEFT + GRID_RIGHT) / 2
        if self.STACKED:
            gap = 0.42
            ch = min(0.26, (top - bottom - gap) / sum(self._n_rows(c) for c in cands))
            h0, h1 = (self._n_rows(c) * ch for c in cands)
            centers = [(cx, top - h0 / 2), (cx, top - h0 - gap - h1 / 2)]
        else:
            ch = min(0.26, (top - bottom) / max(self._n_rows(c) for c in cands))
            centers = [(cx, (top + bottom) / 2)] * 2
        panels = [Trellis(d, c, cw, ch, context=self.CONTEXT, center=centers[i]) for i, c in enumerate(cands)]

        w_lab = txt(f"W = frames [{d.window[0]}, {d.window[1]})", size=14, color=WINDOW_C)
        shown = []
        for i, (c, p) in enumerate(zip(cands, panels)):
            if not self.STACKED and i == 1:
                old = shown.pop()  # (panel, name, w_box, stats)
                self.play(*[FadeOut(m) for m in (old[0], old[0].path_line, old[0].path_dots, old[1], old[2], w_lab)],
                          old[3].animate.scale(0.85).move_to([STATS_X + old[3].width * 0.425, -1.5, 0]),
                          run_time=0.8)
            name = txt(f"{c.reading}: …{c.left[-self.CONTEXT:]} | {c.span_text} | {c.right[:self.CONTEXT]}…",
                       size=15, color=READING_COLOR[c.reading])
            fit_width(name, p.image.width)
            name.next_to(p.image, UP, buff=0.04, aligned_edge=LEFT)
            self.play(FadeIn(p), FadeIn(name), run_time=1.0)
            self.play(Create(p.path_line), LaggedStart(*[FadeIn(x, scale=0.5) for x in p.path_dots], lag_ratio=1.0),
                      run_time=max(2.5, min(6.0, n_cols * 0.06)), rate_func=linear)
            stats = _stats(d, c)
            if self.STACKED:
                stats.move_to(p.image).set_x(STATS_X + stats.width / 2)
                w_box = None
            else:
                stats.move_to([STATS_X + stats.width / 2, 0.9, 0])
                w_box = p.window_box(d.window)
                w_lab.next_to(w_box, UP, buff=0.04).align_to(w_box, RIGHT)
            anims = [FadeIn(stats, shift=LEFT * 0.2)]
            if w_box is not None:
                anims += [FadeIn(w_box), FadeIn(w_lab)]
            self.play(*anims, run_time=1.0)
            shown.append((p, name, w_box, stats))
            self.wait(0.6)

        if self.STACKED:
            # One window over both trellises: the same frames count for both readings.
            boxes = [p.window_box(d.window) for p in panels]
            w_lab.next_to(boxes[0], UP, buff=0.04).align_to(boxes[0], RIGHT)
            self.play(*[FadeIn(b) for b in boxes], FadeIn(w_lab), run_time=1.0)

        w0, w1 = d.window
        note = txt(
            f"Both readings are scored on the same {w1 - w0} frames of W ({(w1 - w0) * d.frame_seconds:.2f} s); "
            f"the cardinal path must fit {d.cardinal.recorded['n_chars']} span characters into them, "
            f"the digit path {d.digit.recorded['n_chars']}.",
            size=16,
        )
        fit_width(note, config.frame_width - 2 * FRAME_MARGIN)
        note.next_to(foot, UP, buff=0.1, aligned_edge=LEFT)
        self.play(Write(note), run_time=1.2)
        self.wait(2.0)


class AlignmentPathDigitYear(_AlignmentPathBase):
    """NpKmGZ0nZWg_1160672_1170560 s1: 'ปีห้าสี่' spoken digit by digit."""

    CLIP_KEY = "digit_year"
    STACKED = True


class AlignmentPathCardinalYear(_AlignmentPathBase):
    """5c6hg2Vn43M_1431872_1435648 s0: 'ปีพันเก้าร้อยเก้าสิบเจ็ด' spoken as a cardinal."""

    CLIP_KEY = "cardinal_year"
    STACKED = False
    CONTEXT = 2
