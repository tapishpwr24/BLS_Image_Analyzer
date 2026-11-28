"""
Writes one leaf photo in every format the app should open, plus ref.json with
the expected size and mean colour, for tools/test_formats.js.

  python tools/make_format_fixtures.py OUT_DIR

Pillow writes the common formats; tiled, 16-bit and predictor TIFFs (made by
scanners and lab cameras, but not by Pillow) are written by hand below.
"""
import json
import os
import struct
import sys
import zlib

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "_synth", "formats")
os.makedirs(out, exist_ok=True)

src = Image.open(os.path.join(ROOT, "example_data", "BLS_02.JPEG")).convert("RGB")
src = src.resize((src.width // 4, src.height // 4))
arr = np.asarray(src)
H, W, _ = arr.shape
ref = {}


def record(name):
    back = np.asarray(Image.open(os.path.join(out, name)).convert("RGB"))
    ref[name] = {"w": back.shape[1], "h": back.shape[0], "mean": [float(back[..., c].mean()) for c in range(3)]}


def save(name, img, **kw):
    img.save(os.path.join(out, name), **kw)
    record(name)


save("plain.tif", src, compression=None)
save("lzw.tif", src, compression="tiff_lzw")
save("deflate.tif", src, compression="tiff_adobe_deflate")
save("packbits.tif", src, compression="packbits")
save("grey.tif", src.convert("L"), compression="tiff_lzw")
save("rgba.tif", src.convert("RGBA"), compression="tiff_lzw")
save("photo.png", src)
save("photo.webp", src, lossless=True)
save("photo.bmp", src)
save("photo.gif", src)
save("photo.jpg", src, quality=95)


def write_tiff(name, chunks, extra_tags, bps):
    """Little-endian baseline TIFF: header, image data, one IFD, then tag arrays."""
    data = b"".join(chunks)
    offs, pos = [], 8
    for c in chunks:
        offs.append(pos)
        pos += len(c)
    ifd_at = 8 + len(data)
    extra_at = ifd_at + 2 + 12 * 20 + 4
    extra = bytearray()

    def arr_tag(vals, typ=4):
        at = extra_at + len(extra)
        extra.extend(struct.pack("<%d%s" % (len(vals), "H" if typ == 3 else "I"), *vals))
        return at

    tags = [(256, 4, 1, W), (257, 4, 1, H), (258, 3, 3, arr_tag([bps] * 3, 3)), (262, 3, 1, 2), (277, 3, 1, 3), (284, 3, 1, 1)]
    tags += extra_tags(arr_tag, offs, [len(c) for c in chunks], len(chunks))
    tags.sort()
    ifd = struct.pack("<H", len(tags))
    for t, typ, cnt, val in tags:
        ifd += struct.pack("<HHIHH", t, typ, cnt, val, 0) if (typ == 3 and cnt == 1) else struct.pack("<HHII", t, typ, cnt, val)
    ifd = (ifd + struct.pack("<I", 0)).ljust(2 + 12 * 20 + 4, b"\0")
    with open(os.path.join(out, name), "wb") as f:
        f.write(b"II*\0" + struct.pack("<I", ifd_at) + data + ifd + bytes(extra))
    ref[name] = {"w": W, "h": H, "mean": [float(arr[..., c].mean()) for c in range(3)]}


T, ROWS = 64, 32
tiles = []
for ty in range(0, H, T):
    for tx in range(0, W, T):
        t = np.zeros((T, T, 3), np.uint8)
        blk = arr[ty:ty + T, tx:tx + T]
        t[:blk.shape[0], :blk.shape[1]] = blk
        tiles.append(t.tobytes())
write_tiff("tiled.tif", tiles, lambda A, o, l, n: [(259, 3, 1, 1), (322, 3, 1, T), (323, 3, 1, T), (324, 4, n, A(o)), (325, 4, n, A(l))], 8)

a16 = (arr.astype(np.uint16) * 257).astype("<u2")
write_tiff("rgb16.tif", [a16[y:y + ROWS].tobytes() for y in range(0, H, ROWS)],
           lambda A, o, l, n: [(259, 3, 1, 1), (278, 4, 1, ROWS), (273, 4, n, A(o)), (279, 4, n, A(l))], 16)

pred = arr.astype(np.int16).copy()
pred[:, 1:] = (arr[:, 1:].astype(np.int16) - arr[:, :-1].astype(np.int16)) % 256
pred = pred.astype(np.uint8)
write_tiff("pred_deflate.tif", [zlib.compress(pred[y:y + ROWS].tobytes()) for y in range(0, H, ROWS)],
           lambda A, o, l, n: [(259, 3, 1, 8), (317, 3, 1, 2), (278, 4, 1, ROWS), (273, 4, n, A(o)), (279, 4, n, A(l))], 8)

with open(os.path.join(out, "ref.json"), "w") as f:
    json.dump(ref, f, indent=1)
print(f"{len(ref)} test images in {out}")
