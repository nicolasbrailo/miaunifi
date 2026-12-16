import json
import logging
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace

from miaunifi import device
from miaunifi.__main__ import JournalFormatter, handle_upgrade, reported_version


class TestVersion(unittest.TestCase):
    def test_newer_version(self):
        self.assertTrue(device.newer_version("6.6.77.15402", "6.6.55.15189"))
        self.assertTrue(device.newer_version("6.10.0", "6.9.9"))
        self.assertFalse(device.newer_version("6.6.55.15189", "6.6.55.15189"))
        self.assertFalse(device.newer_version("6.5.0", "6.6.55"))
        self.assertFalse(device.newer_version(None, "6.6.55"))


class TestUpgrade(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.cfg = SimpleNamespace(state=os.path.join(self.dir.name, "state.json"))
        self.state = {}

    def tearDown(self):
        self.dir.cleanup()

    def test_claims_newer_version(self):
        self.assertEqual(reported_version(self.state), device.VERSION)
        handle_upgrade({"_type": "upgrade", "version": "99.0.1"}, self.state, self.cfg)
        self.assertEqual(reported_version(self.state), "99.0.1")
        with open(self.cfg.state) as f:
            self.assertEqual(json.load(f)["version"], "99.0.1")

    def test_ignores_older_version(self):
        handle_upgrade({"_type": "upgrade", "version": "99.0.1"}, self.state, self.cfg)
        handle_upgrade({"_type": "upgrade", "version": "98.0"}, self.state, self.cfg)
        self.assertEqual(reported_version(self.state), "99.0.1")

    def test_code_version_wins_over_stale_state(self):
        self.assertEqual(reported_version({"version": "1.0"}), device.VERSION)



class TestJournalFormatter(unittest.TestCase):
    def fmt(self, level, msg, exc_info=None):
        record = logging.LogRecord("miaunifi", level, __file__, 1, msg, None, exc_info)
        return JournalFormatter("%(levelname)s %(message)s").format(record)

    def test_priorities(self):
        self.assertEqual(self.fmt(logging.CRITICAL, "x"), "<2>CRITICAL x")
        self.assertEqual(self.fmt(logging.ERROR, "x"), "<3>ERROR x")
        self.assertEqual(self.fmt(logging.WARNING, "x"), "<4>WARNING x")
        self.assertEqual(self.fmt(logging.INFO, "x"), "<6>INFO x")
        self.assertEqual(self.fmt(logging.DEBUG, "x"), "<7>DEBUG x")

    def test_every_traceback_line_prefixed(self):
        try:
            raise ValueError("boom")
        except ValueError:
            out = self.fmt(logging.ERROR, "failed", sys.exc_info())
        lines = out.split("\n")
        self.assertGreater(len(lines), 2)
        self.assertTrue(all(line.startswith("<3>") for line in lines))


if __name__ == "__main__":
    unittest.main()
