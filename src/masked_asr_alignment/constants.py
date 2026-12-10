"""Spec numbers in one place (0000 decision 1; 0001 §2, §5-§9; 0002 changes 5-6).

Every module reads these values from here; function defaults use them directly
instead of private copies (catalog: "Function defaults must use these constants").
"""

from __future__ import annotations

# Model A, pinned at Gate 1 (0000 decision 1).
ENCODER_ID = "typhoon-ai/typhoon-whisper-medium"
ENCODER_REVISION = "945a87c38a2a6390e43dbca1d09c060fd4c00bc2"
HEAD_ID = "typhoon-ai/typhoon-whisper-medium-ctc"
HEAD_REVISION = "da0a5a6988bc2f5fad6435632efba487e79e986c"

# The CTC head: 80 symbols, <blank> at index 0, 50 frames per second (§5.1).
VOCAB_SIZE = 80
FRAME_SECONDS = 0.02

# One Whisper window; longer clips are dropped and listed (§2, decision 4).
MAX_CLIP_SECONDS = 30.0

# Tie thresholds. Fixed on TTS + TVSpeech before any FLEURS run and not changed
# afterwards (§6; 0002 change 5). These are the starting values.
EPS = 0.02  # nats per frame, CTC span score
EPS_DEC = 0.5  # nats per span, decoder summed span cross-entropy

# Digit-leak detector: flagged if the max digit posterior in W is above this (§7).
LEAK_THRESHOLD = 0.5

# Prior check on TVSpeech: stop if digit-spoken accuracy is more than this many
# points below cardinal-spoken accuracy (0002 change 6).
PRIOR_GAP_POINTS = 10.0

# Bootstrap over clips (§8).
N_BOOTSTRAP = 1000
CI_LEVEL = 0.95
BOOTSTRAP_SEED = 20261121

# --------------------------------------------------------------------------- #
# typhoon-asr-edge (0010): the project's model since 0010 decision 1.
# The model A values above stay for its old runs (0010 clarification 6b).
# --------------------------------------------------------------------------- #
EDGE_ID = "typhoon-ai/typhoon-asr-edge"
EDGE_REVISION = "da33d5b3ddb219e9151baf2b4429dfe50cfdc0f8"

# File hashes (0010 decision 3; clarification 5; docs/research/models-downloaded.md §1-§2).
# The .nemo and the inner checkpoint are provenance of the conversion; the project
# loads only the .safetensors and the config (and the tokenizer model).
EDGE_NEMO_SHA256 = "5a66e44bf6467c91ca01898cd166c7c57dc1482f5da66026fc87102fd78aa3b9"
EDGE_CKPT_SHA256 = "cc8e47f1993e78f4629790b281a0172792bafddac5bc187927d4f367aec69b8e"
EDGE_SAFETENSORS_SHA256 = "b1d44889d4f9f4830d802f1e9caddcd414e2c0dd0419cfd7a264cc26957b7a30"
EDGE_CONFIG_SHA256 = "37df1e8ab6319e7d1fb01b0d76edf2b3b59d432e39144df909761f61703058f1"
EDGE_TOKENIZER_SHA256 = "583a8eff9711bf6aef637d83ee617c5fcf8d56b25cb18f3a9b3f3ed45402f1f9"

# Front end (0010 decision 4; clarification 1). The YAML states the sample rate,
# 80 mels, the 25 ms window, the 10 ms hop and n_fft. The rest are NeMo's usual
# defaults, [ASSUMPTION], validated by the loader check (decision 6 (a)), not truth.
EDGE_SAMPLE_RATE = 16000
EDGE_N_MELS = 80
EDGE_WIN_LENGTH = 400  # 25 ms
EDGE_HOP_LENGTH = 160  # 10 ms
EDGE_N_FFT = 512
EDGE_PREEMPH = 0.97
EDGE_LOG_GUARD = 2.0**-24  # added before the log
EDGE_MAG_POWER = 2.0  # power spectrum
EDGE_NORM_EPS = 1e-5  # added to the per-feature std
EDGE_DITHER = 0.0  # no dither at inference
EDGE_STFT_CENTER = True
EDGE_STFT_PAD_MODE = "constant"  # [ASSUMPTION] NeMo's torch.stft call pads the centered frames with zeros

# Encoder and CTC head (0010 decisions 4, 7).
EDGE_N_LAYERS = 16
EDGE_D_MODEL = 256
EDGE_SUBSAMPLING = 8
EDGE_FRAME_SECONDS = 0.08  # 80 ms frames
EDGE_FRAMES_PER_SECOND = 12.5
EDGE_NUM_CLASSES = 2049  # 2,048 SentencePiece pieces + blank
EDGE_BLANK_ID = 2048  # the last output (clarification 3; confirmed by the decision 6 check)
EDGE_UNK_ID = 0
EDGE_DIGIT_PIECE_IDS = tuple(range(2033, 2043))  # the pieces "0" ... "9" (decision 10)

# Thresholds (0010 decision 11): None until fixed on TTS + TVSpeech by the 0004
# procedure, before any edge FLEURS run; then floats that never change.
EDGE_EPS: float | None = None  # nats per frame at 80 ms frames
EDGE_LEAK_THRESHOLD: float | None = None

# The edge TVSpeech run the user approved (0010 clarifications 6, 10): its run
# folder name, recorded in 0010's decision log. None until approved.
EDGE_TVSPEECH_APPROVED_RUN_ID: str | None = None
