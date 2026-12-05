"""Tests for the graphical client. They drive the real window code (hidden) against a real server.

Run from the project folder:  python -m unittest discover -s tests -v
The tests are skipped automatically if Tkinter or a display is not available.

Owner: Ahmed Hejazi (Client Lead)
"""

import socket
import unittest

import helpers

try:
    import tkinter as tk
    import gui_client
except ImportError:  # no Tkinter installed
    tk = None


def make_root():
    root = tk.Tk()
    root.withdraw()  # keep the test windows hidden
    return root


@unittest.skipIf(tk is None, "Tkinter is not available")
class GuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            make_root().destroy()
        except tk.TclError:
            raise unittest.SkipTest("no display available for Tkinter")

    def setUp(self):
        self.server = helpers.start_server()
        self.apps = []

    def tearDown(self):
        for app in self.apps:
            app.quit()
        self.server.shutdown()

    def new_app(self, name=None):
        app = gui_client.BookingApp(make_root(), "127.0.0.1", self.server.port, poll=False)
        self.apps.append(app)
        if name:
            self.assertTrue(app.connect("127.0.0.1", self.server.port, name))
        return app

    def test_login_shows_the_seat_map(self):
        app = self.new_app("sara")
        self.assertEqual(len(app.buttons), 20)
        self.assertIn("20 of 20 seats free", app.header.cget("text"))
        self.assertEqual(app.buttons["A1"].cget("bg"), gui_client.FREE_BG)
        self.assertEqual(app.root.title(), "Ticket Booking - sara")

    def test_empty_username_is_refused(self):
        app = self.new_app()
        self.assertFalse(app.connect("127.0.0.1", self.server.port, ""))
        self.assertIn("username", app.login_error.cget("text"))

    def test_bad_and_taken_usernames_show_a_friendly_error(self):
        self.new_app("sara")
        app = self.new_app()
        self.assertFalse(app.connect("127.0.0.1", self.server.port, "SARA"))
        self.assertIn("already in use", app.login_error.cget("text"))
        self.assertFalse(app.connect("127.0.0.1", self.server.port, "ab"))
        self.assertIn("3-15", app.login_error.cget("text"))

    def test_cannot_connect_when_no_server_is_running(self):
        probe = socket.socket()
        probe.bind(("127.0.0.1", 0))
        closed_port = probe.getsockname()[1]
        probe.close()
        app = self.new_app()
        self.assertFalse(app.connect("127.0.0.1", closed_port, "sara"))
        self.assertIn("Could not connect", app.login_error.cget("text"))

    def test_clicking_a_free_seat_books_it(self):
        app = self.new_app("sara")
        app.buttons["B3"].invoke()
        self.assertEqual(app.buttons["B3"].cget("bg"), gui_client.MINE_BG)
        self.assertEqual(app.buttons["B3"].cget("state"), "disabled")
        self.assertIn("Booked seat B3", app.status.cget("text"))
        self.assertIn("19 of 20 seats free", app.header.cget("text"))

    def test_another_client_sees_the_booking_as_taken(self):
        sara, omar = self.new_app("sara"), self.new_app("omar")
        sara.buttons["C2"].invoke()
        omar.refresh()
        self.assertEqual(omar.buttons["C2"].cget("bg"), gui_client.TAKEN_BG)
        self.assertEqual(omar.buttons["C2"].cget("state"), "disabled")

    def test_seat_taken_between_refreshes_shows_a_friendly_error(self):
        sara, omar = self.new_app("sara"), self.new_app("omar")
        sara.buttons["A1"].invoke()
        omar.buttons["A1"].invoke()  # omar's map is out of date, the button still looks free
        self.assertIn("already taken", omar.status.cget("text"))
        self.assertEqual(omar.buttons["A1"].cget("bg"), gui_client.TAKEN_BG)

    def test_limit_of_three_seats(self):
        app = self.new_app("sara")
        for seat in ("A1", "A2", "A3"):
            app.buttons[seat].invoke()
        app.buttons["A4"].invoke()
        self.assertIn("3 seats", app.status.cget("text"))
        self.assertEqual(app.buttons["A4"].cget("bg"), gui_client.FREE_BG)

    def test_my_seats_button(self):
        app = self.new_app("sara")
        app.show_my_seats()
        self.assertIn("not booked any seats", app.status.cget("text"))
        app.buttons["D5"].invoke()
        app.buttons["A2"].invoke()
        app.show_my_seats()
        self.assertEqual(app.status.cget("text"), "Your seats: A2, D5")

    def test_messages_are_shown_in_the_log(self):
        app = self.new_app("sara")
        app.buttons["B1"].invoke()
        log = app.log.get("1.0", "end")
        self.assertIn("> BOOK B1", log)
        self.assertIn("< OK BOOKED B1", log)

    def test_lost_connection_is_reported_and_buttons_are_disabled(self):
        app = self.new_app("sara")
        self.server.shutdown()
        app.refresh()
        self.assertIsNone(app.conn)
        self.assertTrue(app.status.cget("text").startswith("Connection lost"))
        self.assertTrue(all(b.cget("state") == "disabled" for b in app.buttons.values()))


if __name__ == "__main__":
    unittest.main()
