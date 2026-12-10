"""Spec numbers in one place (0001 §2, §5-§9; 0010).

Every module reads these values from here; function defaults use them directly
instead of private copies (catalog: "Function defaults must use these constants").
"""

from __future__ import annotations

# Clips longer than this are dropped when a manifest is built (edge's training range is 0.3-30 s).
MAX_CLIP_SECONDS = 30.0

# Prior check on TVSpeech: stop if digit-spoken accuracy is more than this many
# points below cardinal-spoken accuracy (0002 change 6).
PRIOR_GAP_POINTS = 10.0

# Bootstrap over clips (§8).
N_BOOTSTRAP = 1000
CI_LEVEL = 0.95
BOOTSTRAP_SEED = 20261121

# --------------------------------------------------------------------------- #
# typhoon-asr-edge, the project's only model. No revision or file hash is pinned:
# the loader uses whatever converted files are in models/typhoon-asr-edge/.
# --------------------------------------------------------------------------- #
EDGE_ID = "typhoon-ai/typhoon-asr-edge"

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

# Thresholds (0010 decision 11). None = not fixed yet: a run then uses a tie
# threshold of 0 (raw differences), skips the digit-leak flag and writes "unset".
EDGE_EPS: float | None = None  # nats per frame at 80 ms frames
EDGE_LEAK_THRESHOLD: float | None = None
