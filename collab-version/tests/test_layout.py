"""Tests for ui.layout (contract section 5)."""

import unittest

from ui.layout import Layout, Rect


class TestLayout(unittest.TestCase):
    def test_minimum_size(self):
        lay = Layout(120, 34)
        self.assertFalse(lay.too_small)
        self.assertEqual(lay.story, Rect(1, 0, 58, 34))       # x 1..58
        self.assertEqual(lay.divider, Rect(60, 0, 1, 34))
        self.assertEqual(lay.right, Rect(61, 0, 59, 34))      # x 61..119
        self.assertEqual(lay.status, Rect(61, 25, 59, 9))
        self.assertEqual(lay.art, Rect(61, 0, 59, 25))
        # 0.64 * 59 = 37.8 -> min 46; 0.62 * 25 = 15.5 -> round() = 16
        self.assertEqual((lay.overlay.w, lay.overlay.h), (46, 16))
        self.assertEqual(lay.overlay, Rect(61 + 6, 4, 46, 16))

    def test_large_window(self):
        lay = Layout(200, 60)
        self.assertEqual(lay.story, Rect(1, 0, 98, 60))
        self.assertEqual(lay.divider.x, 100)
        self.assertEqual(lay.right, Rect(101, 0, 99, 60))
        self.assertEqual(lay.status, Rect(101, 51, 99, 9))
        self.assertEqual(lay.art, Rect(101, 0, 99, 51))
        w, h = round(0.64 * 99), round(0.62 * 51)            # 63, 32
        self.assertEqual((lay.overlay.w, lay.overlay.h), (w, h))
        self.assertEqual(lay.overlay.x, 101 + (99 - w) // 2)
        self.assertEqual(lay.overlay.y, (51 - h) // 2)

    def test_odd_width(self):
        lay = Layout(161, 45)
        self.assertEqual(lay.story.x + lay.story.w - 1, 161 // 2 - 2)
        self.assertEqual(lay.divider.x, 80)
        self.assertEqual(lay.right.x, 81)
        self.assertEqual(lay.right.x + lay.right.w - 1, 160)

    def test_overlay_inside_art(self):
        for cols in range(120, 260, 7):
            for rows in range(34, 80, 5):
                lay = Layout(cols, rows)
                o, a = lay.overlay, lay.art
                self.assertTrue(a.x <= o.x and o.right <= a.right, (cols, rows))
                self.assertTrue(a.y <= o.y and o.bottom <= a.bottom, (cols, rows))
                self.assertGreaterEqual(o.w, 46)
                self.assertGreaterEqual(o.h, 16)

    def test_too_small(self):
        self.assertTrue(Layout(119, 34).too_small)
        self.assertTrue(Layout(120, 33).too_small)
        self.assertTrue(Layout(80, 24).too_small)
        self.assertEqual(Layout(80, 24).too_small_message,
                         "Please make the window larger (need 120×34, now 80×24)")
        lay = Layout(40, 10)                  # still builds without negative sizes
        self.assertTrue(lay.overlay.w >= 0 and lay.overlay.h >= 0)

    def test_ending_mode(self):
        lay = Layout(150, 40).with_ending_mode(True)
        self.assertEqual(lay.story, Rect(1, 0, 148, 40))
        self.assertIsNone(lay.right)
        self.assertIsNone(lay.art)
        self.assertIsNone(lay.status)
        self.assertIsNone(lay.overlay)
        back = lay.with_ending_mode(False)
        self.assertEqual(back.story, Layout(150, 40).story)
        self.assertIsNotNone(back.overlay)

    def test_rect_helpers(self):
        r = Rect(2, 3, 4, 5)
        self.assertEqual((r.right, r.bottom), (6, 8))
        self.assertTrue(r.contains(2, 3) and r.contains(5, 7))
        self.assertFalse(r.contains(6, 3) or r.contains(2, 8))
        self.assertEqual(r.inset(1), Rect(3, 4, 2, 3))


if __name__ == "__main__":
    unittest.main()
