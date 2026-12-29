"""Exercise desktop actions without using the live audio, radios or monitors."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from helpers import ROOT, SCRIPTS

with patch.object(sys, "path", [str(ROOT / "rice/.config/rice"), *sys.path]):
    import quick_controls as controls


class QuickSettingsTests(unittest.TestCase):
    def setUp(self):
        self.run = self.enterContext(patch.object(controls, "run"))

    def test_wifi_names_are_display_only(self):
        self.run.side_effect = ["enabled:enabled", "wifi:connected:Office: 5G",
                                "ethernet:other:no:Dock\n802-11-wireless:test-id:yes:Office: 5G"]
        self.assertEqual(controls.state("wifi").detail, "Office: 5G")
        network, = controls.devices("wifi")
        self.assertEqual(network.title, "Office: 5G")
        self.assertTrue(network.selected)
        self.assertEqual(network.command[-2:], ("uuid", "test-id"))

    def test_no_adapter_and_radio_off_are_different(self):
        self.run.return_value = "enabled:disabled"
        self.assertFalse(controls.state("wifi").active)
        self.run.return_value = "missing:disabled"
        with self.assertRaises(RuntimeError):
            controls.state("wifi")

    def test_pairing_and_connections(self):
        headset = "Device AB:CD:EF:01:02:03 Studio headphones"
        self.run.side_effect = [headset, headset + "\nDevice 11:22:33:44:55:66 Mouse"]
        connected, available = controls.devices("bluetooth")
        self.assertEqual(connected.command, ("bluetoothctl", "disconnect", "AB:CD:EF:01:02:03"))
        self.assertEqual(available.command, ("bluetoothctl", "connect", "11:22:33:44:55:66"))

    def test_muting_does_not_change_volume(self):
        self.run.return_value = "Volume: 0.71 [MUTED]"
        state = controls.state("volume")
        self.assertFalse(state.active)
        self.assertEqual(state.value, 71)
        controls.change("volume", True)
        self.run.assert_called_with("wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0")
        controls.change("mic", False)
        self.run.assert_called_with("wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "1")
        controls.change("volume", 124)
        self.run.assert_called_with("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "100%")

    def test_audio_source_excludes_monitor_inputs(self):
        self.run.side_effect = ["mic", json.dumps([
            {"name": "mic", "description": "USB microphone"},
            {"name": "sink.monitor", "description": "System sound"},
        ])]
        mic, = controls.devices("mic")
        self.assertTrue(mic.selected)
        self.assertEqual(mic.command, ("pactl", "set-default-source", "mic"))

    def test_display_outputs_identify_the_connector_and_keep_the_real_sink(self):
        self.run.side_effect = ["gpu.pro-output-3", json.dumps([
            {"name": "gpu.pro-output-3", "description": "GPU Pro", "properties": {"alsa.name": "HDMI2"}},
            {"name": "usb", "description": "USB headset"},
        ]), json.dumps([{"name": "HDMI-A-1", "model": "HDMI2"}])]
        display, usb = controls.devices("volume")
        self.assertEqual(display.title, "HDMI2  ·  HDMI-A-1")
        self.assertTrue(display.selected)
        self.assertEqual(display.command, ("pactl", "set-default-sink", "gpu.pro-output-3"))
        self.assertEqual(usb.title, "USB headset")

    def test_display_labels_do_not_guess_when_ambiguous_or_offline(self):
        self.run.side_effect = [json.dumps([{"name": "DP-1", "model": "Panel"},
                                            {"name": "DP-2", "model": "Panel"}]), OSError()]
        self.assertEqual(controls.display_outputs(), {})
        self.assertEqual(controls.display_outputs(), {})

    def test_shared_inhibitor_and_dnd_use_explicit_state(self):
        self.run.return_value = "active"
        self.assertTrue(controls.state("awake").active)
        controls.change("awake", False)
        self.run.assert_called_with("systemctl", "--user", "stop", "rice-awake.service")
        controls.change("dnd", True)
        self.run.assert_called_with("swaync-client", "-dn")

    def test_available_profiles_only(self):
        self.run.side_effect = ["* balanced:\n  CpuDriver: platform\n  power-saver:", "balanced"]
        profile = controls.state("power")
        self.assertEqual(profile.profiles, ("power-saver", "balanced"))
        self.assertEqual(profile.detail, "balanced")
        with self.assertRaises(ValueError):
            controls.change("power", "invalid")


class DisplayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = dict(os.environ, XDG_RUNTIME_DIR=str(self.root), PATH=f"{self.root}:/usr/bin",
                        DISP="Display 2\n  DRM connector: card1-DP-3", TRACE=str(self.root / "calls"))
        for name, code in {
            "ddcutil": 'echo "$*" >> "$TRACE"\ncase "$1" in\n'
                       'detect) echo "$DISP" ;;\ngetvcp) echo "VCP 10 C 35 50" ;;\nesac',
            "notify-send": "exit 0",
        }.items():
            path = self.root / name
            path.write_text("#!/bin/sh\n" + code + "\n")
            path.chmod(0o755)

    def invoke(self, *args):
        return subprocess.run([SCRIPTS / "rice-brightness", *args], env=self.env,
                              capture_output=True, text=True)

    def test_read_only_and_normalized_brightness(self):
        self.assertEqual(self.invoke("get").stdout.strip(), "70")
        self.assertNotIn("setvcp", (self.root / "calls").read_text())
        self.assertEqual(self.invoke("set", "80").returncode, 0)
        self.assertIn("setvcp 10 40 --display 2", (self.root / "calls").read_text())

    def test_unplugged_display_never_falls_back_to_display_one(self):
        self.env["DISP"] = "Display 1\n  DRM connector: card1-HDMI-A-1"
        self.assertNotEqual(self.invoke("down").returncode, 0)
        self.assertNotIn("setvcp", (self.root / "calls").read_text())

    def test_burst_uses_one_write_and_reports_representable_level(self):
        result = self.invoke("adjust", "++-")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "76")
        self.assertEqual((self.root / "rice-brightness.percent").read_text().strip(), "76")
        calls = (self.root / "calls").read_text()
        self.assertEqual(calls.count("setvcp"), 1)
        self.assertIn("setvcp 10 38 --display 2", calls)

    def test_cancelled_steps_and_invalid_input_never_write(self):
        self.assertNotEqual(self.invoke("adjust", "+x").returncode, 0)
        self.assertEqual(self.invoke("adjust", "+-").stdout.strip(), "70")
        self.assertNotIn("setvcp", (self.root / "calls").read_text())
