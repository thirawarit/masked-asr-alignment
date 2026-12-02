"""Scene 2: the span mask over the common window W.

Real data: TVSpeech run 20261126-tvspeech-full-10b351a, clip
5c6hg2Vn43M_1431872_1435648 s0 (3.8 s, 'ในปีพันเก้าร้อยเก้าสิบเจ็ด เก้าสิบแปดเนี่ย';
silver label cardinal). The whole clip fits on screen, so both context sides
are visible.

Shows, for both candidates: the alignment target (left context | span | right
context), the forced path over all frames of the clip, each candidate's own
window, W as their union, the mask (context frames do not count), and the
per-frame best-path log-prob summed over W only. Every number shown is a
recorded value from scores.jsonl.

Render: uv run --frozen manim render -ql animations/span_mask.py SpanMaskWindow
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from manim import (  # noqa: E402
    DOWN,
    LEFT,
    ORIGIN,
    RIGHT,
    UP,
    Arrow,
    BraceBetweenPoints,
    Create,
    FadeIn,
    FadeOut,
    Line,
    LaggedStart,
    Rectangle,
    Scene,
    VGroup,
    Write,
    ManimColor,
)

from scene_data import frame_states, load_clip  # noqa: E402
from style import (  # noqa: E402
    BLANK_C,
    CONTEXT_C,
    READING_COLOR,
    WINDOW_C,
    fit_right,
    fit_width,
    footer,
    num,
    strip,
    title_block,
    txt,
)

CLIP_KEY = "cardinal_year"
X0, X1 = -5.6, 6.6  # frame axis
STRIP_H = 0.28
BAR_MAX_NATS = 8.0  # bars are clipped at this many nats
BAR_H = 0.75
BLANK_FRAME = ManimColor("#30343c")
CONTEXT_FRAME = ManimColor("#9aa0a6")


class SpanMaskWindow(Scene):
    def construct(self):
        d = load_clip(CLIP_KEY)
        T = d.n_frames
        fw = (X1 - X0) / T

        def fx(t: float) -> float:
            return X0 + t * fw

        title = title_block(
            "The span mask over the common window W",
            f"{d.dataset} {d.clip_id} {d.span_id} · {d.duration_s:.2f} s = {T} frames of {d.frame_seconds * 1000:g} ms · "
            f"silver label: {d.result.label}",
        )
        foot = footer([
            f"Real data: {d.dataset} run {d.run_id} (commit {d.run_git_commit[:7]}); paths recomputed with "
            "align.ctc.force_align and checked against scores.jsonl.",
            "Numbers are the recorded values (sum_logprob, n_frames, span_score).",
        ])
        self.play(FadeIn(title, shift=DOWN * 0.1), run_time=0.8)
        self.add(foot)

        # 1. Transcript and the two alignment targets.
        tr_lab = txt("transcript:", size=17, color=CONTEXT_C)
        tr = txt(d.transcript, size=22)
        tr_row = VGroup(tr_lab, tr).arrange(RIGHT, buff=0.2).move_to([0, 2.35, 0]).align_to(title, LEFT)
        fit_right(tr_row)
        self.play(FadeIn(tr_row), run_time=0.8)

        rows = {}
        for i, c in enumerate([d.digit, d.cardinal]):
            color = READING_COLOR[c.reading]
            lab = txt(f"{c.reading} target:", size=17, color=color)
            parts = VGroup(txt(c.left, size=22), txt(c.span_text, size=22, color=color), txt(c.right, size=22))
            parts.arrange(RIGHT, buff=0.06, aligned_edge=DOWN)
            row = VGroup(lab, parts).arrange(RIGHT, buff=0.2)
            row.move_to([0, 1.8 - i * 0.5, 0]).align_to(title, LEFT)
            fit_right(row)
            rows[c.reading] = (row, parts)
        note = txt("no spaces; same left and right context in both", size=14, color=CONTEXT_C)
        note.next_to(rows["cardinal"][0], RIGHT, buff=0.4)
        fit_right(note)
        self.play(*[FadeIn(r[0], shift=RIGHT * 0.2) for r in rows.values()], FadeIn(note), run_time=1.0)
        self.wait(0.5)

        # 2. The forced path of each candidate over every frame of the clip.
        strips, strip_labels, ys = {}, VGroup(), {}
        for i, c in enumerate([d.digit, d.cardinal]):
            color = READING_COLOR[c.reading]
            cols = []
            for kind, k in frame_states(c, range(T)):
                if kind == "blank":
                    cols.append(BLANK_FRAME)
                elif c.span_start <= k < c.span_end:
                    cols.append(color)
                else:
                    cols.append(CONTEXT_FRAME)
            y = 0.35 - i * 0.62
            ys[c.reading] = y
            s = strip(cols, X1 - X0, STRIP_H).move_to([(X0 + X1) / 2, y, 0])
            strips[c.reading] = s
            strip_labels.add(txt(c.reading, size=15, color=color).next_to(s, LEFT, buff=0.12))
        ticks = VGroup()
        for t in range(0, T + 1, 25):
            ticks.add(txt(str(t), size=11, color=CONTEXT_C, mono=True).move_to([fx(t), ys["cardinal"] - 0.3, 0]))
        key = VGroup(
            *[VGroup(Rectangle(width=0.2, height=0.12, fill_color=col, fill_opacity=1, stroke_width=0),
                     txt(s, size=12, color=CONTEXT_C)).arrange(RIGHT, buff=0.06)
              for col, s in ((CONTEXT_FRAME, "context character"), (READING_COLOR["digit"], "digit span character"),
                             (READING_COLOR["cardinal"], "cardinal span character"), (BLANK_FRAME, "blank"))]
        ).arrange(RIGHT, buff=0.3)
        fit_width(key, X1 - X0).move_to([(X0 + X1) / 2, ys["digit"] + 0.55, 0])
        self.play(LaggedStart(*[FadeIn(s) for s in strips.values()], lag_ratio=0.4), FadeIn(strip_labels),
                  FadeIn(ticks), FadeIn(key), run_time=1.4)

        # Where the context ends and starts again on the frame axis.
        arrows = VGroup()
        for c in (d.digit, d.cardinal):
            parts = rows[c.reading][1]
            last_left = c.char_ranges[c.span_start - 1] if c.span_start > 0 else (0, 0)
            first_right = c.char_ranges[c.span_end] if c.span_end < len(c.chars) else (T, T)
            if c.reading == "digit":
                arrows.add(Arrow(parts[0].get_bottom(), [fx(last_left[1]), ys["digit"] + STRIP_H / 2, 0],
                                 buff=0.05, stroke_width=2, color=CONTEXT_C, max_tip_length_to_length_ratio=0.08))
                arrows.add(Arrow(parts[2].get_bottom(), [fx(first_right[0]), ys["digit"] + STRIP_H / 2, 0],
                                 buff=0.05, stroke_width=2, color=CONTEXT_C, max_tip_length_to_length_ratio=0.08))
        self.play(FadeOut(key), Create(arrows), run_time=1.0)

        # 3. Each candidate's own window, then W = their union.
        own = VGroup()
        for c in (d.digit, d.cardinal):
            a, b = c.own_window
            y = ys[c.reading] + STRIP_H / 2 + 0.02
            br = BraceBetweenPoints([fx(a), y, 0], [fx(b), y, 0], UP, color=READING_COLOR[c.reading], buff=0.02)
            br.stretch_to_fit_height(0.1)
            lab = txt(f"own window [{a}, {b})", size=12, color=READING_COLOR[c.reading])
            lab.next_to(br, UP, buff=0.02).set_x(fx(b) - lab.width / 2 - 0.05)
            own.add(VGroup(br, lab))
        self.play(FadeOut(arrows), FadeIn(own[0]), run_time=0.8)
        self.play(FadeIn(own[1]), run_time=0.8)
        w0, w1 = d.window
        top = ys["digit"] + STRIP_H / 2 + 0.06
        bottom = ys["cardinal"] - STRIP_H / 2 - 0.06
        w_box = Rectangle(width=fx(w1) - fx(w0), height=top - bottom, stroke_color=WINDOW_C, stroke_width=3,
                          fill_opacity=0).move_to([(fx(w0) + fx(w1)) / 2, (top + bottom) / 2, 0])
        same = "the same" if d.digit.own_window == d.cardinal.own_window else "different"
        w_lab = txt(
            f"W = union of the own windows = frames [{w0}, {w1}): {w1 - w0} frames ({(w1 - w0) * d.frame_seconds:.2f} s) "
            f"for both readings (here the own windows are {same})",
            size=14, color=WINDOW_C,
        )
        fit_width(w_lab, X1 - X0 + 0.9).next_to(w_box, DOWN, buff=0.38)  # the room the clamp below allows
        w_lab.set_x(min(max(w_lab.get_x(), X0 + w_lab.width / 2 - 0.9), X1 - w_lab.width / 2))
        self.play(FadeOut(own), Create(w_box), FadeIn(w_lab), run_time=1.2)
        self.wait(0.6)

        # 4. The mask: context frames and context characters do not count.
        masks = VGroup()
        for a, b in ((0, w0), (w1, T)):
            if b > a:
                masks.add(Rectangle(width=fx(b) - fx(a), height=top - bottom, stroke_width=0, fill_color="#000000",
                                    fill_opacity=0.72).move_to([(fx(a) + fx(b)) / 2, (top + bottom) / 2, 0]))
        mask_labs = VGroup()
        if w0 > 0:
            mask_labs.add(txt("left context:\nmasked", size=12, color=CONTEXT_C).move_to([fx(w0 / 2), top + 0.25, 0]))
        if w1 < T:
            mask_labs.add(txt("right context: masked", size=12, color=CONTEXT_C).move_to([fx((w1 + T) / 2), top + 0.18, 0]))
        dim = [r[1][0].animate.set_opacity(0.3) for r in rows.values()] + \
              [r[1][2].animate.set_opacity(0.3) for r in rows.values()]
        self.play(FadeIn(masks), FadeIn(mask_labs), *dim, run_time=1.0)
        self.wait(0.6)

        # 5. Per-frame best-path log-prob; only the frames of W are summed.
        self.play(FadeOut(w_lab), run_time=0.3)
        bars, bar_base = VGroup(), {}
        base_y = {"digit": -1.35, "cardinal": -2.35}
        for c in (d.digit, d.cardinal):
            color = READING_COLOR[c.reading]
            y0 = base_y[c.reading]
            bar_base[c.reading] = Line([X0, y0, 0], [X1, y0, 0], stroke_width=1, color=CONTEXT_C)
            g = VGroup()
            for t in range(T):
                h = min(-c.path_logprob[t], BAR_MAX_NATS) / BAR_MAX_NATS * BAR_H
                inside = w0 <= t < w1
                g.add(Rectangle(width=fw * 0.85, height=max(h, 0.004), stroke_width=0, fill_color=color,
                                fill_opacity=0.95 if inside else 0.18).move_to([fx(t + 0.5), y0 - max(h, 0.004) / 2, 0]))
            bars.add(g)
        bar_title = txt(f"best-path log-prob per frame (bars point down; clipped at {BAR_MAX_NATS:.0f} nats)",
                        size=13, color=CONTEXT_C)
        fit_width(bar_title, X1 - X0, ORIGIN).move_to([(X0 + X1) / 2, base_y["digit"] + 0.22, 0])
        self.play(FadeIn(bar_title), *[Create(l) for l in bar_base.values()],
                  LaggedStart(*[FadeIn(g) for g in bars], lag_ratio=0.5), run_time=1.6)

        results = VGroup()
        for c in (d.digit, d.cardinal):
            r = c.recorded
            color = READING_COLOR[c.reading]
            line = VGroup(
                txt(f"{c.reading}: sum over W {num(r['sum_logprob'], 2)} / {r['n_frames']} frames", size=15,
                    color=color),
                txt(f"= {num(r['span_score'], 3)} per frame", size=17, color=color),
            ).arrange(DOWN, aligned_edge=RIGHT, buff=0.06)
            fit_width(line, (X1 - X0) / 2, RIGHT)
            line.move_to([X1 - line.width / 2, base_y[c.reading] - 0.42, 0])
            results.add(line)
        self.play(LaggedStart(*[Write(x) for x in results], lag_ratio=0.5), run_time=1.6)
        self.wait(2.5)
