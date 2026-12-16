"""Copy the Basic Pitch detector from a supplied wheel; optionally fetch the pinned hand detector."""

import argparse, hashlib, urllib.request, zipfile
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--wheel", type=Path)
p.add_argument("--hands", action="store_true")
a = p.parse_args()
cache = Path.home() / ".cache/guitar-tab-visualizer"
cache.mkdir(parents=True, exist_ok=True)


def save(name, data, sha):
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError("Unexpected model hash")
    (cache / name).write_bytes(data)


if a.wheel:
    with zipfile.ZipFile(a.wheel) as f:
        save(
            "nmp.onnx",
            f.read("basic_pitch/saved_models/icassp_2022/nmp.onnx"),
            "2c3c1d144bfa61ad236e92e169c13535c880469a12a047d4e73451f2c059a0ec",
        )
if a.hands:
    with urllib.request.urlopen(
        "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
        timeout=60,
    ) as f:
        save(
            "hand.task",
            f.read(),
            "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1",
        )
