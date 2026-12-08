r"""Source-group keys for the group-level CI, 0004 decision 3, §3 and §5.2.

The key is derived here from fields the clip manifest already has (rule (a));
no data or manifest field is added.

- TVSpeech: the source video id, `clip_id.rsplit("_", 2)[0]`. Every real id
  matches `^(.+)_([0-9]+)_([0-9]+)$` (an 11-character YouTube id and two
  millisecond offsets in ASCII digits; Thai or other Unicode digits are off the
  pattern, lead decision N3). Video ids may hold `_` themselves, so the first
  `_` is not the cut.
  An id off the pattern raises ValueError (§5.2); it is never split anyway.
- FLEURS (any dataset name starting `fleurs`): `fleurs_sentence_id`. A clip
  without one (None or "") raises ValueError (§5.2).
- Any other dataset (the `tts_kanya` fixture) has no key and gets no group CI.

The strings `TVSPEECH_GROUPING` and `FLEURS_GROUPING` are what summary.json
records as `grouping_key`.
"""

from __future__ import annotations

import re
from typing import Iterable

__all__ = [
    "TVSPEECH_GROUPING",
    "FLEURS_GROUPING",
    "grouping_key",
    "tvspeech_video_id",
    "group_key",
    "group_keys",
]

TVSPEECH_GROUPING = 'clip_id.rsplit("_", 2)[0]'
FLEURS_GROUPING = "fleurs_sentence_id"

_TVSPEECH = "tvspeech"
# ASCII digits only in the offsets (lead decision on qa note N3): `\d` would also match
# Thai and any other Unicode decimal digit.
_TVSPEECH_ID = re.compile(r"^(.+)_([0-9]+)_([0-9]+)$")


def grouping_key(dataset: str) -> str | None:
    """The 0004 §3 rule for `dataset`, or None if 0004 gives it no key."""
    if dataset == _TVSPEECH:
        return TVSPEECH_GROUPING
    if dataset.startswith("fleurs"):
        return FLEURS_GROUPING
    return None


def tvspeech_video_id(clip_id: str) -> str:
    r"""`clip_id.rsplit("_", 2)[0]`; ValueError unless the id matches ^(.+)_([0-9]+)_([0-9]+)$."""
    if not isinstance(clip_id, str) or _TVSPEECH_ID.fullmatch(clip_id) is None:
        raise ValueError(
            f"TVSpeech clip id {clip_id!r} does not match <video id>_<ms>_<ms> (0004 §5.2); no group key"
        )
    return clip_id.rsplit("_", 2)[0]


def group_key(clip) -> str:
    """The source-group key of one clip (`data.clips.Clip`); uses only `clip_id` and `fleurs_sentence_id`."""
    rule = grouping_key(clip.dataset)
    if rule is None:
        raise ValueError(f"dataset {clip.dataset!r} has no grouping key (0004 §5.2); no group CI")
    if rule == TVSPEECH_GROUPING:
        return tvspeech_video_id(clip.clip_id)
    sid = clip.fleurs_sentence_id
    if sid is None or str(sid) == "":
        raise ValueError(f"FLEURS clip {clip.clip_id!r} has no fleurs_sentence_id (0004 §3, §5.2)")
    return str(sid)


def group_keys(clips: Iterable) -> dict[str, str]:
    """{clip_id: group key} for every clip."""
    return {c.clip_id: group_key(c) for c in clips}
