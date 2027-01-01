#!/usr/bin/env python3
"""Find the original of a screenshotted photo in a folder of pictures.

Usage:
    python find_photo.py <screenshot> <folder> [--top 10]

The screenshot's black borders and status bar are trimmed first, then every
picture under <folder> is compared by how it looks (a perceptual hash), so it
still matches after resizing, recompression or a format change.

Needs Pillow:  pip install pillow
For iPhone HEIC photos also:  pip install pillow-heif
"""
import argparse
import os
import sys

from PIL import Image, ImageOps

try:
    import pillow_heif  # optional, for .heic/.heif

    pillow_heif.register_heif_opener()
except ImportError:
    pillow_heif = None

EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff", ".heic", ".heif"}
HASH = 16  # 16x16 = 256-bit hash


def trim_borders(img):
    """Keep the largest block of rows/columns that is mostly not black."""
    g = img.convert("L")
    w, h = g.size
    px = g.load()

    def longest_run(flags):
        best, start = (0, 0), None
        for i, f in enumerate(flags + [False]):
            if f and start is None:
                start = i
            elif not f and start is not None:
                if i - start > best[1] - best[0]:
                    best = (start, i)
                start = None
        return best

    def lit(values):  # share of pixels that are not (near) pure black
        return sum(v > 12 for v in values) / max(1, len(values))

    xs = range(0, w, max(1, w // 200))
    top, bottom = longest_run([lit([px[x, y] for x in xs]) > 0.5 for y in range(h)])
    ys = range(top, bottom, max(1, (bottom - top) // 200))
    left, right = longest_run([lit([px[x, y] for y in ys]) > 0.1 for x in range(w)])
    if (right - left) < w * 0.2 or (bottom - top) < h * 0.1:
        return img  # nothing sensible found; use as is
    return img.crop((left, top, right, bottom))


def center_square(img):
    w, h = img.size
    s = min(w, h)
    return img.crop(((w - s) // 2, (h - s) // 2, (w + s) // 2, (h + s) // 2))


def dhash(img):
    g = img.convert("L").resize((HASH + 1, HASH), Image.LANCZOS)
    p = list(g.get_flattened_data() if hasattr(g, "get_flattened_data") else g.getdata())
    bits = 0
    for r in range(HASH):
        for c in range(HASH):
            bits = (bits << 1) | (p[r * (HASH + 1) + c] > p[r * (HASH + 1) + c + 1])
    return bits


def variants(img):
    """The whole picture plus its center square (Instagram-style crop)."""
    img = ImageOps.exif_transpose(img).convert("RGB")
    out = [dhash(img)]
    w, h = img.size
    if abs(w - h) > min(w, h) * 0.05:
        out.append(dhash(center_square(img)))
    return out


def open_small(path):
    img = Image.open(path)
    img.draft("RGB", (512, 512))  # fast decode for big JPEGs
    return img


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("screenshot")
    ap.add_argument("folder")
    ap.add_argument("--top", type=int, default=10)
    a = ap.parse_args()

    target_img = trim_borders(ImageOps.exif_transpose(Image.open(a.screenshot)).convert("RGB"))
    targets = variants(target_img)

    results, scanned, failed = [], 0, 0
    for root, _, files in os.walk(a.folder):
        for name in files:
            if os.path.splitext(name)[1].lower() not in EXTS:
                continue
            path = os.path.join(root, name)
            try:
                hs = variants(open_small(path))
            except Exception:
                failed += 1
                continue
            scanned += 1
            d = min(bin(t ^ h).count("1") for t in targets for h in hs)
            results.append((d, path))
            if scanned % 500 == 0:
                print(f"  ...已掃描 {scanned} 張", file=sys.stderr)

    results.sort()
    print(f"掃描 {scanned} 張照片（{failed} 張無法讀取）。最像的：")
    for d, path in results[: a.top]:
        tag = "很可能就是這張" if d <= 40 else ("有點像" if d <= 70 else "")
        print(f"  差異 {d:3d}/256  {tag:8s} {path}")
    if not results or results[0][0] > 70:
        print("沒有找到明顯相同的照片。")
    if pillow_heif is None:
        print("提示：沒裝 pillow-heif，iPhone 的 .heic 照片會略過（pip install pillow-heif）。")


if __name__ == "__main__":
    main()
