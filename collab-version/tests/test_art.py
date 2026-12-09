"""Tests for art/scenes.py (T3): shape, size, palette and independence from ui/ and game/."""
import ast
import dataclasses
import unittest
from pathlib import Path

from art import scenes
from art.scenes import SCENES, Scene

REQUIRED = {"beach", "forest", "mysterious_forest", "tribe_camp", "village", "cave",
            "volcano", "unknown_beach", "ocean"}
MAX_W, MAX_H = 72, 22


class SceneArtTests(unittest.TestCase):
    def test_all_required_scenes_present(self):
        self.assertTrue(REQUIRED <= set(SCENES), f"missing: {REQUIRED - set(SCENES)}")

    def test_scene_is_frozen_dataclass_with_contract_fields(self):
        self.assertTrue(dataclasses.is_dataclass(Scene))
        self.assertEqual([f.name for f in dataclasses.fields(Scene)], ["rows", "colors", "palette"])
        with self.assertRaises(dataclasses.FrozenInstanceError):
            SCENES["beach"].rows = []

    def test_rows_and_colors_have_same_shape(self):
        for name, sc in SCENES.items():
            with self.subTest(scene=name):
                self.assertIsInstance(sc, Scene)
                self.assertEqual(len(sc.rows), len(sc.colors))
                for y, (row, col) in enumerate(zip(sc.rows, sc.colors)):
                    self.assertEqual(len(row), len(col), f"row {y}")

    def test_within_size_limit(self):
        for name, sc in SCENES.items():
            with self.subTest(scene=name):
                self.assertGreater(len(sc.rows), 0)
                self.assertLessEqual(len(sc.rows), MAX_H)
                for row in sc.rows:
                    self.assertLessEqual(len(row), MAX_W)

    def test_rows_are_rectangular(self):
        for name, sc in SCENES.items():
            with self.subTest(scene=name):
                self.assertEqual(len({len(r) for r in sc.rows}), 1)

    def test_color_keys_are_in_palette_or_space(self):
        for name, sc in SCENES.items():
            with self.subTest(scene=name):
                used = {k for line in sc.colors for k in line}
                missing = used - set(sc.palette) - {" "}
                self.assertFalse(missing, f"keys not in palette: {sorted(missing)}")

    def test_palette_values_are_rgb(self):
        for name, sc in SCENES.items():
            with self.subTest(scene=name):
                for key, rgb in sc.palette.items():
                    self.assertEqual(len(key), 1)
                    self.assertNotEqual(key, " ")
                    self.assertEqual(len(rgb), 3)
                    for v in rgb:
                        self.assertIsInstance(v, int)
                        self.assertTrue(0 <= v <= 255)

    def test_characters_are_printable_ascii(self):
        # One column per character in any terminal: no tabs, no wide or control characters.
        for name, sc in SCENES.items():
            with self.subTest(scene=name):
                for row in sc.rows:
                    self.assertTrue(all(32 <= ord(ch) < 127 for ch in row), repr(row))

    def test_scenes_module_imports_nothing_from_ui_or_game(self):
        tree = ast.parse(Path(scenes.__file__).read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            else:
                continue
            for n in names:
                self.assertFalse(n.split(".")[0] in ("ui", "game"), n)


if __name__ == "__main__":
    unittest.main()
