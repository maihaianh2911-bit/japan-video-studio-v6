"""Regression tests for Cinema v6.0 footage cut-trimming & OCR pick-review guards (`tools/phase2_test.py`)."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from news import ocr_guard  # noqa: E402
from news.visuals import Footage  # noqa: E402


def _cjk_font(size=42):
    try:
        path = subprocess.run(
            ["fc-match", "-f", "%{file}", "Noto Sans CJK JP:style=Bold"],
            capture_output=True, text=True, check=False,
        ).stdout.strip()
        if path:
            return ImageFont.truetype(path, size)
    except Exception:
        pass
    for local_font in (ROOT / "fonts" / "MPLUS1p-Black.ttf", ROOT / "fonts" / "MPLUSRounded1c-ExtraBold.ttf"):
        if local_font.is_file():
            return ImageFont.truetype(str(local_font), size)
    return ImageFont.load_default(size)


def check_footage_scdet(td: Path):
    """Concatenate 1.3s pure red + 2.9s pure blue; `Footage` must isolate the 2.9s blue continuous shot (0 red frames)."""
    mp4 = td / "cut.mp4"
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-f", "lavfi", "-i", "color=c=red:s=320x240:r=25:d=1.3",
            "-f", "lavfi", "-i", "color=c=blue:s=320x240:r=25:d=2.9",
            "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(mp4),
        ],
        check=True,
    )
    ft = Footage(mp4, 0.0, 3.8, 320, 240)
    for probe_t in (0.05, 1.0, 2.0):
        fr = ft.at(probe_t, 3.8)
        r, _, b = fr.getpixel((fr.width // 2, fr.height // 2))
        assert b > 170 and r < 60, f"scdet leaked pre-cut red shot at t={probe_t}: RGB={(r, b)}"
    return mp4


def check_review_picks_video_and_ocr(td: Path, mp4: Path):
    """Verify `tools/review_picks.py` extracts `.mp4` mid-frame thumbnails and flags OCR watermarks when `rapidocr` is present."""
    find_dir, stills_dir, out_dir = td / "find", td / "stills", td / "out"
    find_dir.mkdir()
    stills_dir.mkdir()
    out_dir.mkdir()

    branded = Image.new("RGB", (920, 660), "white")
    draw = ImageDraw.Draw(branded)
    draw.text((60, 140), "PIXTA  gettyimages", font=_cjk_font(44), fill="black")
    branded.save(find_dir / "w1.jpg", quality=92)
    (find_dir / "v1.mp4").write_bytes(mp4.read_bytes())
    (find_dir / "index.json").write_text(
        json.dumps([
            {"query": "photo", "results": [{"file": "w1.jpg", "title": "Sample photo", "page": "https://example.com"}]},
            {"query": "clip", "results": [{"file": "v1.mp4", "title": "Sample video", "page": "https://example.com"}]},
        ]),
        encoding="utf-8",
    )
    story_json = td / "story.json"
    story_json.write_text(
        json.dumps(
            {
                "style": "magazine",
                "scenes": [
                    {
                        "label": "Hook",
                        "headline": "テスト見出し",
                        "lines": ["テストのナレーション行です。"],
                        "photo": [{"pick": "w1"}, {"pick": "v1"}],
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    subprocess.run(
        [sys.executable, str(ROOT / "tools/review_picks.py"), str(story_json), str(find_dir), str(stills_dir), str(out_dir)],
        check=True,
    )
    with Image.open(out_dir / "review-1.jpg") as sheet:
        px_r, _, px_b = sheet.getpixel((450, 650))
    assert px_b > 150 and px_r < 80, f"expected extracted blue video mid-frame in review-1.jpg, got RGB={(px_r, px_b)}"

    md = (out_dir / "review.md").read_text(encoding="utf-8")
    if ocr_guard._engine() is not None:
        assert "OCR WATERMARK (PIXTA)" in md, f"expected PIXTA OCR warning in review.md:\n{md}"


def main():
    with tempfile.TemporaryDirectory(prefix="phase2-test-") as td_str:
        td = Path(td_str)
        mp4 = check_footage_scdet(td)
        check_review_picks_video_and_ocr(td, mp4)
    print("phase2_test: all active Cinema v6.0 footage scdet & OCR checks passed.")


if __name__ == "__main__":
    main()
