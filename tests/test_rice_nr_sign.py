from __future__ import annotations

import contextlib
import io
import json
import sys
import unittest
from unittest import mock

from helpers import load_script


class NightRivieraSignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sign = load_script("rice-nr-sign")

    def run_mode(self, mode: str) -> dict:
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["rice-nr-sign", mode]), \
                contextlib.redirect_stdout(out):
            self.sign.main()
        return json.loads(out.getvalue())

    def test_every_sign_mode_outputs_markup(self):
        for mode in self.sign.SIGNS:
            payload = self.run_mode(mode)
            self.assertTrue(payload["text"], mode)
            self.assertEqual(payload["class"], mode)

    def test_date_is_uppercase_and_timestamped(self):
        payload = self.run_mode("date")
        self.assertRegex(payload["text"], r">[A-Z]{3} \d{2} [A-Z]{3}<")
