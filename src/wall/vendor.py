"""Télécharge MediaPipe (31 Mo) dans wall/vendor/mediapipe. Ensuite, le mur vit hors ligne."""

from __future__ import annotations

import hashlib
import io
import tarfile
import urllib.request
from pathlib import Path

TARGET = Path(__file__).resolve().parents[2] / "wall/vendor/mediapipe"
PACKAGE = ("https://registry.npmjs.org/@mediapipe/tasks-vision/-/tasks-vision-1.5.0.tgz",
           "a7c5ae711487d0d68b30d8d725d8fd468f89b3573a80d37d22879cab57db1350")
MODEL = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
         "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff")
FILES = ["LICENSE", "vision_bundle.mjs", "wasm/vision_wasm_internal.js", "wasm/vision_wasm_internal.wasm",
         "wasm/vision_wasm_module_internal.js", "wasm/vision_wasm_module_internal.wasm"]


def _download(url: str, expected: str) -> bytes:
    with urllib.request.urlopen(url, timeout=120) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != expected:
        raise SystemExit(f"Fichier inattendu (empreinte différente) : {url}")
    return data


def fetch() -> None:
    if (TARGET / "face_landmarker.task").exists() and all((TARGET / f).exists() for f in FILES):
        print("MediaPipe est déjà là.")
        return
    (TARGET / "wasm").mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(_download(*PACKAGE))) as archive:
        for name in FILES:
            (TARGET / name).write_bytes(archive.extractfile(f"package/{name}").read())
    (TARGET / "face_landmarker.task").write_bytes(_download(*MODEL))
    print(f"MediaPipe est prêt dans {TARGET}")
