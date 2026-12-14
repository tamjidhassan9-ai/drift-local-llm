"""Download pinned inference assets once. The benchmark itself runs offline."""

import hashlib
import platform
import shutil
import tarfile
import tempfile
import zipfile
from pathlib import Path
from urllib.request import Request, urlopen

from engine import BUILD, CACHE, MODEL, MODEL_REV, MODEL_SHA, executable


PACKAGES = {
    ("Windows", "x64"): ("win-cpu-x64.zip", "5d91f747a77f5418ba825ec7f6b7a51c31fdbada720a51ad6ba3c3982525fbef"),
    ("Windows", "arm64"): ("win-cpu-arm64.zip", "ce9979d10ef19cda45ffcec16fe32ccb390ab25b3316ddf2ccf4246cbbd12c98"),
    ("Linux", "x64"): ("ubuntu-x64.tar.gz", "9dfd06783e12d2d03db426fa77497f380acea847b8b3ce1c24b9d6b11b401e9b"),
    ("Linux", "arm64"): ("ubuntu-arm64.tar.gz", "3e4742f96a224d3e28f5eddb9e35dbe69927e63f9abde50fd42231038c4e237d"),
    ("Darwin", "x64"): ("macos-x64.tar.gz", "bae9cd399cb4d676a85c736edbc7c0ef4e186a5be615efd0b8d17bdaaff04b86"),
    ("Darwin", "arm64"): ("macos-arm64.tar.gz", "2aabc6be47f7287c30c734c6af2118a765b8e1db17bde84af3a34c134561d84b"),
}


def checksum(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def download(url, path, digest):
    if path.is_file() and checksum(path) == digest:
        return
    print(f"Downloading {path.name}", flush=True)
    part = path.with_name(path.name + ".part")
    if part.exists() and checksum(part) == digest:
        part.replace(path)
        return
    offset = part.stat().st_size if part.exists() else 0
    headers = {"Range": f"bytes={offset}-"} if offset else {}
    with urlopen(Request(url, headers=headers), timeout=120) as response:
        mode = "ab" if response.status == 206 else "wb"
        with part.open(mode) as handle:
            shutil.copyfileobj(response, handle, length=256 * 1024)
    if checksum(part) != digest:
        part.unlink()
        raise ValueError(f"SHA-256 mismatch for {path.name}. Run prepare.py again.")
    part.replace(path)


def install_engine():
    machine = platform.machine().lower()
    arch = {"amd64": "x64", "x86_64": "x64", "aarch64": "arm64"}.get(machine, machine)
    key = platform.system(), arch
    if key not in PACKAGES:
        raise SystemExit(f"No pinned build for {key}")
    suffix, digest = PACKAGES[key]
    target = CACHE / f"llama-{BUILD}"
    stamp = target / "archive.sha256"
    if executable() and stamp.exists() and stamp.read_text().strip() == digest:
        return
    archive = CACHE / f"llama-{BUILD}-bin-{suffix}"
    download(f"https://github.com/ggml-org/llama.cpp/releases/download/{BUILD}/{archive.name}", archive, digest)
    with tempfile.TemporaryDirectory(dir=CACHE) as directory:
        extracted = Path(directory) / "runtime"
        if archive.suffix == ".zip":
            with zipfile.ZipFile(archive) as bundle:
                bundle.extractall(extracted)
        else:
            with tarfile.open(archive) as bundle:
                bundle.extractall(extracted, filter="data")
        (extracted / "archive.sha256").write_text(digest, encoding="ascii")
        if target.exists():
            shutil.rmtree(target)
        extracted.rename(target)
    archive.unlink()


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True)
    install_engine()
    model_url = f"https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/{MODEL_REV}/{MODEL}"
    download(model_url, CACHE / MODEL, MODEL_SHA)
    print(f"Ready for offline inference with {MODEL} and llama.cpp {BUILD}")
