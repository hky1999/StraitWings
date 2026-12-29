"""Exercise launcher transitions without opening a browser or a GPU window."""

import unittest
from http.client import HTTPConnection
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

from src.launcher import Launcher, WebSessions


class LauncherTest(unittest.TestCase):
    def test_isolated_browser_sessions(self):
        web = WebSessions()
        self.addCleanup(web.close)
        with patch("src.launcher.registration", return_value="B-1395"):
            manual = urlsplit(web.url(False))
            assisted = urlsplit(web.url(True, True))
            fallback = urlsplit(web.url(False, True))
        self.assertEqual(manual.port, fallback.port)
        self.assertNotEqual(manual.port, assisted.port)
        self.assertEqual(parse_qs(manual.query), {"aircraft": ["B-1395"]})
        self.assertEqual(parse_qs(assisted.query)["pilot"], ["local"])
        self.assertEqual(parse_qs(fallback.query)["start"], ["routes"])
        self.assertNotIn("pilot", parse_qs(fallback.query))
        self.assertEqual(assisted.hostname, "127.0.0.1")
        self.assertTrue(web.servers[True].with_pilot)
        connection = HTTPConnection(manual.hostname, manual.port, timeout=5)
        self.addCleanup(connection.close)
        headers = {"Origin": f"http://{manual.netloc}", "X-Strait-Wings": "route"}
        connection.request("POST", "/pilot/up", headers=headers)
        self.assertEqual(connection.getresponse().status, 403)

    @patch("src.launcher.FROZEN", True)
    @patch("src.launcher.subprocess.Popen")
    def test_hangar_f5_starts_departure_and_returns_on_exit(self, spawn):
        ui = Launcher.__new__(Launcher)
        ui.root = Mock()
        ui.pending = False
        ui.child = None
        ui.refresh = Mock()
        spawn.side_effect = [Mock(), Mock()]
        ui.native(True)
        self.assertEqual(spawn.call_args.args[0][1:], ["--hangar", "--linked"])
        ui.child.poll.return_value = 42
        ui.watch(True)
        self.assertEqual(spawn.call_args.args[0][1:], ["--depart"])
        self.assertEqual(spawn.call_count, 2)
        ui.root.deiconify.assert_not_called()
        ui.child.poll.return_value = 0
        ui.watch(False)
        ui.root.deiconify.assert_called_once()

    def test_offline_model_still_opens_route_picker(self):
        ui = Mock()
        ui.results.get_nowait.return_value = False
        Launcher.poll_model(ui)
        ui.browse.assert_called_once_with(False, True)
        self.assertFalse(ui.pending)
