"""Opt-in MLX speech on Apple silicon. Run with the community venv only."""
import hashlib
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
LOCAL = ROOT / ".runtime"
WHISPER = "mlx-community/whisper-large-v3-turbo"
PARAKEET = "mlx-community/parakeet-tdt-0.6b-v2"
FILES = (
    (WHISPER, "a4aaeec0636e6fef84abdcbe3544cb2bf7e9f6fb", "whisper-mlx", {
        "config.json": (268, "b34fc29e4e11e0a25e812775dd67f4dd16fc2c8eb43d28ae25ff7d660ecb6379"),
        "weights.safetensors": (1613977612, "951ed3fc1203e6a62467abb2144a96ce7eafca8fa77e3704fdb8635ff3e7f8a6"),
    }),
    (PARAKEET, "8ae155301e23d820d82aa60d24817c900e69e487", "speech-model", {
        "config.json": (36176, "9bd323e60afe2615c983a5d9fc3a2c0470df2a03edf90c0f861bd59509d07264"),
        "model.safetensors": (2471559904, "b958c37a6baa6874a279108755c8f2818e27bf647d72d54800a234a421341dfe"),
    }),
)


def fetch(url, dest, size, checksum):
    if dest.is_file() and dest.stat().st_size == size:
        with dest.open("rb") as src:
            if hashlib.file_digest(src, "sha256").hexdigest() == checksum:
                return
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        partial = Path(temp) / "download"
        with urlopen(url, timeout=90) as source, partial.open("wb") as out:
            h = hashlib.sha256()
            while chunk := source.read(1024 * 1024):
                if out.tell() + len(chunk) > size:
                    raise ValueError("Unexpected model size")
                out.write(chunk)
                h.update(chunk)
        if partial.stat().st_size != size or h.hexdigest() != checksum:
            raise ValueError("Unexpected model content")
        partial.replace(dest)


def main():
    if (sys.platform != "darwin" or platform.machine() != "arm64"
            or Path(sys.prefix).resolve() != (LOCAL / "venv").resolve()):
        raise SystemExit("Use .runtime/venv/bin/python accelerate.py on Apple silicon.")
    if shutil.disk_usage(ROOT).free < 7_000_000_000:
        raise SystemExit("Free at least 7 GB for the optional download.")
    subprocess.run([sys.executable, "-m", "pip", "install", "-e", ".[voice,local-stt]",
                    "mlx==0.32.2", "mlx-metal==0.32.2", "mlx-whisper==0.4.3", "parakeet-mlx==0.7.0"],
                   check=True, cwd=ROOT)
    from freefall.audio import local_speech
    local_speech.install("whisper:turbo")
    for repo, revision, folder, files in FILES:
        for name, (size, digest) in files.items():
            print("Checking", repo, name, flush=True)
            fetch(f"https://huggingface.co/{repo}/resolve/{revision}/{name}", LOCAL / folder / name, size, digest)
    print("Restart Jarvis and choose Whisper Turbo.")


if __name__ == "__main__":
    main()
