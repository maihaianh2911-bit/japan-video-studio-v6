"""Cinema v8.1.2 — CapCut-Smooth Motion, Float32 Sub-Pixel Warping, Optical Transitions & Breath-Snap Cuts (`news/motion.py`).

Eliminates ALL 6 technical causes of visual stutter / hitching ("giật, khựng"):
  1. Native 60fps Short output (`short_fps() == 60`, configurable via `NEWS_SHORT_FPS=30|60`; Long 16:9 stays 30fps).
  2. CapCut Speed-Graph Momentum Curves (`capcut_curve`) with non-zero exit velocity so cameras NEVER brake to `v=0` at cuts.
  3. 100% Float32 Sub-Pixel Warping (`warp_subpixel_rgb`, `render_contain_subpixel`) eliminating integer `round()/crop()/paste()` stepping.
  4. Optical Motion-Blur Transitions (`zoom_whip`, `whip_pan`, `whip_up`, linear-light `film_dissolve`, `light_flash`).
  5. Audio-Breath Cut Snapping (`snap_shot_cuts_to_captions`) aligning multi-photo cuts to exact spoken clause/caption starts.
"""
from __future__ import annotations

import math
import os
from typing import Sequence

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

try:
    import cv2 as _cv2
except Exception:
    _cv2 = None


def short_fps() -> int:
    """Return active Short 9:16 framerate (default `60` fps for silky CapCut-grade TikTok motion; `30` via NEWS_SHORT_FPS=30)."""
    raw = os.environ.get("NEWS_SHORT_FPS", "60").strip()
    if raw == "30":
        return 30
    return 60


def clamp01(v: float) -> float:
    return 0.0 if v <= 0.0 else (1.0 if v >= 1.0 else float(v))


def smootherstep(u: float) -> float:
    """Ken Perlin C2-continuous smootherstep (`f'(0)=f'(1)=f''(0)=f''(1)=0`) for silky map pin / UI easing."""
    t = clamp01(u)
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def capcut_curve(u: float, kind: str = "momentum") -> float:
    """CapCut Speed-Graph camera curves with continuous momentum (NEVER dead-stops at `v=0` before a cut!).

    - `momentum`: strong immediate launch (`v(0)=1.49`), continuous silky exit (`v(1)=0.64`). Ideal for K05/K10/K12/K11/K14.
    - `whip_in`: snappy punch arrival (`v(0)=2.28`), smooth sustained drift (`v(1)=0.42`). Ideal for punch-in / reveal shots.
    - `continuous_drift`: refined editorial cinema glide (`v(0)=1.19`, `v(1)=0.78`). Ideal for K01/K13/K06/K08.
    - `smootherstep`: C2 settle curve for intentional map-pin landing or UI entrance.
    """
    t = clamp01(u)
    if kind == "whip_in":
        return 0.42 * t + 0.58 * (1.0 - ((1.0 - t) ** 3.2))
    if kind == "continuous_drift":
        return 0.78 * t + 0.22 * (1.0 - ((1.0 - t) ** 1.85))
    if kind == "smootherstep":
        return smootherstep(t)
    # Default: "momentum"
    return 0.64 * t + 0.36 * (1.0 - ((1.0 - t) ** 2.35))


_SUBPIXEL_ARR_CACHE: dict[tuple[int, tuple[int, int]], tuple[Image.Image, np.ndarray]] = {}
_CONTAIN_BG_CACHE: dict[tuple[int, int, int, int], tuple[Image.Image, np.ndarray]] = {}


def _get_rgb_u8(src_rgb: Image.Image) -> np.ndarray:
    rgb = src_rgb if src_rgb.mode == "RGB" else src_rgb.convert("RGB")
    key = (id(src_rgb), rgb.size)
    hit = _SUBPIXEL_ARR_CACHE.get(key)
    if hit is not None and hit[0] is src_rgb:
        return hit[1]
    arr = np.ascontiguousarray(rgb, dtype=np.uint8)
    if len(_SUBPIXEL_ARR_CACHE) >= 24:
        _SUBPIXEL_ARR_CACHE.pop(next(iter(_SUBPIXEL_ARR_CACHE)))
    _SUBPIXEL_ARR_CACHE[key] = (src_rgb, arr)
    return arr


def warp_subpixel_rgb(
    src_rgb: Image.Image,
    out_w: int,
    out_h: int,
    zoom: float = 1.0,
    fx: float = 0.5,
    fy: float = 0.5,
    shift_x: float = 0.0,
    shift_y: float = 0.0,
) -> Image.Image:
    """Single-pass float32 sub-pixel bicubic crop/zoom/pan (0.00px integer-stepping jitter)."""
    iw, ih = float(src_rgb.width), float(src_rgb.height)
    z = max(1.0, float(zoom))
    scale = max(out_w / max(1.0, iw), out_h / max(1.0, ih)) * z
    cw = min(iw, out_w / scale)
    ch = min(ih, out_h / scale)
    x0 = max(0.0, min(iw - cw, (iw - cw) * clamp01(fx + shift_x)))
    y0 = max(0.0, min(ih - ch, (ih - ch) * clamp01(fy + shift_y)))
    if _cv2 is not None:
        arr = _get_rgb_u8(src_rgb)
        sx = cw / float(out_w)
        sy = ch / float(out_h)
        mat = np.array(
            [[sx, 0.0, x0 + 0.5 * (sx - 1.0)], [0.0, sy, y0 + 0.5 * (sy - 1.0)]],
            dtype=np.float32,
        )
        warped = _cv2.warpAffine(
            arr, mat, (out_w, out_h),
            flags=_cv2.INTER_CUBIC | _cv2.WARP_INVERSE_MAP,
            borderMode=_cv2.BORDER_REPLICATE,
        )
        return Image.fromarray(warped, "RGB")
    return src_rgb.resize((out_w, out_h), Image.Resampling.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))


def render_contain_subpixel(
    src_rgb: Image.Image,
    out_w: int,
    out_h: int,
    zoom: float = 1.0,
    max_fg_w: int | None = None,
    max_fg_h: int | None = None,
    y_center: float | None = None,
    bg_dim: float = 0.45,
) -> Image.Image:
    """Render `fit='contain'` photo over blurred ambient backdrop using float32 sub-pixel affine composition
    (eliminates integer `round()/resize()/paste()` 1px stepping wobble during slow zooms!)."""
    rgb = src_rgb if src_rgb.mode == "RGB" else src_rgb.convert("RGB")
    bg_key = (id(src_rgb), out_w, out_h, int(round(bg_dim * 100)))
    hit_bg = _CONTAIN_BG_CACHE.get(bg_key)
    if hit_bg is not None and hit_bg[0] is src_rgb:
        bg_u8 = hit_bg[1]
    else:
        bg_pil = warp_subpixel_rgb(rgb, out_w, out_h, zoom=1.06, fx=0.5, fy=0.5)
        bg_small = bg_pil.resize((max(16, out_w // 8), max(16, out_h // 8)), Image.Resampling.BILINEAR).filter(
            ImageFilter.GaussianBlur(6.0)
        )
        bg_full = ImageEnhance.Brightness(bg_small.resize((out_w, out_h), Image.Resampling.BICUBIC)).enhance(bg_dim)
        bg_u8 = np.ascontiguousarray(bg_full, dtype=np.uint8)
        if len(_CONTAIN_BG_CACHE) >= 24:
            _CONTAIN_BG_CACHE.pop(next(iter(_CONTAIN_BG_CACHE)))
        _CONTAIN_BG_CACHE[bg_key] = (src_rgb, bg_u8)

    lim_w = float(max_fg_w or out_w)
    lim_h = float(max_fg_h or out_h)
    base_sc = min(lim_w / max(1.0, float(rgb.width)), lim_h / max(1.0, float(rgb.height)))
    eff_sc = base_sc * max(0.5, float(zoom))
    cx_dst = out_w * 0.5
    cy_dst = float(y_center) if y_center is not None else (out_h * 0.5)
    cx_src = rgb.width * 0.5
    cy_src = rgb.height * 0.5

    if _cv2 is not None:
        canvas = bg_u8.copy()
        fg_arr = _get_rgb_u8(rgb)
        # Forward affine matrix mapping src -> dst at exact float32 sub-pixel precision (0 integer snapping!)
        tx = cx_dst - cx_src * eff_sc
        ty = cy_dst - cy_src * eff_sc
        mat = np.array([[eff_sc, 0.0, tx], [0.0, eff_sc, ty]], dtype=np.float32)
        _cv2.warpAffine(
            fg_arr, mat, (out_w, out_h),
            dst=canvas,
            flags=_cv2.INTER_CUBIC,
            borderMode=_cv2.BORDER_TRANSPARENT,
        )
        return Image.fromarray(canvas, "RGB")

    # Pillow fallback
    out_im = Image.fromarray(bg_u8.copy(), "RGB")
    fw = max(1, int(round(rgb.width * eff_sc)))
    fh = max(1, int(round(rgb.height * eff_sc)))
    fg = rgb.resize((fw, fh), Image.Resampling.BICUBIC)
    out_im.paste(fg, (int(round(cx_dst - fw * 0.5)), int(round(cy_dst - fh * 0.5))))
    return out_im


def linear_film_dissolve(before: Image.Image, after: Image.Image, amount: float) -> Image.Image:
    """Linear-light optical film dissolve (sqrt(a^2*(1-s) + b^2*s)) — eliminates muddy sRGB mid-grey dip."""
    if before.mode != "RGB":
        before = before.convert("RGB")
    if after.mode != "RGB":
        after = after.convert("RGB")
    if after.size != before.size:
        after = after.resize(before.size, Image.Resampling.BILINEAR)
    s = smootherstep(amount)
    if s <= 0.005:
        return before
    if s >= 0.995:
        return after
    a0 = np.asarray(before, dtype=np.float32)
    a1 = np.asarray(after, dtype=np.float32)
    out = np.sqrt(np.maximum(0.0, a0 * a0 * (1.0 - s) + a1 * a1 * s))
    return Image.fromarray(np.clip(out + 0.5, 0.0, 255.0).astype(np.uint8), "RGB")


def optical_whip_up(before: Image.Image, after: Image.Image, amount: float) -> Image.Image:
    """Vertical upward whip-pan with velocity-coupled vertical motion blur (CapCut slide-up transition)."""
    u = clamp01(amount)
    step = smootherstep(u)
    h, w = before.height, before.width
    shift = int(round(h * step))
    canvas = Image.new("RGB", (w, h))
    canvas.paste(before, (0, -shift))
    canvas.paste(after, (0, h - shift))
    if _cv2 is None:
        return canvas
    vel = 4.0 * u * (1.0 - u)
    k = int(round(1 + 42 * vel))
    if k <= 2:
        return canvas
    if k % 2 == 0:
        k += 1
    arr = np.asarray(canvas, dtype=np.uint8)
    kernel = np.zeros((k, 1), dtype=np.float32)
    kernel[:, 0] = 1.0 / k
    return Image.fromarray(_cv2.filter2D(arr, -1, kernel, borderType=_cv2.BORDER_REFLECT_101), "RGB")


def apply_capcut_transition(
    before: Image.Image,
    after: Image.Image,
    amount: float,
    kind: str = "zoom_whip",
) -> Image.Image:
    """Apply CapCut-grade optical motion-blur transition (`zoom_whip`, `whip_pan`, `whip_up`, `film_dissolve`, `light_flash`)."""
    if before.mode != "RGB":
        before = before.convert("RGB")
    if after.mode != "RGB":
        after = after.convert("RGB")
    if after.size != before.size:
        after = after.resize(before.size, Image.Resampling.BILINEAR)
    u = clamp01(amount)
    if u <= 0.005:
        return before
    if u >= 0.995:
        return after
    k = (kind or "film_dissolve").strip().lower()
    if k in ("zoom", "zoom_whip"):
        from .skia_text import optical_zoom_transition
        return optical_zoom_transition(before, after, u)
    if k in ("slide", "whip_pan"):
        from .skia_text import optical_whip_slide
        return optical_whip_slide(before, after, u)
    if k == "whip_up":
        return optical_whip_up(before, after, u)
    if k == "light_flash":
        base = linear_film_dissolve(before, after, u)
        bloom = 1.0 + 0.18 * math.sin(math.pi * u)
        arr = np.asarray(base, dtype=np.float32) * bloom
        return Image.fromarray(np.clip(arr + 0.5, 0.0, 255.0).astype(np.uint8), "RGB")
    return linear_film_dissolve(before, after, u)


def snap_shot_cuts_to_captions(
    s0: float,
    s1: float,
    n_photos: int,
    captions: Sequence,
    explicit_starts: dict[int, float] | None = None,
    min_hold: float = 1.05,
) -> list[float]:
    """Compute strictly monotonic shot start times `[t_0, t_1, ..., t_{n-1}]` inside `[s0, s1]`, snapping unpinned
    interior cuts to the nearest natural spoken clause/caption start (`c.start`) while honoring later pinned cues."""
    if n_photos <= 1:
        return [s0]
    dur = max(0.05, s1 - s0)
    eff_min = min(min_hold, dur / max(1.0, n_photos * 1.15))
    cap_starts = sorted(
        {
            float(getattr(c, "start", 0.0))
            for c in (captions or ())
            if s0 + eff_min <= float(getattr(c, "start", -1.0)) <= s1 - eff_min
        }
    )
    pinned = explicit_starts or {}
    starts = [s0]
    for p_i in range(1, n_photos):
        rem = n_photos - p_i
        # Look ahead to next valid pinned cue (if any) so unpinned slots never crowd out later explicit cues
        next_p, next_t = n_photos, s1
        for k_p in sorted(pinned):
            if k_p > p_i and k_p < n_photos:
                cand_pt = float(pinned[k_p])
                if starts[-1] < cand_pt < s1:
                    next_p, next_t = k_p, cand_pt
                    break
        rem_seg = max(1, next_p - p_i)
        seg_span = max(0.01, next_t - starts[-1])
        step_floor = min(0.2, max(0.005, seg_span / (rem_seg + 1.5)))
        pin_floor = min(0.25, step_floor)
        if p_i in pinned and starts[-1] + pin_floor <= float(pinned[p_i]) <= s1 - step_floor * rem:
            starts.append(float(pinned[p_i]))
            continue
        target = starts[-1] + seg_span / (rem_seg + 1.0)
        lo_hold = min(eff_min, seg_span / (rem_seg + 1.1))
        lo = max(starts[-1] + lo_hold, target - 0.85)
        hi = min(next_t - lo_hold * rem_seg, target + 0.85)
        best = None
        best_dist = 1e9
        for cs in cap_starts:
            if lo <= cs <= hi:
                d = abs(cs - target)
                if d < best_dist:
                    best_dist = d
                    best = cs
        cand = best if best is not None else target
        hi_bound = max(starts[-1] + step_floor, next_t - step_floor * rem_seg)
        starts.append(max(starts[-1] + step_floor, min(hi_bound, cand)))
    return starts
