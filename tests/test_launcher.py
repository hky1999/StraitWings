"""Exercise launcher transitions without opening a browser or a GPU window."""

import unittest
from http.client import HTTPConnection
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

from src.launcher import Routes, WebSessions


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

    def test_embedded_view_reuses_parent_and_returns_to_menu(self):
        game = Mock()
        game.jet.key = "A6-ECM"
        game.win.getWindowHandle.return_value.getIntHandle.return_value = 777
        routes = Routes(game)
        self.addCleanup(routes.close)
        with patch("src.embedded.RouteView") as view:
            view.return_value.back = False
            routes.start()
            self.assertTrue(routes.tick())
            view.assert_called_once_with(777)
            self.assertIn("/desktop.html?", view.return_value.navigate.call_args.args[0])
            game.inputs.ignoreAll.assert_called_once()
            view.return_value.aircraft = None
            view.return_value.back = True
            self.assertFalse(routes.tick())
            game.bind_flight.assert_called_once()
            view.return_value.hide.assert_called_once()

    def test_direct_destination_survives_fallback(self):
        game = Mock()
        game.jet.key = "B-1728"
        routes = Routes(game)
        self.addCleanup(routes.close)
        with patch("src.embedded.RouteView") as view, patch("src.launcher.Thread"):
            view.return_value.back = False
            routes.start(True, "kinmen")
            routes.results.put((routes.serial, False))
            routes.sessions.url = Mock(return_value="http://127.0.0.1:1/?aircraft=B-1728")
            self.assertTrue(routes.tick())
            args = parse_qs(urlsplit(view.return_value.navigate.call_args.args[0]).query)
            self.assertEqual(args["destination"], ["kinmen"])
            self.assertEqual(args["offline"], ["1"])
            routes.leave()
            self.assertIsNone(routes.destination)

    def test_offline_model_and_cancelled_request(self):
        routes = Routes(Mock())
        routes.open = Mock()
        routes.pending = True
        routes.leave()
        routes.results.put((0, True))
        routes.tick()
        routes.open.assert_not_called()
        routes.pending = True
        routes.results.put((routes.serial, False))
        routes.tick()
        routes.open.assert_called_once_with(False, True)
