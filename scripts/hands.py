import sys, csv, argparse
from pathlib import Path

cache = Path.home() / ".cache/guitar-tab-visualizer"

import cv2 as c, numpy as np, mediapipe as mp

p = argparse.ArgumentParser()
p.add_argument("source")
p.add_argument("out", type=Path)
p.add_argument("--start", type=float, required=True)
p.add_argument("--seconds", type=float, required=True)
p.add_argument(
    "--points", required=True, help="nut6,nut1,fret12-6,fret12-1 x,y in raw frame"
)
a = p.parse_args()
a.out.mkdir(exist_ok=False, parents=True)
base = np.array(list(map(float, a.points.split(","))), np.float32).reshape(4, 2)
v = c.VideoCapture(a.source)
fps = v.get(5)
v.set(1, round(fps * a.start))
V = mp.tasks.vision
opts = V.HandLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(model_asset_path=str(cache / "hand.task")),
    running_mode=V.RunningMode.VIDEO,
    num_hands=1,
    min_hand_detection_confidence=0.3,
    min_hand_presence_confidence=0.3,
    min_tracking_confidence=0.35,
)


def project(q, H):
    return c.perspectiveTransform(np.array(q, np.float32).reshape(-1, 1, 2), H).reshape(
        -1, 2
    )


def F(i):
    return 2 * (1 - 2 ** (-i / 12))


board = np.float32([[0, 6], [0, 1], [1, 6], [1, 1]])
M = c.getPerspectiveTransform(board, base)
pts = project([[F(i), s] for i in range(7) for s in (1, 2, 5, 6)], M)
path = a.out / "fingers.csv"
with (
    V.HandLandmarker.create_from_options(opts) as hand,
    path.open("w", newline="") as file,
    (a.out / "positions.csv").open("w", newline="") as pos,
):
    w = csv.writer(file)
    w.writerow(["time", "finger", "x", "y", "fret_float", "string_float", "inliers"])
    pos.write("time,fret\n")
    total = seen = 0
    for k in range(round(a.seconds * fps)):
        ok, im = v.read()
        if not ok:
            break
        total += 1
        t = (v.get(1) - 1) / fps
        gray = c.cvtColor(im, c.COLOR_BGR2GRAY)
        if k == 0:
            ref = gray
        dst, status, err = c.calcOpticalFlowPyrLK(
            ref, gray, pts, None, winSize=(25, 25), maxLevel=4
        )
        keep = (status.ravel() > 0) & (err.ravel() < 28)
        affine, inliers = (
            c.estimateAffinePartial2D(pts[keep], dst[keep], ransacReprojThreshold=3)
            if keep.sum() >= 8
            else (None, None)
        )
        if affine is None or inliers.sum() < 8:
            w.writerow([t, "lost"])
            continue
        H = np.vstack((affine, [0, 0, 1])) @ M
        corners = project([[-0.03, 8], [1.35, 8], [-0.03, -12], [1.35, -12]], H)
        x, y = np.maximum(0, corners.min(0).astype(int))
        X, Y = corners.max(0).astype(int)
        patch = im[y:Y, x:X]
        h, b = patch.shape[:2]
        det = hand.detect_for_video(
            mp.Image(
                image_format=mp.ImageFormat.SRGB,
                data=c.cvtColor(patch, c.COLOR_BGR2RGB),
            ),
            round(t * 1000),
        )
        if not det.hand_landmarks:
            w.writerow([t, "hidden"])
            continue
        seen += 1
        tips = np.array([(f.x * b + x, f.y * h + y) for f in det.hand_landmarks[0]])[
            [4, 8, 12, 16, 20]
        ]
        loc = project(tips, np.linalg.inv(H))
        frets = []
        for finger, ((u, z), (r, s)) in enumerate(zip(tips, loc)):
            f = -12 * np.log2(max(0.01, 1 - r / 2))
            w.writerow(
                [
                    round(t, 4),
                    finger,
                    round(u, 1),
                    round(z, 1),
                    round(f, 2),
                    round(s, 2),
                    int(inliers.sum()),
                ]
            )
            if finger and 0.25 < s < 6.75 and 0 < f < 21:
                frets.append(f)
        if frets:
            pos.write("%.4f,%.2f\n" % (t, np.median(frets)))
        if seen == 1 or k % 30 == 0:
            for i in range(1, 7):
                c.line(
                    im, *project([[0, i], [1.27, i]], H).astype(int), (145, 210, 110), 1
                )
            for i in range(17):
                c.line(
                    im,
                    *project([[F(i), 1], [F(i), 6]], H).astype(int),
                    (80, 190, 245),
                    1,
                )
            for i, q in enumerate(tips.astype(int)):
                c.circle(im, q, 6, (80, 40, 255), -1)
                c.putText(im, "T1234"[i], q + [5, -7], 0, 0.6, (255, 255, 255), 2)
            c.imwrite(str(a.out / ("frame-%04d.jpg" % k)), im[y:Y, x:X])
print(total, seen)
