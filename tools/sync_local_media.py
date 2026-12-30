"""Sync newly added/updated local `file:` or `music:file:` searches into `pictures/index.json` before render."""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from news.find import file_find, music_file, save_index  # noqa: E402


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
        qs = str(q).strip()
        if not qs.startswith(("file:", "music:file:")):
            continue
        # Always re-sync local repo assets into pictures/ so regenerated AI art or BGM at the same
        # stories/media/ path NEVER gets silently ignored by a stale renders/<story>/find/index.json.
        if qs.startswith("music:file:"):
            res = music_file(qs[len("music:file:"):].strip(), k, out)
        else:
            res = file_find(qs[len("file:"):].strip(), k, out)
        by_k[k] = {"k": k, "query": qs, "results": res}
        changed = True
    if changed:
        save_index([by_k[k] for k in sorted(by_k)], idx_p)
        print(f"sync_local_media: updated local entries in {idx_p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
