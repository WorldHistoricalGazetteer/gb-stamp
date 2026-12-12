"""Cached z17 tiles -> de-rotated word crops, and ink binarisation.

`derotate(record)` takes a spotter record with a `gpoly` polygon (z17 global pixels) and returns the word
cut out of the map and turned to horizontal. Tiles come from the block store built by build_tile_corpus.py.
"""

import paths
import glob, io, math, os, ssl, sys, threading, urllib.request
import cv2
import numpy as np
from PIL import Image

try:
    import certifi
    _SSLCTX = ssl.create_default_context(cafile=certifi.where())
except Exception:                                  # no certifi: fall back, but say so on first failure
    _SSLCTX = None


SPOT = paths.EDITION + '/spot'


# Loose-tile cache, used only when a tile is not in the block store. Set FCTILES to fetch missing tiles.
TILES = (os.environ.get("FCTILES")
         or (os.path.join(os.environ["SLURM_SCRATCH"], "fc_tiles") if os.environ.get("SLURM_SCRATCH")
             else paths.DATA + '/fc_tiles'))


_S3 = "https://mapseries-tilesets.s3.amazonaws.com/os/6inchsecond/17/{x}/{y}.png"


_FETCH = bool(os.environ.get("FCTILES"))          # only the isolated backfill cache fetches on miss


IX1 = paths.TILES_ARCHIVE                  # archived tiles (moved here after spotting)


_FETCH_FAIL = [0]


def _read(p):
    try: return np.asarray(Image.open(p).convert("L"), np.uint8)
    except Exception: return None


_STORE_DIR = os.environ.get("TILE_STORE", paths.TILESTORE)


# PER THREAD. This accessor is read from ThreadPoolExecutors (concurrent crop readers), and
# sqlite3.connect defaults to check_same_thread=True: every thread but the one that opened the connection
# raises, the except below swallows it as a missing tile, and the crop comes back blank or fetched from the
# network. The identical bug in spot_sheet.store_tile served 0 of 64 tiles on the threaded path and meant
# the whole spotting pass ran off S3 without anyone noticing. Fixed here before it could do the same to
# every font anchor and face classification.
_STORE_TLS = threading.local()


_STORE_BLOCK = 64


ABSENT = object()   # corpus positively records this tile as absent upstream — do not go looking for it


def _store_tile(tx, ty):
    """Read the block corpus. Same store spot_sheet uses — this accessor is a separate code path and
    would otherwise keep its own loose cache."""
    cache = getattr(_STORE_TLS, "cache", None)
    if cache is None:
        cache = _STORE_TLS.cache = {}
    key = (tx // _STORE_BLOCK, ty // _STORE_BLOCK)
    con = cache.get(key, False)
    if con is False:
        import sqlite3
        path = f"{_STORE_DIR}/z17_{key[0]}_{key[1]}.sqlite"
        con = None
        if os.path.exists(path):
            try:
                con = sqlite3.connect(path, timeout=30)
                # O(1) liveness probe. `SELECT count(*)` walks the whole b-tree — `tile` is WITHOUT ROWID
                # with the PNG inline, so counting reads ~140 MB of NFS per connection, now once per
                # thread per block.
                con.execute("SELECT 1 FROM tile LIMIT 1").fetchone()
            except Exception:
                con = None
        cache[key] = con
    if con is None:
        return None
    try:
        row = con.execute("SELECT data FROM tile WHERE tx=? AND ty=?", (tx, ty)).fetchone()
        if not row:
            # The corpus also records what does NOT exist upstream, and that answer is authoritative.
            if con.execute("SELECT 1 FROM absent WHERE tx=? AND ty=?", (tx, ty)).fetchone():
                return ABSENT
            return None
    except Exception:
        return None
    return np.asarray(Image.open(io.BytesIO(row[0])).convert("L"), np.uint8)


def _get_tile(tx, ty):
    d = _store_tile(tx, ty)
    if d is not None: return d                    # the durable corpus in the block store, tried first
    p = f"{TILES}/{tx}/{ty}.png"
    if os.path.exists(p): return _read(p)         # hot local cache
    q = f"{IX1}/{tx}/{ty}.png"
    if os.path.exists(q): return _read(q)         # tile archive (cheaper than re-hitting NLS)
    if not _FETCH: return None                    # inline mode: tiles are hot, a miss means genuinely absent
    try:
        os.makedirs(f"{TILES}/{tx}", exist_ok=True)
        for attempt in range(3):                  # NLS/S3 drops connections; a single try loses whole crops
            try:
                data = urllib.request.urlopen(urllib.request.Request(_S3.format(x=tx, y=ty),
                                              headers={"User-Agent": "whg-fc"}),
                                              timeout=30, context=_SSLCTX).read()
                break
            except Exception as e:
                if attempt == 2:
                    raise
        if len(data) > 400:
            open(p, "wb").write(data); return np.asarray(Image.open(io.BytesIO(data)).convert("L"), np.uint8)
    except Exception as e:
        _FETCH_FAIL[0] += 1
        if _FETCH_FAIL[0] in (1, 10, 100, 1000):
            print(f"[tiles] fetch failed ({_FETCH_FAIL[0]} so far) {tx}/{ty}: {e}", flush=True)
    return None


def assemble(bbox, pad):
    x0, y0, x1, y1 = bbox; x0 -= pad; y0 -= pad; x1 += pad; y1 += pad
    tx0, tx1, ty0, ty1 = x0 // 256, x1 // 256, y0 // 256, y1 // 256
    cv = np.full(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256), 255, np.uint8); ok = False
    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            t = _get_tile(tx, ty)
            if t is not None:
                cv[(ty - ty0) * 256:(ty - ty0) * 256 + 256, (tx - tx0) * 256:(tx - tx0) * 256 + 256] = t; ok = True
    if not ok: return None, 0, 0
    # Return the CANVAS origin, not the padded-bbox origin. The canvas is a tile mosaic starting at
    # tx0*256, so reporting x0/y0 put every caller's local coordinates out by up to 255 px in each axis —
    # crops landed on whatever happened to sit a tile away. This was invisible while derotate() was
    # swallowing its own exception and returning the whole canvas.
    return cv, tx0 * 256, ty0 * 256


def derotate(r):
    """crop the word-box and rotate to horizontal using its polygon; fallback to axis-aligned bbox."""
    poly = np.array(r["gpoly"], np.float32)
    xs, ys = poly[:, 0], poly[:, 1]
    bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    canvas, ox, oy = assemble(bbox, pad=10)
    if canvas is None: return None
    # float32 MUST be forced: `poly - [ox, oy]` promotes float32 against an int64 array to float64, and
    # minAreaRect accepts only CV_32F/CV_32S. Without this the call raised on EVERY word, the bare except
    # below swallowed it, and the function returned the whole tile-aligned canvas — a 256x512 map region in
    # place of a 74x24 word — with no error anywhere. Everything downstream then described a neighbourhood
    # rather than a label. Never widen the except; a failure here must be visible.
    local = np.asarray(poly - [ox, oy], np.float32)
    try:
        (cx, cy), (w, h), ang = cv2.minAreaRect(local)
        if w < h: ang += 90; w, h = h, w
        if w < 6 or h < 6: return None
        # minAreaRect is 180-degree ambiguous, so half of all words came out upside down — legible to a human
        # but a different shape to a matcher, and silently so. The spotter's polygon is ordered ALONG the text
        # (it is traced from the top edge in reading order), so its leading edge disambiguates the two.
        lead = local[min(3, max(1, len(local) // 2))] - local[0]
        if np.hypot(*lead) > 1e-6:
            lead_ang = math.degrees(math.atan2(lead[1], lead[0]))
            if math.cos(math.radians(ang - lead_ang)) < 0:
                ang += 180
        M = cv2.getRotationMatrix2D((cx, cy), ang, 1.0)
        rot = cv2.warpAffine(canvas, M, (canvas.shape[1], canvas.shape[0]), borderValue=255)
        patch = cv2.getRectSubPix(rot, (int(w) + 8, int(h) + 8), (cx, cy))
        return patch
    except cv2.error as e:
        print(f"[derotate] FAILED on {r.get('text','?')!r}: {e}", flush=True)
        return None


def binarise(crop, erase_lines=True):
    # erase_crossing_lines works on GRAYSCALE and returns (image, n_lines) — it must run before thresholding,
    # not after, since it thresholds internally to find the map linework crossing the word.
    if erase_lines:
        try:
            from line_erase import erase_crossing_lines
            crop = erase_crossing_lines(crop)[0]
        except Exception:
            pass
    _, bw = cv2.threshold(crop, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(bw, 8)
    for i in range(1, n):                                       # specks are not letters
        if stats[i][4] <= 3:
            bw[lab == i] = 0
    return bw
