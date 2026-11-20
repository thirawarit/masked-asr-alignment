# Manim setup

**Status:** installed (`manim` 0.22.1). Manim is a *nice to have* in `user_files/requirements.md`.

## History

- **2026-11-20, deferred.** `pycairo` 1.29.2, which Manim depends on, has no prebuilt wheel for macOS arm64 and has to compile from source. That build finds the cairo headers through `pkg-config`, which was not installed. So Manim was left out of the first `uv` setup.
- **2026-11-20, installed.** The user installed `pkg-config` (Homebrew `pkgconf` 3.0.11). It finds cairo 1.18.4 and pango 1.56.4. After that, `uv add manim` built `pycairo` and installed Manim.

## System requirements (macOS, Homebrew)

| Tool | Version | Needed for |
|---|---|---|
| `pkgconf` (`pkg-config`) | 3.0.11 | building `pycairo` from source |
| `cairo` | 1.18.4 | `pycairo` |
| `pango` | 1.56.4 | `manimpango` / `Text` (including Thai) |
| `ffmpeg` | 7.1.1 | rendering video |
| LaTeX (`/Library/TeX/texbin/latex`) | installed | `MathTex` / `Tex` |

On a fresh machine, install these before running `uv sync`:

```sh
brew install pkg-config cairo pango ffmpeg
```

## Verified

- `uv pip check` reports all packages compatible.
- A `Text` scene with "ยี่สิบ vs สองศูนย์" rendered correctly through Pango, with tone marks and vowels placed properly.

Run a scene:

```sh
uv run manim render -ql path/to/scene.py SceneName
```

## Known noise

`pydub` 0.25.1 (a Manim dependency) prints `SyntaxWarning: invalid escape sequence` on Python 3.13. It is harmless and does not affect rendering.

## What Manim would be used for

Possible animations for this project:

- How the CTC forced-alignment path moves across frames, for "ยี่สิบ" vs "สองศูนย์".
- The loss mask: other Thai words dimmed, only the number span counted.
- Comparing the two candidates, with per-span loss normalized by frame count.
