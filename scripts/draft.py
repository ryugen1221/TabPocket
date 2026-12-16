"""Local fingerstyle first pass and self-contained review player."""

import argparse, base64, csv, json, sys, subprocess, html
from pathlib import Path

cache = Path.home() / ".cache/guitar-tab-visualizer"

import numpy as np
from scipy.io.wavfile import read, write
from scipy.signal import find_peaks
import guitarpro as gp, guitarpro.models as g, mido

p = argparse.ArgumentParser()
p.add_argument("media", type=Path)
p.add_argument("out", type=Path)
p.add_argument(
    "--tuning", default="40,45,50,55,59,64", help="MIDI, string 6 to 1 before capo"
)
p.add_argument("--capo", type=int, default=0)
p.add_argument("--fingers", type=Path)
p.add_argument("--csv", type=Path)
p.add_argument("--bpm", type=int, default=100)
p.add_argument("--meter", choices=["4/4", "6/8", "3/4", "12/8"], default="4/4")
p.add_argument("--start", type=float, default=0)
p.add_argument("--seconds", type=float)
p.add_argument("--focus", type=float, default=0)
p.add_argument("--memo", default="自动初稿 · 弦品、分声部和节拍待核")
p.add_argument("--positions", type=Path, help="time,fret manual or video anchors")
a = p.parse_args()
T = list(reversed(list(map(int, a.tuning.split(",")))))
assert len(T) == 6 and 0 <= a.capo <= 12 and 30 <= a.bpm <= 240
O = a.out
O.mkdir(parents=True, exist_ok=True)
if any(O.iterdir()):
    sys.exit("Use an empty output folder to preserve earlier versions.")


def ff(*args):
    return subprocess.run(
        ["ffmpeg", "-v", "error", "-nostdin", *args], check=True, stdout=subprocess.PIPE
    ).stdout


rate = 22050
raw = ff(
    "-ss",
    str(a.start),
    "-i",
    str(a.media.resolve()),
    *(["-t", str(a.seconds)] if a.seconds else []),
    "-vn",
    "-ac",
    "1",
    "-ar",
    str(rate),
    "-f",
    "s16le",
    "-",
)
x = np.frombuffer(raw, dtype="<i2").astype("f") / 32768
length = len(x) / rate
pos = np.loadtxt(a.positions, delimiter=",", skiprows=1, ndmin=2) if a.positions else []
# Internal rows: time, end, string, fret, sounding pitch, voice, velocity, technique
rows = []
if a.csv:
    for n in csv.DictReader(a.csv.open(encoding="utf-8-sig")):
        t = float(n["start"]) - a.start
        if 0 <= t < length:
            rows.append(
                [
                    t,
                    min(length, float(n["end"]) - a.start),
                    int(n["string"]),
                    int(n["fret"]),
                    int(n["midi"]),
                    int(n["voice"]),
                    int(n.get("velocity") or 80),
                    n.get("tech", ""),
                ]
            )
else:
    import onnxruntime as ort

    sess = ort.InferenceSession(str(cache / "nmp.onnx"))
    padded = np.pad(x, (3840, 43844))
    frames = []
    for i in range(0, len(x), 142 * 256):
        z = sess.run(
            ["StatefulPartitionedCall:2", "StatefulPartitionedCall:1"],
            {sess.get_inputs()[0].name: padded[i : i + 43844][None, :, None]},
        )
        frames.append(np.array(z)[:, 0, 15:-15])
    onset, held = np.concatenate(frames, axis=1)
    cand = []
    for pitch in range(min(T) + a.capo, min(109, max(T) + 22)):
        j = pitch - 21
        for i in find_peaks(onset[:, j], height=0.41, distance=9)[0]:
            t = i * 256 / rate
            if t >= length - 0.03 or held[i : i + 9, j].mean() < 0.31:
                continue
            q = i + 5
            while q < len(held) and held[q, j] > 0.29 and q < i + 260:
                q += 1
            cand.append(
                (round(t / 0.06), -onset[i, j], t, pitch, max(t + 0.12, q * 256 / rate))
            )
    prev = 4
    last = {}
    group = -1
    for k, neg, t, pitch, end in sorted(cand):
        if group != k:
            group = k
            used = set()
            frets = []
        if t - last.get(pitch, -5) < 0.31 and neg > -0.65:
            continue
        target = prev
        if len(pos):
            idx = np.argmin(abs(pos[:, 0] - t - a.start))
            if abs(pos[idx, 0] - t - a.start) < 1.6:
                target = pos[idx, 1]
        options = []
        for s, o in enumerate(T, 1):
            f = pitch - o - a.capo
            if s in used or not 0 <= f <= 21 - a.capo:
                continue
            if f and np.ptp(frets + [f]) > 4:
                continue
            cost = -1 if not f else abs(f - target) + abs(f - prev) * 0.3
            options.append((cost, s, f))
        if not options:
            continue
        _, s, f = min(options)
        used.add(s)
        last[pitch] = t
        if f:
            frets.append(f)
            prev = float(np.median(frets))
        rows.append(
            [
                t,
                min(length, end),
                s,
                f,
                pitch,
                2 if s >= 4 and pitch < 55 else 1,
                80,
                "",
            ]
        )
if not rows:
    sys.exit("No playable events. Check the selected range and tuning.")
rows.sort()
if not a.csv:

    def attack(n):
        t, u, s, f, pitch, *_ = n
        hz = 440 * 2 ** ((pitch - 69) / 12)

        def energy(start):
            i = round(start * rate)
            y = x[max(i, 0) : max(i + 3072, 0)]
            if len(y) < 128:
                return 0.0
            z = abs(np.fft.rfft(y * np.hanning(len(y)), 8192))
            return sum(z[round(hz * h * 8192 / rate)] ** 2 / h for h in range(1, 4))

        return 10 * np.log10(max(1, energy(t + 0.012) - energy(t - 0.15)))

    db = np.array(list(map(attack, rows)))
    for l in [1, 2]:
        ids = [i for i, n in enumerate(rows) if n[5] == l]
        if not ids:
            continue
        for i in ids:
            rows[i][6] = round(
                78 * 10 ** (np.clip(0.52 * (db[i] - np.median(db[ids])), -5, 4) / 20)
            )
limit = {}
for n in reversed(rows):
    t, u, s, f, pitch, l, v, h = n
    assert (
        1 <= s <= 6
        and 0 <= f <= 24
        and l in [1, 2]
        and 0 < v < 128
        and (h in ["NH", "AH"] or pitch == T[s - 1] + a.capo + f)
    ), n
    n[1] = min(u, limit.get(s, length))
    limit[s] = t
rows = [n for n in rows if n[1] - n[0] > 0.018]
with (O / "notes.csv").open("w", newline="") as file:
    w = csv.writer(file)
    w.writerow("start end string fret midi voice velocity tech".split())
    w.writerows(rows)
# Performance timeline stays separate from the grid.
y = np.zeros_like(x)
msgs = []
mid = mido.MidiFile(ticks_per_beat=500)
track = mido.MidiTrack()
mid.tracks.append(track)
for ch in range(6):
    track.append(mido.Message("program_change", channel=ch, program=25))
for t, u, s, f, pitch, l, v, h in rows:
    i, j = round(t * rate), round(u * rate)
    tt = np.arange(j - i) / rate
    hz = 440 * 2 ** ((pitch - 69) / 12)
    z = sum(
        np.sin(2 * np.pi * hz * b * tt)
        * np.sin(0.22 * np.pi * b)
        * np.exp(-tt * ((0.8 if h or l == 2 else 1.6) + b * 0.62))
        / b
        for b in range(1, min(4 if h else 12, int(rate * 0.48 / hz) + 1))
    )
    y[i:j] += z * v / 90 * np.minimum(1, tt * 450) * np.minimum(1, (tt[-1] - tt) * 45)
    for time, vel in [(t, v), (u, 0)]:
        msgs.append((round(time * 1000), vel, pitch, s - 1))
prev = 0
for tick, v, pitch, ch in sorted(msgs):
    track.append(
        mido.Message("note_on", channel=ch, note=pitch, velocity=v, time=tick - prev)
    )
    prev = tick
mid.save(O / "draft.mid")


def encode(data):
    gain = min(
        0.11 / max(float(np.sqrt(np.mean(data**2))), 1e-6),
        0.97 / max(float(abs(data).max()), 1e-6),
    )
    return np.int16(np.clip(data * gain, -1, 1) * 31000)


A, B = encode(x), encode(y)
write(O / "draft.wav", rate, B)
write(O / "left-original-right-draft.wav", rate, np.stack([A, B], 1))


def mp3(data):
    import tempfile

    with tempfile.TemporaryDirectory() as temp:
        dest = Path(temp) / "listen.mp3"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "s16le",
                "-ar",
                str(rate),
                "-ac",
                "1",
                "-i",
                "-",
                "-b:a",
                "96k",
                str(dest),
            ],
            input=data.tobytes(),
            check=True,
        )
        return base64.b64encode(dest.read_bytes()).decode()


song = g.Song(title="Fingerstyle draft", tempo=a.bpm)
tr = song.tracks[0]
tr.strings = [g.GuitarString(i, n) for i, n in enumerate(T, 1)]
tr.offset = a.capo
tr.channel.instrument = 25
num, den = map(int, a.meter.split("/"))
size = num * 16 // den
resolution = 16
for resolution in (16, 32, 64):
    keys = {(round(n[0] * a.bpm * resolution / 240), n[2]) for n in rows}
    if len(keys) == len(rows):
        break
size = num * resolution // den
grid = {}
unit = 240 / a.bpm / resolution
(O / "grid.txt").write_text(str(resolution))
for n in rows:
    k = round(n[0] / unit)
    grid.setdefault((k, n[5]), {})[n[2]] = n
for bar in range(max(k for k, l in grid) // size + 1):
    if bar:
        song.newMeasure()
    m = tr.measures[bar]
    m.header.timeSignature.numerator = num
    m.header.timeSignature.denominator.value = den
    if den == 8:
        m.header.timeSignature.beams = [3] * (num // 3) + [0] * (4 - num // 3)
    for l, voice in enumerate(m.voices, 1):
        base = bar * size
        stops = sorted(
            {base, base + size}
            | {k for k in range(base, base + size) if (k, l) in grid}
        )
        for first, last in zip(stops, stops[1:]):
            notes = list(grid.get((first, l), {}).values())
            k = first
            while k < last:
                span = max(
                    d for d in (1, 2, 4, 8, 16) if k + d <= last and (k - base) % d == 0
                )
                bt = g.Beat(
                    voice,
                    start=960 + k * (3840 // resolution),
                    duration=g.Duration(resolution // span),
                    status=g.BeatStatus.normal if notes else g.BeatStatus.rest,
                )
                for t, u, s, f, pitch, _, v, h in notes:
                    note = g.Note(
                        bt,
                        string=s,
                        value=f,
                        velocity=v,
                        type=g.NoteType.normal if k == first else g.NoteType.tie,
                    )
                    note.effect.letRing = u - t > unit
                    if h == "NH":
                        note.effect.harmonic = g.NaturalHarmonic()
                    if h == "AH":
                        note.effect.harmonic = g.ArtificialHarmonic(
                            g.PitchClass((pitch - 12) % 12), g.Octave.ottava
                        )
                    bt.notes.append(note)
                voice.beats.append(bt)
                k += span
gp.write(song, str(O / "draft.gp5"))
check = gp.parse(str(O / "draft.gp5")).tracks[0]
assert all(
    sum(b.duration.time for b in v.beats) == m.header.length
    for m in check.measures
    for v in m.voices
)
payload = dict(
    rows=rows,
    tuning=T,
    capo=a.capo,
    focus=a.focus,
    offset=a.start,
    memo=a.memo,
    title=a.media.stem,
    duration=length,
    A=mp3(A),
    B=mp3(B),
)
from audit import audit

payload.update(audit(x, y, rate, rows, T, a))
page = (
    Path(__file__)
    .with_name("review.html")
    .read_text(encoding="utf8")
    .replace(
        "/*DATA*/", json.dumps(payload, ensure_ascii=False).replace("<", r"\u003c")
    )
)
(O / "review.html").write_text(page, encoding="utf8")
print(
    O,
    len(rows),
    length,
    "seconds; GP grid merged",
    len(rows) - sum(len(v) for v in grid.values()),
)
