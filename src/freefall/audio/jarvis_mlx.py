"""Local acceleration for Jarvis on Apple silicon. Never fetch weights."""
from __future__ import annotations

import platform
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter

# Optional pinned Apple silicon model installed by the user.
SNAPSHOT = Path(__file__).resolve().parents[3] / ".runtime" / "whisper-mlx"
# Keep all MLX operations on the same thread, including background warmup.
_worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="jarvis-mlx")


def available() -> bool:
    if sys.platform != "darwin" or platform.machine() != "arm64":
        return False
    try:
        return ((SNAPSHOT / "config.json").stat().st_size == 268 and
                (SNAPSHOT / "weights.safetensors").stat().st_size == 1613977612)
    except OSError:
        return False


class Turbo:
    spec = "whisper:turbo"

    def __init__(self):
        start = perf_counter()
        _worker.submit(self._warm).result()
        print(f"Jarvis speech: MLX Turbo ready in {perf_counter() - start:.2f}s", file=sys.stderr, flush=True)

    def _warm(self):
        import mlx.core as mx
        import mlx_whisper
        import numpy as np
        from mlx_whisper.tokenizer import LANGUAGES

        if not mx.metal.is_available() or not available():
            raise RuntimeError("Apple GPU or local snapshot unavailable")
        self.np = np
        self.languages = LANGUAGES
        self.decode = mlx_whisper.transcribe
        # Exercise the encoder and decoder before the microphone opens.
        self.quick = None
        self._recognize(np.zeros(16000, dtype=np.float32), "en")
        from .jarvis_parakeet import load
        self.quick = load()
        if self.quick is not None:
            print("jarvis sky dive: Parakeet commands and Whisper fallback ready.", file=sys.stderr, flush=True)

    def _recognize(self, wave, hint):
        if self.quick is not None and hint in ("", "en") and 4800 <= len(wave) <= 160000:
            try:
                if text := self.quick.decode(wave):
                    return text
            except Exception as exc:
                self.quick = None
                print(f"jarvis sky dive: {type(exc).__name__} in Parakeet. Using Whisper.", file=sys.stderr)
        # Only an absolute, existing local model directory is passed to MLX.
        result = self.decode(wave, path_or_hf_repo=str(SNAPSHOT),
                             language=hint if hint in self.languages else None,
                             temperature=0.0, verbose=None, condition_on_previous_text=False)
        return result["text"].strip()

    def transcribe(self, pcm, rate, language_hint=""):
        np = self.np
        wave = np.frombuffer(pcm, dtype="<i2", count=len(pcm)//2).astype(np.float32) / 32768
        if len(wave) < rate // 10 or not np.any(wave):
            return ""
        if rate != 16000:
            at = np.arange(int(len(wave)*16000/rate))*rate/16000
            wave = np.interp(at, np.arange(len(wave)), wave).astype(np.float32)
        return _worker.submit(self._recognize, wave, language_hint).result()
