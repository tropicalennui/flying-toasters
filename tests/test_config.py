import json
import os
import pathlib
import tempfile
import unittest
from unittest import mock

from flying_toasters import config


class SettingsTest(unittest.TestCase):
    def load(self, text):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "settings.json"
            if text is not None:
                path.write_text(text)
            return config.load(path)

    def test_missing_or_broken_file_gives_defaults(self):
        for text in (None, "", "{oops", "[]", "null"):
            self.assertEqual(self.load(text), config.DEFAULTS)

    def test_good_settings_are_used(self):
        wanted = {"enabled": False, "start_after_minutes": 5, "mouse_sensitivity": "low"}
        self.assertEqual(self.load(json.dumps(wanted)), wanted)

    def test_bad_values_fall_back_one_by_one(self):
        for minutes in (0, -1, "2", True, None, 1e9):
            got = self.load(json.dumps({"enabled": False, "start_after_minutes": minutes, "mouse_sensitivity": []}))
            self.assertEqual(got, {**config.DEFAULTS, "enabled": False})


    def test_saved_settings_load_again(self):
        wanted = {"enabled": False, "start_after_minutes": 8, "mouse_sensitivity": "high"}
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "new" / "settings.json"
            config.save(wanted, path)
            self.assertEqual(config.load(path), wanted)
            self.assertEqual([p.name for p in path.parent.iterdir()], ["settings.json"])


class OutlookTest(unittest.TestCase):
    def outlook(self, blank, **changes):
        return config.outlook({**config.DEFAULTS, **changes}, blank)

    def test_play_time(self):
        self.assertEqual(self.outlook(600), ("Toasters will play for 8 minutes before the screen blanks.", False))
        self.assertEqual(self.outlook(180), ("Toasters will play for 1 minute before the screen blanks.", False))

    def test_warns_when_blank_comes_first_or_together(self):
        self.assertTrue(self.outlook(60)[1])
        self.assertTrue(self.outlook(120)[1])

    def test_never_blank_and_switched_off_are_not_problems(self):
        self.assertFalse(self.outlook(0)[1])
        self.assertFalse(self.outlook(60, enabled=False)[1])


class OnlyOneTest(unittest.TestCase):
    def test_second_copy_is_refused_until_the_first_ends(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, XDG_RUNTIME_DIR=folder):
            first = config.only_one("x")
            self.assertIsNotNone(first)
            self.assertIsNone(config.only_one("x"))
            first.close()
            again = config.only_one("x")
            self.assertIsNotNone(again)
            again.close()
