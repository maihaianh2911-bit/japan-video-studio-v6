"""Map Engine v9.0 — Deterministic Builder for Compressed Japan Geo Data Packs (`tools/build_geo_packs.py`).

Generates three lightweight, commercial-safe compressed vector packs under `news/data/`:
  1. `japan_railways.json.gz` — Real station-to-station waypoints for Japan's Shinkansen & key JR lines (OSM/GSI coords).
  2. `japan_faults.json.gz` — Major tectonic lines, subduction trenches, active fault belts & active volcanoes (J-SHIS/JMA).
  3. `japan_old_provinces.json.gz` — Historical Edo-era provinces (`令制国`) & regional splits clipped seamlessly from
     `news/data/japan_prefs.json.gz` coastlines so adjacent subregions meet with zero gaps.
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "news" / "data"


def _clip_halfplane(ring: list, a: float, b: float, c: float) -> list:
    """Keep points satisfying `a * lon + b * lat + c >= 0` using exact Sutherland-Hodgman polygon clipping."""
    if len(ring) < 3:
        return []
    out: list = []
    n = len(ring)
    for i in range(n):
        p1 = ring[i]
        p2 = ring[(i + 1) % n]
        v1 = a * p1[0] + b * p1[1] + c
        v2 = a * p2[0] + b * p2[1] + c
        in1, in2 = (v1 >= 0.0), (v2 >= 0.0)
        if in1:
            out.append(p1)
        if in1 != in2 and abs(v1 - v2) > 1e-12:
            t = v1 / (v1 - v2)
            out.append([round(p1[0] + t * (p2[0] - p1[0]), 5), round(p1[1] + t * (p2[1] - p1[1]), 5)])
    return out if len(out) >= 3 else []


def _clip_rings(rings: list, planes: list[tuple[float, float, float]]) -> list:
    res = []
    for ring in rings:
        pts = list(ring)
        for a, b, c in planes:
            pts = _clip_halfplane(pts, a, b, c)
            if not pts:
                break
        if len(pts) >= 3:
            res.append(pts)
    return res


RAILWAYS: dict[str, dict] = {
    "tokaido_shinkansen": {
        "name_ja": "東海道新幹線",
        "color": "#2563eb",
        "path": [
            [139.7671, 35.6812], [139.7387, 35.6285], [139.6176, 35.5075], [139.1558, 35.2562],
            [139.0777, 35.1037], [138.9107, 35.1269], [138.6634, 35.1422], [138.3890, 34.9717],
            [138.0149, 34.7692], [137.7347, 34.7038], [137.3818, 34.7629], [137.0609, 34.9690],
            [136.8815, 35.1709], [136.6852, 35.3159], [136.2896, 35.3145], [135.7588, 34.9858],
            [135.5003, 34.7335],
        ],
    },
    "sanyo_shinkansen": {
        "name_ja": "山陽新幹線",
        "color": "#1d4ed8",
        "path": [
            [135.5003, 34.7335], [135.1955, 34.7067], [134.9612, 34.6669], [134.6904, 34.8273],
            [134.4741, 34.8180], [133.9182, 34.6665], [133.7609, 34.6048], [133.3614, 34.4892],
            [133.1829, 34.4293], [133.0825, 34.4002], [132.7429, 34.3910], [132.4757, 34.3977],
            [132.1869, 34.1643], [131.8027, 34.0510], [131.3975, 34.0933], [131.1819, 34.0315],
            [130.9482, 34.0061], [130.8825, 33.8867], [130.4207, 33.5900],
        ],
    },
    "tohoku_shinkansen": {
        "name_ja": "東北新幹線",
        "color": "#22c55e",
        "path": [
            [139.7671, 35.6812], [139.7774, 35.7141], [139.6238, 35.9063], [139.8065, 36.3130],
            [139.8984, 36.5590], [140.0209, 36.9317], [140.1886, 37.1228], [140.3886, 37.3982],
            [140.4593, 37.7541], [140.6317, 38.0061], [140.8824, 38.2601], [140.9673, 38.5707],
            [141.0749, 38.7484], [141.1387, 38.9268], [141.1456, 39.1449], [141.1223, 39.2820],
            [141.1727, 39.4086], [141.1363, 39.7016], [141.2179, 39.9746], [141.2856, 40.2598],
            [141.4310, 40.5090], [141.1536, 40.7195], [140.6934, 40.8275],
        ],
    },
    "hokkaido_shinkansen": {
        "name_ja": "北海道新幹線",
        "color": "#10b981",
        "path": [
            [140.6934, 40.8275], [140.5171, 41.1444], [140.3712, 41.3200], [140.4153, 41.6050],
            [140.6484, 41.9046],
        ],
    },
    "akita_shinkansen": {
        "name_ja": "秋田新幹線",
        "color": "#ef4444",
        "path": [
            [141.1363, 39.7016], [140.9718, 39.6960], [140.7224, 39.7000], [140.5703, 39.5919],
            [140.4792, 39.4655], [140.1297, 39.7169],
        ],
    },
    "joetsu_shinkansen": {
        "name_ja": "上越新幹線",
        "color": "#f97316",
        "path": [
            [139.6238, 35.9063], [139.3897, 36.1397], [139.1820, 36.2194], [139.0127, 36.3225],
            [138.9767, 36.6931], [138.8099, 36.9362], [138.9225, 37.1667], [138.8539, 37.4479],
            [138.9383, 37.6484], [139.0612, 37.9120],
        ],
    },
    "hokuriku_shinkansen": {
        "name_ja": "北陸新幹線",
        "color": "#38bdf8",
        "path": [
            [139.0127, 36.3225], [138.6352, 36.3426], [138.4628, 36.2779], [138.2498, 36.3964],
            [138.1886, 36.6431], [138.3586, 36.8453], [138.2636, 37.0811], [137.8617, 37.0436],
            [137.4820, 36.8744], [137.2131, 36.7014], [137.0156, 36.7267], [136.6479, 36.5781],
            [136.4533, 36.4017], [136.3511, 36.3198], [136.2356, 36.2169], [136.2233, 36.0621],
            [136.1835, 35.8990], [136.0764, 35.6454],
        ],
    },
    "kyushu_shinkansen": {
        "name_ja": "九州新幹線",
        "color": "#e11d48",
        "path": [
            [130.4207, 33.5900], [130.5177, 33.3694], [130.5015, 33.3199], [130.4910, 33.1782],
            [130.4930, 33.0300], [130.6594, 32.9296], [130.6887, 32.7904], [130.6345, 32.5172],
            [130.4292, 32.2123], [130.3580, 32.0897], [130.3125, 31.8132], [130.5416, 31.5838],
        ],
    },
    "joban_line": {
        "name_ja": "常磐線（直流・交流境界）",
        "color": "#38bdf8",
        "path": [
            [139.7774, 35.7141], [139.8047, 35.7497], [139.9006, 35.7845], [139.9708, 35.8622],
            [140.0632, 35.8964], [140.1456, 35.9293], [140.1930, 36.0789], [140.2816, 36.1897],
            [140.4760, 36.3706], [140.6606, 36.5908], [140.8920, 37.0581],
        ],
    },
    "keiyo_line": {
        "name_ja": "京葉線",
        "color": "#dc2626",
        "path": [
            [139.7671, 35.6812], [139.7966, 35.6626], [139.8180, 35.6562], [139.8266, 35.6458],
            [139.8617, 35.6443], [139.8837, 35.6361], [139.9125, 35.6500], [139.9612, 35.6833],
            [140.0422, 35.6484], [140.1306, 35.5818],
        ],
    },
}

FAULTS_AND_VOLCANOES: dict[str, dict] = {
    "faults": {
        "itoigawa_shizuoka": {
            "name_ja": "糸魚川静岡構造線（フォッサマグナ西縁）",
            "color": "#ff3b30",
            "path": [
                [137.861, 37.043], [137.865, 36.705], [137.855, 36.490], [137.955, 36.235],
                [138.110, 36.045], [138.305, 35.815], [138.435, 35.640], [138.455, 35.355],
                [138.405, 35.015], [138.380, 34.930],
            ],
        },
        "fossa_magna_east": {
            "name_ja": "柏崎千葉構造線（フォッサマグナ東縁）",
            "color": "#fb923c",
            "path": [
                [138.555, 37.365], [138.890, 36.980], [139.150, 36.520], [139.480, 36.180],
                [139.880, 35.820], [140.125, 35.605], [140.320, 35.380],
            ],
        },
        "median_tectonic_line": {
            "name_ja": "中央構造線断層帯",
            "color": "#ff3b30",
            "path": [
                [138.110, 36.045], [137.960, 35.580], [137.550, 35.020], [136.980, 34.620],
                [136.320, 34.460], [135.720, 34.360], [135.160, 34.230], [134.550, 34.120],
                [133.900, 34.020], [133.150, 33.910], [132.400, 33.580], [131.650, 33.240],
                [130.820, 32.780],
            ],
        },
        "nankai_trough": {
            "name_ja": "南海トラフ",
            "color": "#ef4444",
            "path": [
                [138.620, 34.920], [138.300, 34.350], [137.550, 33.720], [136.450, 33.180],
                [135.300, 32.850], [134.150, 32.600], [133.050, 32.220], [132.100, 31.680],
                [131.550, 31.020],
            ],
        },
        "sagami_trough": {
            "name_ja": "相模トラフ",
            "color": "#f97316",
            "path": [
                [139.180, 35.280], [139.460, 35.100], [139.780, 34.900], [140.250, 34.660],
                [140.950, 34.350], [141.750, 34.150],
            ],
        },
        "japan_trench": {
            "name_ja": "日本海溝",
            "color": "#dc2626",
            "path": [
                [144.450, 41.200], [144.280, 39.850], [144.080, 38.400], [143.750, 37.100],
                [143.250, 35.950], [142.300, 34.700],
            ],
        },
    },
    "volcanoes": {
        "fuji": {"name_ja": "富士山", "at": [138.7274, 35.3606], "elev_m": 3776},
        "sakurajima": {"name_ja": "桜島", "at": [130.6572, 31.5850], "elev_m": 1117},
        "aso": {"name_ja": "阿蘇山", "at": [131.1040, 32.8842], "elev_m": 1592},
        "asama": {"name_ja": "浅間山", "at": [138.5230, 36.4063], "elev_m": 2568},
        "unzen": {"name_ja": "雲仙岳", "at": [130.2990, 32.7614], "elev_m": 1483},
        "ontake": {"name_ja": "御嶽山", "at": [137.4803, 35.8928], "elev_m": 3067},
        "hakone": {"name_ja": "箱根山", "at": [139.0208, 35.2333], "elev_m": 1438},
    },
}


def build_old_provinces(prefs: dict) -> dict:
    """Clip clean Edo-era `令制国` / regional polygons directly from `japan_prefs.json.gz`."""
    out: dict[str, list] = {}
    # Aichi -> 尾張国 (west of Sakai River ~ lon 137.04) vs 三河国 (east)
    aichi = prefs.get("愛知県", [])
    out["尾張国"] = _clip_rings(aichi, [(-1.0, 0.0, 137.04)])
    out["三河国"] = _clip_rings(aichi, [(1.0, 0.0, -137.04)])
    # Shizuoka -> 遠江国 (west of Oi River ~ lon 138.22), 駿河国 (central), 伊豆国 (Izu Peninsula east of 138.82)
    shizu = prefs.get("静岡県", [])
    out["遠江国"] = _clip_rings(shizu, [(-1.0, 0.0, 138.22)])
    out["駿河国"] = _clip_rings(shizu, [(1.0, 0.0, -138.22), (-1.0, 0.0, 138.82)])
    out["伊豆国"] = _clip_rings(shizu, [(1.0, 0.0, -138.82)])
    # Yamaguchi -> 長門国 (west/north) vs 周防国 (east/south)
    yama = prefs.get("山口県", [])
    out["長門国"] = _clip_rings(yama, [(-1.0, 0.35, 131.52 - 0.35 * 34.18)])
    out["周防国"] = _clip_rings(yama, [(1.0, -0.35, -(131.52 - 0.35 * 34.18))])
    # Fukui -> 越前国 (north/east of Tsuruga/Kinome pass) vs 若狭国 (west)
    fukui = prefs.get("福井県", [])
    out["越前国"] = _clip_rings(fukui, [(1.0, 0.0, -136.04)])
    out["若狭国"] = _clip_rings(fukui, [(-1.0, 0.0, 136.04)])
    # Aomori -> 津軽 (west of Natsudomari lon 140.95) vs 南部 (east)
    aomori = prefs.get("青森県", [])
    out["津軽"] = _clip_rings(aomori, [(-1.0, 0.0, 140.95)])
    out["南部"] = _clip_rings(aomori, [(1.0, 0.0, -140.95)])
    # Hokkaido -> 道南 (south of lat 42.65 & west of lon 141.35) vs 道央/道北/道東
    hok = prefs.get("北海道", [])
    out["道南"] = _clip_rings(hok, [(0.0, -1.0, 42.65), (-1.0, 0.0, 141.35)])
    out["道央"] = _clip_rings(hok, [(0.0, 1.0, -42.35), (0.0, -1.0, 43.95), (-1.0, 0.0, 142.85)])
    out["道北"] = _clip_rings(hok, [(0.0, 1.0, -43.95), (-1.0, 0.0, 143.20)])
    out["道東"] = _clip_rings(hok, [(1.0, 0.0, -142.85)])
    # Fukushima -> 会津 (west of 140.18), 中通り (140.18..140.72), 浜通り (east of 140.72)
    fuku = prefs.get("福島県", [])
    out["会津"] = _clip_rings(fuku, [(-1.0, 0.0, 140.18)])
    out["中通り"] = _clip_rings(fuku, [(1.0, 0.0, -140.18), (-1.0, 0.0, 140.72)])
    out["浜通り"] = _clip_rings(fuku, [(1.0, 0.0, -140.72)])
    # Kagoshima -> 薩摩国 (west of 130.65) vs 大隅国 (east)
    kago = prefs.get("鹿児島県", [])
    out["薩摩国"] = _clip_rings(kago, [(-1.0, 0.0, 130.65), (0.0, 1.0, -30.90)])
    out["大隅国"] = _clip_rings(kago, [(1.0, 0.0, -130.65), (0.0, 1.0, -30.90)])
    # Okayama -> 備前 (SE), 備中 (SW), 美作 (North lat >= 34.95)
    oka = prefs.get("岡山県", [])
    out["美作国"] = _clip_rings(oka, [(0.0, 1.0, -34.95)])
    out["備前国"] = _clip_rings(oka, [(0.0, -1.0, 34.95), (1.0, 0.0, -133.86)])
    out["備中国"] = _clip_rings(oka, [(0.0, -1.0, 34.95), (-1.0, 0.0, 133.86)])
    # Classic 1-to-1 historical aliases for Sengoku / Bakumatsu battle maps (`K16`)
    for old_name, pref_name in (
        ("美濃国", "岐阜県"), ("近江国", "滋賀県"), ("甲斐国", "山梨県"), ("信濃国", "長野県"),
        ("越後国", "新潟県"), ("安芸国", "広島県"), ("土佐国", "高知県"), ("伊予国", "愛媛県"),
        ("讃岐国", "香川県"), ("阿波国", "徳島県"), ("大和国", "奈良県"), ("紀伊国", "和歌山県"),
        ("山城国", "京都府"), ("武蔵国", "東京都"), ("相模国", "神奈川県"),
    ):
        if pref_name in prefs:
            out[old_name] = prefs[pref_name]
    return out


def main() -> int:
    with gzip.open(DATA_DIR / "japan_prefs.json.gz", "rt", encoding="utf-8") as fh:
        prefs = json.load(fh)
    old_provs = build_old_provinces(prefs)
    for fname, obj in (
        ("japan_railways.json.gz", RAILWAYS),
        ("japan_faults.json.gz", FAULTS_AND_VOLCANOES),
        ("japan_old_provinces.json.gz", old_provs),
    ):
        dst = DATA_DIR / fname
        with gzip.open(dst, "wt", encoding="utf-8", compresslevel=9) as fh:
            json.dump(obj, fh, ensure_ascii=False, separators=(",", ":"))
        print(f"Wrote {dst.name}: {dst.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
