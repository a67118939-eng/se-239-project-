# Ticket Booking System (SE239 Network Programming, team Engineers)

A TCP client-server ticket booking system written in Python 3 (standard library only).
One server holds 20 seats (A1 to D5) for one event. Several clients connect at once, log in
with a username, view the seats and book them. A seat is never given to two clients, even if
two requests arrive at the same moment (the booking code uses a lock).

There are two clients that speak the same messages: a **graphical client** (`gui_client.py`)
and a **command-line client** (`client.py`).

![Three GUI clients connected at the same time](docs/screenshots/gui_4_three_clients.png)

## Requirements

- Python 3.8 or newer. Nothing else to install. The graphical client uses Tkinter, which
  comes with the standard Python installer on Windows and macOS. On Linux you may need
  `sudo apt install python3-tk`.
- On Windows, if `python` is not found, use `py` instead.

## How to run

Open a terminal in the project folder. **Start the server first**, then start as many clients
as you like, each in its own terminal.

**1. The server**

```
python server.py
```

It prints `listening on 127.0.0.1:5000` and `Server running`. Every connection, request and
disconnect is logged in this window. Press Ctrl+C to stop it.

**2. The graphical client** (one window per user)

```
python gui_client.py
```

Type a username and press **Connect**. Click a green seat to book it. Seats you booked are
blue, seats booked by others are red, and the map refreshes by itself every 2 seconds. The
buttons **Refresh**, **My seats** and **Quit** do what they say, and the box at the bottom
shows the messages sent to and received from the server.

**3. The command-line client** (optional)

```
python client.py
```

Commands: `list`, `book <seat>` (for example `book B3`), `mine`, `quit`, `help`, and
`raw <text>` (sends the text exactly as typed, to test bad input).

**Options.** Both clients and the server accept `--host` and `--port`:

```
python server.py --port 6000
python gui_client.py --port 6000
python client.py --port 6000
```

- To use several computers on the same network, start the server with
  `python server.py --host 0.0.0.0` and the clients with `--host <server-ip>`.
- If the server says `Cannot start the server ... port 5000`, another program already uses that
  port (for example a Windows service). Use a different port, such as `--port 5050`, for the
  server and for every client.

## How to run the tests

```
python -m unittest discover -s tests -v     # 44 automatic tests
python tests/selfcheck.py                   # PASS/FAIL for each required feature
python tests/stress_same_seat.py --port 5000 --clients 10 --seat A1   # needs a running server
```

The last command makes 10 fake clients book seat A1 at the same moment. Exactly one must win.
The GUI tests need a display and are skipped automatically if there is none.

## Files and who built them

| File | What it does | Built by |
|---|---|---|
| `server.py` | Accepts connections, one thread per client, error handling, clean shutdown | Mohammed Badr Alsakran |
| `booking.py` | Seat table, the lock, booking rules, online users | Abdulaziz Al Thunyan |
| `protocol.py`, `config.py` | Message format, parsing, validation, error codes, shared constants | Zain Osama Alkatmah |
| `client.py`, `gui_client.py` | Command-line client and graphical client | Ahmed Hejazi (also repository owner) |
| `tests/` | Automatic tests, race test script, self-check | Mohammad Asaad Alrefai (GUI and server-start tests by Ahmed Hejazi) |
| `docs/` | Proposal, design document, test checklist, GUI screenshots | the whole team |

## Messages (one line each, ending in a newline)

| Client sends | Meaning |
|---|---|
| `LOGIN <username>` | Join with a username (3 to 15 letters, digits or underscores) |
| `LIST` | Ask for the seat list |
| `BOOK <seat>` | Book one seat, for example `BOOK B3` (at most 3 seats per user) |
| `MYBOOKING` | Ask which seats I have booked |
| `QUIT` | Leave |

The server answers every message with exactly one line: `OK ...` or `ERROR <code>`. Codes:
`BAD_COMMAND`, `LINE_TOO_LONG`, `NOT_LOGGED_IN`, `ALREADY_LOGGED_IN`, `BAD_USERNAME`,
`USERNAME_TAKEN`, `UNKNOWN_SEAT`, `SEAT_TAKEN`, `LIMIT_REACHED`, `SERVER_ERROR`.
The full table is in the design document in `docs/`.

## Acknowledgement of tools

The code, tests and documents were drafted with the help of the AI assistant Claude
(Anthropic), then reviewed and tested by the team. The only library used is Python's standard
library (`socket`, `threading`, `tkinter`, `unittest` and others).
