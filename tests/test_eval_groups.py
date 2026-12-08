r"""Source-group keys for the group-level CI, 0004 decision 3 and §3 (owner: evaluation-analyst).

0004 §3 (Accepted):
- TVSpeech: source video id = `clip_id.rsplit("_", 2)[0]`. Video ids may hold
  `_` and `-` themselves, so splitting on the first `_` is wrong.
- FLEURS: `fleurs_sentence_id`, already in the manifest.
- Rule (a): the key is derived inside the eval code from fields the manifest
  already has. No data or manifest change.
- §5.2 (lead decisions): a TVSpeech id that does not match ^(.+)_(\d+)_(\d+)$
  raises; a FLEURS clip without a sentence id raises; a dataset without a key
  (the TTS fixtures) gets no group CI.
- Lead decision on qa note N3 (2026-11-26): the offsets are ASCII digits only
  (`re.ASCII` or `[0-9]`); Thai or other Unicode digits raise (GRP-12).

Proposed interface (docs/quality/catalog.md, "0004: group-level CI"; a proposal
for research-lead):
    masked_asr_alignment.eval.groups
        TVSPEECH_GROUPING = 'clip_id.rsplit("_", 2)[0]'
        FLEURS_GROUPING = "fleurs_sentence_id"
        grouping_key(dataset: str) -> str | None   # what summary.json records
        tvspeech_video_id(clip_id: str) -> str
        group_key(clip: Clip) -> str
        group_keys(clips: Iterable[Clip]) -> dict[str, str]   # clip_id -> key
"""

from __future__ import annotations

import collections
import dataclasses
import json
import re

import pytest

from _helpers import mod


def g():
    return mod("eval.groups")


def clip(clip_id, dataset="tvspeech", sentence_id=None, **kw):
    fields = dict(clip_id=clip_id, dataset=dataset, split="test", transcript="ราคา 250 บาท", duration_s=5.0,
                  sample_rate=16000, n_samples=80000, audio_path="raw/x", license="t", source_revision="r",
                  fleurs_sentence_id=sentence_id)
    fields.update(kw)
    return mod("data.clips").Clip(**fields)


# ---- TVSpeech: the source video id ---------------------------------------------------------
@pytest.mark.parametrize(
    ("clip_id", "video"),
    [
        ("_uoazRjhG_I_100_200", "_uoazRjhG_I"),      # leading and inner "_"
        ("3M_kJC8zJZg_0_5120", "3M_kJC8zJZg"),
        ("8XnJYCa-h_A_12000_19500", "8XnJYCa-h_A"),  # "-" and "_"
        ("ljiUBQvxF_g_7_8", "ljiUBQvxF_g"),          # "_" one before the end
        ("oA-wn9qgZgI_1000_2000", "oA-wn9qgZgI"),    # "-" only
        ("abcdefghijk_5_6", "abcdefghijk"),          # plain 11-character id
        ("abcdefghij__1_2", "abcdefghij_"),          # id ending in "_"
    ],
)
def test_tvspeech_video_id_is_rsplit_on_the_last_two_underscores(clip_id, video):
    # GRP-01 (0004 §3): clip_id.rsplit("_", 2)[0]; the two numbers are millisecond offsets
    assert g().tvspeech_video_id(clip_id) == video
    assert g().tvspeech_video_id(clip_id) == clip_id.rsplit("_", 2)[0]


# Lead decision on qa note N3 (2026-11-26, hardening round): the two offsets are ASCII
# digits only (`re.ASCII`, or `[0-9]`). Any other Unicode decimal digit (Nd) is off the
# pattern and raises, as any other malformed id does.
NON_ASCII_DIGIT_IDS = [
    pytest.param("vid_๑๒_๓", id="thai-both"),
    pytest.param("vid_12_๓", id="thai-end"),
    pytest.param("vid_๑๒_3", id="thai-start"),
    pytest.param("_uoazRjhG_I_๑๐๐_๒๐๐", id="thai-real-video-id"),
    pytest.param("vid_١٢_٣", id="arabic-indic"),
    pytest.param("vid_۱۲_۳", id="extended-arabic-indic"),
    pytest.param("vid_१२_३", id="devanagari"),
    pytest.param("vid_１２_３", id="fullwidth"),
    pytest.param("vid_𝟏𝟐_𝟑", id="math-bold"),
]


@pytest.mark.parametrize(
    "clip_id",
    ["t_card", "vid_12", "vid_12_x", "vid_x_12", "vid_-1_2", "vid_1_2_", "_1_2", "vid_1.5_2", "vid", "",
     *NON_ASCII_DIGIT_IDS],
)
def test_a_tvspeech_id_off_the_pattern_raises(clip_id):
    # GRP-12 (0004 §5.2; lead decision N3): an id that does not match ^(.+)_([0-9]+)_([0-9]+)$
    # raises ValueError, in tvspeech_video_id and in group_key; it is never split anyway.
    # The offsets are ASCII digits only: Thai and other Unicode digits raise too
    with pytest.raises(ValueError):
        g().tvspeech_video_id(clip_id)
    with pytest.raises(ValueError):
        g().group_key(clip(clip_id))


@pytest.mark.parametrize("clip_id", ["_uoazRjhG_I_100_200", "3M_kJC8zJZg_0_5120", "8XnJYCa-h_A_12000_19500"])
def test_splitting_on_the_first_underscore_would_be_wrong(clip_id):
    # GRP-02 (0004 §3): for a video id that holds "_", the first-"_" split gives another key
    assert g().tvspeech_video_id(clip_id) != clip_id.split("_", 1)[0]


def test_tvspeech_group_key_is_the_video_id():
    # GRP-03 (0004 §3): clips of one video share a key; other videos get other keys
    a = clip("_uoazRjhG_I_100_200")
    b = clip("_uoazRjhG_I_3000_9000")
    c = clip("8XnJYCa-h_A_100_200")
    assert g().group_key(a) == g().group_key(b) == "_uoazRjhG_I"
    assert g().group_key(c) == "8XnJYCa-h_A"
    assert g().group_keys([a, b, c]) == {
        "_uoazRjhG_I_100_200": "_uoazRjhG_I",
        "_uoazRjhG_I_3000_9000": "_uoazRjhG_I",
        "8XnJYCa-h_A_100_200": "8XnJYCa-h_A",
    }


# ---- FLEURS: the sentence id -----------------------------------------------------------------
def test_fleurs_group_key_is_the_sentence_id():
    # GRP-04 (0004 §3): the three recordings of one sentence share a key; the clip id is not used
    rows = [clip("test/1.wav", "fleurs_th_th", "1501"), clip("test/2.wav", "fleurs_th_th", "1501"),
            clip("dev/3_4_5.wav", "fleurs_th_th", "1501"), clip("test/9.wav", "fleurs_th_th", "1777")]
    assert [g().group_key(c) for c in rows] == ["1501", "1501", "1501", "1777"]
    assert g().group_keys(rows) == {"test/1.wav": "1501", "test/2.wav": "1501", "dev/3_4_5.wav": "1501",
                                    "test/9.wav": "1777"}


@pytest.mark.parametrize("missing", [None, ""])
def test_a_fleurs_clip_without_a_sentence_id_has_no_key(missing):
    # GRP-05 (0004 §3 rule (a), §5.2): the key comes from the manifest only, so a FLEURS
    # clip without fleurs_sentence_id raises; it is never grouped by its clip id
    with pytest.raises(ValueError):
        g().group_key(clip("test/1.wav", "fleurs_th_th", missing))


def test_grouping_key_names_the_rule_per_dataset():
    # GRP-06 (0004 §3; recorded in summary.json): one string per dataset. A dataset with
    # no key (the TTS fixture) has None and gets no group CI (0004 §5.2)
    assert g().TVSPEECH_GROUPING == 'clip_id.rsplit("_", 2)[0]'
    assert g().FLEURS_GROUPING == "fleurs_sentence_id"
    assert g().grouping_key("tvspeech") == g().TVSPEECH_GROUPING
    assert g().grouping_key("fleurs_th_th") == g().FLEURS_GROUPING
    assert g().grouping_key("tts_kanya") is None


def test_a_dataset_without_a_grouping_has_no_group_key():
    # GRP-07 (0004 §5.2): group_key refuses a clip of a dataset 0004 gives no key for
    with pytest.raises(ValueError):
        g().group_key(clip("room20_digit", "tts_kanya"))


# ---- rule (a): no manifest change -------------------------------------------------------------
CLIP_FIELDS = frozenset({
    "clip_id", "dataset", "split", "transcript", "duration_s", "sample_rate", "n_samples", "audio_path",
    "license", "source_revision", "audio_row", "source_name", "fleurs_sentence_id", "fleurs_transcription",
    "gender",
})


def test_the_clip_record_is_unchanged():
    # GRP-08 (0004 §3 rule (a)): no new manifest field; the key is derived, not stored
    assert {f.name for f in dataclasses.fields(mod("data.clips").Clip)} == CLIP_FIELDS


def test_keys_come_from_a_manifest_as_written_today(tmp_path):
    # GRP-09 (rule (a)): a manifest written with today's fields is read back and grouped;
    # only clip_id (TVSpeech) and fleurs_sentence_id (FLEURS) matter
    rows = [clip("_uoazRjhG_I_100_200", audio_row=3, source_name="thaipublica-cc/x.wav"),
            clip("_uoazRjhG_I_200_300", audio_row=4, transcript="อื่น", gender="male", split="train")]
    path = tmp_path / "tvspeech.jsonl"
    mod("data.manifest").write_manifest(path, rows)
    back = mod("data.manifest").read_manifest(path)
    assert g().group_keys(back) == {c.clip_id: "_uoazRjhG_I" for c in rows}
    f1 = clip("test/1.wav", "fleurs_th_th", "1501", gender="FEMALE", transcript="a")
    f2 = clip("test/2.wav", "fleurs_th_th", "1501", gender="MALE", transcript="b", split="dev")
    assert g().group_key(f1) == g().group_key(f2)


# ---- the real manifests (data) -----------------------------------------------------------------
def _manifest(data_path, name):
    p = data_path / "interim" / "manifests" / f"{name}.jsonl"
    if not p.is_file():
        pytest.skip(f"{p} not built")
    return mod("data.manifest").read_manifest(p)


@pytest.mark.data
def test_real_tvspeech_manifest_groups(data_path):
    # GRP-10 (0004 §3): 570 ids match ^(.+)_(\d+)_(\d+)$; each key is the 11-character
    # video id (group 1 of the pattern); 18 videos; 4 video ids hold "_" (23 clips), and
    # for exactly those 23 clips the first-"_" split gives a wrong key. (On this manifest
    # the wrong keys happen to give the same partition; the key values still differ.)
    clips = _manifest(data_path, "tvspeech")
    assert len(clips) == 570
    pat = re.compile(r"^(.+)_([0-9]+)_([0-9]+)$")  # ASCII offsets (lead decision N3)
    assert all(pat.match(c.clip_id) for c in clips)
    keys = g().group_keys(clips)
    assert set(keys) == {c.clip_id for c in clips}
    assert all(keys[c.clip_id] == pat.match(c.clip_id).group(1) and len(keys[c.clip_id]) == 11 for c in clips)
    sizes = collections.Counter(keys.values())
    assert len(sizes) == 18
    underscored = {v: n for v, n in sizes.items() if "_" in v}
    assert len(underscored) == 4 and sum(underscored.values()) == 23
    assert sum(keys[c.clip_id] != c.clip_id.split("_", 1)[0] for c in clips) == 23


@pytest.mark.data
def test_real_fleurs_manifest_groups(data_path):
    # GRP-11 (0004 §3): 495 groups in the 1,447 kept clips: 464 x 3, 24 x 2, 7 x 1;
    # no sentence id appears in both dev and test
    clips = _manifest(data_path, "fleurs_th_th")
    assert len(clips) == 1447
    keys = g().group_keys(clips)
    sizes = collections.Counter(keys.values())
    assert len(sizes) == 495
    assert collections.Counter(sizes.values()) == {3: 464, 2: 24, 1: 7}
    by_split = collections.defaultdict(set)
    for c in clips:
        by_split[c.split].add(keys[c.clip_id])
    assert not (by_split["dev"] & by_split["test"])
    assert all(keys[c.clip_id] == c.fleurs_sentence_id for c in clips)
    assert json.dumps(sorted(set(keys.values())))  # plain strings, JSON-safe
