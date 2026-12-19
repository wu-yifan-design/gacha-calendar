"""Offline tests: python -m unittest discover -s tests -p test_artwork.py"""

import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image

from tools import artwork


def encoded(image, fmt="PNG", **options):
    buffer = io.BytesIO()
    image.save(buffer, fmt, **options)
    return buffer.getvalue()


class ArtworkTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.output = Path(directory.name) / "art"

    def test_webp_dimensions_names_and_repeatability(self):
        content = encoded(Image.new("RGB", (640, 360), "#abcdef"))
        result = artwork.process(content, self.output)
        self.assertEqual(result["accent"], "#abcdef")
        self.assertEqual(result["focal"], [0.5, 0.4])
        self.assertEqual(result, artwork.process(content, self.output))
        self.assertEqual(len(list(self.output.iterdir())), 2)
        for kind, size in (("hero", (1280, 720)), ("thumb", (320, 320))):
            self.assertRegex(result[kind], rf"^[0-9a-f]+-{kind}\.webp$")
            with Image.open(self.output / result[kind]) as image:
                self.assertEqual(image.size, size)
                self.assertEqual(image.format, "WEBP")

    def test_manual_focus_skips_detection_and_shifts_both_crops(self):
        image = Image.new("RGB", (600, 100), "red")
        image.paste("blue", (300, 0, 600, 100))
        with patch.object(artwork, "_face", side_effect=AssertionError):
            left = artwork.process(encoded(image), self.output, (0, 0.3))
            right = artwork.process(encoded(image), self.output, (1, 0.3))
        self.assertEqual(right["focal"], [1, 0.3])
        for kind in ("hero", "thumb"):
            self.assertNotEqual(left[kind], right[kind])
            for result, channel in ((left, 0), (right, 2)):
                with Image.open(self.output / result[kind]) as crop:
                    self.assertGreater(crop.getpixel((10, 10))[channel], 240)

    def test_largest_confident_anime_face_precedes_saliency(self):
        def face(x, size, score):
            box = SimpleNamespace(x=x, y=10, width=size, height=size)
            return SimpleNamespace(face=SimpleNamespace(pos=box), likelihood=score)

        faces = [face(1, 32, 1), face(120, 60, 0.9), face(0, 80, 0.1)]
        with patch.dict(sys.modules, {"animeface": SimpleNamespace(detect=lambda _: faces)}):
            result = artwork.process(encoded(Image.new("RGB", (200, 100))), self.output)
        self.assertEqual(result["focal"], [0.75, 0.4])

    def test_salient_patch_without_detector_dependencies(self):
        image = Image.new("RGB", (300, 200), "black")
        image.paste("yellow", (210, 30, 270, 90))
        with patch.dict(sys.modules, {"animeface": None, "cv2": None}):
            x, y = artwork.process(encoded(image), self.output)["focal"]
        self.assertAlmostEqual(x, 0.8, delta=0.06)
        self.assertAlmostEqual(y, 0.3, delta=0.06)

    def test_orientation_before_focus_and_metadata_removed(self):
        image = Image.new("RGB", (300, 100), "red")
        image.paste("blue", (150, 0, 300, 100))
        exif = Image.Exif()
        exif[274] = 6  # Rotate clockwise, so red is on top.
        exif[315] = "private"
        content = encoded(image, "JPEG", exif=exif, icc_profile=b"private")
        result = artwork.process(content, self.output, (0.5, 1))
        for kind in ("hero", "thumb"):
            with Image.open(self.output / result[kind]) as crop:
                self.assertGreater(crop.getpixel((10, 10))[2], 240)
                self.assertFalse(crop.getexif())
                self.assertNotIn("icc_profile", crop.info)
                self.assertNotIn("xmp", crop.info)

    def test_transparent_pixels_do_not_leak_hidden_rgb(self):
        content = encoded(Image.new("RGBA", (60, 60), (255, 0, 0, 0)))
        result = artwork.process(content, self.output, (0.5, 0.5))
        self.assertEqual(result["accent"], "#20232f")

    def test_refuse_invalid_images_before_writing(self):
        frame = Image.new("RGB", (64, 64))
        animated = encoded(frame, "WEBP", save_all=True,
                           append_images=[Image.new("RGB", frame.size, "red")])
        for data in (b"", b"<svg/>", encoded(frame, "BMP"), encoded(frame)[:30],
                     animated, bytes(artwork.MAX_BYTES + 1),
                     encoded(Image.new("L", (artwork.MAX_SIDE + 1, 1)))):
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                artwork.process(data, self.output)
        with patch.object(artwork, "MAX_PIXELS", 4095), self.assertRaises(ValueError):
            artwork.process(encoded(frame), self.output)
        self.assertFalse(self.output.exists())

    def test_refuse_invalid_focal_points(self):
        for point in ((-0.1, 0), (0, 1.1), (float("nan"), 0), (0.2,)):
            with self.subTest(point=point), self.assertRaises(ValueError):
                artwork.process(encoded(Image.new("RGB", (100, 50))), self.output, point)
        self.assertFalse(self.output.exists())

    def test_poster_regions_are_bounded(self):
        sheet = Image.new("RGB", (20, 200), "blue")
        sheet.paste("red", (0, 100, 20, 200))
        red = artwork.region(sheet, [0, 100, 20, 200])
        self.assertEqual(red.size, (20, 100))
        self.assertEqual(artwork.render(red, self.output)["accent"], "#ff0000")
        for box in ([-1, 0, 20, 50], [10, 0, 9, 50], [0, 0, 20, 201]):
            with self.assertRaises(ValueError):
                artwork.region(sheet, box)

    def test_cli_prints_json(self):
        source = self.output.parent / "test.webp"
        source.write_bytes(encoded(Image.new("RGB", (80, 100)), "WEBP"))
        result = subprocess.run(
            [sys.executable, artwork.__file__, source, self.output, "--focal", ".6", ".25"],
            check=True, capture_output=True, text=True,
        )
        data = json.loads(result.stdout)
        self.assertEqual(data["focal"], [0.6, 0.25])
        self.assertTrue((self.output / data["hero"]).is_file())


if __name__ == "__main__":
    unittest.main()
