"""Sync newly added/updated local `file:` or `music:file:` searches into `pictures/index.json` before render."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from news.custom import search_parts  # noqa: E402
from news.find import Unusable, clear, file_find, music_file, save_index, sheet  # noqa: E402


def _write_github_env(key: str, value: str) -> None:
    env_path = os.environ.get("GITHUB_ENV")
    if not env_path:
        return
    clean = value.replace("\r", " ").replace("\n", " ").strip()
    try:
        with open(env_path, "a", encoding="utf-8") as fh:
            fh.write(f"{key}={clean}\n")
    except OSError:
        pass


def main() -> int:
    if len(sys.argv) != 3:
        sys.exit("usage: python tools/sync_local_media.py stories/<name>.json pictures")
    story_path = Path(sys.argv[1])
    out = Path(sys.argv[2])
    idx_p = out / "index.json"
    if not idx_p.is_file():
        return 0
    story = json.loads(story_path.read_text(encoding="utf-8"))
    idx = json.loads(idx_p.read_text(encoding="utf-8"))
    if not isinstance(idx, list):
        return 0
    by_k: dict[int, dict] = {}
    for pos, g in enumerate(idx, 1):
        if isinstance(g, dict):
            k_num = int(g.get("k") or pos)
            by_k[k_num] = g
    changed = False
    for k, q in enumerate(story.get("searches") or [], 1):
        raw_q = str(q)
        kind, words, _ = search_parts(raw_q)
        is_local_music = kind == "music" and words.startswith("file:")
        if kind != "file" and not is_local_music:
            continue
        # Always clear stale {k}-*.* / sheet_{k}.jpg and re-sync local repo assets into pictures/
        # so regenerated AI art, extension changes, or BGM at the same stories/media/ path NEVER
        # get silently ignored by a stale renders/<story>/find/index.json.
        clear(out, k, {})
        try:
            if is_local_music:
                res = music_file(words[len("file:"):].strip(), k, out)
            else:
                res = file_find(words.strip(), k, out)
        except (ValueError, Unusable) as exc:
            msg = f"thiếu hoặc lỗi file local trong stories/media/ ở mục tìm kiếm số {k}: {exc}"
            _write_github_env("WHY", msg)
            print(f"error: sync_local_media: {msg}", file=sys.stderr)
            return 1
        by_k[k] = {"k": k, "query": raw_q, "results": res}
        if res and not is_local_music:
            sheet(res, out, out / f"sheet_{k}.jpg")
        changed = True
    if changed:
        save_index([by_k[k] for k in sorted(by_k)], idx_p)
        _write_github_env("LOCAL_SYNCED", "yes")
        print(f"sync_local_media: updated local entries in {idx_p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
