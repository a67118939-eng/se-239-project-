# Test checklist

What we tried, what we expected and what happened. Every row was run against a real server
with real clients over TCP. "Test" is the automatic test that covers it (run with
`python -m unittest discover -s tests -v`; all 44 tests pass). Rows marked GUI were run
through the real graphical client windows.

## Main features

| # | What we tried | What we expected | What happened | Test | Result |
|---|---|---|---|---|---|
| 1 | 3 clients connect and log in with different names (sara, omar, lina) | All three get `OK LOGIN` and can use the server at the same time | All three logged in; each received the seat list | `test_three_clients_at_once` | Pass |
| 2 | A second client logs in with a name already online (also with different upper/lower case) | `ERROR USERNAME_TAKEN` | `Sara` then `sara` gave `ERROR USERNAME_TAKEN` | `test_username_taken_ignoring_case` | Pass |
| 3 | Username too short, too long, or with bad characters (`ab`, 16 letters, `sara!`, `sa-ra`) | `ERROR BAD_USERNAME` | All four were refused with `ERROR BAD_USERNAME` | `test_bad_usernames` | Pass |
| 4 | `LIST`, `BOOK`, `MYBOOKING` before logging in | `ERROR NOT_LOGGED_IN` | All three refused with `ERROR NOT_LOGGED_IN` | `test_commands_need_login` | Pass |
| 5 | `LIST` after login | 20 seats, all shown correctly | 20 seats, first A1:FREE, last D5:FREE, all free at the start | `test_list_starts_with_20_free_seats` | Pass |
| 6 | Client 1 books B3 | `OK BOOKED B3`, and B3 then shows as booked | `OK BOOKED B3`; `LIST` showed `B3:BOOKED` | `test_book_then_list_shows_booked` | Pass |
| 7 | Client 2 then books B3 | `ERROR SEAT_TAKEN` | `ERROR SEAT_TAKEN` | `test_seat_already_taken` | Pass |
| 8 | Client 2 runs `LIST` | B3 shows as booked | `B3:BOOKED` was shown to the other client | `test_other_client_sees_the_booking` | Pass |
| 9 | Book a seat that does not exist (`Z9`, `A6`, `E1`, `A0`, `AA`) | `ERROR UNKNOWN_SEAT` | All five refused with `ERROR UNKNOWN_SEAT` | `test_unknown_seat` | Pass |
| 10 | One user books a 4th seat | `ERROR LIMIT_REACHED` | A1, A2, A3 booked; A4 gave `ERROR LIMIT_REACHED` | `test_limit_of_three_seats` | Pass |
| 11 | `MYBOOKING` without and with bookings | `NONE`, then the seat list in order | `OK MYBOOKING NONE`, then `OK MYBOOKING A5 C2` | `test_mybooking` | Pass |
| 12 | `quit` | `OK BYE`, connection closed, server keeps running | `OK BYE`; the server closed the connection; other clients still worked | `test_quit_closes_connection` | Pass |
| 13 | Log back in with the same name after leaving | Earlier bookings are still there | D1 was still booked after leaving and logging in again | `test_bookings_survive_leaving_and_rejoining` | Pass |

## Several clients at the same time (the booking race)

| # | What we tried | What we expected | What happened | Test | Result |
|---|---|---|---|---|---|
| 14 | 12 clients book seat A1 at exactly the same moment, repeated 10 times | Exactly 1 `OK BOOKED A1` and 11 `ERROR SEAT_TAKEN` every time | 1 winner and 11 losers in all 10 rounds | `test_same_seat_only_one_winner` | Pass |
| 15 | 8 clients all try to book all 20 seats at once | No seat given twice, nobody above 3 seats, all 20 seats end up booked | No duplicates, nobody above 3 seats, 20 seats booked | `test_everyone_grabs_everything` | Pass |
| 16 | 10 fake clients book the same seat against a running server (`stress_same_seat.py`) | Exactly one winner | Exactly one winner | `selfcheck.py` check 3 | Pass |

## Bad input

| # | What we tried | What we expected | What happened | Test | Result |
|---|---|---|---|---|---|
| 17 | Unknown command (`HELLO`), missing or extra arguments, blank lines | `ERROR BAD_COMMAND`, server keeps working | `ERROR BAD_COMMAND` every time; the next `LIST` worked | `test_unknown_command` | Pass |
| 18 | Bytes that are not text (binary garbage) | `ERROR BAD_COMMAND`, server keeps working | `ERROR BAD_COMMAND`; the next request worked | `test_binary_garbage` | Pass |
| 19 | A line of 1000 characters | `ERROR LINE_TOO_LONG`, client and server stay in sync | `ERROR LINE_TOO_LONG`; the next request worked | `test_line_too_long` | Pass |
| 20 | Two messages in one packet, and one message split in two packets | Each message is understood correctly | Both messages were answered; the split message was joined | `test_two_messages_in_one_packet`, `test_message_split_across_packets` | Pass |
| 21 | Lower-case commands and seats (`book b3`) and Windows line endings | Accepted | Accepted | `test_commands_are_case_insensitive`, `test_windows_line_endings` | Pass |
| 22 | `LOGIN` twice on one connection | `ERROR ALREADY_LOGGED_IN` | `ERROR ALREADY_LOGGED_IN` | `test_login_twice_on_one_connection` | Pass |

## Sudden disconnect and server start/stop

| # | What we tried | What we expected | What happened | Test | Result |
|---|---|---|---|---|---|
| 23 | A client books a seat and closes its window with no `quit` | Server keeps running, username freed, booking kept, other clients unaffected | The same name could log in again, still had its seat, and another client could book | `test_sudden_disconnect_frees_the_username_and_server_survives` | Pass |
| 24 | A client connects and drops without sending anything | Server is not affected | A new client logged in normally | `test_connect_and_drop_without_sending` | Pass |
| 25 | Ctrl+C in the server window (simulated as a `KeyboardInterrupt`) | Server stops cleanly, no crash | Printed "Stopping...", closed everything, exit code 0 | `test_ctrl_c_stops_the_server_cleanly` | Pass |
| 26 | Stop the server while a client is connected | The client's connection is closed | The client saw the connection closed | `test_shutdown_closes_connected_clients` | Pass |
| 27 | Start a second server on a port already in use | A clear error, not two servers on one port | "Cannot start the server ...", exit code 1 | `test_second_server_on_the_same_port_is_refused` | Pass |

## Graphical client (GUI)

| # | What we tried | What we expected | What happened | Test | Result |
|---|---|---|---|---|---|
| 28 | Log in through the window | Seat map with 20 free seats | Map shown, "20 of 20 seats free" | `test_login_shows_the_seat_map` | Pass |
| 29 | Empty username; username already in use; username too short | A friendly message on the login screen | "Please type a username.", "already in use", "3-15 letters" | `test_empty_username_is_refused`, `test_bad_and_taken_usernames_show_a_friendly_error` | Pass |
| 30 | Connect when no server is running | "Could not connect" message, no crash | Message shown on the login screen | `test_cannot_connect_when_no_server_is_running` | Pass |
| 31 | Click a free seat | Seat turns blue and counts as booked | Seat turned blue "yours"; "Booked seat B3."; 19 of 20 free | `test_clicking_a_free_seat_books_it` | Pass |
| 32 | A second window refreshes | The seat shows red (booked by someone else) and cannot be clicked | Red and disabled | `test_another_client_sees_the_booking_as_taken` | Pass |
| 33 | Click a seat that was taken after the last refresh | Friendly error "that seat is already taken", map updates | "Sorry, that seat is already taken." and the seat turned red | `test_seat_taken_between_refreshes_shows_a_friendly_error` | Pass |
| 34 | Try to book a 4th seat | Friendly limit message | "You already have 3 seats, the maximum." | `test_limit_of_three_seats` (GUI) | Pass |
| 35 | The server stops while the window is open | "Connection lost" message, buttons disabled, no crash | Message shown; all seat buttons disabled | `test_lost_connection_is_reported_and_buttons_are_disabled` | Pass |

Screenshots of the graphical client with three windows are in `docs/screenshots/`.
