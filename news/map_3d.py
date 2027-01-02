"""Map Engine v9.0 — 9:16 3D Shaded Relief, Extruded Terrain Blocks, Historical 1974–78 Ortho & DEM Flood Sim.

All Japanese basemaps use Geospatial Information Authority of Japan (国土地理院 / GSI) public XYZ tiles,
which are 100% free for commercial use under the Japan Government Public Data License 1.0 with citation:
  - `seamlessphoto`: Modern high-resolution aerial/satellite orthoimagery
  - `ort_old10`: 1974–1978 historical aerial photography (for "then vs. now" comparisons)
  - `dem_png` / `demgm_png`: Elevation PNG tiles decoded to float32 meters
  - `relief`: Hypsometric color elevation relief
  - `pale`: Clean vector water-mask aid (combined with DEM nodata so modern labels never leak)
Non-Japan global views use Esri World Imagery + GSI global DEM (`demgm_png`).
"""
from __future__ import annotations

import concurrent.futures
from io import BytesIO
import math
import os
from pathlib import Path
from urllib.request import Request, urlopen

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

try:
    import cv2 as _cv2
except Exception:
    _cv2 = None

W, H = 1080, 1920
TILES_CACHE = Path(os.environ.get("CHIRI_TILE_CACHE", Path.home() / ".cache" / "news-chiri-tiles"))
UA = "JapanVideoStudio-v9/1.0 (GSI-OSM-Commercial-Compliant)"


def lonlat_to_tile_xy(lon: float, lat: float, z: int) -> tuple[float, float]:
    n = 2.0 ** z
    x = (lon + 180.0) / 360.0 * n
    lr = math.radians(max(-85.05, min(85.05, lat)))
    y = (1.0 - math.asinh(math.tan(lr)) / math.pi) / 2.0 * n
    return x, y


def _fetch_raw_tile(url: str, cache_path: Path) -> bytes | None:
    if cache_path.exists() and cache_path.stat().st_size > 250:
        return cache_path.read_bytes()
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(2):
        try:
            req = Request(url, headers={"User-Agent": UA})
            with urlopen(req, timeout=8) as r:
                data = r.read()
            if len(data) > 250:
                cache_path.write_bytes(data)
                return data
        except Exception:
            pass
    return None


def fetch_gsi_or_esri_tile(z: int, tx: int, ty: int, source: str = "gsi") -> Image.Image:
    """Fetch commercial-safe aerial/historical/relief tile with disk cache and clean fallback."""
    TILES_CACHE.mkdir(parents=True, exist_ok=True)
    src = str(source or "gsi").strip().lower()
    # Reuse chiri.py's battle-tested aerial tile fetcher for standard GSI/Esri imagery
    if src in ("gsi", "esri"):
        try:
            from . import chiri as _ch
            return _ch.fetch_aerial_tile(z, tx, ty, source=src)
        except Exception:
            pass
    ext = "png" if src in ("gsi_relief", "gsi_pale") else "jpg"
    cache = TILES_CACHE / f"v9_{src}_{z}_{tx}_{ty}.{ext}"

    if src == "gsi_old":
        urls = [
            f"https://cyberjapandata.gsi.go.jp/xyz/ort_old10/{z}/{tx}/{ty}.jpg",
            f"https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/{z}/{tx}/{ty}.jpg",
        ]
    elif src == "gsi_relief":
        urls = [
            f"https://cyberjapandata.gsi.go.jp/xyz/relief/{z}/{tx}/{ty}.png",
            f"https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/{z}/{tx}/{ty}.jpg",
        ]
    elif src == "gsi_pale":
        urls = [f"https://cyberjapandata.gsi.go.jp/xyz/pale/{z}/{tx}/{ty}.png"]
    elif src == "esri":
        urls = [f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{ty}/{tx}"]
    else:
        urls = [
            f"https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/{z}/{tx}/{ty}.jpg",
            f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{ty}/{tx}",
        ]

    for url in urls:
        raw = _fetch_raw_tile(url, cache)
        if raw:
            try:
                return Image.open(BytesIO(raw)).convert("RGB")
            except Exception:
                try:
                    cache.unlink(missing_ok=True)
                except Exception:
                    pass

    if z > 9 and src in ("gsi", "gsi_old"):
        step = 2 ** (z - 9)
        parent = fetch_gsi_or_esri_tile(9, tx // step, ty // step, source="gsi")
        sub_sz = max(1, 256 // step)
        sx = (tx % step) * sub_sz
        sy = (ty % step) * sub_sz
        return parent.crop((sx, sy, sx + sub_sz, sy + sub_sz)).resize((256, 256), Image.Resampling.BICUBIC)

    return Image.new("RGB", (256, 256), (9, 32, 66))


def _decode_gsi_dem_bytes(png_bytes: bytes | None) -> tuple[np.ndarray, np.ndarray]:
    if not png_bytes:
        return np.zeros((256, 256), dtype=np.float32), np.ones((256, 256), dtype=bool)
    try:
        im = Image.open(BytesIO(png_bytes)).convert("RGB")
    except Exception:
        return np.zeros((256, 256), dtype=np.float32), np.ones((256, 256), dtype=bool)
    arr = np.asarray(im, dtype=np.int32)
    x = arr[..., 0] * 65536 + arr[..., 1] * 256 + arr[..., 2]
    invalid = (x == 8388608)
    elev = np.where(invalid, 0.0, np.where(x < 8388608, x * 0.01, (x - 16777216) * 0.01)).astype(np.float32)
    return elev, invalid


def fetch_dem_tile(z: int, tx: int, ty: int, is_jp: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """Fetch GSI elevation tile (`dem_png` for Japan z<=14, `demgm_png` global z<=8)."""
    layer = "dem_png" if (is_jp and z <= 14) else "demgm_png"
    z_eff = min(z, 14 if layer == "dem_png" else 8)
    scale = 1 << max(0, z - z_eff)
    tx_e, ty_e = tx // scale, ty // scale
    cache = TILES_CACHE / f"v9_{layer}_{z_eff}_{tx_e}_{ty_e}.png"
    url = f"https://cyberjapandata.gsi.go.jp/xyz/{layer}/{z_eff}/{tx_e}/{ty_e}.png"
    raw = _fetch_raw_tile(url, cache)
    if raw is None and layer == "dem_png" and z_eff > 8:
        # Fallback to lower-res global DEM over ocean margins
        return fetch_dem_tile(min(8, z_eff), tx_e // (1 << max(0, z_eff - 8)), ty_e // (1 << max(0, z_eff - 8)), is_jp=False)
    elev, nodata = _decode_gsi_dem_bytes(raw)
    if scale > 1:
        sub = max(1, 256 // scale)
        sx = (tx % scale) * sub
        sy = (ty % scale) * sub
        e_im = Image.fromarray(elev[sy:sy + sub, sx:sx + sub], mode="F").resize((256, 256), Image.Resampling.BICUBIC)
        n_im = Image.fromarray(nodata[sy:sy + sub, sx:sx + sub].astype(np.uint8) * 255).resize((256, 256), Image.Resampling.NEAREST)
        return np.asarray(e_im, dtype=np.float32), (np.asarray(n_im) > 127)
    return elev, nodata


def _gaussian_blur_f32(arr: np.ndarray, sigma: float = 1.4) -> np.ndarray:
    if _cv2 is not None:
        return _cv2.GaussianBlur(arr.astype(np.float32), (0, 0), float(sigma))
    rad = max(1, int(math.ceil(sigma * 3.0)))
    xs = np.arange(-rad, rad + 1, dtype=np.float32)
    k = np.exp(-0.5 * (xs / sigma) ** 2)
    k /= k.sum()
    px = np.pad(arr, ((0, 0), (rad, rad)), mode="edge")
    ox = sum(k[i] * px[:, i:i + arr.shape[1]] for i in range(len(k)))
    py = np.pad(ox, ((rad, rad), (0, 0)), mode="edge")
    return sum(k[i] * py[i:i + arr.shape[0], :] for i in range(len(k)))


def _solve_homography(src_pts: np.ndarray, dst_pts: np.ndarray) -> np.ndarray:
    """Compute exact 3x3 forward homography `H_fwd` mapping `src_pts (plate px)` -> `dst_pts (screen px)`."""
    if _cv2 is not None:
        return _cv2.getPerspectiveTransform(src_pts.astype(np.float32), dst_pts.astype(np.float32)).astype(np.float64)
    matrix = []
    rhs = []
    for (X, Y), (x, y) in zip(src_pts, dst_pts):
        matrix.append([X, Y, 1, 0, 0, 0, -x * X, -x * Y])
        matrix.append([0, 0, 0, X, Y, 1, -y * X, -y * Y])
        rhs.extend([x, y])
    h = np.linalg.solve(np.array(matrix, dtype=np.float64), np.array(rhs, dtype=np.float64))
    return np.array([[h[0], h[1], h[2]], [h[3], h[4], h[5]], [h[6], h[7], 1.0]], dtype=np.float64)


def _studio_sky_backdrop(mode: str) -> Image.Image:
    """Clean vertical gradient backdrop behind floating 3D extruded terrain blocks (`@kininaru_24` style)."""
    if mode == "infra3d":
        top_c = np.array([112.0, 142.0, 178.0], dtype=np.float32)
        bot_c = np.array([202.0, 216.0, 232.0], dtype=np.float32)
    elif mode == "senjou":
        top_c = np.array([12.0, 11.0, 13.0], dtype=np.float32)
        bot_c = np.array([28.0, 22.0, 18.0], dtype=np.float32)
    else:  # bousai dark radar
        top_c = np.array([5.0, 12.0, 24.0], dtype=np.float32)
        bot_c = np.array([11.0, 24.0, 44.0], dtype=np.float32)
    t = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None, None]
    grad = np.clip(top_c * (1.0 - t) + bot_c * t, 0, 255).astype(np.uint8)
    arr = np.broadcast_to(grad, (H, W, 3)).copy()
    return Image.fromarray(arr, "RGB")


_BACKDROP_CACHE: dict[str, Image.Image] = {}


def _get_backdrop(mode: str) -> Image.Image:
    if mode not in _BACKDROP_CACHE:
        _BACKDROP_CACHE[mode] = _studio_sky_backdrop(mode)
    return _BACKDROP_CACHE[mode]


class Relief3DCanvas:
    """Pre-stitched 3D-ready GSI DEM + Aerial/Historical/Radar canvas with exact perspective projection
    and live DEM coastal tsunami flood simulation (`Map Engine v9.0`)."""

    def __init__(
        self,
        west: float,
        south: float,
        east: float,
        north: float,
        z: int,
        local_rings: list,
        source: str = "gsi",
        mode: str = "infra3d",
        offline: bool = False,
        scope: str = "japan",
    ):
        self.z = int(z)
        self.mode = str(mode or "infra3d").strip().lower()
        self.theme = self.mode
        self.scope = str(scope or "japan").strip().lower()
        self.source = str(source or "gsi").strip().lower()

        x0f, y0f = lonlat_to_tile_xy(west, north, self.z)
        x1f, y1f = lonlat_to_tile_xy(east, south, self.z)
        max_tile = (1 << self.z) - 1
        self.tx0 = max(0, int(math.floor(x0f)) - 1)
        self.ty0 = max(0, int(math.floor(y0f)) - 1)
        self.tx1 = min(max_tile, int(math.ceil(x1f)) + 1)
        self.ty1 = min(max_tile, int(math.ceil(y1f)) + 1)
        cols = max(1, self.tx1 - self.tx0 + 1)
        rows = max(1, self.ty1 - self.ty0 + 1)
        cw, ch = cols * 256, rows * 256

        # Safety cap: keep stitched plate compact for fast 4-core CoW memory (~<= 2800px)
        self._tile_scale = 1.0
        if max(cw, ch) > 2560:
            self._tile_scale = 2560.0 / float(max(cw, ch))
        pw = max(64, int(round(cw * self._tile_scale)))
        ph = max(64, int(round(ch * self._tile_scale)))

        if offline:
            bg_c = (18, 38, 68) if self.mode == "infra3d" else ((14, 18, 26) if self.mode == "senjou" else (7, 18, 36))
            land_c = (78, 108, 72) if self.mode == "infra3d" else ((76, 68, 52) if self.mode == "senjou" else (34, 58, 62))
            out_c = (210, 224, 238) if self.mode == "infra3d" else ((196, 170, 122) if self.mode == "senjou" else (110, 185, 220))
            canvas = Image.new("RGB", (pw, ph), bg_c)
            elev = np.zeros((ph, pw), dtype=np.float32)
            nodata = np.ones((ph, pw), dtype=bool)
            cd = ImageDraw.Draw(canvas)
            lm = Image.new("L", (pw, ph), 0)
            ld = ImageDraw.Draw(lm)
            for ring in local_rings or ():
                pts = [self.lonlat_to_px(pt[0], pt[1]) for pt in ring]
                if len(pts) >= 3:
                    cd.polygon(pts, fill=land_c, outline=out_c)
                    ld.polygon(pts, fill=255)
            # Synthesize realistic dome elevation inside land polygons for offline DEM flood tests
            lmask = np.asarray(lm, dtype=np.uint8) > 127
            if np.any(lmask):
                if _cv2 is not None:
                    dist = _cv2.distanceTransform(lmask.astype(np.uint8), _cv2.DIST_L2, 5)
                    elev = np.where(lmask, np.clip(dist * 14.0, 0.5, 2800.0), 0.0).astype(np.float32)
                else:
                    elev = np.where(lmask, 85.0, 0.0).astype(np.float32)
                nodata = ~lmask
            self.base = canvas
            self.elev = elev
            self.nodata = nodata
            self._base_u8 = np.asarray(self.base, dtype=np.uint8)
            return

        # Live fetch: aerial/historical photo + GSI DEM in parallel
        coords = [(tx, ty) for ty in range(self.ty0, self.ty1 + 1) for tx in range(self.tx0, self.ty1 + 1)]
        is_jp = (self.scope != "world") and (122.0 <= west <= 155.0) and (23.0 <= south <= 47.0)
        sat_raw = Image.new("RGB", (cw, ch), (12, 34, 66))
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
            sat_tiles = list(ex.map(lambda c: fetch_gsi_or_esri_tile(self.z, c[0], c[1], source=self.source), coords))
        for (tx, ty), im in zip(coords, sat_tiles):
            sat_raw.paste(im, ((tx - self.tx0) * 256, (ty - self.ty0) * 256))

        # Fetch DEM at capped zoom (z_dem <= 11 keeps tile count tiny & sharp for hillshade/flood)
        z_dem = min(self.z, 11 if is_jp else 7)
        dx0f, dy0f = lonlat_to_tile_xy(west, north, z_dem)
        dx1f, dy1f = lonlat_to_tile_xy(east, south, z_dem)
        # Align DEM box exactly to our padded tile footprint
        nt_main = float(1 << self.z)
        pw_lon = (self.tx0 / nt_main) * 360.0 - 180.0
        pe_lon = ((self.tx1 + 1) / nt_main) * 360.0 - 180.0
        pn_lat = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * self.ty0 / nt_main))))
        ps_lat = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * (self.ty1 + 1) / nt_main))))
        px0f, py0f = lonlat_to_tile_xy(pw_lon, pn_lat, z_dem)
        px1f, py1f = lonlat_to_tile_xy(pe_lon, ps_lat, z_dem)
        dtx0 = max(0, int(math.floor(px0f)))
        dty0 = max(0, int(math.floor(py0f)))
        dtx1 = min((1 << z_dem) - 1, int(math.ceil(px1f)))
        dty1 = min((1 << z_dem) - 1, int(math.ceil(py1f)))
        dcols, drows = max(1, dtx1 - dtx0 + 1), max(1, dty1 - dty0 + 1)
        dcoords = [(tx, ty) for ty in range(dty0, dty1 + 1) for tx in range(dtx0, dtx1 + 1)]
        eg = np.zeros((drows * 256, dcols * 256), dtype=np.float32)
        ng = np.ones((drows * 256, dcols * 256), dtype=bool)
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            dem_res = list(ex.map(lambda c: fetch_dem_tile(z_dem, c[0], c[1], is_jp=is_jp), dcoords))
        for (tx, ty), (el, inv) in zip(dcoords, dem_res):
            r0, c0 = (ty - dty0) * 256, (tx - dtx0) * 256
            eg[r0:r0 + 256, c0:c0 + 256] = el
            ng[r0:r0 + 256, c0:c0 + 256] = inv

        crop_box = ((px0f - dtx0) * 256.0, (py0f - dty0) * 256.0, (px1f - dtx0) * 256.0, (py1f - dty0) * 256.0)
        e_im = Image.fromarray(eg, mode="F").resize((pw, ph), Image.Resampling.BICUBIC, box=crop_box)
        n_im = Image.fromarray(ng.astype(np.uint8) * 255).resize((pw, ph), Image.Resampling.NEAREST, box=crop_box)
        elev = np.asarray(e_im, dtype=np.float32)
        nodata = np.asarray(n_im) > 127

        if self._tile_scale < 0.999:
            sat_raw = sat_raw.resize((pw, ph), Image.Resampling.LANCZOS)
        sat = np.asarray(sat_raw, dtype=np.float32)

        # Multi-azimuth Lambertian hillshade from real GSI elevation
        mid_lat = 0.5 * (south + north)
        cell_m = max(8.0, ((pe_lon - pw_lon) * 111320.0 * math.cos(math.radians(mid_lat))) / float(pw))
        if self.mode == "senjou" and self.z >= 10:
            z_exag = 7.8
        elif self.mode == "senjou":
            z_exag = 4.6
        elif self.mode == "infra3d":
            z_exag = 3.0
        else:
            z_exag = 4.8
        el_s = _gaussian_blur_f32(elev, sigma=1.2 if self.z >= 10 else 1.4)
        dy, dx = np.gradient(el_s * z_exag, cell_m, cell_m)
        slope = np.arctan(np.hypot(dx, dy))
        aspect = np.arctan2(-dx, dy)

        def _sh(az_d: float, alt_d: float) -> np.ndarray:
            az, ze = math.radians(az_d), math.radians(90.0 - alt_d)
            return np.clip(np.cos(ze) * np.cos(slope) + np.sin(ze) * np.sin(slope) * np.cos(az - aspect), 0.0, 1.0)

        ao = 1.0 - 0.28 * np.clip(slope / (math.pi * 0.38), 0.0, 1.0)
        hs = np.clip((0.60 * _sh(315.0, 36.0) + 0.24 * _sh(270.0, 26.0) + 0.16 * _sh(50.0, 58.0)) * ao, 0.0, 1.0)

        # Land mask from DEM (~nodata) + optional polygon reinforcement
        land_m = (~nodata).astype(np.float32)
        if local_rings and float(land_m.mean()) < 0.01:
            pm = Image.new("L", (pw, ph), 0)
            pd = ImageDraw.Draw(pm)
            for ring in local_rings:
                pts = [self.lonlat_to_px(pt[0], pt[1]) for pt in ring]
                if len(pts) >= 3:
                    pd.polygon(pts, fill=255)
            land_m = np.asarray(pm, dtype=np.float32) / 255.0
            nodata = land_m < 0.5
        lm_soft = _gaussian_blur_f32(land_m, sigma=1.2)[..., None]
        shelf = np.clip(_gaussian_blur_f32(land_m, sigma=9.0)[..., None] * 1.45, 0.0, 1.0)

        # Guard: detect if satellite tile fell back to solid dark ocean blue on land pixels
        land_bool = ~nodata
        sat_is_fallback = False
        if np.any(land_bool):
            l_rgb = sat[land_bool]
            if float(l_rgb[:, 2].mean()) > float(l_rgb[:, 1].mean()) + 12.0 and float(l_rgb[:, 0].mean()) < 22.0:
                sat_is_fallback = True

        if self.mode == "infra3d":
            # Crisp daylight aerial + bright natural green/alpine 3D topographic shading (`@kininaru_24` look)
            h_norm = np.clip(elev / 1600.0, 0.0, 1.0)[..., None]
            day_low = np.array([92.0, 134.0, 82.0], dtype=np.float32)
            day_mid = np.array([128.0, 152.0, 96.0], dtype=np.float32)
            day_hi = np.array([196.0, 186.0, 152.0], dtype=np.float32)
            day_hypso = np.where(
                h_norm < 0.35,
                day_low * (1.0 - h_norm / 0.35) + day_mid * (h_norm / 0.35),
                day_mid * (1.0 - (h_norm - 0.35) / 0.65) + day_hi * ((h_norm - 0.35) / 0.65),
            )
            shade_mul = (0.64 + 0.68 * hs[..., None])
            if self.source == "gsi_old":
                vintage = sat * np.array([1.05, 1.00, 0.88], dtype=np.float32)
                comp = np.clip(vintage * (0.86 + 0.22 * hs[..., None]), 0, 255)
            else:
                if sat_is_fallback:
                    land_base = day_hypso
                else:
                    # Brighten dark forest tiles cleanly while blending 28% sunlit hypsometry
                    sat_lifted = np.clip(sat * 1.28 + 18.0, 0, 255)
                    land_base = sat_lifted * 0.72 + day_hypso * 0.28
                land_lit = np.clip(land_base * shade_mul, 0, 255)
                sea_c = np.array([34.0, 84.0, 136.0], dtype=np.float32) * (1.0 - shelf) + np.array([76.0, 138.0, 186.0], dtype=np.float32) * shelf
                sea_mix = 0.82 if self.z <= 11 else 0.40
                sea_lit = (sea_c if sat_is_fallback else (sat * (1.0 - sea_mix) + sea_c * sea_mix))
                comp = land_lit * lm_soft + sea_lit * (1.0 - lm_soft)
        elif self.mode == "senjou":
            # Historical Sumi-Gold 3D Diorama (`戦場マップ` — dynamic local relief stretch for close-up hills!)
            if np.any(land_bool):
                el_lo = float(np.percentile(elev[land_bool], 5))
                el_hi = float(np.percentile(elev[land_bool], 98))
                el_span = max(55.0 if self.z >= 10 else 650.0, el_hi - el_lo)
            else:
                el_lo, el_span = 0.0, 900.0
            h_norm = np.clip((elev - el_lo) / el_span, 0.0, 1.0)[..., None]
            low_c = np.array([68.0, 74.0, 56.0], dtype=np.float32)
            mid_c = np.array([124.0, 114.0, 78.0], dtype=np.float32)
            hi_c = np.array([208.0, 172.0, 112.0], dtype=np.float32)
            hypso = np.where(
                h_norm < 0.35,
                low_c * (1.0 - h_norm / 0.35) + mid_c * (h_norm / 0.35),
                mid_c * (1.0 - (h_norm - 0.35) / 0.65) + hi_c * ((h_norm - 0.35) / 0.65),
            )
            sat_part = hypso if sat_is_fallback else sat
            sat_w = 0.16 if self.z >= 10 else 0.28
            land_lit = (hypso * (1.0 - sat_w) + sat_part * sat_w) * (0.36 + 1.28 * (hs[..., None] ** 0.88)) + np.clip(hs[..., None] - 0.56, 0.0, 0.44) * 145.0 * np.array([1.0, 0.88, 0.62])
            # Crisp antique gold topographic contour lines (20m close-up battlefield / 250m regional)
            c_step = 20.0 if self.z >= 10 else 250.0
            contour_band = np.abs(((np.maximum(elev, 0.0) % c_step) / c_step) - 0.5) > 0.468
            land_lit = np.where((contour_band & land_bool)[..., None], land_lit * 0.72 + np.array([222.0, 188.0, 112.0]) * 0.28, land_lit)
            sea_c = np.array([10.0, 24.0, 42.0], dtype=np.float32) * (1.0 - shelf) + np.array([26.0, 62.0, 96.0], dtype=np.float32) * shelf
            comp = land_lit * lm_soft + sea_c * (1.0 - lm_soft)
        else:
            # `bousai`: Meteorological / Geological Dark Radar Terrain (`5A`)
            h_norm = np.clip(elev / 1400.0, 0.0, 1.0)[..., None]
            low_c = np.array([24.0, 46.0, 52.0], dtype=np.float32)
            mid_c = np.array([48.0, 82.0, 72.0], dtype=np.float32)
            hi_c = np.array([162.0, 128.0, 76.0], dtype=np.float32)
            hypso = np.where(
                h_norm < 0.35,
                low_c * (1.0 - h_norm / 0.35) + mid_c * (h_norm / 0.35),
                mid_c * (1.0 - (h_norm - 0.35) / 0.65) + hi_c * ((h_norm - 0.35) / 0.65),
            )
            sat_part = hypso if sat_is_fallback else sat
            land_lit = (hypso * 0.56 + sat_part * 0.44) * (0.36 + 1.24 * (hs[..., None] ** 0.92))
            contour_band = np.abs(((elev % 400.0) / 400.0) - 0.5) > 0.475
            land_lit = np.where((contour_band & land_bool)[..., None], land_lit * 0.80 + np.array([85.0, 175.0, 210.0]) * 0.20, land_lit)
            sea_c = np.array([5.0, 15.0, 32.0], dtype=np.float32) * (1.0 - shelf) + np.array([16.0, 48.0, 84.0], dtype=np.float32) * shelf
            comp = land_lit * lm_soft + sea_c * (1.0 - lm_soft)

        plate = Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8), "RGB")
        if local_rings and self.z <= 10 and self.mode in ("senjou", "bousai"):
            ol = Image.new("RGBA", plate.size, (0, 0, 0, 0))
            od = ImageDraw.Draw(ol, "RGBA")
            b_col = (218, 192, 134, 86) if self.mode == "senjou" else (120, 200, 240, 74)
            for ring in local_rings:
                if len(ring) >= 5:
                    pts = [self.lonlat_to_px(pt[0], pt[1]) for pt in ring]
                    od.line(pts + [pts[0]], fill=b_col, width=2, joint="curve")
            plate = Image.alpha_composite(plate.convert("RGBA"), ol).convert("RGB")

        self.base = plate
        self.elev = elev
        self.nodata = nodata
        self._base_u8 = np.asarray(self.base, dtype=np.uint8)

    def lonlat_to_px(self, lon: float, lat: float) -> tuple[float, float]:
        xf, yf = lonlat_to_tile_xy(lon, lat, self.z)
        return ((xf - self.tx0) * 256.0 * self._tile_scale, (yf - self.ty0) * 256.0 * self._tile_scale)

    def _plate_with_flood(self, flood_level_m: float | None, flood_color=(14, 165, 233)) -> np.ndarray:
        base_u8 = self._base_u8
        if flood_level_m is None or flood_level_m <= 0.05 or self.elev is None:
            return base_u8
        inundated = (~self.nodata) & (self.elev <= float(flood_level_m)) & (self.elev > -10.0)
        if not np.any(inundated):
            return base_u8
        arr = base_u8.astype(np.float32)
        depth_ratio = np.clip((float(flood_level_m) - self.elev) / max(3.0, float(flood_level_m)), 0.0, 1.0)
        fc = np.array(flood_color, dtype=np.float32)
        deep_fc = np.array([6.0, 72.0, 152.0], dtype=np.float32)
        w_col = fc * (1.0 - 0.55 * depth_ratio[..., None]) + deep_fc * (0.55 * depth_ratio[..., None])
        alpha = np.where(inundated, 0.72 + 0.16 * depth_ratio, 0.0)[..., None]
        # Glowing white/red surge crest at the advancing flood edge
        edge = inundated & (self.elev >= float(flood_level_m) - max(1.2, float(flood_level_m) * 0.12))
        comp = arr * (1.0 - alpha) + w_col * alpha
        comp = np.where(edge[..., None], comp * 0.35 + np.array([255.0, 96.0, 82.0]) * 0.65, comp)
        return np.clip(comp, 0, 255).astype(np.uint8)

    def crop_view(
        self,
        center_lon: float,
        center_lat: float,
        km_wide: float,
        tilt: float = 0.0,
        yaw_deg: float = 0.0,
        extrude_block: bool = False,
        flood_level_m: float | None = None,
        flood_color: tuple[int, int, int] = (14, 165, 233),
    ):
        """Render 1080x1920 3D tilted / extruded perspective view (or 2D affine when tilt==0) and return `(rgba, to_screen)`."""
        cx, cy = self.lonlat_to_px(center_lon, center_lat)
        meters_per_px = (156543.03392 * math.cos(math.radians(center_lat)) / (2 ** self.z)) / max(1e-6, self._tile_scale)
        px_wide = max(16.0, (km_wide * 1000.0) / meters_per_px)
        px_tall = px_wide * (H / W)

        plate_u8 = self._plate_with_flood(flood_level_m, flood_color=flood_color)
        ph, pw = plate_u8.shape[:2]
        bg_ocean = (12, 34, 66) if self.mode == "infra3d" else ((10, 24, 42) if self.mode == "senjou" else (5, 15, 32))

        eff_tilt = max(0.0, min(0.28, float(tilt)))
        if eff_tilt <= 0.004 and abs(float(yaw_deg)) <= 0.2 and not extrude_block:
            x0, y0 = cx - px_wide / 2.0, cy - px_tall / 2.0
            scale = W / px_wide
            a, e = px_wide / W, px_tall / H
            if _cv2 is not None:
                mat = np.array([[a, 0.0, x0 + 0.5 * a - 0.5], [0.0, e, y0 + 0.5 * e - 0.5]], dtype=np.float32)
                warped = _cv2.warpAffine(
                    plate_u8, mat, (W, H),
                    flags=_cv2.INTER_CUBIC | _cv2.WARP_INVERSE_MAP,
                    borderMode=_cv2.BORDER_CONSTANT, borderValue=bg_ocean,
                )
                frame = Image.fromarray(warped, "RGB").convert("RGBA")
            else:
                frame = Image.fromarray(plate_u8, "RGB").transform(
                    (W, H), Image.Transform.AFFINE, (a, 0, x0, 0, e, y0), resample=Image.Resampling.BICUBIC
                ).convert("RGBA")

            def to_screen_2d(lon: float, lat: float) -> tuple[float, float]:
                px, py = self.lonlat_to_px(lon, lat)
                return ((px - x0) * scale, (py - y0) * scale)

            return frame, to_screen_2d

        # True 3D perspective trapezoid with optional yaw & extruded floating terrain slab!
        hw, hh = px_wide * 0.5, px_tall * 0.5
        if extrude_block:
            # Show terrain slab suspended cleanly inside frame with beveled earth walls (`@kininaru_24` Joban style)
            src_local = np.array([
                [-hw, -hh * 0.86],
                [+hw, -hh * 0.86],
                [+hw, +hh * 0.86],
                [-hw, +hh * 0.86],
            ], dtype=np.float64)
            top_in = W * (0.14 + 0.30 * eff_tilt)
            bot_out = W * 0.04
            dst_quad = np.array([
                [top_in, 185.0],
                [W - top_in, 185.0],
                [W - bot_out, H - 180.0],
                [bot_out, H - 180.0],
            ], dtype=np.float64)
        else:
            # Full-bleed 3D oblique diorama (camera diving over relief)
            inset_top = hw * (1.0 + eff_tilt * 1.35)
            inset_bot = hw * (1.0 - eff_tilt * 0.65)
            src_local = np.array([
                [-inset_top, -hh],
                [+inset_top, -hh],
                [+inset_bot, +hh],
                [-inset_bot, +hh],
            ], dtype=np.float64)
            dst_quad = np.array([[0.0, 0.0], [float(W), 0.0], [float(W), float(H)], [0.0, float(H)]], dtype=np.float64)

        if abs(float(yaw_deg)) > 0.05:
            rad = math.radians(float(yaw_deg))
            ca, sa = math.cos(rad), math.sin(rad)
            rot = np.array([[ca, -sa], [sa, ca]], dtype=np.float64)
            src_local = src_local @ rot.T

        src_quad = src_local + np.array([[cx, cy]], dtype=np.float64)
        H_fwd = _solve_homography(src_quad, dst_quad)

        if _cv2 is not None:
            if extrude_block:
                backdrop = _get_backdrop(self.mode).copy()
                bd_rgba = backdrop.convert("RGBA")
                # Draw shadowed extruded earth wall slab beneath the terrain quad
                wall_h = 34.0
                q = dst_quad
                slab = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                sd = ImageDraw.Draw(slab, "RGBA")
                # Soft drop shadow below slab
                sh_poly = [
                    (q[0][0] + 18, q[0][1] + wall_h + 26),
                    (q[1][0] + 18, q[1][1] + wall_h + 26),
                    (q[2][0] + 22, q[2][1] + wall_h + 34),
                    (q[3][0] + 22, q[3][1] + wall_h + 34),
                ]
                sd.polygon(sh_poly, fill=(10, 18, 30, 128))
                slab = slab.filter(ImageFilter.GaussianBlur(radius=14.0))
                bd_rgba = Image.alpha_composite(bd_rgba, slab)
                # Left/right/bottom earth bevel walls
                wall_lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                wd = ImageDraw.Draw(wall_lay, "RGBA")
                wall_bot = (64, 72, 82, 255) if self.mode == "infra3d" else ((48, 38, 30, 255) if self.mode == "senjou" else (24, 42, 62, 255))
                wall_side = (84, 94, 108, 255) if self.mode == "infra3d" else ((64, 52, 40, 255) if self.mode == "senjou" else (34, 56, 82, 255))
                wd.polygon([(q[3][0], q[3][1]), (q[2][0], q[2][1]), (q[2][0], q[2][1] + wall_h), (q[3][0], q[3][1] + wall_h)], fill=wall_bot)
                wd.polygon([(q[0][0], q[0][1]), (q[3][0], q[3][1]), (q[3][0], q[3][1] + wall_h), (q[0][0], q[0][1] + wall_h)], fill=wall_side)
                wd.polygon([(q[1][0], q[1][1]), (q[2][0], q[2][1]), (q[2][0], q[2][1] + wall_h), (q[1][0], q[1][1] + wall_h)], fill=wall_side)
                bd_rgba = Image.alpha_composite(bd_rgba, wall_lay)

                warped_rgb = _cv2.warpPerspective(
                    plate_u8, H_fwd.astype(np.float32), (W, H),
                    flags=_cv2.INTER_CUBIC, borderMode=_cv2.BORDER_REPLICATE,
                )
                q_mask = Image.new("L", (W, H), 0)
                ImageDraw.Draw(q_mask).polygon([(p[0], p[1]) for p in q], fill=255)
                bd_rgba.paste(Image.fromarray(warped_rgb, "RGB").convert("RGBA"), (0, 0), q_mask)
                # Crisp bright rim along slab top edge
                rim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ImageDraw.Draw(rim, "RGBA").polygon([(p[0], p[1]) for p in q], outline=(235, 244, 255, 165), width=2)
                frame = Image.alpha_composite(bd_rgba, rim)
            else:
                warped_rgb = _cv2.warpPerspective(
                    plate_u8, H_fwd.astype(np.float32), (W, H),
                    flags=_cv2.INTER_CUBIC, borderMode=_cv2.BORDER_CONSTANT, borderValue=bg_ocean,
                )
                frame = Image.fromarray(warped_rgb, "RGB").convert("RGBA")
        else:
            H_inv = np.linalg.inv(H_fwd)
            coeffs = (H_inv[0, 0], H_inv[0, 1], H_inv[0, 2], H_inv[1, 0], H_inv[1, 1], H_inv[1, 2], H_inv[2, 0], H_inv[2, 1])
            frame = Image.fromarray(plate_u8, "RGB").transform(
                (W, H), Image.Transform.PERSPECTIVE, coeffs, resample=Image.Resampling.BICUBIC
            ).convert("RGBA")

        def to_screen_3d(lon: float, lat: float) -> tuple[float, float]:
            px, py = self.lonlat_to_px(lon, lat)
            v = H_fwd @ np.array([px, py, 1.0], dtype=np.float64)
            w_div = float(v[2])
            if not math.isfinite(w_div) or abs(w_div) < 0.08:
                w_div = 0.08 if w_div >= 0.0 else -0.08
            sx = float(v[0] / w_div)
            sy = float(v[1] / w_div)
            sx = max(-12000.0, min(12000.0, sx)) if math.isfinite(sx) else 0.0
            sy = max(-12000.0, min(12000.0, sy)) if math.isfinite(sy) else 0.0
            return (sx, sy)

        return frame, to_screen_3d
