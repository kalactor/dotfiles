from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from helpers import load_script

KIB = 1024
GIB = 1024 * KIB


def sample(
    total: float = 16,
    available: float = 8,
    buffers: float = 1,
    cached: float = 2,
    shared: float = 0.5,
    swap_total: float = 2,
    swap_free: float = 2,
) -> dict[str, int]:
    return {
        "MemTotal": int(total * GIB),
        "MemFree": int(available * GIB),
        "MemAvailable": int(available * GIB),
        "Buffers": int(buffers * GIB),
        "Cached": int(cached * GIB),
        "SReclaimable": 0,
        "Shmem": int(shared * GIB),
        "SwapTotal": int(swap_total * GIB),
        "SwapFree": int(swap_free * GIB),
    }


class MemoryModuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.memory = load_script("rice-memory")

    def test_read_meminfo_parses_kibibytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "meminfo"
            path.write_text(
                "MemTotal:       16384 kB\n"
                "MemAvailable:    8192 kB\n"
                "Malformed line\n",
                encoding="utf-8",
            )
            values = self.memory.read_meminfo(path)
        self.assertEqual(values["MemTotal"], 16384)
        self.assertEqual(values["MemAvailable"], 8192)
        self.assertNotIn("Malformed line", values)

    def test_used_is_total_minus_available(self):
        stats = self.memory.analyze(sample(total=16, available=6))
        self.assertEqual(stats["used"], 10 * GIB)
        self.assertEqual(stats["percent"], 62)

    def test_fallback_when_memavailable_is_missing(self):
        data = sample(total=16, available=8, buffers=1, cached=2, shared=0.5)
        del data["MemAvailable"]
        stats = self.memory.analyze(data)
        self.assertEqual(stats["available"], int(10.5 * GIB))
        self.assertEqual(stats["used"], int(5.5 * GIB))

    def test_thresholds_are_seventy_and_ninety(self):
        self.assertEqual(self.memory.state(69), "normal")
        self.assertEqual(self.memory.state(70), "warning")
        self.assertEqual(self.memory.state(89), "warning")
        self.assertEqual(self.memory.state(90), "critical")

    def test_tooltip_breaks_down_memory_and_swap(self):
        output = self.memory.render(sample(total=16, available=4), tops=[])
        tooltip = output["tooltip"]
        self.assertIn("12.0 GiB / 16.0 GiB", tooltip)
        self.assertIn("Available 4.0 GiB", tooltip)
        self.assertIn("Cache     2.0 GiB", tooltip)
        self.assertIn("Buffers   1.0 GiB", tooltip)
        self.assertIn("Swap      0 B / 2.0 GiB", tooltip)
        self.assertEqual(output["text"], "75%")
        self.assertEqual(output["percentage"], 75)
        self.assertEqual(output["class"], "warning")

    def test_missing_swap_is_reported_as_off(self):
        output = self.memory.render(sample(swap_total=0, swap_free=0), tops=[])
        self.assertIn("Swap      off", output["tooltip"])

    def test_top_processes_are_listed_largest_first(self):
        tops = [(2 * GIB, 123, "chrome"), (GIB // 2, 88, "kitty")]
        output = self.memory.render(sample(), tops=tops)
        chrome = output["tooltip"].index("chrome [123]")
        kitty = output["tooltip"].index("kitty [88]")
        self.assertLess(chrome, kitty)

    def test_drawer_exposes_highest_alert_even_when_closed(self):
        normal = self.memory.tools_summary(self.memory.render(sample(), tops=[]), 24)
        self.assertEqual(normal["text"], "")
        self.assertIn("24%", normal["tooltip"])
        alert = self.memory.tools_summary(self.memory.render(sample(available=4), tops=[]), 83)
        self.assertEqual(alert["class"], "critical")
        self.assertEqual(alert["text"], "\u2002CPU 83%\u2002RAM 75%")

    def test_single_alert_keeps_space_after_the_tools_icon(self):
        for cpu, ram, label in [(50, 30, "CPU 50%"), (12, 100, "RAM 100%")]:
            result = self.memory.tools_summary({"percentage": ram, "tooltip": ""}, cpu)
            self.assertEqual(result["text"], "\u2002" + label)

    def test_unreadable_meminfo_degrades_gracefully(self):
        output = self.memory.render({}, tops=[])
        self.assertEqual(output["text"], "--")
        self.assertEqual(output["class"], "normal")


if __name__ == "__main__":
    unittest.main()
