# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["kokoro-onnx==0.6.1", "pillow>=11,<13"]
# ///
"""Render a resolved storyboard with stock Bella narration and timed subtitles."""
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import urllib.request
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
import onnxruntime as ort
from kokoro_onnx import Kokoro
from PIL import Image, ImageDraw, ImageFont, ImageOps

SIZE = (1280, 720)
FPS = 24
RATE = 24000
INK = "#101c32"
PAPER = "#fff4d8"
MINT = "#9fe6be"
GOLD = "#ffcf57"
MUTED = "#a9bacc"
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/"
WEIGHTS = {
    "kokoro-v1.0.onnx": "beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}


def digest(path):
    hash_ = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hash_.update(chunk)
    return hash_.hexdigest()


def narrator():
    cache = Path(os.environ.get("KOKORO_MODEL_DIR", Path.home() / ".cache/code-unpacked/kokoro"))
    cache.mkdir(parents=True, exist_ok=True)
    for name, checksum in WEIGHTS.items():
        dest = cache / name
        if dest.exists() and digest(dest) == checksum:
            continue
        with tempfile.NamedTemporaryFile(dir=cache, delete=False) as handle:
            download = Path(handle.name)
        try:
            with urllib.request.urlopen(MODEL_URL + name, timeout=180) as src, download.open("wb") as out:
                shutil.copyfileobj(src, out)
            if digest(download) != checksum:
                raise ValueError(f"Checksum mismatch for {name}")
            download.replace(dest)
        finally:
            download.unlink(missing_ok=True)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    options.inter_op_num_threads = 1
    model, voices = WEIGHTS
    session = ort.InferenceSession(str(cache / model), sess_options=options, providers=["CPUExecutionProvider"])
    return Kokoro.from_session(session, str(cache / voices))


@lru_cache(maxsize=160)
def font(size, mono=False):
    candidates = (["DejaVuSansMono.ttf", "consola.ttf", "/System/Library/Fonts/Menlo.ttc"] if mono
                  else ["DejaVuSans-Bold.ttf", "arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"])
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def fit(draw, xy, text, width, size, color, mono=False, minimum=24):
    for point in range(size, minimum - 1, -1):
        face = font(point, mono)
        if draw.textlength(text, font=face) <= width:
            draw.text(xy, text, font=face, fill=color, anchor="lt")
            return
    raise ValueError(f"Shorten on-screen text: {text}")


def card(shot, cue, assets):
    kind = shot["kind"]
    image = Image.new("RGB", SIZE, INK)
    draw = ImageDraw.Draw(image)
    title = shot["title"]
    if kind == "image":
        art = (assets / shot["image"]).resolve()
        if not art.is_relative_to(assets):
            raise ValueError("Artwork must be inside the storyboard directory")
        with Image.open(art) as source:
            panel = ImageOps.fit(source.convert("RGB"), (710, 448), centering=(0.5, 0.48))
        image.paste(panel, (511, 100))
        words = textwrap.wrap(title, width=13, break_long_words=False)
        if len(words) > 4:
            raise ValueError(f"Shorten image headline: {title}")
        for i, line in enumerate(words):
            fit(draw, (60, 170 + i * 75), line, 435, 65, PAPER)
    elif kind == "punch":
        image.paste(GOLD, (0, 0, *SIZE))
        fit(draw, (62, 132), title, 1140, 78, INK)
        rule = shot["labels"][min(cue, len(shot["labels"]) - 1)]
        draw.line((66, 278, 1206, 278), fill=INK, width=5)
        fit(draw, (66, 338), rule, 1140, 78, INK)
    else:
        fit(draw, (64, 85), title, 1148, 62, PAPER)
        if kind == "code":
            lines = textwrap.dedent("\n".join(shot["code"])).splitlines()
            if not lines:
                raise ValueError("Code shot has no source")
            draw.rounded_rectangle((62, 192, 1218, 550), 18, fill="#192b44")
            fit(draw, (90, 218), shot["file"], 1090, 24, MUTED, True, 17)
            first = shot["lines"][0]
            for i, line in enumerate(lines):
                y = 287 + 47 * i
                selected = i == min(cue, len(lines) - 1)
                fit(draw, (92, y), str(first + i), 63, 24, MUTED, True)
                fit(draw, (164, y), line, 1018, 36, GOLD if selected else PAPER, True, 19)
        elif kind == "flow":
            labels = shot["labels"]
            width = (1148 - (len(labels) - 1) * 55) // len(labels)
            for i, label in enumerate(labels):
                x = 64 + i * (width + 55)
                active = i == min(cue, len(labels) - 1)
                draw.rounded_rectangle((x, 255, x + width, 460), 16, fill=MINT if active else "#263952")
                color = INK if active else PAPER
                fit(draw, (x + 20, 337), label, width - 40, 43, color)
                if i < len(labels) - 1:
                    tip = x + width + 42
                    draw.line((tip - 28, 358, tip, 358), fill=GOLD, width=5)
                    draw.polygon([(tip, 349), (tip + 9, 358), (tip, 367)], fill=GOLD)
        elif kind == "chart":
            bars = shot["bars"]
            scale = max(bar["value"] for bar in bars) or 1
            for i, bar in enumerate(bars):
                y = 222 + i * 90
                fit(draw, (65, y), bar["label"], 265, 33, PAPER)
                width = round(610 * bar["value"] / scale)
                draw.rectangle((360, y, 360 + width, y + 34), fill=MINT if i == cue else GOLD)
                fit(draw, (990, y), f'{bar["value"]} {shot["unit"]}', 220, 30, PAPER)
        else:
            raise ValueError(f"Unknown shot kind: {kind}")
    return image


def timestamp(samples):
    ms = round(samples * 1000 / RATE)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}.{ms % 1000:03}"


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def render(stage, assets):
    if not shutil.which("ffmpeg"):
        raise ValueError("Install FFmpeg with libx264 support and put ffmpeg on PATH")
    board = json.loads((stage / "board.json").read_text(encoding="utf-8"))
    cuts = []
    for shot in board["shots"]:
        kind = shot["kind"]
        if kind in ("punch", "flow") and not (1 <= len(shot["labels"]) <= 4 and
                all(isinstance(s, str) and s.strip() for s in shot["labels"])):
            raise ValueError("Use one to four short labels")
        if kind == "chart" and not (1 <= len(shot["bars"]) <= 4 and shot["unit"].strip() and
                all(math.isfinite(b["value"]) and b["value"] >= 0 for b in shot["bars"])):
            raise ValueError("Use one to four nonnegative finite bars and a unit")
        for i, cue in enumerate(shot["cues"]):
            if len(textwrap.wrap(cue, width=46)) > 2:
                raise ValueError(f"Split long subtitle into two spoken cues: {cue}")
            still = card(shot, i, assets)
            filename = stage / f"cut-{len(cuts):03}.png"
            still.save(filename)
            if not cuts:
                still.save(stage / "poster.jpg", quality=86)
            cuts.append((cue, filename, kind))

    voice = narrator()
    elapsed = 0
    captions = ["WEBVTT\n"]
    clips = []
    with wave.open(str(stage / "narration.wav"), "wb") as audio:
        audio.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        for cue, still, kind in cuts:
            samples, rate = voice.create(cue, voice="af_bella", speed=1.08, lang="en-us")
            if rate != RATE or not len(samples) or not np.isfinite(samples).all():
                raise ValueError("Bella returned invalid audio")
            frames = math.ceil((len(samples) + RATE * 0.08) / (RATE // FPS))
            padded = frames * (RATE // FPS)
            audio.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
            audio.writeframes(bytes(2 * (padded - len(samples))))
            caption = textwrap.fill(cue, width=46, break_long_words=False)
            captions.append(f"{timestamp(elapsed)} --> {timestamp(elapsed + len(samples))}\n{caption}\n")
            elapsed += padded
            clip = still.with_suffix(".mp4")
            # Push in on the comic. Hold exact source lines steady while Bella reads them.
            zoom = "1+0.045*on/" + str(frames) if kind == "image" else "1"
            motion = f"zoompan=z='{zoom}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=1280x720:fps={FPS}"
            ffmpeg("-i", still, "-vf", motion, "-frames:v", frames, "-an", "-c:v", "libx264",
                   "-threads", 2, "-preset", "veryfast", "-pix_fmt", "yuv420p", clip)
            clips.append(f"file '{clip.name}'")
    (stage / "clips.txt").write_text("\n".join(clips), encoding="utf-8")
    (stage / "captions.vtt").write_text("\n".join(captions), encoding="utf-8")
    ffmpeg("-f", "concat", "-safe", 1, "-i", stage / "clips.txt", "-i", stage / "narration.wav",
           "-i", stage / "captions.vtt", "-map", "0:v", "-map", "1:a", "-map", "2:s",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "96k", "-c:s", "mov_text",
           "-metadata:s:s:0", "language=eng", "-disposition:s:0", "default",
           "-metadata", "title=" + board["title"], "-metadata", "comment=" + board["revision"],
           "-movflags", "+faststart", stage / "walkthrough.mp4")


if __name__ == "__main__":
    render(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
