import importlib.util
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "figure" / "scripts" / "style_constants.py"
SPEC = importlib.util.spec_from_file_location("style_constants_catalog", SCRIPT)
style_constants = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(style_constants)


class PaletteCatalogTests(unittest.TestCase):
    def test_expected_palettes_are_registered(self):
        expected = {
            "okabe_ito_7",
            "nature_semantic_6",
            "nmi_pastel_6",
            "user_coolwarm_7",
            "user_earthwater_8",
            "user_spectrum_8",
            "user_soft_10",
        }
        self.assertEqual(set(style_constants.PALETTE_CATALOG), expected)

    def test_colors_are_unique_hex_values_within_each_palette(self):
        pattern = re.compile(r"^#[0-9A-F]{6}$")
        for name, palette in style_constants.PALETTE_CATALOG.items():
            with self.subTest(name=name):
                self.assertTrue(all(pattern.fullmatch(color) for color in palette))
                self.assertEqual(len(palette), len(set(palette)))

    def test_get_palette_returns_requested_prefix(self):
        self.assertEqual(
            style_constants.get_palette("nature_semantic_6", 3),
            ("#0F4D92", "#8BCF8B", "#B64342"),
        )

    def test_get_palette_rejects_unknown_or_oversized_request(self):
        with self.assertRaises(ValueError):
            style_constants.get_palette("missing")
        with self.assertRaises(ValueError):
            style_constants.get_palette("okabe_ito_7", 8)


if __name__ == "__main__":
    unittest.main()
