"""Frame check of the method animations (0005 §5 side task; Phase B of manim-animator/container-font).

ANIM-01  Every scene in animations/, run as a Manim dry run with the font style.py
         picks on this machine, keeps every visible Text inside the frame after
         each animation (`Scene.play`) and at the end.
ANIM-02  The same with the Thai font forced to Waree (the Docker image's font),
         DejaVu Serif (Pango's default in the image when no font is named) and
         Verdana (a wide sans on macOS). Each case skips when that font is not
         installed. The font is forced by replacing `style.THAI_FONT`, so the check
         also runs on trees that predate MASKED_ASR_ANIM_FONT.

Data test: it needs the extracted animation JSON (`media/animation_data/`, git-ignored,
found upwards from the repo or through MASKED_ASR_ANIM_DATA) and skips without it.
It is marked `data`, so it also skips without data/; with data/ present the scenes
verify the run's scores.jsonl hash. Each font configuration runs once, in a
subprocess (tests/_anim_frame_runner.py), with Manim writing only under tmp_path.
Nothing is read from or written to data/ except that read-only hash check.

Manim is the optional `animations` extra (pyproject.toml, since 2026-12-08). Without
it every item skips with that reason (user's decision, 2026-12-08: "Skip without
manim (Recommended)"); with it the items and assertions are unchanged. The check
uses find_spec, not an import, so collection never imports Manim.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import data_dir

REPO = Path(__file__).resolve().parents[1]
ANIMATIONS = REPO / "animations"
RUNNER = Path(__file__).resolve().parent / "_anim_frame_runner.py"
ANIM_DATA_ENV = "MASKED_ASR_ANIM_DATA"
FONT_ENV = "MASKED_ASR_ANIM_FONT"

SCENES = [
    "AlignmentPathDigitYear",
    "AlignmentPathCardinalYear",
    "SpanMaskWindow",
    "CandidateComparison",
    "DigitLeakDecoder",
]
STRESS_FONTS = ["Waree", "DejaVu Serif", "Verdana"]


def anim_data_dir() -> Path | None:
    env = os.environ.get(ANIM_DATA_ENV)
    if env:
        p = Path(env)
        return p if p.is_dir() and any(p.glob("*.json")) else None
    for base in (REPO, *REPO.parents):
        p = base / "media" / "animation_data"
        if p.is_dir() and any(p.glob("*.json")):
            return p
    return None


ANIM_DATA = anim_data_dir()
EXTRA_HINT = "optional 'animations' extra; install with `uv sync --frozen --extra animations`"

pytestmark = [
    pytest.mark.data,
    pytest.mark.skipif(importlib.util.find_spec("manim") is None,
                       reason=f"manim is not installed ({EXTRA_HINT})"),
    pytest.mark.skipif(not ANIMATIONS.is_dir(), reason="no animations/ in this tree"),
    pytest.mark.skipif(ANIM_DATA is None,
                       reason="media/animation_data not found (set MASKED_ASR_ANIM_DATA; see animations/README.md)"),
]


def _installed_fonts() -> set[str]:
    try:
        import manimpango
    except ImportError:  # manim requires manimpango; kept so the reason is never "font not installed"
        pytest.skip(f"manimpango is not installed, so installed fonts cannot be listed ({EXTRA_HINT})")
    return set(manimpango.list_fonts())


@pytest.fixture(scope="module")
def frame_runs(tmp_path_factory):
    """Runs the runner once per font configuration ("" = style.py's own choice); cached."""
    cache: dict[str, dict] = {}

    def run(font: str) -> dict:
        if font not in cache:
            work = tmp_path_factory.mktemp("anim_frame")
            env = dict(os.environ)
            env.pop(FONT_ENV, None)
            env[ANIM_DATA_ENV] = str(ANIM_DATA)
            env["HF_HUB_OFFLINE"] = "1"
            env["TRANSFORMERS_OFFLINE"] = "1"
            ddir = data_dir()
            if ddir is not None:
                env["MASKED_ASR_DATA_DIR"] = str(ddir)
            out = work / "result.json"
            cmd = [sys.executable, "-W", "ignore", str(RUNNER), str(ANIMATIONS), str(work / "media"), str(out)]
            if font:
                cmd.append(font)
            proc = subprocess.run(cmd, cwd=work, env=env, capture_output=True, text=True, timeout=900)
            assert proc.returncode == 0 and out.is_file(), (
                f"frame runner failed (font {font or 'default'!r}):\n{proc.stdout[-2000:]}\n{proc.stderr[-4000:]}"
            )
            cache[font] = json.loads(out.read_text(encoding="utf-8"))
        return cache[font]

    return run


def _assert_inside(result: dict, scene: str) -> None:
    assert scene not in result["errors"], f"{scene} failed in the dry run:\n{result['errors'][scene]}"
    info = result["scenes"][scene]
    assert info["plays"] > 0 and info["texts"], f"{scene}: no animation or no Text was checked"
    seen, lines = set(), []
    for o in result["overflow"]:
        if o["scene"] == scene and o["text"] not in seen:
            seen.add(o["text"])
            lines.append(f"  first {o['where']}: {o['text']!r} {o['box']} (frame {o['frame']})")
    assert not lines, (
        f"{scene}: {len(lines)} Text object(s) leave the frame with font {result['font'] or '(Pango default)'!r}:\n"
        + "\n".join(lines)
    )


@pytest.mark.parametrize("scene", SCENES)
def test_anim01_text_inside_frame_default_font(frame_runs, scene):
    _assert_inside(frame_runs(""), scene)


@pytest.mark.parametrize("font", STRESS_FONTS)
@pytest.mark.parametrize("scene", SCENES)
def test_anim02_text_inside_frame_forced_font(frame_runs, scene, font):
    if font not in _installed_fonts():
        pytest.skip(f"font {font!r} is not installed here")
    result = frame_runs(font)
    assert result["font"] == font, f"the runner did not force the font: {result['font']!r}"
    _assert_inside(result, scene)
