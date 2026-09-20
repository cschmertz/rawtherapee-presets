from __future__ import annotations

import sys
import configparser
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bin"))

from presetlib import (  # noqa: E402
    PresetError,
    _read_effects,
    load_look,
    materialize_profile,
    validate_repository,
)


class PresetLibraryTests(unittest.TestCase):
    def test_effects_reject_legacy_grain_and_nonfinite_doses(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "fx.conf"
            for value in ("01 8 1.6 0.55", "01 nan", "01 inf", "01 -0.1", "01 2.1"):
                with self.subTest(value=value):
                    path.write_text(value, encoding="utf-8")
                    with self.assertRaises(PresetError):
                        _read_effects(path)

    def test_repository_contract(self) -> None:
        errors, warnings = validate_repository(ROOT)
        self.assertEqual(errors, [])
        self.assertLessEqual(len(warnings), 4)
        self.assertEqual(len(load_look(ROOT, "boardwalk").presets), 4)

    def test_bleach_bypass_is_a_curve_based_strength_progression(self) -> None:
        look = load_look(ROOT, "bleach-bypass")
        self.assertEqual(
            [preset.label for preset in look.presets.values()],
            ["Half", "Silver", "Grit"],
        )
        self.assertTrue(
            all(preset.clut_name is None for preset in look.presets.values())
        )
        contrasts = []
        for preset in look.presets.values():
            profile = configparser.ConfigParser()
            profile.read(preset.path)
            contrasts.append(profile.getint("Exposure", "Contrast"))
        self.assertLess(contrasts[0], contrasts[1])
        self.assertLess(contrasts[1], contrasts[2])

    def test_materializes_clut_profile_without_changing_source(self) -> None:
        look = load_look(ROOT, "portra")
        preset = look.presets["01"]
        source_text = preset.path.read_text(encoding="utf-8")
        self.assertIn("ClutFilename=cluts/", source_text)
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / preset.path.name
            materialize_profile(preset, ROOT, output)
            materialized = output.read_text(encoding="utf-8")
            self.assertIn(f"ClutFilename={ROOT / 'cluts'}", materialized)
        self.assertEqual(preset.path.read_text(encoding="utf-8"), source_text)


if __name__ == "__main__":
    unittest.main()
