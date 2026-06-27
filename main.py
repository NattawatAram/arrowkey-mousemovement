#!/usr/bin/env python3
"""Move the mouse cursor with the arrow keys (hold-to-glide).

Hold an arrow key to glide the cursor in that direction; release to stop.
Hold two adjacent arrows for diagonal movement. Press Esc to quit.

Requires: pip install pynput   (pulls in pyobjc-framework-Quartz on macOS)

macOS: grant your terminal app both "Accessibility" and "Input Monitoring"
permissions in System Settings -> Privacy & Security, or mouse moves and key
capture are silently blocked.

Game note: this posts low-level HID events with explicit movement *deltas*, so
games that capture the mouse and read raw relative motion (first-person camera,
etc.) respond to it -- not just plain cursor warps.
"""

import threading
import time

from pynput import keyboard

# Pixels moved per tick. The loop runs ~60x/sec, so 10 ~= 600 px/sec.
SPEED = 10
TICK = 1 / 60

# dx, dy direction for each arrow key.
DIRECTIONS = {
    keyboard.Key.up: (0, -1),
    keyboard.Key.down: (0, 1),
    keyboard.Key.left: (-1, 0),
    keyboard.Key.right: (1, 0),
}

held = set()              # arrow keys currently pressed
stop = threading.Event()  # set when Esc is pressed


# --- Mouse movement -------------------------------------------------------
# On macOS, post a HID mouse-moved event with the DeltaX/DeltaY fields set so
# captured games (which read raw relative motion, not cursor position) respond.
# Falls back to pynput's plain warp on other platforms / if Quartz is missing.
try:
    import Quartz

    def move_relative(dx, dy):
        # Current cursor location (so the visible cursor also tracks along).
        loc = Quartz.CGEventGetLocation(Quartz.CGEventCreate(None))
        event = Quartz.CGEventCreateMouseEvent(
            None,
            Quartz.kCGEventMouseMoved,
            (loc.x + dx, loc.y + dy),
            Quartz.kCGMouseButtonLeft,
        )
        # The fields games actually read for relative movement.
        Quartz.CGEventSetIntegerValueField(
            event, Quartz.kCGMouseEventDeltaX, int(dx))
        Quartz.CGEventSetIntegerValueField(
            event, Quartz.kCGMouseEventDeltaY, int(dy))
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)

except ImportError:  # non-macOS fallback
    from pynput.mouse import Controller

    _mouse = Controller()

    def move_relative(dx, dy):
        _mouse.move(dx, dy)


def on_press(key):
    if key in DIRECTIONS:
        held.add(key)
    elif key == keyboard.Key.esc:
        stop.set()
        return False  # stop the listener


def on_release(key):
    held.discard(key)


def motion_loop():
    while not stop.is_set():
        dx = dy = 0
        for key in list(held):
            kx, ky = DIRECTIONS[key]
            dx += kx
            dy += ky
        if dx or dy:
            move_relative(dx * SPEED, dy * SPEED)
        time.sleep(TICK)


def main():
    print("Arrow keys move the mouse (hold to glide). Press Esc to quit.")
    listener = keyboard.Listener(on_press=on_press, on_release=on_release)
    listener.start()
    try:
        motion_loop()
    except KeyboardInterrupt:
        stop.set()
    finally:
        listener.stop()
    print("Stopped.")


if __name__ == "__main__":
    main()
