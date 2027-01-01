"""Moving pictures: a short video clip in the place of a picture (owner, 18/11/2026: "dùng nhiều đoạn video có công
chúa trông rất đẹp" — the best moments of the source video, cut out by the owner).

A clip is kept in the repository as stories/media/<story>/<name>.mp4 and asked for like a picture of the repository,
with the search "file:stories/media/<story>/<name>.mp4". The find stage copies it as <k>-1.mp4 beside a still of its
middle (<k>-1.jpg, for the contact sheet and the review); the render plays it, frame by frame, in the picture box,
and the chosen move (push-in, pan, …) runs over the moving picture. Its sound is not used. The depth effect is never
used on a clip (it would wobble from frame to frame).

If the clip is shorter than the time its picture stays on screen, its last frame is held (a warning says so).
"""
import json
import math
from pathlib import Path
import subprocess

from PIL import Image

FPS = 30
OPEN = []   # every clip being read, closed at the end of a render
WARN = [True]   # off for the stills (their scenes last a made-up 10 seconds)


def probe(path):
    """(width, height, seconds) of a video file."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:format=duration", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout
    info = json.loads(out)
    stream = info["streams"][0]
    return int(stream["width"]), int(stream["height"]), float(info["format"]["duration"])


def probe_fps(path) -> float:
    """Return the clip's native source framerate (e.g. 23.976, 25.0, 29.97, 30.0, 60.0) to eliminate pulldown judder."""
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=avg_frame_rate,r_frame_rate", "-of", "json", str(path)],
            capture_output=True, text=True, check=True,
        ).stdout
        st = (json.loads(out).get("streams") or [{}])[0]
        for key in ("avg_frame_rate", "r_frame_rate"):
            raw = str(st.get(key) or "")
            if "/" in raw:
                num, den = raw.split("/", 1)
                if float(den) > 0:
                    val = float(num) / float(den)
                    if 10.0 <= val <= 120.0:
                        return val
            elif raw:
                val = float(raw)
                if 10.0 <= val <= 120.0:
                    return val
    except Exception:
        pass
    return float(FPS)


def still(path, seconds, out):
    """Save the frame of the clip at `seconds` as a picture."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0.0, seconds):.3f}", "-i", str(path),
                    "-frames:v", "1", "-q:v", "2", str(out)], check=True)


class Clip:
    """Reads native-rate frames of a clip and synthesizes smooth optical-flow intermediates for 60fps/slow-mo."""

    def __init__(self, path, start=0.0):
        self.path, self.start = str(path), float(start)
        _, _, self.seconds = probe(path)
        self.src_fps = probe_fps(path)
        # the size of a decoded frame (a phone video may be stored turned and shown upright)
        first = subprocess.run(["ffmpeg", "-v", "error", "-i", self.path, "-frames:v", "1", "-pix_fmt", "rgb24",
                                "-f", "image2pipe", "-vcodec", "ppm", "-"],
                               capture_output=True, check=True).stdout
        header = first.split(maxsplit=3)
        self.width, self.height = int(header[1]), int(header[2])
        self.process, self.number, self.frame, self.next_frame = None, -1, None, None
        self._tail_cache: dict[int, Image.Image] = {}
        self.warned = False

    def length(self):
        """The seconds of the clip that are played (from `start` to its end)."""
        return max(0.0, self.seconds - self.start)

    def close(self):
        if self.process:
            self.process.kill()
            self.process.wait()
            self.process = None

    def open(self, number):
        self.close()
        src_rate = max(12.0, min(60.0, float(self.src_fps)))
        self.process = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-ss", f"{number / src_rate:.4f}", "-i", self.path, "-an",
             "-vf", f"fps={src_rate:.4f}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            stdout=subprocess.PIPE)
        self.number = number - 1
        self.frame = None
        self.next_frame = None
        if self not in OPEN:
            OPEN.append(self)

    def _read_next_raw(self, size: int) -> Image.Image | None:
        if self.process is None or self.process.stdout is None:
            return None
        data = self.process.stdout.read(size)
        if len(data) < size:
            return None
        return Image.frombytes("RGB", (self.width, self.height), data)

    def at(self, seconds):
        """The frame `seconds` after the clip's `start`: native-rate decode + forward lookahead optical-flow
        interpolation for 60fps (zero 24->30/60fps pulldown stutter) and cosine-eased turnaround."""
        eff_sec = max(0.0, float(seconds))
        avail_len = self.length()
        if avail_len > 0.4 and eff_sec > avail_len:
            # Smooth cosine turnaround instead of abrupt linear V-corner boomerang
            over = eff_sec - avail_len
            span = min(1.1, avail_len * 0.48)
            if span > 0.05:
                back = span * 0.5 * (1.0 - math.cos(math.pi * over / span))
                eff_sec = max(0.0, avail_len - back)
        src_rate = max(12.0, min(60.0, float(self.src_fps)))
        exact_f = (self.start + eff_sec) * src_rate
        number = max(0, int(exact_f))
        frac = exact_f - number
        last = max(0, int(self.seconds * src_rate) - 1)
        number = min(number, last)
        if number in self._tail_cache and (frac <= 0.05 or number >= last or (number + 1) in self._tail_cache):
            base_im = self._tail_cache[number]
            nxt_im = self._tail_cache.get(min(last, number + 1))
            if nxt_im is not None and nxt_im is not base_im:
                if frac >= 0.95:
                    return nxt_im
                if 0.05 < frac < 0.95:
                    try:
                        from . import rife
                        if rife.available():
                            return rife.interpolate(base_im, nxt_im, frac)
                    except Exception:
                        pass
            return base_im
        size = self.width * self.height * 3
        tail_keep = max(48, int(math.ceil(src_rate * 1.25)) + 2)
        if self.process is None or number < self.number or number > self.number + 5 * src_rate:
            self.open(number)
        while self.number < number:
            if self.next_frame is not None:
                self.frame = self.next_frame
                self.next_frame = None
            else:
                nxt = self._read_next_raw(size)
                if nxt is None:
                    break
                self.frame = nxt
            self.number += 1
            if self.number >= max(0, last - tail_keep):
                self._tail_cache[self.number] = self.frame
                if len(self._tail_cache) > tail_keep + 16:
                    self._tail_cache.pop(next(iter(self._tail_cache)))
        if self.frame is None:
            self.open(0)
            self.frame = self._read_next_raw(size)
            self.number = 0
        if self.next_frame is None and self.number < last and frac > 0.05:
            peek = self._read_next_raw(size)
            if peek is not None:
                self.next_frame = peek
                if self.number + 1 >= max(0, last - tail_keep):
                    self._tail_cache[self.number + 1] = peek
                    if len(self._tail_cache) > tail_keep + 16:
                        self._tail_cache.pop(next(iter(self._tail_cache)))
        if self.next_frame is not None and self.frame is not None:
            if frac >= 0.95:
                return self.next_frame
            if 0.05 < frac < 0.95:
                try:
                    from . import rife
                    if rife.available():
                        return rife.interpolate(self.frame, self.next_frame, frac)
                except Exception:
                    pass
        return self.frame


def close_all():
    while OPEN:
        OPEN.pop().close()
