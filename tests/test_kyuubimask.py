"""Unit tests for the kyuubimask script (config generation only).

Run: python3 -m unittest discover -s tests -v
The end-to-end behaviour against a real dunst is covered separately by
tests/integration-xvfb.sh.
"""

import importlib.machinery
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "bin" / "kyuubimask"
loader = importlib.machinery.SourceFileLoader("kyuubimask", str(SCRIPT))
spec = importlib.util.spec_from_loader("kyuubimask", loader)
km = importlib.util.module_from_spec(spec)
spec.loader.exec_module(km)

DEFAULTS = {"mask_text": "新しい通知", "show_app_name": False, "mask_critical": True}


class SandboxTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        os.environ["KYUUBIMASK_CONFIG_HOME"] = str(root / "config")
        os.environ["KYUUBIMASK_STATE_HOME"] = str(root / "state")
        self.config = root / "config"
        self.state = root / "state"

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("KYUUBIMASK_CONFIG_HOME", None)
        os.environ.pop("KYUUBIMASK_STATE_HOME", None)


class TestMaskRule(SandboxTestCase):
    def test_default_rule_hides_everything(self):
        rule = km.dunst_mask_rule(DEFAULTS)
        self.assertIn("[kyuubimask]", rule)
        self.assertIn('format = "<b>新しい通知</b>"', rule)
        self.assertNotIn("%s", rule)
        self.assertNotIn("%b", rule)
        self.assertNotIn("%a", rule)
        self.assertIn("icon_position = off", rule)

    def test_show_app_name(self):
        settings = {**DEFAULTS, "show_app_name": True}
        self.assertIn("%a", km.dunst_mask_rule(settings))
        self.assertIn("%a", km.mako_snippet(settings))

    def test_critical_pass_through_rule_comes_after_mask(self):
        settings = {**DEFAULTS, "mask_critical": False}
        rule = km.dunst_mask_rule(settings)
        self.assertLess(rule.index("[kyuubimask]"), rule.index("msg_urgency = critical"))

    def test_setup_dunst_appends_rule_last_and_backs_up(self):
        dunstrc = self.config / "dunst" / "dunstrc"
        dunstrc.parent.mkdir(parents=True)
        original = '[global]\n    format = "<b>%s</b>\\n%b"\n'
        dunstrc.write_text(original, encoding="utf-8")

        km.setup_dunst(DEFAULTS)
        text = dunstrc.read_text(encoding="utf-8")
        # User config first, mask rule last so it wins.
        self.assertLess(text.index("[global]"), text.index("[kyuubimask]"))
        backup = dunstrc.with_name("dunstrc.kyuubimask-backup")
        self.assertEqual(backup.read_text(encoding="utf-8"), original)

        # Re-running refreshes the managed block instead of duplicating.
        km.setup_dunst({**DEFAULTS, "mask_text": "Notification"})
        text = dunstrc.read_text(encoding="utf-8")
        self.assertEqual(text.count("[kyuubimask]"), 1)
        self.assertIn("Notification", text)
        self.assertIn("[global]", text)

    def test_setup_dunst_without_existing_config(self):
        km.setup_dunst(DEFAULTS)
        dunstrc = self.config / "dunst" / "dunstrc"
        self.assertIn("[kyuubimask]", dunstrc.read_text(encoding="utf-8"))


class TestMakoSetup(SandboxTestCase):
    def test_setup_appends_once_and_backs_up(self):
        mako_config = self.config / "mako" / "config"
        mako_config.parent.mkdir(parents=True)
        mako_config.write_text("font=Sans 11\n", encoding="utf-8")

        first = km.setup_mako(DEFAULTS)
        self.assertIn("added", first)
        text = mako_config.read_text(encoding="utf-8")
        self.assertIn("font=Sans 11", text)
        self.assertIn("[mode=kyuubimask]", text)
        self.assertIn("icons=0", text)
        backup = mako_config.with_name("config.kyuubimask-backup")
        self.assertEqual(backup.read_text(encoding="utf-8"), "font=Sans 11\n")

        second = km.setup_mako(DEFAULTS)
        self.assertIn("already set up", second)
        self.assertEqual(mako_config.read_text(encoding="utf-8").count("[mode=kyuubimask]"), 1)


class TestSettings(SandboxTestCase):
    def test_defaults_without_config_file(self):
        self.assertEqual(km.load_settings(), DEFAULTS)

    def test_reads_config_file(self):
        path = self.config / "kyuubimask" / "config.ini"
        path.parent.mkdir(parents=True)
        path.write_text(
            "[kyuubimask]\nmask_text = New notification\nshow_app_name = true\n",
            encoding="utf-8",
        )
        settings = km.load_settings()
        self.assertEqual(settings["mask_text"], "New notification")
        self.assertTrue(settings["show_app_name"])
        self.assertTrue(settings["mask_critical"])


class TestState(SandboxTestCase):
    def test_state_round_trip(self):
        self.assertFalse(km.read_state())
        km.write_state(True)
        self.assertTrue(km.read_state())
        km.write_state(False)
        self.assertFalse(km.read_state())


if __name__ == "__main__":
    unittest.main()
