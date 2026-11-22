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
