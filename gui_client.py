"""Graphical client for the ticket booking server (Tkinter).

Usage:  python gui_client.py [--host 127.0.0.1] [--port 5000]

Click a green seat to book it. The seat map refreshes every 2 seconds, so bookings made by
other clients appear on their own. It sends the same messages as client.py:
LOGIN, LIST, BOOK, MYBOOKING and QUIT.

Owner: Ahmed Hejazi (Client Lead)
"""

import argparse
import tkinter as tk

import config
from client import Connection, FRIENDLY_ERRORS

POLL_MS = 2000  # how often the seat map is refreshed, in milliseconds
FREE_BG = "#c8e6c9"   # green: free
MINE_BG = "#90caf9"   # blue: booked by this user
TAKEN_BG = "#ef9a9a"  # red: booked by someone else
OK_FG = "#1b5e20"
ERROR_FG = "#b71c1c"


class GuiConnection(Connection):
    """Same as Connection, but waiting more than 5 seconds for a reply counts as a lost connection."""

    def __init__(self, host, port):
        super().__init__(host, port)
        self._sock.settimeout(5)


class BookingApp:
    def __init__(self, root, host=config.DEFAULT_HOST, port=config.DEFAULT_PORT, poll=True):
        self.root = root
        self.poll = poll
        self.conn = None
        self.username = None
        self.my_seats = set()
        self.buttons = {}
        self.control_buttons = []
        self._poll_job = None
        root.title("Ticket Booking")
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.quit)
        self.login_frame = tk.Frame(root, padx=22, pady=18)
        self.main_frame = tk.Frame(root, padx=14, pady=10)
        self._build_login(host, port)
        self.login_frame.pack()

    # ---------------------------------------------------------------- login screen
    def _build_login(self, host, port):
        frame = self.login_frame
        tk.Label(frame, text="Ticket Booking System", font=("Calibri", 16, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 10))
        self.host_var = tk.StringVar(value=host)
        self.port_var = tk.StringVar(value=str(port))
        self.name_var = tk.StringVar()
        fields = (("Server", self.host_var), ("Port", self.port_var), ("Username", self.name_var))
        for row, (label, variable) in enumerate(fields, start=1):
            tk.Label(frame, text=label).grid(row=row, column=0, sticky="e", padx=(0, 8), pady=3)
            entry = tk.Entry(frame, textvariable=variable, width=22)
            entry.grid(row=row, column=1, pady=3)
            entry.bind("<Return>", lambda event: self.on_connect_clicked())
        self.login_error = tk.Label(frame, text="", fg=ERROR_FG, wraplength=280, justify="left")
        self.login_error.grid(row=4, column=0, columnspan=2, pady=(6, 0))
        tk.Button(frame, text="Connect", width=12, command=self.on_connect_clicked).grid(
            row=5, column=0, columnspan=2, pady=(8, 0))

    def on_connect_clicked(self):
        try:
            port = int(self.port_var.get())
        except ValueError:
            self.login_error.config(text="The port must be a number.")
            return
        self.connect(self.host_var.get().strip(), port, self.name_var.get().strip())

    def connect(self, host, port, username):
        """Connect and log in. Returns True on success, otherwise shows the problem and returns False."""
        if not username:
            self.login_error.config(text="Please type a username.")
            return False
        try:
            conn = GuiConnection(host, port)
        except OSError as problem:
            self.login_error.config(text=f"Could not connect to {host}:{port}: {problem}")
            return False
        try:
            reply = conn.request("LOGIN " + username)
        except OSError as problem:
            conn.close()
            self.login_error.config(text=f"Connection lost: {problem}")
            return False
        if not reply.startswith("OK"):
            conn.close()
            self.login_error.config(text=self._friendly(reply))
            return False
        self.conn, self.username = conn, username
        self.login_frame.pack_forget()
        self._build_main()
        self.main_frame.pack()
        self.root.title(f"Ticket Booking - {username}")
        self.refresh()
        return True

    # ---------------------------------------------------------------- main screen
    def _build_main(self):
        frame = self.main_frame
        self.header = tk.Label(frame, text="", font=("Calibri", 13, "bold"), anchor="w")
        self.header.grid(row=0, column=0, columnspan=config.SEATS_PER_ROW + 1, sticky="w")
        legend = tk.Frame(frame)
        legend.grid(row=1, column=0, columnspan=config.SEATS_PER_ROW + 1, sticky="w", pady=(2, 6))
        for color, label in ((FREE_BG, "free"), (MINE_BG, "yours"), (TAKEN_BG, "booked")):
            tk.Label(legend, text=" ", bg=color, width=2, relief="solid", borderwidth=1).pack(side="left")
            tk.Label(legend, text=label + "   ").pack(side="left")
        for column in range(config.SEATS_PER_ROW):
            tk.Label(frame, text=str(column + 1), font=("Calibri", 11, "bold")).grid(row=2, column=column + 1)
        for r, letter in enumerate(config.ROWS):
            tk.Label(frame, text=letter, font=("Calibri", 11, "bold")).grid(row=3 + r, column=0, padx=(0, 6))
            for column in range(config.SEATS_PER_ROW):
                seat = f"{letter}{column + 1}"
                button = tk.Button(frame, text=seat, width=7, height=2,
                                   command=lambda s=seat: self.book(s))
                button.grid(row=3 + r, column=column + 1, padx=3, pady=3)
                self.buttons[seat] = button
        last = 3 + len(config.ROWS)
        self.status = tk.Label(frame, text="Click a green seat to book it.", anchor="w",
                               justify="left", wraplength=430)
        self.status.grid(row=last, column=0, columnspan=config.SEATS_PER_ROW + 1, sticky="w", pady=(6, 4))
        controls = tk.Frame(frame)
        controls.grid(row=last + 1, column=0, columnspan=config.SEATS_PER_ROW + 1, sticky="w")
        for text, command in (("Refresh", self.refresh), ("My seats", self.show_my_seats), ("Quit", self.quit)):
            button = tk.Button(controls, text=text, width=10, command=command)
            button.pack(side="left", padx=(0, 6))
            self.control_buttons.append(button)
        self.log = tk.Text(frame, height=7, width=58, state="disabled", font=("Consolas", 9))
        self.log.grid(row=last + 2, column=0, columnspan=config.SEATS_PER_ROW + 1, pady=(8, 0))

    def _friendly(self, reply):
        parts = reply.split()
        if len(parts) == 2 and parts[0] == "ERROR":
            return FRIENDLY_ERRORS.get(parts[1], reply)
        return reply

    def _set_status(self, text, ok=True):
        self.status.config(text=text, fg=OK_FG if ok else ERROR_FG)

    def _log(self, text):
        self.log.config(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.config(state="disabled")

    def request(self, line, log=True):
        """Send one message and return the reply, or None if the connection was lost."""
        if self.conn is None:
            return None
        if log:
            self._log("> " + line)
        try:
            reply = self.conn.request(line)
        except OSError as problem:
            self._lost(str(problem))
            return None
        if log:
            self._log("< " + reply)
        return reply

    def _lost(self, problem):
        if self.conn is not None:
            self.conn.close()
        self.conn = None
        self._cancel_poll()
        self._set_status(f"Connection lost: {problem}. Close this window and start again.", ok=False)
        for button in list(self.buttons.values()) + self.control_buttons:
            if button.cget("text") != "Quit":
                button.config(state="disabled")

    # ---------------------------------------------------------------- actions
    def refresh(self):
        """Ask the server for the seat list and our bookings, then redraw the seat map."""
        if self.conn is None:
            return
        seats = self.request("LIST", log=False)
        mine = self.request("MYBOOKING", log=False)
        if seats is None or mine is None:
            return
        parts = seats.split()
        if parts[:2] == ["OK", "SEATS"]:
            states = dict(token.split(":", 1) for token in parts[2:])
            self.my_seats = set(mine.split()[2:]) - {"NONE"}
            self._paint(states)
        self._schedule()

    def _paint(self, states):
        free = 0
        for seat, button in self.buttons.items():
            if seat in self.my_seats:
                button.config(text=f"{seat}\nyours", bg=MINE_BG, state="disabled", disabledforeground="#0d2b4d")
            elif states.get(seat) == "BOOKED":
                button.config(text=f"{seat}\nbooked", bg=TAKEN_BG, state="disabled", disabledforeground="#5a1a1a")
            else:
                free += 1
                button.config(text=f"{seat}\nfree", bg=FREE_BG, state="normal", activebackground="#a5d6a7")
        self.header.config(text=f"Logged in as {self.username}   |   {free} of {len(self.buttons)} seats free")

    def _schedule(self):
        self._cancel_poll()
        if self.poll and self.conn is not None:
            self._poll_job = self.root.after(POLL_MS, self.refresh)

    def _cancel_poll(self):
        if self._poll_job is not None:
            self.root.after_cancel(self._poll_job)
            self._poll_job = None

    def book(self, seat):
        reply = self.request(f"BOOK {seat}")
        if reply is None:
            return
        if reply.startswith("OK"):
            self._set_status(f"Booked seat {seat}.", ok=True)
        else:
            self._set_status(self._friendly(reply), ok=False)
        self.refresh()

    def show_my_seats(self):
        reply = self.request("MYBOOKING")
        if reply is None:
            return
        seats = reply.split()[2:]
        if seats == ["NONE"] or not seats:
            self._set_status("You have not booked any seats yet.", ok=True)
        else:
            self._set_status("Your seats: " + ", ".join(seats), ok=True)

    def quit(self):
        if self.conn is not None:
            self.request("QUIT")
            if self.conn is not None:
                self.conn.close()
            self.conn = None
        self._cancel_poll()
        try:
            self.root.destroy()
        except tk.TclError:
            pass  # the window was already closed


def main():
    parser = argparse.ArgumentParser(description="Ticket booking client (graphical)")
    parser.add_argument("--host", default=config.DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=config.DEFAULT_PORT)
    args = parser.parse_args()
    root = tk.Tk()
    BookingApp(root, args.host, args.port)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
