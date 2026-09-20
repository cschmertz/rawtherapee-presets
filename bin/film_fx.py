#!/usr/bin/env python3
"""Finish color grades with optional halation and a single JPEG encode."""

from __future__ import annotations

import argparse
import math
import os
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


TINT = np.array([1.0, 0.55, 0.25], dtype=np.float32)
TILE_ROWS = 256


def _halation_in_place(rgb: np.ndarray, strength: float) -> None:
    if strength <= 0:
        return
    height, width = rgb.shape[:2]
    values = np.arange(256, dtype=np.float32)
    mask_lut = np.clip((values - 255.0 * 0.72) / (255.0 * 0.28), 0, 1) ** 2
    mask_lut = np.round(mask_lut * 255).astype(np.uint8)
    bright = rgb.max(axis=2)
    mask = mask_lut[bright]
    del bright

    radius = max(6.0, width * 0.004)
    glow_image = Image.fromarray(mask, mode="L").filter(ImageFilter.GaussianBlur(radius))
    glow = np.asarray(glow_image, dtype=np.uint8)
    del mask, glow_image

    for top in range(0, height, TILE_ROWS):
        bottom = min(height, top + TILE_ROWS)
        block = rgb[top:bottom].astype(np.float32)
        dose = glow[top:bottom].astype(np.float32)[..., None] * TINT
        dose *= strength
        np.clip(dose, 0, 255, out=dose)
        block = 255.0 - (255.0 - block) * (255.0 - dose) / 255.0
        rgb[top:bottom] = np.clip(block, 0, 255).astype(np.uint8)


def add_halation(rgb: np.ndarray, strength: float = 0.55) -> np.ndarray:
    """Return a halated uint8 RGB array without changing the caller's array."""
    result = np.clip(rgb, 0, 255).astype(np.uint8, copy=True)
    _halation_in_place(result, strength)
    return result


def _metadata(image: Image.Image) -> tuple[bytes, bytes | None]:
    exif = image.info.get("exif", b"")
    if not exif:
        try:
            values = image.getexif()
            exif = values.tobytes() if values else b""
        except (AttributeError, OSError, ValueError):
            exif = b""
    return exif, image.info.get("icc_profile")


def _atomic_jpeg_save(
    image: Image.Image,
    destination: Path,
    *,
    exif: bytes = b"",
    icc_profile: bytes | None = None,
) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.stem}.", suffix=".jpg", dir=destination.parent
    )
    os.close(descriptor)
    temporary = Path(temporary_name)
    options: dict[str, object] = {
        "quality": 95,
        "subsampling": 0,
        "optimize": True,
    }
    if exif:
        options["exif"] = exif
    if icc_profile:
        options["icc_profile"] = icc_profile
    try:
        image.save(temporary, format="JPEG", **options)
        temporary.chmod(0o644)
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def process_image(
    source: str | Path,
    destination: str | Path,
    *,
    halation: float = 0.0,
) -> Path:
    source_path = Path(source)
    destination_path = Path(destination)
    if not math.isfinite(halation) or not 0 <= halation <= 2:
        raise ValueError("halation must be finite and between 0 and 2")

    with Image.open(source_path) as image:
        exif, icc_profile = _metadata(image)
        rgb = np.array(image.convert("RGB"), dtype=np.uint8, copy=True)
    _halation_in_place(rgb, halation)
    finished = Image.fromarray(rgb, mode="RGB")
    _atomic_jpeg_save(
        finished, destination_path, exif=exif, icc_profile=icc_profile
    )
    print(f"{destination_path}: halation={halation}")
    return destination_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__
    )
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--halation", type=float, default=0.0)
    args = parser.parse_args()
    process_image(
        args.source,
        args.destination,
        halation=args.halation,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
