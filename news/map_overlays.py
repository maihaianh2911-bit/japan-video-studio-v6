"""Map Engine v9.0 — Viral Motion-Graphics Overlay Primitives (`news/map_overlays.py`).

Six bespoke, zero-emoji-tofu, 60fps vector primitives supporting all 5 independent map channels:
  1. `draw_elimination_hud` (`K14` — `@chizu_hodo` countdown `残り 47`, dropped prefecture sidebar, red × pins).
  2. `draw_vector_icons` (`K14/K15/K16/K17` — procedural glowing castle/train/volcano/compass/mayor/swords/ship/snow icons).
  3. `draw_train_on_route` (`K15` — `@nekomomo01` numbered multi-car Shinkansen gliding & splitting along real OSM tracks).
  4. `draw_diagram_inset` (`K15/K16/K17` — `@kininaru_24` / `@nekomomo01` animated 2D explanatory schematic popups).
  5. `draw_year_clock_and_battle` (`K16` — `戦場マップ` live ticking year clock & moving-chevron tactical advance arrows).
  6. `draw_hazard_overlays` (`K17` 5A & `K11` — active faults, P/S seismic shockwaves, km radius rings, wind/current streamlines,
     tsunami DEM meter gauge, and global divider line with percentage counter).
"""
from __future__ import annotations

import math
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

try:
    import cv2 as _cv2
except Exception:
    _cv2 = None

W, H = 1080, 1920
SAFE_L, SAFE_CX, SAFE_R = 172, 540, 908


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, float(v)))


def _ease_out(v: float) -> float:
    v = _clamp(v)
    return 1.0 - (1.0 - v) ** 3


def _hex(color, default=(56, 189, 248)) -> tuple[int, int, int]:
    if isinstance(color, (tuple, list)) and len(color) >= 3:
        return (int(color[0]), int(color[1]), int(color[2]))
    s = str(color or "").lstrip("#")
    if len(s) == 6:
        try:
            return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
        except Exception:
            pass
    return default


def _font(size: int, style: str = "bold"):
    from . import chiri as C
    if style == "mincho":
        try:
            from . import rekishi as RK
            return RK.get_font(size, "mincho")
        except Exception:
            pass
    return C.font_bold(size)


# ---------------------------------------------------------------------------
# 1. K14 Elimination Game HUD (`@chizu_hodo`: 残り 41, dropped list, red ×)
# ---------------------------------------------------------------------------

def draw_elimination_hud(
    frame: Image.Image,
    spec: dict,
    to_screen: Callable[[float, float], tuple[float, float]],
    u: float,
    t_abs: float,
) -> Image.Image:
    if not isinstance(spec, dict):
        return frame
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, "RGBA")

    # 1a. Optional top rule callout (`「山」で脱落 / 和歌山`) on Scene 2+
    rule_title = str(spec.get("title") or "").strip()
    rule_sub = str(spec.get("subtitle") or "").strip()
    if rule_title:
        f_rt = _font(54)
        tw = d.textlength(rule_title, font=f_rt)
        rx = max(SAFE_L + 8, SAFE_CX - tw / 2.0)
        d.text((rx, 255), rule_title, font=f_rt, fill=(255, 255, 255, 255), anchor="ls",
               stroke_width=10, stroke_fill=(6, 10, 22, 245))
    if rule_sub:
        f_rs = _font(58)
        tw2 = d.textlength(rule_sub, font=f_rs)
        rx2 = max(SAFE_L + 8, SAFE_CX - tw2 / 2.0)
        accent_c = _hex(spec.get("accent", "#fde047"))
        d.text((rx2, 326), rule_sub, font=f_rs, fill=(*accent_c, 255), anchor="ls",
               stroke_width=10, stroke_fill=(6, 10, 22, 245))

    # 1b. Vertical dropped-prefecture sidebar (`山形 / 富山 / 山梨 / 和歌山` in coral pink)
    dropped = [str(x).strip() for x in (spec.get("dropped_list") or ()) if str(x).strip()][:8]
    if dropped:
        f_dl = _font(42)
        side = str(spec.get("list_side") or "left").strip().lower()
        base_x = SAFE_L + 22 if side != "right" else SAFE_R - 170
        start_y = 510
        step_y = 56
        vis_n = max(1, int(math.ceil(len(dropped) * _clamp(u * 1.45 + 0.25))))
        for idx, name in enumerate(dropped[:vis_n]):
            py = start_y + idx * step_y
            d.text((base_x, py), name, font=f_dl, fill=(255, 130, 178, 255), anchor="ls",
                   stroke_width=8, stroke_fill=(10, 14, 28, 245))

    # 1c. Red × elimination pins with labels on specific prefectures
    for xp in spec.get("x_pins") or ():
        if not isinstance(xp, dict) or "at" not in xp:
            continue
        px, py = to_screen(*xp["at"])
        if not (20 <= px <= W - 20 and 80 <= py <= 1320):
            continue
        sz = float(xp.get("size", 22))
        for dx, dy in ((-sz, -sz), (sz, sz)):
            pass
        d.line([(px - sz, py - sz), (px + sz, py + sz)], fill=(0, 0, 0, 235), width=14)
        d.line([(px + sz, py - sz), (px - sz, py + sz)], fill=(0, 0, 0, 235), width=14)
        d.line([(px - sz, py - sz), (px + sz, py + sz)], fill=(255, 52, 62, 255), width=8)
        d.line([(px + sz, py - sz), (px - sz, py + sz)], fill=(255, 52, 62, 255), width=8)
        lbl = str(xp.get("label") or "").strip()
        if lbl:
            fl = _font(36)
            lw = d.textlength(lbl, font=fl)
            off_y = float(xp.get("offset_y", -52))
            lx = _clamp(px - lw / 2.0, SAFE_L + 6, SAFE_R - 6 - lw)
            ly = _clamp(py + off_y, 260, 1140)
            d.line([(px, py - sz - 2 if off_y < 0 else py + sz + 2), (lx + lw / 2.0, ly + (8 if off_y < 0 else -34))],
                   fill=(255, 255, 255, 210), width=3)
            d.text((lx, ly), lbl, font=fl, fill=(255, 236, 92, 255), anchor="ls",
                   stroke_width=7, stroke_fill=(8, 12, 24, 245))

    # 1d. Live countdown HUD (`残り 41`) safely above subtitles (`y = 1095`)
    if "remaining" in spec or "remaining_from" in spec:
        if "remaining_from" in spec and "remaining_to" in spec:
            r_val = int(round(float(spec["remaining_from"]) + (float(spec["remaining_to"]) - float(spec["remaining_from"])) * _ease_out(u)))
        else:
            r_val = int(spec["remaining"])
        prompt_lbl = str(spec.get("counter_label") or "いくつ残る？").strip()
        if prompt_lbl:
            fp = _font(38)
            pw_t = d.textlength(prompt_lbl, font=fp)
            d.text((SAFE_CX - pw_t / 2.0, 1052), prompt_lbl, font=fp, fill=(255, 255, 255, 250), anchor="ls",
                   stroke_width=7, stroke_fill=(8, 12, 24, 240))
        f_pre = _font(44)
        f_num = _font(64)
        pre_txt = str(spec.get("counter_prefix") or "残り ")
        num_txt = str(r_val)
        w_pre = d.textlength(pre_txt, font=f_pre)
        w_num = d.textlength(num_txt, font=f_num)
        tot_w = w_pre + w_num
        bx0 = SAFE_CX - tot_w / 2.0 - 28
        bx1 = SAFE_CX + tot_w / 2.0 + 28
        d.rounded_rectangle((bx0, 1066, bx1, 1148), radius=22,
                            fill=(8, 18, 38, 212), outline=(56, 189, 248, 225), width=3)
        tx = SAFE_CX - tot_w / 2.0
        d.text((tx, 1126), pre_txt, font=f_pre, fill=(240, 246, 255, 255), anchor="ls",
               stroke_width=6, stroke_fill=(6, 10, 20, 245))
        d.text((tx + w_pre, 1130), num_txt, font=f_num, fill=(56, 216, 255, 255), anchor="ls",
               stroke_width=8, stroke_fill=(6, 10, 20, 245))

    return Image.alpha_composite(frame, lay)


# ---------------------------------------------------------------------------
# 2. Procedural Vector Icons (`castle`, `train`, `volcano`, `compass`, etc.)
# ---------------------------------------------------------------------------

def _draw_single_icon(d: ImageDraw.ImageDraw, kind: str, cx: float, cy: float, r: float, col: tuple[int, int, int], alpha: int):
    dark = (8, 14, 26, min(235, alpha))
    fill = (*col, alpha)
    hi = (255, 255, 255, min(245, alpha))
    k = kind.lower().strip()
    if k == "castle":
        # 3-tier Japanese tenshukaku silhouette
        d.polygon([(cx - r * 0.72, cy + r * 0.65), (cx + r * 0.72, cy + r * 0.65),
                   (cx + r * 0.56, cy + r * 0.25), (cx - r * 0.56, cy + r * 0.25)], fill=fill, outline=dark)
        d.polygon([(cx - r * 0.68, cy + r * 0.25), (cx + r * 0.68, cy + r * 0.25),
                   (cx + r * 0.44, cy - r * 0.08), (cx - r * 0.44, cy - r * 0.08)], fill=fill, outline=dark)
        d.polygon([(cx - r * 0.52, cy - r * 0.08), (cx + r * 0.52, cy - r * 0.08),
                   (cx + r * 0.24, cy - r * 0.48), (cx - r * 0.24, cy - r * 0.48)], fill=fill, outline=dark)
        d.polygon([(cx - r * 0.36, cy - r * 0.48), (cx + r * 0.36, cy - r * 0.48), (cx, cy - r * 0.78)], fill=hi, outline=dark)
    elif k == "volcano":
        d.polygon([(cx - r * 0.80, cy + r * 0.65), (cx - r * 0.22, cy - r * 0.25),
                   (cx + r * 0.22, cy - r * 0.25), (cx + r * 0.80, cy + r * 0.65)], fill=(72, 62, 60, alpha), outline=dark)
        d.polygon([(cx - r * 0.22, cy - r * 0.25), (cx, cy - r * 0.02), (cx + r * 0.22, cy - r * 0.25)], fill=(255, 82, 42, alpha))
        d.ellipse((cx - r * 0.38, cy - r * 0.82, cx + r * 0.38, cy - r * 0.34), fill=(255, 148, 56, int(alpha * 0.88)), outline=dark)
    elif k == "compass":
        d.ellipse((cx - r * 0.72, cy - r * 0.72, cx + r * 0.72, cy + r * 0.72), fill=(248, 250, 252, alpha), outline=dark, width=4)
        d.polygon([(cx, cy - r * 0.56), (cx + r * 0.18, cy), (cx - r * 0.18, cy)], fill=(239, 68, 68, alpha))
        d.polygon([(cx, cy + r * 0.56), (cx + r * 0.18, cy), (cx - r * 0.18, cy)], fill=(51, 65, 85, alpha))
        d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=hi, outline=dark)
    elif k == "mayor" or k == "people":
        d.ellipse((cx - r * 0.28, cy - r * 0.72, cx + r * 0.28, cy - r * 0.16), fill=(245, 208, 172, alpha), outline=dark, width=3)
        d.rounded_rectangle((cx - r * 0.42, cy - r * 0.12, cx + r * 0.42, cy + r * 0.68), radius=10, fill=fill, outline=dark, width=3)
        if k == "mayor":
            d.line([(cx - r * 0.32, cy - r * 0.08), (cx + r * 0.34, cy + r * 0.58)], fill=(239, 68, 68, alpha), width=6)
    elif k == "swords":
        d.line([(cx - r * 0.62, cy - r * 0.62), (cx + r * 0.62, cy + r * 0.62)], fill=hi, width=7)
        d.line([(cx + r * 0.62, cy - r * 0.62), (cx - r * 0.62, cy + r * 0.62)], fill=hi, width=7)
        d.line([(cx - r * 0.38, cy + r * 0.38), (cx - r * 0.14, cy + r * 0.62)], fill=fill, width=6)
        d.line([(cx + r * 0.38, cy + r * 0.38), (cx + r * 0.14, cy + r * 0.62)], fill=fill, width=6)
    elif k == "ship":
        d.polygon([(cx - r * 0.75, cy + r * 0.20), (cx + r * 0.75, cy + r * 0.20),
                   (cx + r * 0.52, cy + r * 0.62), (cx - r * 0.52, cy + r * 0.62)], fill=fill, outline=dark)
        d.rectangle((cx - r * 0.30, cy - r * 0.24, cx + r * 0.30, cy + r * 0.20), fill=hi, outline=dark, width=2)
        d.rectangle((cx - r * 0.08, cy - r * 0.58, cx + r * 0.08, cy - r * 0.24), fill=(239, 68, 68, alpha), outline=dark, width=2)
    elif k == "wave":
        d.arc((cx - r * 0.75, cy - r * 0.45, cx + r * 0.55, cy + r * 0.75), start=195, end=355, fill=fill, width=9)
        d.arc((cx - r * 0.45, cy - r * 0.15, cx + r * 0.75, cy + r * 0.85), start=195, end=355, fill=hi, width=6)
    elif k == "snow":
        for deg in range(0, 180, 60):
            rad = math.radians(deg)
            dx, dy = math.cos(rad) * r * 0.68, math.sin(rad) * r * 0.68
            d.line([(cx - dx, cy - dy), (cx + dx, cy + dy)], fill=hi, width=5)
        d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=fill, outline=hi, width=2)
    elif k == "train":
        d.rounded_rectangle((cx - r * 0.72, cy - r * 0.34, cx + r * 0.72, cy + r * 0.34), radius=14, fill=hi, outline=dark, width=3)
        d.rectangle((cx - r * 0.52, cy - r * 0.16, cx + r * 0.52, cy + r * 0.04), fill=fill)
    else:  # radar / pin / default badge
        d.ellipse((cx - r * 0.58, cy - r * 0.58, cx + r * 0.58, cy + r * 0.58), fill=fill, outline=hi, width=4)


def draw_vector_icons(
    frame: Image.Image,
    icons: list,
    to_screen: Callable[[float, float], tuple[float, float]],
    u: float,
    t_abs: float,
) -> Image.Image:
    if not icons:
        return frame
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, "RGBA")
    for ic in icons:
        if not isinstance(ic, dict) or "at" not in ic:
            continue
        fin = float(ic.get("fade_in", 0.0))
        pop = _ease_out((u - fin) / 0.20) if fin > 0 else 1.0
        if pop <= 0.03:
            continue
        px, py = to_screen(*ic["at"])
        if not (30 <= px <= W - 30 and 120 <= py <= 1300):
            continue
        col = _hex(ic.get("color", "#f59e0b"))
        r = float(ic.get("size", 36)) * (0.85 + 0.15 * pop)
        bob = math.sin(t_abs * 3.2) * 3.5
        cy = py - r * 0.85 + bob
        # Holographic base ring on ground
        d.ellipse((px - r * 0.72, py - r * 0.24, px + r * 0.72, py + r * 0.24),
                  outline=(*col, int(210 * pop)), width=3)
        _draw_single_icon(d, str(ic.get("kind", "pin")), px, cy, r, col, int(248 * pop))
        lbl = str(ic.get("label") or "").strip()
        if lbl:
            fl = _font(28)
            lw = d.textlength(lbl, font=fl)
            lx0 = _clamp(px - lw / 2.0 - 14, SAFE_L + 4, SAFE_R - lw - 32)
            ly0 = py + 12
            d.rounded_rectangle((lx0, ly0, lx0 + lw + 28, ly0 + 40), radius=12,
                                fill=(12, 20, 36, int(218 * pop)), outline=(*col, int(230 * pop)), width=2)
            d.text((lx0 + 14, ly0 + 30), lbl, font=fl, fill=(255, 255, 255, int(255 * pop)), anchor="ls")
    return Image.alpha_composite(frame, lay)


# ---------------------------------------------------------------------------
# 3. Animated Multi-Car Shinkansen / Train on Real Track (`@nekomomo01`)
# ---------------------------------------------------------------------------

def _sample_polyline(pts: list[tuple[float, float]], dist_px: float) -> tuple[float, float, float]:
    """Return `(x, y, angle_rad)` at `dist_px` along screen polyline `pts`."""
    if not pts:
        return (0.0, 0.0, 0.0)
    if len(pts) == 1:
        return (pts[0][0], pts[0][1], 0.0)
    acc = 0.0
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        seg = math.hypot(bx - ax, by - ay)
        if seg < 1e-4:
            continue
        if acc + seg >= dist_px or i == len(pts) - 2:
            r = _clamp((dist_px - acc) / seg, 0.0, 1.0)
            return (ax + (bx - ax) * r, ay + (by - ay) * r, math.atan2(by - ay, bx - ax))
        acc += seg
    ax, ay = pts[-2]
    bx, by = pts[-1]
    return (bx, by, math.atan2(by - ay, bx - ax))


def draw_train_on_route(
    frame: Image.Image,
    trains: list,
    to_screen: Callable[[float, float], tuple[float, float]],
    u: float,
    t_abs: float,
) -> Image.Image:
    if not trains:
        return frame
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, "RGBA")
    for tr in trains:
        if not isinstance(tr, dict):
            continue
        raw_path = tr.get("path") or []
        if len(raw_path) < 2:
            continue
        spts = [to_screen(p[0], p[1]) for p in raw_path]
        tot_len = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(spts, spts[1:]))
        if tot_len < 12.0:
            continue
        span = tr.get("span") or [0.0, 1.0]
        prog = _clamp((u - float(span[0])) / max(0.05, float(span[1]) - float(span[0])))
        p_from = float(tr.get("pos_from", 0.12))
        p_to = float(tr.get("pos_to", 0.88))
        head_dist = tot_len * (p_from + (p_to - p_from) * prog)

        cars = tr.get("cars") or []
        if not cars:
            n_cars = int(tr.get("count", 6))
            c_hex = tr.get("color", "#22c55e")
            cars = [{"num": i + 1, "color": c_hex} for i in range(n_cars)]

        car_len = float(tr.get("car_len", 34.0))
        car_w = float(tr.get("car_w", 18.0))
        gap = 4.0
        f_num = _font(17)

        for idx, cinfo in enumerate(cars):
            cdist = head_dist - idx * (car_len + gap)
            if cdist < 0 or cdist > tot_len:
                continue
            cx, cy, ang = _sample_polyline(spts, cdist)
            ca, sa = math.cos(ang), math.sin(ang)
            hl, hw = car_len * 0.5, car_w * 0.5
            col = _hex(cinfo.get("color", "#22c55e"))
            # Nose car has sleek bullet tip
            is_nose = (idx == 0)
            if is_nose:
                local_pts = [(hl * 1.25, 0.0), (hl * 0.45, -hw), (-hl, -hw), (-hl, hw), (hl * 0.45, hw)]
            else:
                local_pts = [(hl, -hw), (-hl, -hw), (-hl, hw), (hl, hw)]
            poly = [(cx + lx * ca - ly * sa, cy + lx * sa + ly * ca) for lx, ly in local_pts]
            d.polygon(poly, fill=(*col, 252), outline=(255, 255, 255, 245))
            # Dark side stripe / windows
            d.line([(cx - hl * 0.65 * ca, cy - hl * 0.65 * sa), (cx + hl * 0.55 * ca, cy + hl * 0.55 * sa)],
                   fill=(12, 20, 32, 185), width=3)
            cnum = str(cinfo.get("num") or "")
            if cnum and car_w >= 14:
                nw = d.textlength(cnum, font=f_num)
                d.text((cx - nw / 2.0, cy + 6), cnum, font=f_num, fill=(255, 255, 255, 255), anchor="ls",
                       stroke_width=3, stroke_fill=(8, 12, 22, 245))

        # Optional passenger marker badge (`友達 秋田へ` / `あなた 北海道へ`)
        badge = tr.get("badge")
        if isinstance(badge, dict):
            b_idx = min(len(cars) - 1, max(0, int(badge.get("car_index", 0))))
            bdist = _clamp(head_dist - b_idx * (car_len + gap), 0.0, tot_len)
            bx, by, _ = _sample_polyline(spts, bdist)
            bcol = _hex(badge.get("color", "#38bdf8"))
            d.ellipse((bx - 16, by - 16, bx + 16, by + 16), fill=(*bcol, 255), outline=(255, 255, 255, 255), width=3)
            d.ellipse((bx - 6, by - 9, bx + 6, by + 3), fill=(255, 255, 255, 255))
            blbl = str(badge.get("label") or "").strip()
            if blbl:
                fb = _font(28)
                bw = d.textlength(blbl, font=fb)
                off = badge.get("offset") or [52, -32]
                lx0 = _clamp(bx + float(off[0]) - bw / 2.0 - 14, SAFE_L + 4, SAFE_R - bw - 32)
                ly0 = _clamp(by + float(off[1]) - 22, 220, 1140)
                d.rounded_rectangle((lx0, ly0, lx0 + bw + 28, ly0 + 44), radius=12,
                                    fill=(10, 20, 38, 228), outline=(*bcol, 245), width=3)
                d.text((lx0 + 14, ly0 + 33), blbl, font=fb, fill=(255, 255, 255, 255), anchor="ls")

    return Image.alpha_composite(frame, lay)


# ---------------------------------------------------------------------------
# 4. Animated 2D Vector Schematic Inset (`@kininaru_24` & `@nekomomo01`)
# ---------------------------------------------------------------------------

def draw_diagram_inset(
    frame: Image.Image,
    spec: dict,
    to_screen: Callable[[float, float], tuple[float, float]],
    u: float,
    t_abs: float,
) -> Image.Image:
    if not isinstance(spec, dict):
        return frame
    span = spec.get("span") or [0.06, 0.96]
    if u < float(span[0]) - 0.02 or u > float(span[1]) + 0.04:
        return frame
    fin = _ease_out((u - float(span[0])) / 0.14)
    fout = _ease_out((float(span[1]) - u) / 0.10) if u > float(span[1]) - 0.10 else 1.0
    pop = _clamp(min(fin, fout))
    if pop <= 0.02:
        return frame

    cw, ch = int(spec.get("width", 690)), int(spec.get("height", 350))
    cx = SAFE_CX
    cy = int(spec.get("cy", 680))
    x0 = int(cx - cw // 2)
    y0 = int(cy - ch // 2 + (1.0 - pop) * 18)
    x1, y1 = x0 + cw, y0 + ch

    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, "RGBA")

    # Optional white zoom-cone leader lines from map pin to inset corners (`@nekomomo01` style)
    if "at" in spec:
        px, py = to_screen(*spec["at"])
        if 40 <= px <= W - 40 and 140 <= py <= 1340:
            d.ellipse((px - 18, py - 18, px + 18, py + 18), outline=(255, 255, 255, int(235 * pop)), width=3)
            c_y = y0 if py < cy else y1
            d.line([(px, py), (x0 + 18, c_y)], fill=(255, 255, 255, int(215 * pop)), width=3)
            d.line([(px, py), (x1 - 18, c_y)], fill=(255, 255, 255, int(215 * pop)), width=3)

    # Card shadow + background
    d.rounded_rectangle((x0 + 4, y0 + 8, x1 + 4, y1 + 8), radius=20, fill=(0, 0, 0, int(170 * pop)))
    bg_hex = _hex(spec.get("bg", "#132138"))
    accent = _hex(spec.get("accent", "#38bdf8"))
    d.rounded_rectangle((x0, y0, x1, y1), radius=20,
                        fill=(*bg_hex, int(242 * pop)), outline=(255, 255, 255, int(235 * pop)), width=4)

    title = str(spec.get("title") or "").strip()
    if title:
        ft = _font(32)
        tw = d.textlength(title, font=ft)
        d.text((cx - tw / 2.0, y0 + 46), title, font=ft, fill=(255, 255, 255, int(255 * pop)), anchor="ls",
               stroke_width=4, stroke_fill=(6, 10, 20, int(220 * pop)))

    kind = str(spec.get("kind") or "data_compare").strip().lower()
    inner_u = _clamp((u - float(span[0])) / max(0.05, float(span[1]) - float(span[0])))
    a255 = int(255 * pop)

    if kind == "train_couple":
        # Two coupled Shinkansen noses separating smoothly on track (`@nekomomo01`)
        split = _ease_out(_clamp((inner_u - 0.35) / 0.45)) * 68.0 if spec.get("animate_split", True) else 0.0
        track_y = y1 - 68
        d.line([(x0 + 26, track_y), (x1 - 26, track_y)], fill=(180, 198, 220, a255), width=6)
        # Left green E5 nose
        lx = cx - 8 - split
        d.polygon([(x0 + 28, track_y - 96), (lx - 55, track_y - 96), (lx, track_y - 24), (lx, track_y - 10), (x0 + 28, track_y - 10)],
                  fill=(34, 197, 94, a255), outline=(255, 255, 255, a255))
        d.line([(x0 + 28, track_y - 46), (lx - 14, track_y - 46)], fill=(244, 63, 94, a255), width=6)
        # Right red E6 nose
        rx = cx + 8 + split
        d.polygon([(x1 - 28, track_y - 96), (rx + 55, track_y - 96), (rx, track_y - 24), (rx, track_y - 10), (x1 - 28, track_y - 10)],
                  fill=(220, 38, 38, a255), outline=(255, 255, 255, a255))
        d.line([(rx + 14, track_y - 46), (x1 - 28, track_y - 46)], fill=(255, 255, 255, a255), width=6)
        # Labels (clean non-overlapping font size inside inset box)
        fl = _font(21)
        l_txt = str(spec.get("left_label") or "1〜10 はやぶさ（北へ）")
        r_txt = str(spec.get("right_label") or "11〜17 こまち（西へ）")
        d.text((x0 + 28, y1 - 22), l_txt, font=fl, fill=(134, 239, 172, a255), anchor="ls")
        rw = d.textlength(r_txt, font=fl)
        d.text((x1 - 28 - rw, y1 - 22), r_txt, font=fl, fill=(252, 165, 165, a255), anchor="ls")

    elif kind == "dc_ac_power":
        # DC 1500V magnetic leak vs AC 20kV clean shield around geomagnetic observatory (`@kininaru_24`)
        mid_y = y0 + ch // 2 + 22
        # Left DC box
        d.rounded_rectangle((x0 + 32, y0 + 76, cx - 18, y1 - 32), radius=14,
                            fill=(38, 22, 30, a255), outline=(248, 113, 113, a255), width=3)
        d.rounded_rectangle((cx + 18, y0 + 76, x1 - 32, y1 - 32), radius=14,
                            fill=(18, 38, 56, a255), outline=(56, 189, 248, a255), width=3)
        fl = _font(34)
        fs = _font(24)
        d.text((x0 + 62, y0 + 124), str(spec.get("left_title") or "直流（DC）"), font=fl, fill=(252, 165, 165, a255), anchor="ls")
        d.text((cx + 48, y0 + 124), str(spec.get("right_title") or "交流（AC）"), font=fl, fill=(125, 211, 252, a255), anchor="ls")
        # Animated current waves
        pts_dc = [(x0 + 54 + i * 24, mid_y + math.sin(i * 0.8 + t_abs * 6) * 6) for i in range(10)]
        d.line(pts_dc, fill=(248, 113, 113, a255), width=5)
        pts_ac = [(cx + 42 + i * 24, mid_y + math.sin(i * 1.4 - t_abs * 8) * 20) for i in range(10)]
        d.line(pts_ac, fill=(56, 189, 248, a255), width=5)
        d.text((x0 + 52, y1 - 54), str(spec.get("left_note") or "地磁気を乱す（観測NG）"), font=fs, fill=(255, 220, 220, a255), anchor="ls")
        d.text((cx + 42, y1 - 54), str(spec.get("right_note") or "影響ほぼゼロ（車両高額）"), font=fs, fill=(224, 242, 254, a255), anchor="ls")

    elif kind == "station_sign":
        # Classic Japanese JR station sign comparison (`@kininaru_24`)
        sw, sh = 460, 140
        sx0, sy0 = cx - sw // 2, y0 + 96
        d.rounded_rectangle((sx0, sy0, sx0 + sw, sy0 + sh), radius=14, fill=(248, 250, 252, a255), outline=(30, 41, 59, a255), width=4)
        bar_c = _hex(spec.get("line_color", "#dc2626"))
        d.rectangle((sx0 + 6, sy0 + sh - 26, sx0 + sw - 6, sy0 + sh - 12), fill=(*bar_c, a255))
        f_st = _font(54)
        st_name = str(spec.get("station") or "舞浜駅")
        stw = d.textlength(st_name, font=f_st)
        d.text((cx - stw / 2.0, sy0 + 76), st_name, font=f_st, fill=(15, 23, 42, a255), anchor="ls")
        f_sub = _font(24)
        sub_s = str(spec.get("station_sub") or "まいはま / Maihama")
        ssw = d.textlength(sub_s, font=f_sub)
        d.text((cx - ssw / 2.0, sy0 + 106), sub_s, font=f_sub, fill=(71, 85, 105, a255), anchor="ls")
        if spec.get("crossed"):
            d.line([(sx0 + 60, sy0 + 16), (sx0 + sw - 60, sy0 + sh - 20)], fill=(239, 68, 68, a255), width=12)
            d.line([(sx0 + sw - 60, sy0 + 16), (sx0 + 60, sy0 + sh - 20)], fill=(239, 68, 68, a255), width=12)

    elif kind == "fault_subduction":
        # Oceanic plate subducting under continental plate + tsunami uplift (`K17` 5A)
        sea_y = y0 + 140
        d.rectangle((x0 + 24, sea_y, x1 - 24, y1 - 24), fill=(12, 58, 108, a255))
        # Continental plate (right)
        rebound = math.sin(inner_u * math.pi) * 18.0
        d.polygon([
            (cx - 20, sea_y + 44 - rebound), (x1 - 24, sea_y + 18),
            (x1 - 24, y1 - 24), (cx + 40, y1 - 24),
        ], fill=(120, 96, 74, a255), outline=(255, 224, 160, a255))
        # Subducting oceanic plate (left -> plunging under right)
        d.polygon([
            (x0 + 24, sea_y + 62), (cx - 10, sea_y + 62),
            (cx + 120, y1 - 24), (x0 + 24, y1 - 24),
        ], fill=(64, 72, 86, a255), outline=(148, 163, 184, a255))
        # Rising tsunami bulge above rebound zone
        d.polygon([
            (cx - 90, sea_y), (cx - 10, sea_y - 34 - rebound), (cx + 70, sea_y),
        ], fill=(56, 189, 248, a255))
        fl = _font(24)
        d.text((x0 + 38, y1 - 40), str(spec.get("left_label") or "海洋プレート"), font=fl, fill=(226, 232, 240, a255), anchor="ls")
        d.text((cx + 70, y1 - 40), str(spec.get("right_label") or "陸のプレート跳ね上がり"), font=fl, fill=(254, 215, 170, a255), anchor="ls")

    elif kind == "weather_foehn":
        # NW monsoon -> mountain barrier -> snow on Sea of Japan side, dry wind on Pacific (`K17` 5A)
        base_y = y1 - 42
        d.rectangle((x0 + 24, base_y - 26, cx - 110, base_y), fill=(14, 116, 180, a255))
        d.polygon([(cx - 110, base_y), (cx, y0 + 108), (cx + 120, base_y)], fill=(78, 92, 108, a255), outline=(226, 232, 240, a255))
        # Snow cap & snowfall on left
        d.polygon([(cx - 42, y0 + 178), (cx, y0 + 108), (cx + 28, y0 + 162)], fill=(241, 245, 249, a255))
        for k in range(6):
            sx = x0 + 120 + k * 28
            sy = y0 + 135 + ((k * 37 + int(t_abs * 80)) % 95)
            d.ellipse((sx - 5, sy - 5, sx + 5, sy + 5), fill=(224, 242, 254, a255))
        # Warm dry arrow descending right
        d.line([(cx + 35, y0 + 130), (x1 - 70, base_y - 36)], fill=(251, 146, 60, a255), width=8)
        fl = _font(22)
        l_lbl = str(spec.get("left_label") or "日本海側：豪雪")
        r_lbl = str(spec.get("right_label") or "太平洋側：乾燥晴れ")
        d.text((x0 + 28, base_y - 34), l_lbl, font=fl, fill=(186, 230, 253, a255), anchor="ls")
        rw_f = d.textlength(r_lbl, font=fl)
        d.text((x1 - 28 - rw_f, base_y - 34), r_lbl, font=fl, fill=(253, 186, 116, a255), anchor="ls")

    else:
        # `data_compare` / `battle_formation`: clean horizontal bars with bold numbers
        items = spec.get("bars") or [
            {"label": "比較A", "value": 80, "text": "80%", "color": "#38bdf8"},
            {"label": "比較B", "value": 35, "text": "35%", "color": "#f97316"},
        ]
        max_v = max(1.0, max(float(it.get("value", 1)) for it in items))
        fl = _font(26)
        fn = _font(26)
        row_y = y0 + 92
        row_h = min(78, (ch - 120) // max(1, len(items)))
        for it in items[:3]:
            bcol = _hex(it.get("color", "#38bdf8"))
            ratio = _clamp(float(it.get("value", 1)) / max_v) * _ease_out(inner_u * 1.4)
            lbl = str(it.get("label") or "")
            val_t = str(it.get("text") or "")
            d.text((x0 + 32, row_y + 24), lbl, font=fl, fill=(241, 245, 249, a255), anchor="ls")
            bx0 = x0 + 32
            by0 = row_y + 34
            bw_max = cw - 235
            d.rounded_rectangle((bx0, by0, bx0 + bw_max, by0 + 28), radius=8, fill=(255, 255, 255, 34))
            d.rounded_rectangle((bx0, by0, bx0 + max(14, int(bw_max * ratio)), by0 + 28), radius=8, fill=(*bcol, a255))
            d.text((bx0 + bw_max + 14, by0 + 23), val_t, font=fn, fill=(*bcol, a255), anchor="ls")
            row_y += row_h

    return Image.alpha_composite(frame, lay)


# ---------------------------------------------------------------------------
# 5. K16 Historical Year Clock & Moving-Chevron Battle Arrows (`戦場マップ`)
# ---------------------------------------------------------------------------

def draw_year_clock_and_battle(
    frame: Image.Image,
    mspec: dict,
    to_screen: Callable[[float, float], tuple[float, float]],
    u: float,
    t_abs: float,
) -> Image.Image:
    yc = mspec.get("year_clock")
    b_arrows = mspec.get("battle_arrows") or ()
    if not yc and not b_arrows:
        return frame

    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, "RGBA")

    # 5a. Moving-chevron tactical battle arrows (9:16 adaptation of rekishi.py)
    for ba in b_arrows:
        if not isinstance(ba, dict):
            continue
        span = ba.get("span") or [0.05, 0.72]
        prog = _ease_out(_clamp((u - float(span[0])) / max(0.05, float(span[1]) - float(span[0]))))
        if prog <= 0.02:
            continue
        col = _hex(ba.get("color", "#D63826"))
        width = int(ba.get("width", 10))
        if "path" in ba and len(ba["path"]) >= 2:
            spts = [to_screen(p[0], p[1]) for p in ba["path"]]
        elif "from" in ba and "to" in ba:
            p0 = to_screen(*ba["from"])
            p1 = to_screen(*ba["to"])
            bend = float(ba.get("bend", -85.0))
            mx, my = (p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            dist = math.hypot(dx, dy) or 1.0
            cx, cy = mx - (dy / dist) * bend, my + (dx / dist) * bend
            spts = [
                ((1 - k / 32.0) ** 2 * p0[0] + 2 * (1 - k / 32.0) * (k / 32.0) * cx + (k / 32.0) ** 2 * p1[0],
                 (1 - k / 32.0) ** 2 * p0[1] + 2 * (1 - k / 32.0) * (k / 32.0) * cy + (k / 32.0) ** 2 * p1[1])
                for k in range(33)
            ]
        else:
            continue

        segs = [(a, b, math.hypot(b[0] - a[0], b[1] - a[1])) for a, b in zip(spts, spts[1:])]
        tot = sum(s[2] for s in segs)
        if tot < 4.0:
            continue
        target = tot * prog
        sub = [spts[0]]
        acc = 0.0
        for a, b, sl in segs:
            if acc + sl <= target:
                sub.append(b)
                acc += sl
            else:
                r = (target - acc) / max(1e-5, sl)
                sub.append((a[0] + (b[0] - a[0]) * r, a[1] + (b[1] - a[1]) * r))
                break
        if len(sub) >= 2:
            d.line(sub, fill=(*col, 72), width=width + 12, joint="curve")
            d.line(sub, fill=(0, 0, 0, 220), width=width + 6, joint="curve")
            d.line(sub, fill=(*col, 250), width=width, joint="curve")
            # Moving white chevrons along arrow shaft
            spacing = 64.0
            d_pos = (t_abs * 120.0) % spacing
            sub_segs = [(a, b, math.hypot(b[0] - a[0], b[1] - a[1])) for a, b in zip(sub, sub[1:])]
            while d_pos < target - 20.0:
                walk = 0.0
                for sa, sb, ssl in sub_segs:
                    if walk + ssl >= d_pos and ssl > 1e-4:
                        rr = (d_pos - walk) / ssl
                        bx = sa[0] + (sb[0] - sa[0]) * rr
                        by = sa[1] + (sb[1] - sa[1]) * rr
                        ang_b = math.atan2(sb[1] - sa[1], sb[0] - sa[0])
                        ch_l = max(8.0, width * 1.05)
                        w1 = (bx - ch_l * math.cos(ang_b - 0.65), by - ch_l * math.sin(ang_b - 0.65))
                        w2 = (bx - ch_l * math.cos(ang_b + 0.65), by - ch_l * math.sin(ang_b + 0.65))
                        d.line([w1, (bx, by), w2], fill=(255, 248, 225, 232), width=3)
                        break
                    walk += ssl
                d_pos += spacing
            tx, ty = sub[-1]
            px, py = sub[-2]
            ang = math.atan2(ty - py, tx - px)
            ah = max(22.0, width * 2.8)
            a1 = (tx - ah * math.cos(ang - 0.52), ty - ah * math.sin(ang - 0.52))
            a2 = (tx - ah * math.cos(ang + 0.52), ty - ah * math.sin(ang + 0.52))
            d.polygon([(tx, ty), a1, a2], fill=(*col, 255), outline=(0, 0, 0, 235))

    # 5b. Antique Sumi-Gold Chronological Year Clock (`1600年 ・ 関ヶ原`)
    if isinstance(yc, dict):
        if "from" in yc and "to" in yc:
            yr = int(round(float(yc["from"]) + (float(yc["to"]) - float(yc["from"])) * _clamp(u)))
            yr_txt = f"{yr}{yc.get('suffix', '年')}"
        else:
            yr_txt = str(yc.get("text") or f"{yc.get('year', 1600)}年")
        sub_txt = str(yc.get("label") or yc.get("era") or "").strip()
        f_yr = _font(44, "mincho")
        f_sb = _font(24, "mincho")
        yw = d.textlength(yr_txt, font=f_yr)
        sw = d.textlength(sub_txt, font=f_sb) if sub_txt else 0.0
        bw = int(max(yw, sw) + 56)
        bh = 98 if sub_txt else 66
        x0 = SAFE_L + 10
        y0 = int(yc.get("y", 360))
        d.rounded_rectangle((x0 + 3, y0 + 5, x0 + bw + 3, y0 + bh + 5), radius=12, fill=(0, 0, 0, 165))
        d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=12,
                            fill=(14, 12, 12, 224), outline=(216, 177, 91, 235), width=3)
        d.rounded_rectangle((x0 + 10, y0 + 12, x0 + 16, y0 + bh - 12), radius=2, fill=(214, 56, 38, 250))
        d.text((x0 + 28, y0 + 50), yr_txt, font=f_yr, fill=(247, 243, 234, 255), anchor="ls",
               stroke_width=3, stroke_fill=(0, 0, 0, 220))
        if sub_txt:
            d.text((x0 + 28, y0 + 82), sub_txt, font=f_sb, fill=(216, 177, 91, 250), anchor="ls")

    return Image.alpha_composite(frame, lay)


# ---------------------------------------------------------------------------
# 6. K17 (5A) Hazard Layers & K11 Global Divider (`faults`, `quakes`, `circles`, `streamlines`, `divider`)
# ---------------------------------------------------------------------------

def draw_hazard_overlays(
    frame: Image.Image,
    mspec: dict,
    to_screen: Callable[[float, float], tuple[float, float]],
    u: float,
    t_abs: float,
    km_wide: float = 400.0,
) -> Image.Image:
    faults = mspec.get("faults") or ()
    quakes = mspec.get("quakes") or ()
    circles = mspec.get("circles") or ()
    streams = mspec.get("streamlines") or ()
    divider = mspec.get("divider")
    flood_m = mspec.get("flood_level_m")
    flood_max = mspec.get("flood_max_m")

    if not (faults or quakes or circles or streams or divider or flood_m is not None):
        return frame

    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, "RGBA")

    # 6a. Real-km geographic radius circles (`半径 約30キロ`, `111km` — useful for K15, K17, K11)
    for ci in circles:
        if not isinstance(ci, dict) or "at" not in ci:
            continue
        lon_c, lat_c = float(ci["at"][0]), float(ci["at"][1])
        r_km = float(ci.get("radius_km", 30.0))
        col = _hex(ci.get("color", "#facc15"))
        # Build true-geodesic circle ring in lon/lat so it warps accurately on 3D perspective maps!
        dlat = r_km / 111.32
        dlon = r_km / max(15.0, 111.32 * math.cos(math.radians(lat_c)))
        ring_s = [
            to_screen(lon_c + dlon * math.cos(a), lat_c + dlat * math.sin(a))
            for a in (math.tau * k / 64.0 for k in range(65))
        ]
        fill_a = int(ci.get("fill", 36))
        if fill_a > 0:
            d.polygon(ring_s[:-1], fill=(*col, fill_a))
        for k in range(0, len(ring_s) - 1, 2):
            d.line([ring_s[k], ring_s[k + 1]], fill=(0, 0, 0, 195), width=8)
            d.line([ring_s[k], ring_s[k + 1]], fill=(*col, 245), width=4)
        lbl = str(ci.get("label") or "").strip()
        if lbl:
            fl = _font(28)
            lw = d.textlength(lbl, font=fl)
            rx, ry = ring_s[0]
            lx = _clamp(rx - lw / 2.0, SAFE_L + 8, SAFE_R - lw - 24)
            ly = _clamp(ry - 16, 230, 1140)
            d.rounded_rectangle((lx - 12, ly - 32, lx + lw + 12, ly + 10), radius=10,
                                fill=(12, 18, 32, 224), outline=(*col, 240), width=2)
            d.text((lx, ly), lbl, font=fl, fill=(*col, 255), anchor="ls")

    # 6b. Active Fault Lines (`糸魚川静岡構造線`, `中央構造線`, `南海トラフ`)
    for flt in faults:
        if not isinstance(flt, dict):
            continue
        pts_ll = flt.get("path") or []
        if len(pts_ll) < 2:
            continue
        span = flt.get("span") or [0.0, 0.65]
        prog = _clamp((u - float(span[0])) / max(0.05, float(span[1]) - float(span[0])))
        if prog <= 0.02:
            continue
        spts = [to_screen(p[0], p[1]) for p in pts_ll]
        max_k = max(2, int(round(len(spts) * prog)))
        sub = spts[:max_k]
        col = _hex(flt.get("color", "#ff3b30"))
        pulse_w = 1.0 + 0.25 * math.sin(t_abs * 5.0)
        d.line(sub, fill=(*col, 82), width=int(20 * pulse_w), joint="curve")
        d.line(sub, fill=(0, 0, 0, 215), width=10, joint="curve")
        d.line(sub, fill=(*col, 252), width=6, joint="curve")
        lbl = str(flt.get("label") or "").strip()
        if lbl and prog > 0.35:
            mx, my = sub[len(sub) // 2]
            fl = _font(28)
            lw = d.textlength(lbl, font=fl)
            lx = _clamp(mx - lw / 2.0, SAFE_L + 10, SAFE_R - lw - 24)
            ly = _clamp(my - 26, 250, 1130)
            d.rounded_rectangle((lx - 12, ly - 32, lx + lw + 12, ly + 10), radius=10,
                                fill=(26, 8, 12, 228), outline=(*col, 245), width=2)
            d.text((lx, ly), lbl, font=fl, fill=(255, 232, 228, 255), anchor="ls")

    # 6c. Seismic P-wave (cyan, fast) & S-wave (crimson, slower) concentric waves
    for q in quakes:
        if not isinstance(q, dict) or "at" not in q:
            continue
        lon_q, lat_q = float(q["at"][0]), float(q["at"][1])
        qx, qy = to_screen(lon_q, lat_q)
        max_km = float(q.get("max_km", 180.0))
        dlat_u = 1.0 / 111.32
        dlon_u = 1.0 / max(15.0, 111.32 * math.cos(math.radians(lat_q)))
        for wave_speed, col_w, w_thick in ((1.0, (56, 189, 248), 4), (0.58, (255, 59, 48), 6)):
            for k in range(2):
                ph = ((t_abs * 0.55 * wave_speed) + k * 0.5) % 1.0
                r_km = max(5.0, max_km * ph)
                al = int(235 * (1.0 - ph) ** 1.2)
                ring_w = [
                    to_screen(lon_q + r_km * dlon_u * math.cos(a), lat_q + r_km * dlat_u * math.sin(a))
                    for a in (math.tau * i / 48.0 for i in range(49))
                ]
                d.line(ring_w, fill=(*col_w, al), width=w_thick)
        # Epicenter × marker
        sz = 14
        d.line([(qx - sz, qy - sz), (qx + sz, qy + sz)], fill=(255, 255, 255, 255), width=7)
        d.line([(qx + sz, qy - sz), (qx - sz, qy + sz)], fill=(255, 255, 255, 255), width=7)
        d.line([(qx - sz, qy - sz), (qx + sz, qy + sz)], fill=(255, 42, 42, 255), width=4)
        d.line([(qx + sz, qy - sz), (qx - sz, qy + sz)], fill=(255, 42, 42, 255), width=4)
        mlbl = str(q.get("label") or "").strip()
        if mlbl:
            fm = _font(30)
            mw = d.textlength(mlbl, font=fm)
            lx = _clamp(qx - mw / 2.0, SAFE_L + 10, SAFE_R - mw - 24)
            ly = _clamp(qy - 34, 240, 1130)
            d.rounded_rectangle((lx - 12, ly - 34, lx + mw + 12, ly + 10), radius=10,
                                fill=(180, 24, 28, 238), outline=(255, 255, 255, 235), width=2)
            d.text((lx, ly), mlbl, font=fm, fill=(255, 255, 255, 255), anchor="ls")

    # 6d. Animated Wind / Ocean Current Streamlines (`streamlines`)
    for st in streams:
        if not isinstance(st, dict):
            continue
        raw_p = st.get("path") or []
        if len(raw_p) < 2:
            continue
        spts = [to_screen(p[0], p[1]) for p in raw_p]
        tot_l = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(spts, spts[1:]))
        if tot_l < 10.0:
            continue
        col = _hex(st.get("color", "#38bdf8"))
        d.line(spts, fill=(*col, 72), width=12, joint="curve")
        # Flowing particles / arrowheads gliding continuously along curve
        n_part = int(st.get("particles", 5))
        for k in range(n_part):
            ph = ((t_abs * 0.42) + k / float(n_part)) % 1.0
            px, py, ang = _sample_polyline(spts, tot_l * ph)
            tail = 26.0
            tx, ty = px - tail * math.cos(ang), py - tail * math.sin(ang)
            d.line([(tx, ty), (px, py)], fill=(*col, 245), width=6)
            a1 = (px - 15 * math.cos(ang - 0.55), py - 15 * math.sin(ang - 0.55))
            a2 = (px - 15 * math.cos(ang + 0.55), py - 15 * math.sin(ang + 0.55))
            d.polygon([(px, py), a1, a2], fill=(255, 255, 255, 248))
        lbl = str(st.get("label") or "").strip()
        if lbl:
            mx, my, _ = _sample_polyline(spts, tot_l * 0.5)
            fl = _font(28)
            lw = d.textlength(lbl, font=fl)
            lx = _clamp(mx - lw / 2.0, SAFE_L + 10, SAFE_R - lw - 24)
            ly = _clamp(my - 26, 250, 1130)
            d.rounded_rectangle((lx - 12, ly - 32, lx + lw + 12, ly + 10), radius=10,
                                fill=(8, 22, 44, 224), outline=(*col, 240), width=2)
            d.text((lx, ly), lbl, font=fl, fill=(240, 249, 255, 255), anchor="ls")

    # 6e. Live Tsunami / Flood Meter Gauge (`津波高 0.0m -> 30.0m`)
    if flood_m is not None:
        cur_m = float(flood_m)
        cap_m = max(10.0, float(flood_max or max(cur_m, 30.0)))
        gx0, gy0, gx1, gy1 = SAFE_R - 74, 470, SAFE_R - 14, 960
        d.rounded_rectangle((gx0 - 12, gy0 - 46, gx1 + 8, gy1 + 48), radius=16,
                            fill=(8, 16, 30, 220), outline=(56, 189, 248, 225), width=2)
        d.rounded_rectangle((gx0 + 10, gy0, gx1 - 10, gy1), radius=10, fill=(24, 38, 58, 235))
        fill_h = int((gy1 - gy0) * _clamp(cur_m / cap_m))
        if fill_h > 2:
            bar_c = (255, 68, 58, 250) if cur_m >= 15.0 else (14, 165, 233, 250)
            d.rounded_rectangle((gx0 + 10, gy1 - fill_h, gx1 - 10, gy1), radius=8, fill=bar_c)
        fg_t = _font(22)
        d.text((gx0 - 2, gy0 - 14), "津波高", font=fg_t, fill=(224, 242, 254, 255), anchor="ls")
        fv = _font(26)
        vtxt = f"{cur_m:.1f}m"
        vw = d.textlength(vtxt, font=fv)
        d.text(((gx0 + gx1) * 0.5 - vw / 2.0, gy1 + 34), vtxt, font=fv, fill=(255, 232, 82, 255), anchor="ls")

    # 6f. K11 Global Divider Line (`80%の人がこの線より東` — `@geo_urabanashi` style)
    if isinstance(divider, dict) and len(divider.get("path") or ()) >= 2:
        span = divider.get("span") or [0.0, 0.55]
        prog = _ease_out(_clamp((u - float(span[0])) / max(0.05, float(span[1]) - float(span[0]))))
        spts = [to_screen(p[0], p[1]) for p in divider["path"]]
        max_k = max(2, int(round(len(spts) * prog)))
        sub = spts[:max_k]
        col = _hex(divider.get("color", "#38bdf8"))
        d.line(sub, fill=(*col, 95), width=18, joint="curve")
        d.line(sub, fill=(255, 255, 255, 250), width=6, joint="curve")
        pct = str(divider.get("percent") or "").strip()
        lbl = str(divider.get("label") or "").strip()
        if pct and "at" in divider:
            px, py = to_screen(*divider["at"])
            fp = _font(72)
            pw_t = d.textlength(pct, font=fp)
            lx = _clamp(px - pw_t / 2.0, SAFE_L + 12, SAFE_R - pw_t - 12)
            ly = _clamp(py, 320, 1060)
            d.text((lx, ly), pct, font=fp, fill=(*col, 255), anchor="ls",
                   stroke_width=10, stroke_fill=(6, 12, 24, 245))
            if lbl:
                fl = _font(32)
                lw = d.textlength(lbl, font=fl)
                d.text((_clamp(px - lw / 2.0, SAFE_L + 12, SAFE_R - lw - 12), ly + 44), lbl, font=fl,
                       fill=(255, 255, 255, 255), anchor="ls", stroke_width=6, stroke_fill=(6, 12, 24, 245))

    return Image.alpha_composite(frame, lay)
