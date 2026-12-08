# Manim setup

**Status:** optional (`manim` 0.22.1), in the `animations` extra (`[project.optional-dependencies].animations`). Manim is a *nice to have* in `user_files/requirements.md`. A plain `uv sync` installs only the scoring pipeline and does not install Manim; it also removes Manim if it was installed.

## History

- **2026-11-20, deferred.** `pycairo` 1.29.2, which Manim depends on, has no prebuilt wheel for macOS arm64 and has to compile from source. That build finds the cairo headers through `pkg-config`, which was not installed. So Manim was left out of the first `uv` setup.
- **2026-11-20, installed.** The user installed `pkg-config` (Homebrew `pkgconf` 3.0.11). It finds cairo 1.18.4 and pango 1.56.4. After that, `uv add manim` built `pycairo` and installed Manim.
- **2026-12-08, made optional.** On a Linux server, building `manimpango` from source failed with "pangocairo >= 1.30.0 is required". Manim moved to the optional `animations` extra so the scoring pipeline installs without the system libraries.

## System requirements

Versions below are from the macOS (Homebrew) setup.

| Tool | Version | Needed for |
|---|---|---|
| `pkgconf` (`pkg-config`) | 3.0.11 | building `pycairo` from source |
| `cairo` | 1.18.4 | `pycairo` |
| `pango` | 1.56.4 | `manimpango` / `Text` (including Thai) |
| `ffmpeg` | 7.1.1 | rendering video |
| LaTeX (`/Library/TeX/texbin/latex`) | installed | `MathTex` / `Tex` |

## Install

A plain `uv sync --frozen` installs only the scoring pipeline. It does not install Manim, and removes it if it was installed. To get Manim:

1. Install the system libraries first. `pycairo` and `manimpango` build from source against them.

   Debian/Ubuntu:

   ```sh
   sudo apt install libpango1.0-dev libcairo2-dev pkg-config
   ```

   macOS:

   ```sh
   brew install pango cairo pkg-config
   ```

   Rendering video also uses `ffmpeg` (table above).

2. Then install the extra:

   ```sh
   uv sync --frozen --extra animations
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
