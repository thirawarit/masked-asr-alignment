"""Data loading and clip manifests (owner: data-curator).

Public interface (docs/quality/catalog.md):
- `clips.drop_long_clips`
- `fleurs.safe_extract`, `fleurs.check_extraction`
- `tvspeech.load_tvspeech`
- `fixtures.load_tts_fixtures`, `fixtures.TtsFixture`, `fixtures.build_tts_manifest`
  (the 6 synthetic TTS clips under `<data root>/synthetic/tts_kanya/`; test
  data only, never evidence)

Everything else here is a helper for building the manifests under
`<data root>/interim/` (see `build.py`). The data root is found by
`paths.data_root`: an explicit argument, then `MASKED_ASR_DATA_DIR`, then the
first ancestor of this package that contains `data/raw` (the same search as
`tests/conftest.py`).

Number spans are not built here (thai-number-builder owns them), and raw
transcripts are never changed.
"""
