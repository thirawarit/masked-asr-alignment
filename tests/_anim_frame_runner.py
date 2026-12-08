"""Subprocess helper for tests/test_animation_frame.py (ANIM-01, ANIM-02). Not a test file.

Usage:
    python _anim_frame_runner.py <animations dir> <media dir> <out json> [<forced Thai font>]

Runs every method-animation scene as a Manim dry run (no frames, no video) and,
after every `Scene.play` and once at the end, records each visible `Text` /
`MarkupText` whose bounding box leaves the frame. It also records every string
passed to `Text` per scene, so two runs can be compared.

- The extracted animation JSON is read through MASKED_ASR_ANIM_DATA, the run's
  scores.jsonl (hash check only) through MASKED_ASR_DATA_DIR; both read-only.
- Manim writes only under <media dir> (the test's tmp_path).
- A forced font replaces `style.THAI_FONT` after import (and is also set as
  MASKED_ASR_ANIM_FONT), so the same check runs on trees that predate that
  variable.
- Outbound network connections are refused, as in conftest.py.
"""

from __future__ import annotations

import importlib
import json
import os
import socket
import sys
import traceback
from pathlib import Path

SCENES = [
    ("alignment_path", "AlignmentPathDigitYear"),
    ("alignment_path", "AlignmentPathCardinalYear"),
    ("span_mask", "SpanMaskWindow"),
    ("comparison", "CandidateComparison"),
    ("comparison", "DigitLeakDecoder"),
]
TOL = 1e-6  # scene units; rounding only


def _block_network() -> None:
    def refuse(*_a, **_k):
        raise RuntimeError("network access attempted in the animation frame check")

    real_connect = socket.socket.connect

    def guarded_connect(self, address, *a, **k):
        if self.family in (socket.AF_INET, socket.AF_INET6):
            refuse()
        return real_connect(self, address, *a, **k)

    socket.socket.connect = guarded_connect
    socket.create_connection = refuse


def main() -> int:
    anim, media, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3])
    forced = sys.argv[4] if len(sys.argv) > 4 else ""
    _block_network()
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    if forced:
        os.environ["MASKED_ASR_ANIM_FONT"] = forced
    sys.path.insert(0, str(anim))

    from manim import MarkupText, Scene, Text, config, tempconfig

    import style

    if forced:
        style.THAI_FONT = forced

    texts: list[str] = []
    overflow: list[dict] = []
    state = {"scene": "", "step": 0}

    orig_init = Text.__init__

    def init(self, text, *a, **kw):
        texts.append(text)
        orig_init(self, text, *a, **kw)

    Text.__init__ = init

    def check(scene, where: str) -> None:
        hw, hh = config.frame_width / 2, config.frame_height / 2
        seen = set()
        for m in scene.mobjects:
            for f in m.get_family():
                if id(f) in seen or not isinstance(f, (Text, MarkupText)):
                    continue
                seen.add(id(f))
                glyphs = [g for g in f.family_members_with_points()]
                if not glyphs or max(g.get_fill_opacity() for g in glyphs) <= 0:
                    continue
                left, right = f.get_left()[0], f.get_right()[0]
                bottom, top = f.get_bottom()[1], f.get_top()[1]
                if left < -hw - TOL or right > hw + TOL or bottom < -hh - TOL or top > hh + TOL:
                    overflow.append({
                        "scene": state["scene"], "where": where, "text": getattr(f, "text", "")[:70],
                        "box": f"x[{left:.3f}, {right:.3f}] y[{bottom:.3f}, {top:.3f}]",
                        "frame": f"±{hw:.3f} × ±{hh:.3f}",
                    })

    orig_play = Scene.play

    def play(self, *a, **kw):
        r = orig_play(self, *a, **kw)
        state["step"] += 1
        check(self, f"after play {state['step']}")
        return r

    Scene.play = play

    result = {"font": style.THAI_FONT, "scenes": {}, "overflow": overflow, "errors": {}}
    for mod_name, cls in SCENES:
        texts.clear()
        state.update(scene=cls, step=0)
        cfg = {"dry_run": True, "quality": "low_quality", "disable_caching": True, "verbosity": "ERROR",
               "progress_bar": "none", "media_dir": str(media)}
        try:
            mod = importlib.import_module(mod_name)
            with tempconfig(cfg):
                scene = getattr(mod, cls)()
                scene.render()
                check(scene, "at the end")
        except Exception:  # reported per scene; the test fails on it
            result["errors"][cls] = traceback.format_exc()
        result["scenes"][cls] = {"plays": state["step"], "texts": list(texts)}
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
