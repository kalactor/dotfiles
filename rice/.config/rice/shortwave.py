"""Shortwave playback visualizer. Cava reads the default output monitor only."""
from pathlib import Path
import os
import subprocess
from gi.repository import GLib

CONFIG = Path(__file__).parent / "themes/shortwave/spectrum.conf"
BANDS = 24
SILENCE = bytes(BANDS)


def equalizer(frame):
    """Cava places the bass bins of each channel next to the centre."""
    summed = [max(a, b) for a, b in zip(frame[11::-1], frame[12:])]
    return "".join("▁▂▃▄▅▆▇█"[max(summed[i:i+2]) // 32] for i in range(0, 12, 2))


class Spectrum:
    def __init__(self, receive):
        self.receive = receive
        self.child = None
        self.watch = None
        self.playing = False

    def set_playing(self, playing):
        if self.playing == playing:
            return
        self.playing = playing
        if not playing:
            self.stop()
            return
        try:
            self.child = subprocess.Popen(["cava", "-p", str(CONFIG)], stdout=subprocess.PIPE,
                                          stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        except OSError:
            return  # Transport controls still work without Cava.
        self.pending = b""
        self.watch = GLib.io_add_watch(self.child.stdout.fileno(), GLib.PRIORITY_DEFAULT,
                                       GLib.IO_IN | GLib.IO_HUP | GLib.IO_ERR, self.read)

    def read(self, fd, condition):
        data = os.read(fd, 4096)
        if not data:
            self.watch = None
            self.stop()
            return False
        self.pending += data
        end = len(self.pending) // BANDS * BANDS
        if end:
            self.receive(self.pending[end-BANDS:end])
            self.pending = self.pending[end:]
        return True

    def stop(self):
        if self.watch:
            GLib.source_remove(self.watch)
            self.watch = None
        if self.child:
            self.child.terminate()
            self.child.stdout.close()
            try:
                self.child.wait(timeout=.25)
            except subprocess.TimeoutExpired:
                self.child.kill()
                self.child.wait()
            self.child = None
        self.receive(SILENCE)
