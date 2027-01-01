"""Tokyo Studio v6.0 — 60-Second Visual Side-by-Side QC Board (`tools/side_by_side_qc.py`).

Generates a high-resolution visual approval board for the Vietnamese producer so all 7–9
channels can be visually audited in 60 seconds without needing native Japanese fluency:
  - Renders each video's cover.jpg (and optional t=15s frame) inside a realistic 35%-scale
    TikTok Japan mobile feed frame with right-rail icon & bottom caption safe-zone overlays.
  - Displays objective traffic-light telemetry (LUFS, Speech-to-Bed SNR dB, Frame-0 Δ, Luma, Dur).
  - Displays Tokyo Studio Japanese Audience Panel verdicts (Score / 10, 3s Hold %, Predicted
    Avg Watch, Audio Noise Flag Risk, PASS / REVISE / KILL badge) and optional real ground-truth
    comparison during backtesting.

Usage:
  python tools/side_by_side_qc.py --packets-dir <dir> --out <board.png> [--report <json>]
"""
from __future__ import annotations

import argparse
import io
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import tiktok_preflight as preflight  # noqa: E402


def _load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\meiryob.ttc" if bold else r"C:\Windows\Fonts\meiryo.ttc",
        r"C:\Windows\Fonts\YuGothB.ttc" if bold else r"C:\Windows\Fonts\YuGothM.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _load_latin_vn_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    """Load a font with complete Latin + Vietnamese diacritic coverage (zero tofu on Windows/Linux)."""
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ]
    for path in candidates:
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return _load_font(size, bold=bold)


def _is_cjk_char(ch: str) -> bool:
    o = ord(ch)
    return (0x2E80 <= o <= 0x9FFF) or (0xF900 <= o <= 0xFAFF) or (0xFF00 <= o <= 0xFFEF) or (0x3000 <= o <= 0x30FF)


def _segment_runs(text: str) -> list[tuple[bool, str]]:
    if not text:
        return []
    runs: list[tuple[bool, str]] = []
    cur_cjk = _is_cjk_char(text[0])
    buf = [text[0]]
    for ch in text[1:]:
        is_c = _is_cjk_char(ch)
        if is_c == cur_cjk:
            buf.append(ch)
        else:
            runs.append((cur_cjk, "".join(buf)))
            cur_cjk = is_c
            buf = [ch]
    runs.append((cur_cjk, "".join(buf)))
    return runs


def _single_line(text: str) -> str:
    return " ".join(str(text or "").splitlines()).strip()


def _mixed_textlength(draw: ImageDraw.ImageDraw, text: str, cjk_font: ImageFont.ImageFont, vn_font: ImageFont.ImageFont) -> float:
    clean = _single_line(text)
    return sum(draw.textlength(seg, font=cjk_font if is_cjk else vn_font) for is_cjk, seg in _segment_runs(clean))


def _draw_mixed_text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    text: str,
    cjk_font: ImageFont.ImageFont,
    vn_font: ImageFont.ImageFont,
    fill: tuple[int, int, int],
) -> None:
    x, y = xy
    for is_cjk, seg in _segment_runs(_single_line(text)):
        fnt = cjk_font if is_cjk else vn_font
        draw.text((x, y), seg, fill=fill, font=fnt)
        x += draw.textlength(seg, font=fnt)


def _fit_letterbox(img: Image.Image, tw: int, th: int, bg: tuple[int, int, int] = (18, 22, 32)) -> Image.Image:
    """Fit a landscape 16:9 image cleanly inside a portrait slot without losing 68% of its width."""
    canvas = Image.new("RGB", (tw, th), bg)
    scale = min(tw / max(img.width, 1), th / max(img.height, 1))
    nw = max(1, int(round(img.width * scale)))
    nh = max(1, int(round(img.height * scale)))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas.paste(resized, ((tw - nw) // 2, (th - nh) // 2))
    return canvas


def _extract_mid_still(video_path: Path, ts: float = 12.0) -> Image.Image | None:
    ff = preflight._find_ffmpeg()
    if not ff or not video_path.is_file():
        return None
    try:
        proc = subprocess.run(
            [
                ff, "-nostdin", "-hide_banner", "-loglevel", "error",
                "-ss", f"{ts:.1f}", "-i", str(video_path),
                "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-",
            ],
            capture_output=True,
            timeout=20,
        )
        if proc.returncode == 0 and proc.stdout:
            return Image.open(io.BytesIO(proc.stdout)).convert("RGB")
    except Exception:
        return None
    return None


def _draw_tiktok_mobile_overlay(img: Image.Image) -> Image.Image:
    """Draw semi-transparent TikTok Japan right-rail & bottom caption safe-zone guides."""
    base = img.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    w, h = base.size

    # Bottom caption safe-zone tint (bottom 20%)
    y_bot = int(h * 0.80)
    draw.rectangle([0, y_bot, w, h], fill=(0, 0, 0, 68))
    draw.line([(0, y_bot), (w, y_bot)], fill=(255, 220, 80, 150), width=1)

    # Right interaction rail (x >= 84%, y = 46%..78%)
    rx = int(w * 0.88)
    r_rad = max(7, int(w * 0.042))
    for frac, label in ((0.50, "♥"), (0.59, "💬"), (0.68, "🔖"), (0.76, "↗")):
        cy = int(h * frac)
        draw.ellipse([rx - r_rad, cy - r_rad, rx + r_rad, cy + r_rad], fill=(20, 20, 24, 155), outline=(255, 255, 255, 190), width=1)
        draw.text((rx - 4, cy - 6), label[0] if label.isascii() else "o", fill=(255, 255, 255, 220))

    return Image.alpha_composite(base, overlay).convert("RGB")


def _fit_cover(img: Image.Image, tw: int, th: int) -> Image.Image:
    src_ratio = img.width / max(img.height, 1)
    dst_ratio = tw / max(th, 1)
    if src_ratio > dst_ratio:
        nh = th
        nw = int(th * src_ratio)
    else:
        nw = tw
        nh = int(tw / src_ratio)
    resized = img.resize((max(1, nw), max(1, nh)), Image.Resampling.LANCZOS)
    x0 = (resized.width - tw) // 2
    y0 = (resized.height - th) // 2
    return resized.crop((x0, y0, x0 + tw, y0 + th))


def _trim_to_width(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.ImageFont,
    max_w: int,
    vn_font: ImageFont.ImageFont | None = None,
) -> str:
    """Trim Latin/CJK/Vietnamese strings cleanly by true rendered pixel width (zero card overflow)."""
    text = _single_line(text)
    measure = (lambda s: _mixed_textlength(draw, s, font, vn_font)) if vn_font is not None else (lambda s: draw.textlength(s, font=font))
    if measure(text) <= max_w:
        return text
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if measure(text[:mid] + "…") <= max_w:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo] + "…"


def render_qc_board(
    items: list[dict[str, Any]],
    out_path: Path,
    title: str = "TOKYO STUDIO v7.0 — 60-SECOND VISUAL & MULTIMODAL QC BOARD",
    cols: int = 4,
) -> Path:
    """Render a clean multi-card PNG board comparing all channels at 35% mobile scale."""
    cols = max(1, min(cols, len(items) or 1))
    rows = (len(items) + cols - 1) // cols if items else 1

    card_w, card_h = 560, 740
    pad = 24
    header_h = 84
    canvas_w = pad + cols * (card_w + pad)
    canvas_h = header_h + pad + rows * (card_h + pad)

    canvas = Image.new("RGB", (canvas_w, canvas_h), (14, 16, 22))
    draw = ImageDraw.Draw(canvas)

    title_sz = 20 if cols < 2 else 28
    f_title, f_title_vn = _load_font(title_sz, bold=True), _load_latin_vn_font(title_sz, bold=True)
    f_h2, f_h2_vn = _load_font(20, bold=True), _load_latin_vn_font(20, bold=True)
    f_body, f_body_vn = _load_font(15, bold=False), _load_latin_vn_font(15, bold=False)
    f_small, f_small_vn = _load_font(13, bold=False), _load_latin_vn_font(13, bold=False)
    f_badge = _load_latin_vn_font(15, bold=True)

    # Header banner (strict width clip so 1-column boards never overflow right edge)
    draw.rectangle([0, 0, canvas_w, header_h], fill=(22, 26, 36))
    draw.rectangle([0, header_h - 3, canvas_w, header_h], fill=(220, 48, 60))
    header_clipped = _trim_to_width(draw, str(title), f_title, canvas_w - 2 * pad, vn_font=f_title_vn)
    _draw_mixed_text(draw, (pad, 26 if cols < 2 else 24), header_clipped, f_title, f_title_vn, fill=(246, 248, 252))

    verdict_colors = {
        "PASS": (22, 163, 74),
        "REVISE": (217, 119, 6),
        "KILL": (220, 38, 38),
    }

    for idx, item in enumerate(items):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (card_w + pad)
        y0 = header_h + pad + r * (card_h + pad)

        # Card surface
        draw.rounded_rectangle([x0, y0, x0 + card_w, y0 + card_h], radius=14, fill=(25, 29, 40), outline=(58, 66, 86), width=2)

        # Card title & verdict pill (width-clipped before pill at x0 + card_w - 116)
        label = str(item.get("label") or item.get("candidate_id") or f"Item {idx + 1}")
        verdict = str(item.get("verdict") or "REVISE").upper()
        v_col = verdict_colors.get(verdict, (100, 116, 139))

        clipped_label = _trim_to_width(draw, label, f_h2, card_w - 144, vn_font=f_h2_vn)
        _draw_mixed_text(draw, (x0 + 16, y0 + 14), clipped_label, f_h2, f_h2_vn, fill=(244, 247, 252))
        draw.rounded_rectangle([x0 + card_w - 116, y0 + 12, x0 + card_w - 14, y0 + 42], radius=8, fill=v_col)
        draw.text((x0 + card_w - 98, y0 + 17), verdict, fill=(255, 255, 255), font=f_badge)

        # Side-by-side miniature previews: Left = 35%-scale cover + TikTok overlay | Right = Mid-body frame
        pw, ph = 250, 444
        py0 = y0 + 54
        cover_path = Path(item["cover_path"]) if item.get("cover_path") else None
        video_path = Path(item["video_path"]) if item.get("video_path") else None
        dur_s = float(item.get("duration_s") or 0.0)

        cover_ok = False
        cover_landscape = False
        if cover_path and cover_path.is_file():
            try:
                with Image.open(cover_path) as raw_cov:
                    cov_rgb = raw_cov.convert("RGB")
                if cov_rgb.width > cov_rgb.height:
                    cover_landscape = True
                    cov = _fit_letterbox(cov_rgb, pw, ph)
                else:
                    cov = _fit_cover(cov_rgb, pw, ph)
                    cov = _draw_tiktok_mobile_overlay(cov)
                canvas.paste(cov, (x0 + 16, py0))
                cover_ok = True
            except Exception:
                cover_ok = False
        if not cover_ok:
            draw.rectangle([x0 + 16, py0, x0 + 16 + pw, py0 + ph], fill=(40, 44, 56))
            draw.text((x0 + 56, py0 + ph // 2), "Cover unavailable", fill=(160, 170, 190), font=f_small_vn)

        early_ts = min(12.0, max(1.0, dur_s * 0.25)) if dur_s > 0 else 12.0
        late_ts = max(early_ts + 2.0, min(dur_s - 4.0, dur_s * 0.68)) if dur_s > 20.0 else max(early_ts + 2.0, dur_s * 0.65)
        mid_im = _extract_mid_still(video_path, ts=early_ts) if video_path else None
        if mid_im is None and item.get("still_early_path") and Path(item["still_early_path"]).is_file():
            try:
                with Image.open(item["still_early_path"]) as _se:
                    mid_im = _se.convert("RGB")
            except Exception:
                mid_im = None
        if mid_im is not None:
            if mid_im.width > mid_im.height:
                # Long 16:9 video: stack TWO full-width uncropped 16:9 frames cleanly!
                draw.rectangle([x0 + 16 + pw + 24, py0, x0 + 16 + 2 * pw + 24, py0 + ph], fill=(18, 22, 32))
                sh_16x9 = int(round(pw * 9 / 16))
                top_f = mid_im.resize((pw, sh_16x9), Image.Resampling.LANCZOS)
                canvas.paste(top_f, (x0 + 16 + pw + 24, py0 + 44))
                draw.text((x0 + 16 + pw + 30, py0 + 22), f"16:9 Early Frame (t={early_ts:.0f}s)", fill=(180, 195, 220), font=f_small_vn)
                late_im = _extract_mid_still(video_path, ts=late_ts) if video_path else None
                if late_im is None and item.get("still_late_path") and Path(item["still_late_path"]).is_file():
                    try:
                        with Image.open(item["still_late_path"]) as _sl:
                            late_im = _sl.convert("RGB")
                    except Exception:
                        late_im = None
                if late_im is not None:
                    bot_f = late_im.resize((pw, sh_16x9), Image.Resampling.LANCZOS)
                    canvas.paste(bot_f, (x0 + 16 + pw + 24, py0 + 44 + sh_16x9 + 46))
                    draw.text((x0 + 16 + pw + 30, py0 + 44 + sh_16x9 + 24), f"16:9 Late Frame (t={late_ts:.0f}s)", fill=(180, 195, 220), font=f_small_vn)
            else:
                mid_fit = _fit_cover(mid_im, pw, ph)
                canvas.paste(mid_fit, (x0 + 16 + pw + 24, py0))
        else:
            draw.rectangle([x0 + 16 + pw + 24, py0, x0 + 16 + 2 * pw + 24, py0 + ph], fill=(35, 39, 52))
            draw.text((x0 + 16 + pw + 74, py0 + ph // 2), "No mid frame", fill=(160, 170, 190), font=f_small_vn)

        # Mini caption labels under previews
        left_lbl = "16:9 Cover (no 9:16)" if cover_landscape else "Cover @ 35% Mobile + Safe-Zone"
        draw.text((x0 + 16, py0 + ph + 4), left_lbl, fill=(156, 168, 192), font=f_small_vn)
        right_lbl = "16:9 Uncropped Early + Late" if (mid_im is not None and mid_im.width > mid_im.height) else f"Body Frame (t={early_ts:.0f}s)"
        draw.text((x0 + 16 + pw + 24, py0 + ph + 4), right_lbl, fill=(156, 168, 192), font=f_small_vn)

        # Metrics block (strict pixel-width clipping + mixed CJK/Vietnamese glyphs with zero tofu)
        my = py0 + ph + 28
        max_text_w = card_w - 32
        metrics_lines = item.get("lines") or []
        for li, line in enumerate(metrics_lines[:7]):
            col = (252, 165, 165) if ("FLAG" in line or "HIGH" in line or "KILL" in line or "GATES:" in line) else (224, 232, 245)
            if li == 0:
                col = (147, 197, 253)
            use_cjk, use_vn = (f_body, f_body_vn) if li < 2 else (f_small, f_small_vn)
            clipped = _trim_to_width(draw, str(line), use_cjk, max_text_w, vn_font=use_vn)
            _draw_mixed_text(draw, (x0 + 16, my + li * 23), clipped, use_cjk, use_vn, fill=col)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG")
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render Tokyo Studio v7.0 60-Second Visual QC Board")
    parser.add_argument("--packets-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--report", default="")
    parser.add_argument("--title", default="TOKYO STUDIO v7.0 — 60-SECOND VISUAL & MULTIMODAL QC BOARD")
    parser.add_argument("--cols", type=int, default=4)
    args = parser.parse_args(argv)

    pdir = Path(args.packets_dir)
    if args.report:
        rep_p = Path(args.report)
        if not rep_p.is_file():
            raise FileNotFoundError(f"--report file not found: {rep_p}")
        rep = json.loads(rep_p.read_text(encoding="utf-8")) or {}
    else:
        rep = {}
    agg_map = rep.get("aggregated") or {}
    obj_map = rep.get("objective") or {}
    rows_by_cid = {
        r["candidate_id"]: r
        for r in ((rep.get("summary") or {}).get("rows") or [])
        if isinstance(r, dict) and r.get("candidate_id")
    }

    items: list[dict[str, Any]] = []
    for sub in sorted(pdir.iterdir()):
        if not sub.is_dir():
            continue
        if not any((sub / fn).is_file() for fn in ("video.mp4", "qc_video.mp4", "cover.jpg", "cover_9x16.png", "meta.json", "script.txt")):
            continue
        cid = sub.name
        agg = agg_map.get(cid) or {}
        obj = obj_map.get(cid) or {}
        row = rows_by_cid.get(cid) or {}
        ebur = obj.get("ebur128") or {}
        pcm = obj.get("pcm_audio") or {}
        mot = obj.get("motion") or {}

        meta = json.loads((sub / "meta.json").read_text(encoding="utf-8")) if (sub / "meta.json").is_file() else {}
        meta_ch = meta.get("channel") or meta.get("channel_id") or ""
        if row:
            ch_lbl = row.get("channel") or meta_ch or cid
            iss_lbl = f" (#{row['issue']})" if row.get("issue") not in (None, "") else ""
            ch_tag = f"{ch_lbl}{iss_lbl} — {cid}"
        elif meta_ch and meta.get("issue"):
            ch_tag = f"{meta_ch} (#{meta['issue']}) — {meta.get('style', '')}"
        elif meta_ch and meta.get("style"):
            ch_tag = f"{meta_ch} — {meta.get('style', '')}"
        else:
            ch_tag = cid
        is_long = agg.get("format_kind") == "long_16x9"
        hold_lbl = "15s" if is_long else "3s"
        hold_val = agg.get("predicted_15s_hold_pct", agg.get("predicted_3s_hold_pct", "?")) if is_long else agg.get("predicted_3s_hold_pct", "?")
        lines = [
            f"Blind Panel: {agg.get('composite_score', '?')}/10 | Dir: {agg.get('director_score', '?')} | {hold_lbl}: {hold_val}% | Watch: {agg.get('predicted_avg_watch_s', '?')}s",
        ]
        if row:
            lines.append(
                f"REAL TikTok: {row.get('actual_views', '?')} views | Avg {row.get('actual_avg_watch_s', '?')}s | Full {row.get('actual_full_watch_pct', '?')}% | 3s {row.get('actual_hold_3s_pct', '?')}%"
            )
        lines.append(
            f"Audio: {ebur.get('integrated_lufs', '?')} LUFS | SNR {pcm.get('speech_to_bed_snr_db', '?')} dB | NoiseRisk: {agg.get('audio_noise_flag_risk', '?')}"
        )
        lines.append(
            f"Motion d0.6s={mot.get('delta_0_06s', '?')} | Dur {obj.get('duration_s', '?')}s | Save/Cmt {int(round(float(agg.get('save_or_comment_rate') or 0)*100))}% | AI {agg.get('avg_ai_smell', '?')}"
        )
        flags = agg.get("critical_flags") or []
        if flags:
            lines.append(f"FLAGS: {', '.join(str(x) for x in flags)}")
        failed_th = agg.get("failed_thresholds") or []
        if failed_th:
            lines.append(f"GATES: {', '.join(str(x) for x in failed_th)}")
        fixes = agg.get("top_3_fixes") or []
        if fixes:
            lines.append(f"Fix1: {str(fixes[0])}")

        cov_9x16 = sub / "cover_9x16.png"
        chosen_cover = cov_9x16 if cov_9x16.is_file() else (sub / "cover.jpg")
        chosen_video = (sub / "video.mp4") if (sub / "video.mp4").is_file() else (
            (sub / "qc_video.mp4") if (sub / "qc_video.mp4").is_file() else Path("")
        )
        still_early = (sub / "still_early.jpg") if (sub / "still_early.jpg").is_file() else (sub / "stills_sheet.jpg")
        still_late = (sub / "still_late.jpg") if (sub / "still_late.jpg").is_file() else Path("")
        items.append({
            "candidate_id": cid,
            "label": ch_tag,
            "verdict": agg.get("gate_verdict", "REVISE"),
            "cover_path": str(chosen_cover),
            "video_path": str(chosen_video) if chosen_video and chosen_video.is_file() else "",
            "still_early_path": str(still_early) if still_early.is_file() else "",
            "still_late_path": str(still_late) if still_late and still_late.is_file() else "",
            "duration_s": float(obj.get("duration_s") or 0.0),
            "lines": lines,
        })

    eff_cols = 3 if (args.cols == 4 and len(items) == 9) else args.cols
    out = render_qc_board(items, Path(args.out), title=args.title, cols=eff_cols)
    print(f"QC board saved: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
