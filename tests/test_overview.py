"""Overview geometry and compositor commands without touching the running session."""
from dataclasses import replace
import sys
import unittest
from unittest.mock import patch

from helpers import ROOT

with patch.object(sys, "path", [str(ROOT / "rice/.config/rice"), *sys.path]):
    import overview as ov


MONITOR = dict(id=7, name="HDMI-A-1", x=0, y=-1080, scale=2, width=3840,
               height=2160, activeWorkspace={"id": 6}, focused=True)
CLIENT = dict(address="0x1234", stableId="1800abcf", monitor=7, workspace={"id": 6},
              at=[0, -1080], size=[960, 1080], mapped=True, hidden=False, initialClass="kitty")
WINDOW = ov.parse([MONITOR], [CLIENT]).windows[0]


class LayoutTests(unittest.TestCase):
    def test_scaled_display_at_negative_offset(self):
        self.assertEqual(WINDOW.area, ov.Rect(0, 0, .5, 1))
        self.assertEqual(ov.preview(6).project(WINDOW.area), ov.Rect(28, 156, 160, 180))

    def test_rotated_output(self):
        desktop = ov.parse([dict(MONITOR, transform=1)], [dict(CLIENT, size=[1080, 1920])])
        self.assertEqual(desktop.windows[0].area, ov.Rect(0, 0, 1, 1))

    def test_filter_special_hidden_and_disconnected(self):
        skipped = [dict(CLIENT, **changes) for changes in (
            {"workspace": {"id": -97}}, {"workspace": {"id": 11}}, {"hidden": True},
            {"mapped": False}, {"monitor": 77}, {"size": [0, 540]})]
        desktop = ov.parse([MONITOR], [CLIENT, *skipped])
        self.assertEqual(desktop.windows, [WINDOW])
        self.assertEqual(desktop.active, {6: "HDMI-A-1"})

    def test_top_window_and_covered_window_handle(self):
        floating = dict(CLIENT, address="0x2", stableId="abc", floating=True)
        desktop = ov.parse([MONITOR], [floating, CLIENT])
        self.assertEqual(ov.hit(desktop, 110, 240)[1].address, "0x2")
        win, rect = next(ov.handles(6, desktop.windows))
        self.assertEqual(ov.hit(desktop, rect.x+10, rect.y+5), (6, WINDOW))
        self.assertEqual(ov.hit(desktop, 250, 240), (6, None))
        self.assertEqual(ov.hit(desktop, 355, 240), (None, None))
        self.assertEqual(ov.hit(desktop, 420, 240), (7, None))

    def test_empty_cards_and_multi_display_navigation(self):
        self.assertLess(ov.CARDS[6].y, ov.CARDS[1].y)
        self.assertEqual(ov.navigate(6, "Left"), 10)
        self.assertEqual(ov.navigate(5, "Right"), 1)
        self.assertEqual(ov.navigate(3, "Up"), 8)
        self.assertEqual(ov.navigate(10, "Down"), 5)
        self.assertEqual(ov.navigate(8, "Up"), 8)
        for width, height in ((1920, 1080), (1366, 768), (1280, 1024)):
            s, x, y = ov.viewport(width, height)
            self.assertGreaterEqual(x, 0)
            self.assertGreaterEqual(y, 0)
            self.assertLessEqual(x+s*ov.WIDTH, width)
            self.assertLessEqual(y+s*ov.HEIGHT, height)


class ActionTests(unittest.TestCase):
    def setUp(self):
        self.hypr = self.enterContext(patch.object(ov, "hypr", return_value="ok"))

    def test_clicks_focus_only(self):
        ov.dispatch(10)
        self.hypr.assert_called_with("dispatch", "hl.dsp.focus({workspace=10})")
        ov.dispatch(6, WINDOW)
        self.assertIn("hl.dsp.focus({window=w})", self.hypr.call_args.args[1])

    def test_validated_silent_move(self):
        ov.dispatch(2, replace(WINDOW, name="test'); os.exit()"))
        command, expr = self.hypr.call_args.args
        self.assertEqual(command, "eval")
        self.assertNotIn("os.exit", expr)
        self.assertIn("w.mapped and not w.hidden", expr)
        self.assertIn("tostring(w.stable_id)=='1800abcf'", expr)
        self.assertIn("w.workspace.id==6 and not w.pinned", expr)
        self.assertIn("window.move({window=w,workspace=2,follow=false})", expr)
        self.assertIn("assert(w.workspace.id==2)", expr)

    def test_invalid_destination_pinned_or_bad_identity(self):
        for ws in (-1, 11, True, "1"):
            with self.assertRaises(ValueError):
                ov.dispatch(ws, WINDOW)
        for changes in (dict(address="0x1'"), dict(token="test'"), dict(pinned=True)):
            with self.assertRaises(ValueError):
                ov.dispatch(3, replace(WINDOW, **changes))
        self.hypr.assert_not_called()

    def test_stale_target_is_reported(self):
        self.hypr.return_value = "error: assertion failed"
        with self.assertRaises(RuntimeError):
            ov.dispatch(3, WINDOW)

    @patch.object(ov.subprocess, "run")
    def test_no_output_capture_fallback(self, run):
        self.assertIsNone(ov.capture(replace(WINDOW, token="")))
        run.assert_not_called()
        run.return_value.returncode = 1
        self.assertIsNone(ov.capture(WINDOW))
        self.assertEqual(run.call_count, 1)
        command = run.call_args.args[0]
        self.assertEqual(command[:3], ["grim", "-T", WINDOW.token])
        self.assertEqual(command[-1], "-")
