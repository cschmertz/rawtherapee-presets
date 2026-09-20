from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageCms


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bin"))

from film_fx import process_image  # noqa: E402


class FilmEffectsTests(unittest.TestCase):
    def test_default_finish_does_not_add_texture(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "flat.tif"
            destination = Path(temporary) / "flat.jpg"
            Image.new("RGB", (96, 64), (128, 128, 128)).save(source)
            process_image(source, destination)
            with Image.open(destination) as result:
                np.testing.assert_array_equal(np.asarray(result), 128)

    def test_process_image_is_deterministic_and_preserves_icc(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            source = directory / "source.tif"
            first = directory / "first.jpg"
            second = directory / "second.jpg"
            icc = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
            Image.new("RGB", (96, 64), (210, 160, 90)).save(
                source, format="TIFF", icc_profile=icc
            )
            for destination in (first, second):
                process_image(
                    source,
                    destination,
                    halation=0.4,
                )
            self.assertEqual(
                hashlib.sha256(first.read_bytes()).digest(),
                hashlib.sha256(second.read_bytes()).digest(),
            )
            with Image.open(first) as result:
                self.assertEqual(result.size, (96, 64))
                self.assertTrue(result.info.get("icc_profile"))


if __name__ == "__main__":
    unittest.main()
