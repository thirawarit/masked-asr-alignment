"""Scene 3: the candidate comparison: mean per frame over W, Δ, the tie band ε, the winner.

Real data: TVSpeech run 20261126-tvspeech-full-10b351a. All scores are the
recorded values from scores.jsonl; Δ, ΔDEC and the winners come from
eval.metrics (delta, decoder_delta, span_winner, winner).

- CandidateComparison: two CTC-decided spans, one per reading:
  NpKmGZ0nZWg_1160672_1170560 s1 (digit-spoken, digit wins) and
  5c6hg2Vn43M_1431872_1435648 s0 (cardinal-spoken, cardinal wins).
- DigitLeakDecoder: fBBH87Lb8OI_25264_54880 s1, a `digit_leak` span: the head
  writes Arabic digits inside W, so the decoder decides (ΔDEC, ε_dec).

Render: uv run --frozen manim render -ql animations/comparison.py CandidateComparison DigitLeakDecoder
"""

from __future__ import annotations

import math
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
    Create,
    DashedLine,
    Dot,
    FadeIn,
    FadeOut,
    GrowArrow,
    Line,
    NumberLine,
    Rectangle,
    Scene,
    Text,
    Transform,
    Triangle,
    VGroup,
    Write,
    ValueTracker,
    always_redraw,
)

from scene_data import load_clip  # noqa: E402
from style import (  # noqa: E402
    BAD_C,
    CONTEXT_C,
    GOOD_C,
    READING_COLOR,
    WINDOW_C,
    fit_frame,
    fit_right,
    fit_width,
    fmt,
    footer,
    num,
    title_block,
    txt,
)

AXIS_LEN = 10.0


def _source_footer(d, extra: str | None = None, clips=None) -> VGroup:
    clips = clips or [d]
    ids = ", ".join(f"{c.clip_id} {c.span_id}" for c in clips)
    word = "clip" if len(clips) == 1 else "clips"
    lines = [f"Real data: {d.dataset} run {d.run_id} (commit {d.run_git_commit[:7]}); {word} {ids}.",
             f"Recorded scores from scores.jsonl ({d.source_note}); Δ, ΔDEC and winners from eval.metrics."]
    if extra:
        lines.append(extra)
    return footer(lines)


def _verdict(d) -> VGroup:
    if d.result.label is None:
        return txt("no label (FLEURS): which reading was spoken is unknown", size=17, color=CONTEXT_C)
    ok = d.winner == d.result.label
    return txt(f"silver label: {d.result.label}  {'agrees' if ok else 'disagrees'}", size=18,
               color=GOOD_C if ok else BAD_C)


def _axis(x_range, length: float, decimals: int, size: float) -> NumberLine:
    """A number line with Text tick labels (Pango), so no scene needs LaTeX.

    `label_constructor=Text` keeps any default labelling path off MathTex as well;
    the labels themselves are built here with the scene font and a true minus sign,
    one per tick, at the place NumberLine would put them.
    """
    ax = NumberLine(x_range=x_range, length=length, include_numbers=False, label_constructor=Text, font_size=size)
    labels = VGroup()
    for v in ax.get_tick_range():
        v = round(float(v), decimals) + 0.0  # no "-0.0"
        labels.add(txt(num(v, decimals), size=size * 0.9).next_to(ax.n2p(v), DOWN, buff=ax.line_to_number_buff))
    ax.numbers = labels
    ax.add(labels)
    return ax


def _tie_band(axis: NumberLine, eps: float, height: float = 0.5) -> Rectangle:
    """The band |x| < eps on `axis`: height/2 above the axis line, and below it only down to just above the
    tick labels. It sits behind the axis, so the 0 tick and its label stay visible (qa N11)."""
    x0, x1 = axis.n2p(-eps)[0], axis.n2p(eps)[0]
    y = axis.n2p(0)[1]
    top, bottom = y + height / 2, y - height / 2
    if len(axis.numbers):
        bottom = max(bottom, max(lab.get_top()[1] for lab in axis.numbers) + 0.05)
    band = Rectangle(width=max(x1 - x0, 0.02), height=top - bottom, stroke_width=0, fill_color=WINDOW_C,
                     fill_opacity=0.55).move_to([(x0 + x1) / 2, (top + bottom) / 2, 0])
    band.set_z_index(-1)
    return band


class CandidateComparison(Scene):
    KEYS = ("digit_year", "cardinal_year")

    def construct(self):
        clips = [load_clip(k) for k in self.KEYS]
        title = title_block("Comparing the readings: mean per frame over W, Δ and the tie band ε",
                            "CTC-decided spans (no digit leak): the span score decides")
        self.play(FadeIn(title, shift=DOWN * 0.1), run_time=0.8)
        foot = _source_footer(clips[0], clips=clips)
        self.add(foot)

        lo = math.floor(min(min(c.digit.recorded["span_score"], c.cardinal.recorded["span_score"])
                            for c in clips) * 5) / 5 - 0.2
        dmax = math.ceil(max(abs(c.delta) for c in clips) * 5) / 5 + 0.2
        score_ax = _axis([lo, 0, 0.2], AXIS_LEN, 1, 18).move_to([0, 0.95, 0])
        score_lab = fit_width(txt("span score = mean best-path log-prob per frame over W (nats; higher is better)",
                                  size=15, color=CONTEXT_C), AXIS_LEN, ORIGIN).next_to(score_ax, DOWN, buff=0.38)
        delta_ax = _axis([-dmax, dmax, 0.2], AXIS_LEN, 1, 18).move_to([0, -1.25, 0])
        delta_lab = txt("Δ = score(cardinal) − score(digit)", size=15, color=CONTEXT_C).next_to(delta_ax, DOWN,
                                                                                                 buff=0.38)
        eps = clips[0].eps
        band = _tie_band(delta_ax, eps)
        band_lab = txt(f"tie band |Δ| < ε = {eps}", size=14, color=WINDOW_C).next_to(band, UP, buff=0.32)
        sides = VGroup(
            txt("← digit wins", size=15, color=READING_COLOR["digit"]).next_to(delta_ax, DOWN, buff=0.38)
            .align_to(delta_ax, LEFT),
            txt("cardinal wins →", size=15, color=READING_COLOR["cardinal"]).next_to(delta_ax, DOWN, buff=0.38)
            .align_to(delta_ax, RIGHT),
        )
        self.play(Create(score_ax), FadeIn(score_lab), run_time=1.0)

        header = None
        shown = VGroup()
        for i, d in enumerate(clips):
            new_header = VGroup(
                txt(f"{d.dataset} {d.clip_id} {d.span_id}: digit '{d.digit.span_text}' vs cardinal "
                    f"'{d.cardinal.span_text}'", size=18),
                txt(f"deciding scorer: {d.result.scorer} (max digit posterior in W {d.digit_leak_p:.3f} ≤ "
                    f"{d.leak_threshold}) · W = {d.window[1] - d.window[0]} frames", size=15, color=CONTEXT_C),
            ).arrange(DOWN, aligned_edge=LEFT, buff=0.08).next_to(title, DOWN, buff=0.25, aligned_edge=LEFT)
            fit_right(new_header)
            if header is None:
                self.play(FadeIn(new_header), run_time=0.6)
            else:
                self.play(FadeOut(shown), Transform(header, new_header), run_time=0.8)
                shown = VGroup()
            header = header or new_header

            marks = VGroup()
            for c, buff in ((d.digit, 0.15), (d.cardinal, 0.5)):
                v = c.recorded["span_score"]
                color = READING_COLOR[c.reading]
                dot = Dot(score_ax.n2p(v), radius=0.1, color=color)
                lab = txt(f"{c.reading} {num(v)}", size=16, color=color).next_to(dot, UP, buff=buff)
                marks.add(VGroup(dot, lab))
            self.play(*[FadeIn(m, scale=0.6) for m in marks], run_time=0.8)
            gap = Arrow(score_ax.n2p(d.digit.recorded["span_score"]), score_ax.n2p(d.cardinal.recorded["span_score"]),
                        buff=0.1, stroke_width=3, color=WINDOW_C, max_tip_length_to_length_ratio=0.06)
            gap.shift(UP * 0.0)
            self.play(GrowArrow(gap), run_time=0.6)
            shown.add(marks, gap)

            if i == 0:
                self.play(Create(delta_ax), FadeIn(delta_lab), FadeIn(band), FadeIn(band_lab), FadeIn(sides),
                          run_time=1.0)
            tracker = ValueTracker(0.0)
            pointer = always_redraw(lambda: Triangle(fill_opacity=1, color=WINDOW_C).scale(0.12).rotate(math.pi)
                                    .move_to(delta_ax.n2p(tracker.get_value()) + UP * 0.22))
            self.add(pointer)
            self.play(tracker.animate.set_value(d.delta), run_time=1.2)
            pointer.clear_updaters()
            dlab = txt(f"Δ = {fmt(d.delta)}", size=18, color=WINDOW_C).next_to(pointer, UP, buff=0.08)
            win_color = READING_COLOR.get(d.ctc_winner, WINDOW_C)
            outcome = "tie" if d.ctc_winner == "tie" else f"{d.ctc_winner} wins"
            rel = "<" if abs(d.delta) < d.eps else "≥"  # tie iff |Δ| < ε (strict)
            result = VGroup(
                txt(f"|Δ| = {abs(d.delta):.3f} {rel} ε = {d.eps}  →  {outcome}", size=22, color=win_color),
                _verdict(d),
            ).arrange(DOWN, aligned_edge=LEFT, buff=0.1).move_to([0, -2.6, 0])
            fit_frame(result)
            self.play(FadeIn(dlab), Write(result[0]), run_time=1.0)
            self.play(FadeIn(result[1]), run_time=0.6)
            shown.add(pointer, dlab, result)
            self.wait(1.8)
        self.wait(1.0)


class DigitLeakDecoder(Scene):
    KEY = "leak_year"

    def construct(self):
        d = load_clip(self.KEY)
        title = title_block(
            "digit_leak: the head writes Arabic digits, so the decoder decides",
            f"{d.dataset} {d.clip_id} {d.span_id}: digit '{d.digit.span_text}' vs cardinal '{d.cardinal.span_text}'"
            f" · W = frames [{d.window[0]}, {d.window[1]})",
        )
        foot = _source_footer(
            d, "Decoder-alone silver accuracy is an upper bound, because training overlap with TVSpeech cannot be "
               "ruled out.")
        self.play(FadeIn(title, shift=DOWN * 0.1), run_time=0.8)
        self.add(foot)

        # 1. Max digit posterior per frame over W, from the unconstrained emissions.
        w0, w1 = d.window
        d0, _ = d.display
        post = d.digit_posterior
        x_left, x_right, y_base, h = -6.2, 0.4, -0.2, 2.0
        fw = (x_right - x_left) / (w1 - w0)
        axis = Line([x_left, y_base, 0], [x_right, y_base, 0], stroke_width=1.5, color=CONTEXT_C)
        bars = VGroup()
        for t in range(w0, w1):
            p = post[t]
            bars.add(Rectangle(width=fw * 0.85, height=max(p * h, 0.004), stroke_width=0, fill_color=BAD_C,
                               fill_opacity=0.9).move_to([x_left + (t - w0 + 0.5) * fw, y_base + max(p * h, 0.004) / 2,
                                                          0]))
        thr = DashedLine([x_left, y_base + d.leak_threshold * h, 0], [x_right, y_base + d.leak_threshold * h, 0],
                         color=WINDOW_C, stroke_width=2)
        thr_lab = txt(f"leak threshold {d.leak_threshold}", size=13, color=WINDOW_C).next_to(thr, UP, buff=0.05).align_to(thr, RIGHT)
        y_lab = txt("max P(digit symbol) per frame in W", size=14, color=CONTEXT_C)
        y_lab.next_to(axis, DOWN, buff=0.12).align_to(axis, LEFT)
        x_col = 1.4  # the right-hand column starts here; the left one keeps clear of it
        left_right = x_col - 0.5  # also clear of the ΔDEC axis's first tick label, which sits left of x_col
        greedy = VGroup()
        for t in range(w0, w1):
            s = d.greedy_symbols[t - d0]
            if s and s.isdigit():
                greedy.add(txt(s, size=20, color=BAD_C, mono=True)
                           .move_to([x_left + (t - w0 + 0.5) * fw, y_base + h + 0.25, 0]))
        greedy_lab = txt("the head's own greedy output in W:", size=14, color=CONTEXT_C)
        greedy_lab.next_to(greedy, UP, buff=0.12).align_to(axis, LEFT)
        fit_right(y_lab, left_right)
        fit_right(greedy_lab, left_right)
        self.play(Create(axis), FadeIn(y_lab), run_time=0.6)
        self.play(FadeIn(bars, lag_ratio=0.02), Create(thr), FadeIn(thr_lab), run_time=1.4)
        self.play(FadeIn(greedy_lab), FadeIn(greedy, lag_ratio=0.3), run_time=1.2)
        leak_txt = VGroup(
            txt(f"max in W = {d.digit_leak_p:.3f} > {d.leak_threshold}", size=18, color=BAD_C),
            txt("→ digit_leak: neither spelled-out reading can use this mass,", size=16),
            txt("so the CTC score is not trusted; the decoder decides (0002 change 1)", size=16),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.08).next_to(y_lab, DOWN, buff=0.25).align_to(axis, LEFT)
        fit_right(leak_txt, left_right)
        self.play(Write(leak_txt), run_time=1.4)
        self.wait(0.8)

        # 2. CTC (not used for this span) vs the decoder (deciding).
        ctc = VGroup(
            txt("CTC span score (not deciding here)", size=16, color=CONTEXT_C),
            txt(f"digit {num(d.digit.recorded['span_score'])} · cardinal {num(d.cardinal.recorded['span_score'])}",
                size=15, color=CONTEXT_C),
            txt(f"Δ = {fmt(d.delta)} → would pick {d.ctc_winner}", size=16, color=CONTEXT_C),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.08).move_to([x_col, 1.85, 0], aligned_edge=LEFT)
        fit_right(ctc)
        bpe = bool(d.result.bpe_cross)
        measure = "sentence CE (a token crosses the span edge)" if bpe else "summed span cross-entropy"
        key = "dec_sentence_ce" if bpe else "dec_span_ce"
        ce_d, ce_c = d.digit.recorded[key], d.cardinal.recorded[key]
        dec = VGroup(
            txt("Decoder, teacher-forced (deciding)", size=18),
            txt(f"{measure}, nats; lower is better", size=14, color=CONTEXT_C),
            txt(f"CE(digit) = {ce_d:.2f}", size=17, color=READING_COLOR["digit"]),
            txt(f"CE(cardinal) = {ce_c:.2f}", size=17, color=READING_COLOR["cardinal"]),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.08).move_to([x_col, 0.35, 0], aligned_edge=LEFT)
        fit_right(dec)
        self.play(FadeIn(ctc, shift=LEFT * 0.2), run_time=0.8)
        cross = Line(ctc[2].get_left(), ctc[2].get_right(), color=CONTEXT_C, stroke_width=2)
        self.play(Create(cross), run_time=0.4)
        self.play(FadeIn(dec, shift=LEFT * 0.2), run_time=0.8)

        # ΔDEC on its own axis with the decoder's tie band.
        dmax = max(5.0, math.ceil(abs(d.decoder_delta) / 5) * 5 + 5)
        ax = _axis([-dmax, dmax, 5], 5.2, 0, 16).move_to([x_col + 2.6, -1.3, 0])
        ax_lab = fit_width(txt("ΔDEC = CE(digit) − CE(cardinal)", size=14, color=CONTEXT_C), ax.width,
                           ORIGIN).next_to(ax, DOWN, buff=0.35)
        band = _tie_band(ax, d.eps_dec, height=0.4)
        band_lab = txt(f"ε_dec = {d.eps_dec}", size=13, color=WINDOW_C).next_to(band, UP, buff=0.28)
        self.play(Create(ax), FadeIn(ax_lab), FadeIn(band), FadeIn(band_lab), run_time=0.8)
        tracker = ValueTracker(0.0)
        pointer = always_redraw(lambda: Triangle(fill_opacity=1, color=WINDOW_C).scale(0.1).rotate(math.pi)
                                .move_to(ax.n2p(tracker.get_value()) + UP * 0.2))
        self.add(pointer)
        self.play(tracker.animate.set_value(d.decoder_delta), run_time=1.0)
        pointer.clear_updaters()
        outcome = "tie" if d.decoder_winner == "tie" else f"{d.decoder_winner} wins"
        rel = "<" if abs(d.decoder_delta) < d.eps_dec else "≥"  # tie iff |ΔDEC| < ε_dec
        res = VGroup(
            txt(f"ΔDEC = {fmt(d.decoder_delta, 2)}, |ΔDEC| {rel} ε_dec → {outcome}", size=19,
                color=READING_COLOR.get(d.decoder_winner, WINDOW_C)),
            _verdict(d),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.08).move_to([x_col, -2.55, 0], aligned_edge=LEFT)
        fit_right(res)
        self.play(Write(res[0]), run_time=1.0)
        self.play(FadeIn(res[1]), run_time=0.6)
        self.wait(2.5)
