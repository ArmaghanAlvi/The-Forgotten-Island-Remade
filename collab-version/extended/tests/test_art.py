"""Tests for art/scenes.py (T3): shape, size, palette and independence from ui/ and game/."""
import ast
import dataclasses
import unittest
from pathlib import Path

from art import scenes
from art.scenes import SCENES, Scene

REQUIRED = {"beach", "forest", "mysterious_forest", "tribe_camp", "village", "cave",
            "volcano", "unknown_beach", "ocean", "hospital"}      # hospital: T9
GAME_DIR = Path(__file__).resolve().parent.parent
MAX_W, MAX_H = 72, 22


class SceneArtTests(unittest.TestCase):
    def test_all_required_scenes_present(self):
        self.assertTrue(REQUIRED <= set(SCENES), f"missing: {REQUIRED - set(SCENES)}")

    def test_ten_scenes(self):
        self.assertEqual(len(SCENES), 10)
        self.assertEqual(set(SCENES), REQUIRED)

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


class ArtToolTests(unittest.TestCase):
    """T9: the art tools run from inside collab-version/ and are never imported by the game."""

    def _load(self, name):
        import importlib.util
        spec = importlib.util.spec_from_file_location("tool_" + name, GAME_DIR / "tools" / (name + ".py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_preview_shows_the_hospital(self):
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(self._load("preview_art").main(["hospital"]), 0)
        import re
        shown = re.sub(r"\x1b\[[0-9;]*m", "", out.getvalue()).split("\n")
        self.assertEqual(shown[:len(SCENES["hospital"].rows)], SCENES["hospital"].rows)

    def test_compose_art_reproduces_every_scene(self):
        tool = self._load("compose_art")
        self.assertEqual(tool.OUT, GAME_DIR / "art" / "scenes.py")
        names = [name for name, _ in tool.SCENE_FUNCS]
        self.assertEqual(set(names), REQUIRED)
        for name, fn in tool.SCENE_FUNCS:
            with self.subTest(scene=name):
                rows, cols = fn().result()
                composed = scenes._scene("\n" + "\n".join(r.rstrip() for r in rows) + "\n",
                                         "\n" + "\n".join(c.rstrip() for c in cols) + "\n",
                                         tool.OVERRIDES.get(name))
                self.assertEqual(composed, SCENES[name])

    def test_tools_are_never_imported_by_the_game(self):
        for folder in ("game", "ui", "art"):
            for path in (GAME_DIR / folder).glob("*.py"):
                tree = ast.parse(path.read_text())
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        names = [a.name for a in node.names]
                    elif isinstance(node, ast.ImportFrom):
                        names = [node.module or ""]
                    else:
                        continue
                    for n in names:
                        self.assertNotIn(n.split(".")[0], ("tools", "compose_art", "art_html", "preview_art"),
                                         f"{path.name} imports {n}")
        main_src = (GAME_DIR / "main.py").read_text()
        self.assertNotIn("compose_art", main_src)
        self.assertNotIn("art_html", main_src)

    def test_hospital_has_no_people(self):
        # no faces, heads or stick figures: the bed is empty
        text = "\n".join(SCENES["hospital"].rows)
        for figure in ("\\o/", "(o.o)", "O-", "(:", ":)"):
            self.assertNotIn(figure, text)


if __name__ == "__main__":
    unittest.main()
