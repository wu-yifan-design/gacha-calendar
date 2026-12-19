"""Offline calendar artwork: python tools/artwork.py INPUT OUTPUT_DIR [--focal X Y].

Focal coordinates are fractions of the upright original, measured from top left.
The anime detector ships with its weights. Optional OpenCV 4 adds photo detection.
"""

import argparse
import hashlib
import io
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter, ImageOps, ImageStat

MAX_BYTES = 12 * 1024 * 1024
MAX_PIXELS = 16_000_000
MAX_SIDE = 8192
SIZES = {"hero": (1280, 720), "thumb": (320, 320)}


def _decode(content: bytes, *, sheet=False) -> Image.Image:
    limit = 24 * 1024**2 if sheet else MAX_BYTES
    if not 0 < len(content) <= limit:
        raise ValueError("素材为空或超过大小限制")
    try:
        with Image.open(io.BytesIO(content), formats=("JPEG", "PNG", "WEBP")) as src:
            side, pixels = (20000, 22000000) if sheet else (MAX_SIDE, MAX_PIXELS)
            if max(src.size) > side or src.width * src.height > pixels:
                raise ValueError("图片分辨率超限")
            if getattr(src, "is_animated", False):
                raise ValueError("不支持动图")
            ImageOps.exif_transpose(src, in_place=True)
            if src.has_transparency_data:
                rgba = src.convert("RGBA")
                image = Image.new("RGB", src.size, "#20232f")
                image.paste(rgba, mask=rgba.getchannel("A"))
            else:
                image = src.convert("RGB")
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("仅支持完整的 JPEG、PNG 或 WebP 静态图片") from exc
    image.info.clear()
    return image


def _face(image: Image.Image) -> tuple[float, float] | None:
    """Prefer the largest confident anime face, then try photographic faces."""
    if min(image.size) < 32:
        return None
    try:
        import animeface
    except ImportError:
        pass
    else:
        boxes = [f.face.pos for f in animeface.detect(image) if f.likelihood >= 0.5]
        if boxes:
            box = max(boxes, key=lambda b: b.width * b.height)
            return ((box.x + box.width / 2) / image.width,
                    (box.y + box.height / 2) / image.height)

    try:
        import cv2
        import numpy as np
    except ImportError:
        return None
    if not hasattr(cv2, "CascadeClassifier"):
        return None
    cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    if not cascade.empty():
        gray = ImageOps.equalize(image.convert("L"))
        faces = cascade.detectMultiScale(np.asarray(gray), minNeighbors=5, minSize=(30, 30))
        if len(faces):
            x, y, w, h = map(int, max(faces, key=lambda b: b[2] * b[3]))
            return (x + w / 2) / image.width, (y + h / 2) / image.height
    return None


def _saliency(image: Image.Image) -> tuple[float, float]:
    """Find a coherent patch with unusual color and detail, not a single edge."""
    sample = image.resize((96, 96), Image.Resampling.BILINEAR)
    background = Image.new("RGB", sample.size, tuple(ImageStat.Stat(sample).median))
    contrast = ImageChops.difference(sample, background).convert("L")
    detail = ImageChops.difference(sample, sample.filter(ImageFilter.GaussianBlur(3))).convert("L")
    score = ImageChops.add(contrast, ImageChops.add(detail, detail))
    score = score.filter(ImageFilter.GaussianBlur(8))
    # A small composition prior breaks ties away from borders and title bars.
    best, point = 0, (0.5, 0.4)
    for i, value in enumerate(score.get_flattened_data()):
        x, y = (i % 96 + 0.5) / 96, (i // 96 + 0.5) / 96
        weight = value * (1 - (x - 0.5) ** 2 - (y - 0.4) ** 2)
        if weight > best:
            best, point = weight, (x, y)
    return point


def _accent(image: Image.Image) -> str:
    # Favor a frequent saturated color over the neutral backdrop.
    sample = image.resize((96, 96)).quantize(colors=12).convert("RGB")
    colors = sample.getcolors()
    _, rgb = max(colors, key=lambda item: item[0] * (32 + max(item[1]) - min(item[1])))
    return "#%02x%02x%02x" % rgb


def _encode(image: Image.Image, size: tuple[int, int], focal: tuple[float, float]) -> bytes:
    # Center the focus in each crop, clamping the crop (not the focus) at edges.
    scale = min(image.width / size[0], image.height / size[1])
    w, h = min(image.width, size[0] * scale), min(image.height, size[1] * scale)
    x = min(max(0, focal[0] * image.width - w / 2), image.width - w)
    y = min(max(0, focal[1] * image.height - h / 2), image.height - h)
    crop = image.resize(size, Image.Resampling.LANCZOS, box=(x, y, x + w, y + h))
    buffer = io.BytesIO()
    crop.save(buffer, "WEBP", quality=84, method=4)
    return buffer.getvalue()


def process(content: bytes, output_dir: Path, focal: tuple[float, float] | None = None) -> dict:
    """Create two content-addressed WebPs and return JSON-ready relative names."""
    return render(_decode(content), output_dir, focal)


def region(sheet: Image.Image, box) -> Image.Image:
    x, y, right, bottom = box
    if not (0 <= x < right <= sheet.width and 0 <= y < bottom <= sheet.height):
        raise ValueError("长图裁切区域越界")
    return sheet.crop(box)


def render(image: Image.Image, output_dir: Path, focal=None) -> dict:
    if focal is not None and (len(focal) != 2 or not all(0 <= v <= 1 for v in focal)):
        raise ValueError("焦点坐标必须在 0 到 1 之间")
    if focal is None:
        preview = ImageOps.contain(image, (768, 768)) if max(image.size) > 768 else image
        point = _face(preview) or _saliency(preview)
        focal = tuple(round(min(1.0, max(0.0, v)), 5) for v in point)
    variants = {name: _encode(image, size, focal) for name, size in SIZES.items()}
    digest = hashlib.sha256(b"".join(variants.values())).hexdigest()[:20]
    result = {"focal": list(focal), "accent": _accent(image)}
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, data in variants.items():
        result[name] = f"{digest}-{name}.webp"
        (output_dir / result[name]).write_bytes(data)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--focal", nargs=2, type=float, metavar=("X", "Y"))
    args = parser.parse_args()
    try:
        with args.input.open("rb") as file:
            result = process(file.read(MAX_BYTES + 1), args.output_dir, args.focal)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
