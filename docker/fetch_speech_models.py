"""Fetch the pinned models: whisper, the two diarization ONNX files, the footage embedding model,
the two face models (YuNet and ArcFace, spec 2026-11-15, 10.12), and the cut-out models.

Run by the Docker build (large-v3-turbo) and by CI (tiny, for tests). Every file is pinned by
revision or URL and verified by SHA-256; a mismatch exits non-zero (operator, 2026-10-13:
models are baked, never downloaded at run time).
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

WHISPER = {
    "tiny": {
        "repo": "Systran/faster-whisper-tiny",
        "revision": "d90ca5fe260221311c53c58e660288d3deb8d356",
        "model_sha256": "dcb76c6586fc06cbdac6dd21f14cfd129cc4cdd9dce19bf4ffa62e59cbe6e6d1",
    },
    # faster-whisper maps large-v3-turbo to mobiuslabsgmbh/…, which now redirects here.
    "large-v3-turbo": {
        "repo": "dropbox-dash/faster-whisper-large-v3-turbo",
        "revision": "0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf",
        "model_sha256": "e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da",
    },
}
RELEASES = "https://github.com/k2-fsa/sherpa-onnx/releases/download"
DIARIZATION = {
    "segmentation.onnx": {
        "url": f"{RELEASES}/speaker-segmentation-models/sherpa-onnx-pyannote-segmentation-3-0.tar.bz2",
        "member": "sherpa-onnx-pyannote-segmentation-3-0/model.onnx",
        "sha256": "220ad67ca923bef2fa91f2390c786097bf305bceb5e261d4af67b38e938e1079",
    },
    "embedding.onnx": {
        "url": f"{RELEASES}/speaker-recongition-models/wespeaker_en_voxceleb_resnet34_LM.onnx",
        "member": None,
        # Re-uploaded by the sherpa-onnx maintainer on 2026-12-07; operator accepted the new file 2026-12-09.
        "sha256": "ce2c5db3fb2c438f1d58de35577c951bc27ea0d41ef74968de4a480a1a59e39b",
    },
}
# Stage 5b story gate (spec 2026-10-14, amendment 2): the official ONNX export in fp32; the
# quantized exports score differently per CPU instruction set (2026-10-16).
EMBEDDING = {
    "repo": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    "revision": "e8f8c211226b894fcb81acc59f3b34ba3efd5f42",
    "files": {
        "model.onnx": (
            "onnx/model.onnx",
            "10f7a088420252b26caf819236ca2c9d2987afd0fc06fec7553b542a5655a05a",
        ),
        "tokenizer.json": (
            "tokenizer.json",
            "2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8",
        ),
    },
}


# Spec 2026-11-15, 10.12: the story's subject by face. The operator waived licence concerns.
FACES = {
    "yunet.onnx": {
        "url": (
            "https://media.githubusercontent.com/media/opencv/opencv_zoo/"
            "f12e12798e8314f7c074a6656816c048dcc95b7a/models/"
            "face_detection_yunet/face_detection_yunet_2023mar.onnx"
        ),
        "sha256": "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
    },
    "arcface.onnx": {
        "repo": "immich-app/buffalo_l",
        "revision": "381829d83a41c0d0e03d0c5b9a4f6ddcaf5d6855",
        "file": "recognition/model.onnx",
        "sha256": "4c06341c33c2ca1f86781dab0e829f88ad5b64be9fba56e56bc9ebdefc619e43",
    },
}


# Spec 2026-12-31, person cut-outs: SAM 2.1 small, 176 MB, and D-FINE small (COCO), 42 MB, which
# finds people. Both Apache 2.0. Repository, revision, file and checksum.
_SAM = ("onnx-community/sam2.1-hiera-small-ONNX", "e0218acf80c8609ba2c7e53ef9666927653193fa")
_FINDER = ("onnx-community/dfine_s_obj2coco-ONNX", "f69c4ca98cba7ca58aa15b3d4600867808fecf1b")
CUTOUT = {
    "vision_encoder.onnx": (
        *_SAM,
        "onnx/vision_encoder.onnx",
        "aacf1f7137bb6fffcf6bf166abcfabe28f57a76059254f3fb611c4a64a208119",
    ),
    "vision_encoder.onnx_data": (
        *_SAM,
        "onnx/vision_encoder.onnx_data",
        "260fd1f0a34e72a3dc79a739e563b4facc0ba75504818b433a1f808e66637456",
    ),
    "prompt_encoder_mask_decoder.onnx": (
        *_SAM,
        "onnx/prompt_encoder_mask_decoder.onnx",
        "079c59b261f723ff5c6a125e69b0170a957b21c58738c28d2b0394ecd0587d7f",
    ),
    "prompt_encoder_mask_decoder.onnx_data": (
        *_SAM,
        "onnx/prompt_encoder_mask_decoder.onnx_data",
        "f9e59a584ab8ced21fa812c211bc01084204db1c9e92a5ef4fb3a49972b4e864",
    ),
    "people.onnx": (
        *_FINDER,
        "onnx/model.onnx",
        "b9e2e76610053aeeac3b2f1f685d8f9a1182a93a338f624b6c8cb7fb390cb532",
    ),
}


def verify(path: Path, expected: str) -> None:
    with path.open("rb") as handle:  # streamed: the turbo model is 1.6 GB
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    if digest != expected:
        sys.exit(f"checksum mismatch for {path.name}")


def fetch_whisper(size: str, out: Path) -> None:
    from huggingface_hub import snapshot_download

    pin = WHISPER[size]
    target = out / f"whisper-{size}"
    snapshot_download(pin["repo"], revision=pin["revision"], local_dir=target)
    verify(target / "model.bin", pin["model_sha256"])


def fetch_diarization(out: Path) -> None:
    target = out / "diarization"
    target.mkdir(parents=True, exist_ok=True)
    for name, asset in DIARIZATION.items():
        with tempfile.TemporaryDirectory() as scratch:
            download = Path(scratch) / "download"
            with urllib.request.urlopen(asset["url"], timeout=120) as response:  # noqa: S310
                download.write_bytes(response.read())
            if asset["member"] is not None:
                with tarfile.open(download) as archive:
                    member = archive.extractfile(asset["member"])
                    if member is None:
                        sys.exit(f"{asset['member']} missing from the archive")
                    (target / name).write_bytes(member.read())
            else:
                shutil.copyfile(download, target / name)
        verify(target / name, asset["sha256"])


def fetch_embedding(out: Path) -> None:
    from huggingface_hub import hf_hub_download

    target = out / "embedding"
    target.mkdir(parents=True, exist_ok=True)
    for name, (remote, digest) in EMBEDDING["files"].items():
        with tempfile.TemporaryDirectory() as scratch:
            path = hf_hub_download(
                EMBEDDING["repo"], remote, revision=EMBEDDING["revision"], local_dir=scratch
            )
            shutil.copyfile(path, target / name)
        verify(target / name, digest)


def fetch_faces(out: Path) -> None:
    from huggingface_hub import hf_hub_download

    target = out / "faces"
    target.mkdir(parents=True, exist_ok=True)
    for name, asset in FACES.items():
        with tempfile.TemporaryDirectory() as scratch:
            if "url" in asset:
                download = Path(scratch) / "download"
                with urllib.request.urlopen(asset["url"], timeout=120) as response:  # noqa: S310
                    download.write_bytes(response.read())
            else:
                download = Path(
                    hf_hub_download(
                        asset["repo"],
                        asset["file"],
                        revision=asset["revision"],
                        local_dir=scratch,
                    )
                )
            shutil.copyfile(download, target / name)
        verify(target / name, asset["sha256"])


def fetch_cutout(out: Path) -> None:
    from huggingface_hub import hf_hub_download

    target = out / "cutout"
    target.mkdir(parents=True, exist_ok=True)
    for name, (repo, revision, remote, digest) in CUTOUT.items():
        with tempfile.TemporaryDirectory() as scratch:
            path = hf_hub_download(repo, remote, revision=revision, local_dir=scratch)
            shutil.copyfile(path, target / name)
        verify(target / name, digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--whisper", choices=sorted(WHISPER), required=True)
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    fetch_whisper(arguments.whisper, arguments.out)
    fetch_diarization(arguments.out)
    fetch_embedding(arguments.out)
    fetch_faces(arguments.out)
    fetch_cutout(arguments.out)
