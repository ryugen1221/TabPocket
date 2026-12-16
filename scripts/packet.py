"""Export cropped, answer-free fretboard strips locally. Never calls external services."""

from pathlib import Path
import sys, argparse, json

import cv2 as cv, numpy as np

p = argparse.ArgumentParser()
p.add_argument("video")
p.add_argument("out", type=Path)
p.add_argument("--times", required=True)
p.add_argument("--crop", required=True, help="left,top,width,height")
a = p.parse_args()
a.out.mkdir(parents=True, exist_ok=False)
x, y, w, h = map(int, a.crop.split(","))
v = cv.VideoCapture(a.video)
assert v.isOpened() and x >= 0 and y >= 0 and w > 0 and h > 0
task = []
for i, t in enumerate(map(float, a.times.split(","))):
    frames = []
    for dt in [-0.1, 0, 0.1]:
        v.set(cv.CAP_PROP_POS_MSEC, max(0, t + dt) * 1000)
        ok, img = v.read()
        if not ok:
            raise ValueError(t)
        assert x + w <= img.shape[1] and y + h <= img.shape[0]
        frames.append(img[y : y + h, x : x + w])
    name = "view-%03d.jpg" % i
    assert cv.imwrite(str(a.out / name), np.vstack(frames))
    task.append(dict(image=name, time=t, low=None, high=None, confidence=None, note=""))
(a.out / "observations.json").write_text(json.dumps(task, indent=2))
(a.out / "instructions.txt").write_text(
    "逐张观察。每张从上到下为目标前 0.1 秒、目标时刻、后 0.1 秒。只依据琴枕与可见品丝判断中间帧的手型。请将 observations.json 中 low/high 填为观察到的最低和最高品，confidence 填 0 到 1 的主观把握，note 描述手指、弦位和遮挡。无法判断时填 0 至 24、把握 0 并注明原因。不要猜测调弦或参考谱。",
    encoding="utf8",
)
