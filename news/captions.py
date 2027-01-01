"""The posting caption of a video: captions/<story name>.txt, published as <name>/caption.txt beside video.mp4.

python -m news.captions captions/<name>.txt   checks one caption file (no other dependency than Python)

Format (owner, 16/11/2026), UTF-8, Japanese, at most 2000 characters:
    line 1        a hook title, at most 80 characters, true to the script
    lines 2-5     2 to 4 short sentences on the video (one block, no blank line inside)
    blank line
    (optional)    a note of 1 to 3 lines, each starting with ※, then a blank line: the correction of a video that tells
                  a rumour (owner, 19/11/2026: rumours may be told on every channel, corrected in the caption), e.g.
                  ※動画内の〇〇の話は噂として伝えられているもので、事実とは確認されていません。
    one line      4 to 6 hashtags (3-4 broad channel tags + 1-2 video-specific tags; legacy up to 8 allowed)
    blank line
    last line     the credit line, starting with 画像出典 (Cinema v5.1: clean native Japanese attribution such as
                  画像出典: イメージ画像・公的資料より作成 or 画像出典: Wikimedia Commons・国土地理院 — never leak
                  internal filename credits.txt on date >= 2027-01-01; say 元動画 when source video frames are used)
"""
from pathlib import Path
import re
import sys

LIMIT, TITLE_LIMIT = 2000, 80
HASHTAG = re.compile(r"^#[^\s#]+$")
NOTE = "※"


def caption_path(story_path):
    """captions/<name>.txt of stories/<name>.json (the folders sit side by side in the repository)."""
    story_path = Path(story_path)
    return story_path.parent.parent / "captions" / f"{story_path.stem}.txt"


def problems(text):
    """The problems of a caption (empty when it is usable).

    Supports both classic 3-block captions (title+sentences / #hashtags / 画像出典) and Cinema v8.2
    LAW-12 Bucket B multi-block captions (title + body/checklist/※ footnote blocks / #hashtags / 画像出典).
    """
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    found = []
    if len(text) > LIMIT:
        found.append(f"the caption has {len(text)} characters, at most {LIMIT}")
    blocks = [block.strip("\n") for block in re.split(r"\n[ \t　]*\n", text.strip("\n")) if block.strip()]
    if len(blocks) < 3:
        return found + [f"the caption must have >= 3 blocks separated by blank lines (title+body / hashtags / "
                        f"credit line; LAW-12 detail or {NOTE} note blocks may sit between body and hashtags), "
                        f"found {len(blocks)}"]
    credit = blocks[-1]
    tags = blocks[-2]
    body_blocks = blocks[:-2]
    head = body_blocks[0]
    lines = head.split("\n")
    title, sentences = lines[0].strip(), [line for line in lines[1:] if line.strip()]
    if not title:
        found.append("line 1 (the title) is empty")
    elif len(title) > TITLE_LIMIT:
        found.append(f"line 1 (the title) has {len(title)} characters, at most {TITLE_LIMIT}")
    all_body_lines = list(sentences)
    for extra_b in body_blocks[1:]:
        all_body_lines.extend([ln for ln in extra_b.split("\n") if ln.strip()])
    if not all_body_lines:
        found.append("after the title come body sentences or notes, found 0 lines")
    words = tags.split()
    if "\n" in tags.strip() or not words or not all(HASHTAG.match(word) for word in words):
        found.append(f"the hashtags are one line of #words separated by spaces, got {tags!r}")
    elif not 3 <= len(words) <= 8:
        found.append(f"3 to 8 hashtags, found {len(words)}")
    elif len(set(words)) != len(words):
        found.append("a hashtag appears twice")
    if "\n" in credit or not credit.startswith("画像出典"):
        found.append(f"the last line is the credit line, starting with 画像出典, got {credit!r}")
    return found


def check(path):
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return [f"{path}: not UTF-8"]
    return [f"{path}: {problem}" for problem in problems(text)]


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python -m news.captions captions/<name>.txt")
    found = check(sys.argv[1])
    if found:
        sys.exit("error: " + "\n  - ".join([f"{len(found)} caption problem(s):"] + found))
    print(f"{sys.argv[1]}: OK")


if __name__ == "__main__":
    main()
