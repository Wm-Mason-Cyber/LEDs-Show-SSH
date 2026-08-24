#!/usr/bin/env python3
"""
ledctl.py - simple CLI to control the lab's LEDs (yellow, green, blue).
Can be run as a persistent background server, or as a client CLI for students.
"""

import argparse
import json
import os
import subprocess
import socket
from gpiozero import LED

# color name -> GPIO pin
LEDS = {"yellow": 17, "green": 27, "blue": 22}
STATE_FILE = "/tmp/ledctl_state.json"
SOCKET_FILE = "/tmp/ledctl.sock"  # Unix domain socket for local communication

EPILOG = """\
examples:
  ledctl.py --led yellow --on    turn the yellow LED on
  ledctl.py --led green --off    turn the green LED off
  ledctl.py --led blue --toggle  flip the blue LED to the opposite state
  ledctl.py --status             show the current state of all LEDs
  ledctl.py --all-off            turn every LED off

teacher notes:
  - Run `python3 ledctl.py --server &` as a background user to start the persistence layer.
"""

# =====================================================================
# SERVER MODE (Keeps gpiozero alive in the background)
# =====================================================================

def run_server():
    """Starts the background loop that holds the GPIO states open."""
    print("[SERVER] Initializing GPIO Zero LEDs...")
    led_objects = {color: LED(pin) for color, pin in LEDS.items()}

    # Load or initialize state
    state = {color: False for color in LEDS}
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE) as f:
                state = json.load(f)
        except Exception:
            pass

    # Apply initial loaded states to the actual LEDs
    for color, on in state.items():
        led_objects[color].on() if on else led_objects[color].off()

    # Clean up any leftover socket files from crashes
    if os.path.exists(SOCKET_FILE):
        os.remove(SOCKET_FILE)

    # Open a local socket connection for students to talk to
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(SOCKET_FILE)
    os.chmod(SOCKET_FILE, 0o666)  # Allow any student to write to this socket
    server.listen(5)

    print(f"[SERVER] Listening for student CLI commands at {SOCKET_FILE}...")

    try:
        while True:
            conn, _ = server.accept()
            try:
                data = conn.recv(1024).decode('utf-8')
                if not data:
                    continue

                req = json.loads(data)
                action = req.get("action")
                user = req.get("user", "someone")

                if action == "set_led":
                    color = req["color"]
                    on = req["on"]

                    # Update hardware instantly!
                    led_objects[color].on() if on else led_objects[color].off()
                    state[color] = on

                    status = "ON" if on else "OFF"
                    msg = f"[ledctl] {user} turned the {color} LED {status}"
                    broadcast(msg)
                    conn.sendall(json.dumps({"success": True, "message": msg}).encode('utf-8'))

                elif action == "get_status":
                    conn.sendall(json.dumps({"success": True, "state": state}).encode('utf-8'))

                # Save state changes to disk safely
                with open(STATE_FILE, "w") as f:
                    json.dump(state, f)
                os.chmod(STATE_FILE, 0o666)

            except Exception as e:
                try:
                    conn.sendall(json.dumps({"success": False, "error": str(e)}).encode('utf-8'))
                except:
                    pass
            finally:
                conn.close()
    except KeyboardInterrupt:
        print("\n[SERVER] Shutting down...")
    finally:
        server.close()
        if os.path.exists(SOCKET_FILE):
            os.remove(SOCKET_FILE)

# =====================================================================
# CLIENT MODE & HELPERS (What the students interact with)
# =====================================================================

def send_to_server(payload):
    """Helper to send a command packet to the background server socket."""
    if not os.path.exists(SOCKET_FILE):
        print("Error: The ledctl background server is not running!")
        print("Please ask the teacher to start it with: ledctl.py --server")
        return None

    try:
        client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        client.connect(SOCKET_FILE)
        client.sendall(json.dumps(payload).encode('utf-8'))
        response = client.recv(4096).decode('utf-8')
        client.close()
        return json.loads(response)
    except Exception as e:
        print(f"Error connecting to server socket: {e}")
        return None

def broadcast(message):
    """Send a message to every logged-in terminal session via `wall`."""
    try:
        subprocess.run(["wall", message], check=False)
    except FileNotFoundError:
        pass

def show_status(state):
    print("Current LED status:")
    for color in LEDS:
        status = "ON" if state.get(color, False) else "OFF"
        print(f"  {color:6s}: {status}")

def main():
    parser = argparse.ArgumentParser(
        prog="ledctl.py",
        description="Control the lab's LEDs (yellow, green, blue) over SSH.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    # Hidden system flag for the teacher
    parser.add_argument("--server", action="store_true", help=argparse.SUPPRESS)

    parser.add_argument(
        "--led", choices=LEDS.keys(), metavar="{yellow,green,blue}", help="which LED to control"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--on", action="store_true", help="turn the chosen LED on")
    group.add_argument("--off", action="store_true", help="turn the chosen LED off")
    group.add_argument("--toggle", action="store_true", help="flip the chosen LED's state")
    group.add_argument("--status", action="store_true", help="show status of all LEDs")
    group.add_argument("--all-off", action="store_true", help="turn all LEDs off")

    args = parser.parse_args()

    # If teacher passes --server, branch entirely into the background process
    if args.server:
        run_server()
        return

    # Everything below here is student Client Mode
    user = os.environ.get("USER", "someone")

    if args.status:
        res = send_to_server({"action": "get_status"})
        if res and res.get("success"):
            show_status(res["state"])
        return

    if args.all_off:
        for color in LEDS:
            send_to_server({"action": "set_led", "color": color, "on": False, "user": user})
        print(f"[ledctl] {user} turned all LEDs OFF")
        return

    if args.led is None:
        parser.error("--led is required unless using --status or --all-off (try -h for examples)")

    if args.on:
        res = send_to_server({"action": "set_led", "color": args.led, "on": True, "user": user})
        if res: print(res.get("message", ""))
    elif args.off:
        res = send_to_server({"action": "set_led", "color": args.led, "on": False, "user": user})
        if res: print(res.get("message", ""))
    elif args.toggle:
        # Check current state first to flip it properly
        res_status = send_to_server({"action": "get_status"})
        if res_status and res_status.get("success"):
            current_state = res_status["state"].get(args.led, False)
            res = send_to_server({"action": "set_led", "color": args.led, "on": not current_state, "user": user})
            if res: print(res.get("message", ""))
    else:
        parser.error("specify one of --on, --off, --toggle, --status, --all-off (try -h for examples)")

if __name__ == "__main__":
    main()
