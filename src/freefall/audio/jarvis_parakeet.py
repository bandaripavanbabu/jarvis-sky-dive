"""Warm Parakeet as an accelerator for a narrow English command grammar.

Quantization and preprocessing adapted from OsmoDive Support/parakeet.py
(MIT, 2026 Shrey Vaughn). Never call the model hub. Keep the general-purpose
Whisper decoder warm on the same MLX worker for uncertain or open speech.
"""

import sys
from pathlib import Path

# Assets live outside the Python package so updating models never changes the signed app.
_BASE = Path(__file__).resolve().parents[3]
ASSETS = _BASE / ".runtime"


def eligible(text, confidence):
    if not confidence >= 0.98 or not text or len(text) > 300 or not text.isascii():
        return False
    from .. import jarvis_v2
    from .utterance import is_stop

    return is_stop(text) or jarvis_v2.route(text, facts=True) is not None


class QuickSpeech:
    def __init__(self):
        import json

        import mlx.core as mx
        import mlx.nn as nn
        import numpy as np
        from mlx.utils import tree_flatten, tree_unflatten

        directory = ASSETS / "speech-model"
        weights = directory / "model.safetensors"
        if weights.stat().st_size != 2471559904:
            raise ValueError("incomplete local speech model")
        library = str(ASSETS / "speech-lib")
        if library not in sys.path:
            sys.path.append(library)
        from parakeet_mlx.audio import get_logmel
        from parakeet_mlx.utils import from_config

        m = from_config(json.loads((directory / "config.json").read_text()))
        m.load_weights(str(weights))
        m.update(
            tree_unflatten(
                [(k, v.astype(mx.bfloat16)) for k, v in tree_flatten(m.parameters())]
            )
        )
        nn.quantize(
            m,
            group_size=64,
            bits=8,
            class_predicate=lambda _, layer: (
                isinstance(layer, nn.Linear) and layer.weight.shape[-1] % 64 == 0
            ),
        )
        mx.eval(m.parameters())
        mx.clear_cache()
        self.model = m
        self.features = get_logmel
        self.array = mx.array
        for size in (1, 2, 3, 5):
            self.decode(np.zeros(size * 16000, dtype=np.float32))

    def decode(self, wave):
        data = self.features(self.array(wave), self.model.preprocessor_config)
        result = self.model.generate(data)[0]
        text = result.text.strip()
        confidence = min((s.confidence for s in result.sentences), default=0)
        return text if eligible(text, confidence) else ""


def load():
    if (ASSETS / "whisper-only").exists() or not (
        ASSETS / "speech-model" / "model.safetensors"
    ).is_file():
        return None
    try:
        return QuickSpeech()
    except Exception as exc:
        print(
            f"jarvis sky dive: {type(exc).__name__} loading Parakeet. Whisper remains active.",
            file=sys.stderr,
        )
        return None
