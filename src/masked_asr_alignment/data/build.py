"""Build the FLEURS and TVSpeech clip manifests (0001 §2, §9). No network.

    uv run --frozen python -m masked_asr_alignment.data.build [--data-root DIR] [--dataset NAME]

Outputs under the data root:
- `interim/fleurs_th_th/{test,dev}/*.wav` (extracted once from the raw tarballs)
- `interim/manifests/{fleurs_th_th,tvspeech}.jsonl` and `.meta.json`
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
from pathlib import Path
from typing import Sequence

from masked_asr_alignment.data import fleurs, tvspeech
from masked_asr_alignment.data.clips import MAX_CLIP_SECONDS, TARGET_SAMPLE_RATE, Clip, drop_long_clips
from masked_asr_alignment.data.manifest import manifest_path, meta_path, write_manifest, write_meta
from masked_asr_alignment.data.paths import data_root, relative_to_root
from masked_asr_alignment.data.provenance import verify_file


def _summarize(
    root: Path, dataset: str, hub_id: str, revision: str, license_: str, clips: list[Clip], sources: dict
) -> dict:
    kept_ids, dropped_ids = drop_long_clips({c.clip_id: c.duration_s for c in clips}, MAX_CLIP_SECONDS)
    by_id = {c.clip_id: c for c in clips}
    kept = [by_id[i] for i in kept_ids]
    n_written = write_manifest(manifest_path(root, dataset), kept)
    per_split = collections.defaultdict(lambda: {"source": 0, "kept": 0, "dropped": 0})
    for c in clips:
        per_split[c.split]["source"] += 1
    for c in kept:
        per_split[c.split]["kept"] += 1
    for i in dropped_ids:
        per_split[by_id[i].split]["dropped"] += 1
    meta = {
        "dataset": dataset,
        "hub_id": hub_id,
        "source_revision": revision,
        "license": license_,
        "built_at_utc": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "manifest": relative_to_root(manifest_path(root, dataset), root),
        "manifest_records": "kept clips only",
        "transcripts": "raw source transcripts, unchanged; no number spans (thai-number-builder)",
        "audio_paths": "relative to the data root",
        "clip_rule": f"drop clips longer than {MAX_CLIP_SECONDS} s (0001 decision 4)",
        "target_sample_rate": TARGET_SAMPLE_RATE,
        "sample_rates": sorted({c.sample_rate for c in clips}),
        "n_clips_source": len(clips),
        "n_clips_kept": n_written,
        "n_clips_dropped": len(dropped_ids),
        "hours_kept": round(sum(c.duration_s for c in kept) / 3600, 4),
        "max_duration_kept_s": max((c.duration_s for c in kept), default=None),
        "per_split": dict(per_split),
        "dropped": [{"clip_id": i, "duration_s": by_id[i].duration_s} for i in dropped_ids],
        "sources": sources,
    }
    write_meta(meta_path(root, dataset), meta)
    return meta


def build_fleurs(root: Path) -> dict:
    sources = {}
    for split in fleurs.SPLITS:
        _, sources[split] = fleurs.extract_split(root, split)
    clips = fleurs.load_fleurs(root)
    return _summarize(root, fleurs.DATASET, fleurs.HUB_ID, fleurs.REVISION, fleurs.LICENSE, clips, sources)


def build_tvspeech(root: Path) -> dict:
    raw = Path(root) / "raw" / tvspeech.DATASET
    sources = {
        "parquet": verify_file(raw, tvspeech.PARQUET_REL, tvspeech.REVISION, lfs=True),
        "readme": verify_file(raw, "README.md", tvspeech.REVISION, lfs=False),
    }
    clips = tvspeech.load_tvspeech(raw / tvspeech.PARQUET_REL, root=root)
    return _summarize(
        root, tvspeech.DATASET, tvspeech.HUB_ID, tvspeech.REVISION, tvspeech.LICENSE, clips, sources
    )


BUILDERS = {fleurs.DATASET: build_fleurs, tvspeech.DATASET: build_tvspeech}


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-root", default=None, help="folder holding raw/ (default: search upwards)")
    ap.add_argument("--dataset", choices=[*BUILDERS, "all"], default="all")
    args = ap.parse_args(argv)
    root = data_root(args.data_root)
    names = list(BUILDERS) if args.dataset == "all" else [args.dataset]
    for name in names:
        meta = BUILDERS[name](root)
        print(
            f"{name}: {meta['n_clips_source']} source, {meta['n_clips_kept']} kept, "
            f"{meta['n_clips_dropped']} dropped -> {meta['manifest']}"
        )
        for d in meta["dropped"]:
            print(f"  dropped {d['clip_id']} ({d['duration_s']:.2f} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
