#!/usr/bin/env python3
"""
ledctl.py - simple CLI to control the lab's LEDs (yellow, green, blue)
and broadcast status changes to everyone else logged in over SSH.
"""

import argparse
import json
import os
import subprocess

from gpiozero import LED

# color name -> GPIO pin
LEDS = {"yellow": 17, "green": 27, "blue": 22}
STATE_FILE = "/tmp/ledctl_state.json"

EPILOG = """\
examples:
  ledctl.py --led yellow --on       turn the yellow LED on
  ledctl.py --led green --off       turn the green LED off
  ledctl.py --led blue --toggle     flip the blue LED to the opposite state
  ledctl.py --status                show the current state of all LEDs
  ledctl.py --all-off               turn every LED off

notes:
  - You do NOT need to know any GPIO pin numbers, just the color name.
  - Every change you make gets broadcast to other students connected
    over SSH right now, so you'll see each other's LED changes live.
"""


def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE) as f:
                return json.load(f)
        except Exception:
            pass
    return {color: False for color in LEDS}


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)
    os.chmod(STATE_FILE, 0o666)  # any student can read/write the shared state


def broadcast(message):
    """Send a message to every logged-in terminal session via `wall`."""
    try:
        subprocess.run(["wall", message], check=False)
    except FileNotFoundError:
        print("(broadcast skipped: 'wall' command not found)")


def set_led(color, on, state):
    led = LED(LEDS[color])
    led.on() if on else led.off()
    led.close()
    state[color] = on
    save_state(state)
    status = "ON" if on else "OFF"
    user = os.environ.get("USER", "someone")
    msg = f"[ledctl] {user} turned the {color} LED {status}"
    print(msg)
    broadcast(msg)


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
    parser.add_argument(
        "--led", choices=LEDS.keys(), metavar="{yellow,green,blue}",
        help="which LED to control"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--on", action="store_true", help="turn the chosen LED on")
    group.add_argument("--off", action="store_true", help="turn the chosen LED off")
    group.add_argument("--toggle", action="store_true", help="flip the chosen LED's state")
    group.add_argument("--status", action="store_true", help="show status of all LEDs")
    group.add_argument("--all-off", action="store_true", help="turn all LEDs off")

    args = parser.parse_args()
    state = load_state()

    if args.status:
        show_status(state)
        return

    if args.all_off:
        for color in LEDS:
            set_led(color, False, state)
        return

    if args.led is None:
        parser.error("--led is required unless using --status or --all-off (try -h for examples)")

    if args.on:
        set_led(args.led, True, state)
    elif args.off:
        set_led(args.led, False, state)
    elif args.toggle:
        set_led(args.led, not state.get(args.led, False), state)
    else:
        parser.error("specify one of --on, --off, --toggle, --status, --all-off (try -h for examples)")


if __name__ == "__main__":
    main()
