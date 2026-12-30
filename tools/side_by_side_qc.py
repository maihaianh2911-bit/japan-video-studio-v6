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
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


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


def _trim_to_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_w: int) -> str:
    """Trim Latin/CJK/Vietnamese strings cleanly by true rendered pixel width (zero card overflow)."""
    if draw.textlength(text, font=font) <= max_w:
        return text
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if draw.textlength(text[:mid] + "…", font=font) <= max_w:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo] + "…"


def render_qc_board(
    items: list[dict[str, Any]],
    out_path: Path,
    title: str = "TOKYO STUDIO v6.0 — 60-SECOND VISUAL & MULTIMODAL QC BOARD",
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

    f_title = _load_font(28, bold=True)
    f_h2 = _load_font(20, bold=True)
    f_body = _load_font(15, bold=False)
    f_small = _load_font(13, bold=False)
    f_badge = _load_font(15, bold=True)

    # Header banner
    draw.rectangle([0, 0, canvas_w, header_h], fill=(22, 26, 36))
    draw.rectangle([0, header_h - 3, canvas_w, header_h], fill=(220, 48, 60))
    draw.text((pad, 24), title, fill=(246, 248, 252), font=f_title)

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

        # Card title & verdict pill
        label = str(item.get("label") or item.get("candidate_id") or f"Item {idx + 1}")
        verdict = str(item.get("verdict") or "REVISE").upper()
        v_col = verdict_colors.get(verdict, (100, 116, 139))

        draw.text((x0 + 16, y0 + 14), label[:34], fill=(244, 247, 252), font=f_h2)
        draw.rounded_rectangle([x0 + card_w - 116, y0 + 12, x0 + card_w - 14, y0 + 42], radius=8, fill=v_col)
        draw.text((x0 + card_w - 98, y0 + 17), verdict, fill=(255, 255, 255), font=f_badge)

        # Side-by-side miniature previews: Left = 35%-scale cover + TikTok overlay | Right = Mid-body frame
        pw, ph = 250, 444
        py0 = y0 + 54
        cover_path = Path(item["cover_path"]) if item.get("cover_path") else None
        video_path = Path(item["video_path"]) if item.get("video_path") else None

        if cover_path and cover_path.is_file():
            cov = _fit_cover(Image.open(cover_path).convert("RGB"), pw, ph)
            cov = _draw_tiktok_mobile_overlay(cov)
            canvas.paste(cov, (x0 + 16, py0))
        else:
            draw.rectangle([x0 + 16, py0, x0 + 16 + pw, py0 + ph], fill=(40, 44, 56))

        mid_im = _extract_mid_still(video_path, ts=12.0) if video_path else None
        if mid_im is not None:
            if mid_im.width > mid_im.height:
                # Long 16:9 video: stack TWO full-width uncropped 16:9 frames (t=12s + t=180s) cleanly!
                draw.rectangle([x0 + 16 + pw + 24, py0, x0 + 16 + 2 * pw + 24, py0 + ph], fill=(18, 22, 32))
                sh_16x9 = int(round(pw * 9 / 16))
                top_f = mid_im.resize((pw, sh_16x9), Image.Resampling.LANCZOS)
                canvas.paste(top_f, (x0 + 16 + pw + 24, py0 + 44))
                draw.text((x0 + 16 + pw + 30, py0 + 22), "16:9 Early Frame (t=12s)", fill=(180, 195, 220), font=f_small)
                late_im = _extract_mid_still(video_path, ts=180.0) if video_path else None
                if late_im is not None:
                    bot_f = late_im.resize((pw, sh_16x9), Image.Resampling.LANCZOS)
                    canvas.paste(bot_f, (x0 + 16 + pw + 24, py0 + 44 + sh_16x9 + 46))
                    draw.text((x0 + 16 + pw + 30, py0 + 44 + sh_16x9 + 24), "16:9 Late Frame (t=180s)", fill=(180, 195, 220), font=f_small)
            else:
                mid_fit = _fit_cover(mid_im, pw, ph)
                canvas.paste(mid_fit, (x0 + 16 + pw + 24, py0))
        else:
            draw.rectangle([x0 + 16 + pw + 24, py0, x0 + 16 + 2 * pw + 24, py0 + ph], fill=(35, 39, 52))
            draw.text((x0 + 16 + pw + 74, py0 + ph // 2), "No mid frame", fill=(160, 170, 190), font=f_small)

        # Mini caption labels under previews
        draw.text((x0 + 16, py0 + ph + 4), "Cover @ 35% Mobile + Safe-Zone", fill=(156, 168, 192), font=f_small)
        right_lbl = "16:9 Uncropped Early + Late" if (mid_im is not None and mid_im.width > mid_im.height) else "Body Frame (t=12s)"
        draw.text((x0 + 16 + pw + 24, py0 + ph + 4), right_lbl, fill=(156, 168, 192), font=f_small)

        # Metrics block (strict pixel-width clipping so CJK & Vietnamese never overflow card edge)
        my = py0 + ph + 28
        max_text_w = card_w - 32
        metrics_lines = item.get("lines") or []
        for li, line in enumerate(metrics_lines[:7]):
            col = (252, 165, 165) if ("FLAG" in line or "HIGH" in line or "KILL" in line) else (224, 232, 245)
            if li == 0:
                col = (147, 197, 253)
            use_font = f_body if li < 2 else f_small
            clipped = _trim_to_width(draw, str(line), use_font, max_text_w)
            draw.text((x0 + 16, my + li * 23), clipped, fill=col, font=use_font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG")
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render Tokyo Studio v6.0 60-Second Visual QC Board")
    parser.add_argument("--packets-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--report", default="")
    parser.add_argument("--title", default="TOKYO STUDIO v6.0 — 60-SECOND VISUAL & MULTIMODAL QC BOARD")
    parser.add_argument("--cols", type=int, default=4)
    args = parser.parse_args(argv)

    pdir = Path(args.packets_dir)
    rep = json.loads(Path(args.report).read_text(encoding="utf-8")) if args.report and Path(args.report).is_file() else {}
    agg_map = rep.get("aggregated", {})
    obj_map = rep.get("objective", {})
    rows_by_cid = {r["candidate_id"]: r for r in rep.get("summary", {}).get("rows", [])}

    items: list[dict[str, Any]] = []
    for sub in sorted(pdir.iterdir()):
        if not sub.is_dir():
            continue
        cid = sub.name
        agg = agg_map.get(cid, {})
        obj = obj_map.get(cid, {})
        row = rows_by_cid.get(cid, {})
        ebur = obj.get("ebur128", {})
        pcm = obj.get("pcm_audio", {})
        mot = obj.get("motion", {})

        meta = json.loads((sub / "meta.json").read_text(encoding="utf-8")) if (sub / "meta.json").is_file() else {}
        if row:
            ch_tag = f"{row['channel']} (#{row['issue']}) — {cid}"
        elif meta.get("channel") and meta.get("issue"):
            ch_tag = f"{meta['channel']} (#{meta['issue']}) — {meta.get('style', '')}"
        else:
            ch_tag = cid
        hold_lbl = "15s" if agg.get("format_kind") == "long_16x9" else "3s"
        lines = [
            f"Blind Panel: {agg.get('composite_score', '?')}/10 | Dir: {agg.get('director_score', '?')} | {hold_lbl}: {agg.get('predicted_3s_hold_pct', '?')}% | Watch: {agg.get('predicted_avg_watch_s', '?')}s",
        ]
        if row:
            lines.append(
                f"REAL TikTok: {row['actual_views']} views | Avg {row['actual_avg_watch_s']}s | Full {row['actual_full_watch_pct']}% | 3s {row['actual_hold_3s_pct']}%"
            )
        lines.append(
            f"Audio: {ebur.get('integrated_lufs', '?')} LUFS | SNR {pcm.get('speech_to_bed_snr_db', '?')} dB | NoiseRisk: {agg.get('audio_noise_flag_risk', '?')}"
        )
        lines.append(
            f"Motion d0.6s={mot.get('delta_0_06s', '?')} | Dur {obj.get('duration_s', '?')}s | Save/Cmt {int(round(float(agg.get('save_or_comment_rate') or 0)*100))}% | AI {agg.get('avg_ai_smell', '?')}"
        )
        flags = agg.get("critical_flags") or []
        if flags:
            lines.append(f"FLAGS: {', '.join(flags)[:62]}")
        failed_th = agg.get("failed_thresholds") or []
        if failed_th and not flags:
            lines.append(f"GATES: {', '.join(failed_th)[:62]}")
        fixes = agg.get("top_3_fixes") or []
        if fixes:
            lines.append(f"Fix1: {str(fixes[0])[:62]}")

        cov_9x16 = sub / "cover_9x16.png"
        chosen_cover = cov_9x16 if cov_9x16.is_file() else (sub / "cover.jpg")
        items.append({
            "candidate_id": cid,
            "label": ch_tag,
            "verdict": agg.get("gate_verdict", "REVISE"),
            "cover_path": str(chosen_cover),
            "video_path": str(sub / "video.mp4"),
            "lines": lines,
        })

    eff_cols = 3 if (args.cols == 4 and len(items) == 9) else args.cols
    out = render_qc_board(items, Path(args.out), title=args.title, cols=eff_cols)
    print(f"QC board saved: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
