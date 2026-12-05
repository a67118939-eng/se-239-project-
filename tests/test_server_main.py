"""Tests for starting and stopping the server program (server.main).

Run from the project folder:  python -m unittest discover -s tests -v

Owner: Ahmed Hejazi (Client Lead)
"""

import contextlib
import io
import sys
import unittest
from unittest import mock

import helpers
import server


class ServerMainTests(unittest.TestCase):
    def run_main(self, *args):
        output = io.StringIO()
        with mock.patch.object(sys, "argv", ["server.py", *args]), contextlib.redirect_stdout(output):
            code = server.main()
        return code, output.getvalue()

    def test_ctrl_c_stops_the_server_cleanly(self):
        with mock.patch.object(server.TicketServer, "serve_forever", side_effect=KeyboardInterrupt):
            code, output = self.run_main("--port", "0")
        self.assertEqual(code, 0)
        self.assertIn("Server running", output)
        self.assertIn("Stopping", output)

    def test_second_server_on_the_same_port_is_refused(self):
        first = helpers.start_server()
        try:
            code, output = self.run_main("--port", str(first.port))
            self.assertEqual(code, 1)
            self.assertIn("Cannot start the server", output)
        finally:
            first.shutdown()

    def test_shutdown_closes_connected_clients(self):
        running = helpers.start_server()
        client = helpers.TestClient(running.port)
        client.login("sara")
        running.shutdown()
        self.assertTrue(client.closed_by_server())
        client.close()


if __name__ == "__main__":
    unittest.main()
