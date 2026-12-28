#!/usr/bin/env python3
"""
Run on the Samsung S6 (postmarketOS / Linux) to forward a keyboard plugged into
the S6 -> Thin Client / PC (CarlitoKeyboardBridge.py on port 9877) -> Phone.
Usage: sudo python3 s6_kbd_forwarder.py <THIN_CLIENT_IP> [port=9877]
"""
import glob
import os
import socket
import struct
import sys

# Linux evdev -> Android keycode map
EV_KEY = 1
EVDEV_TO_ANDROID = {
    1: 4, 2: 8, 3: 9, 4: 10, 5: 11, 6: 12, 7: 13, 8: 14, 9: 15, 10: 16, 11: 7,
    12: 69, 13: 70, 14: 67, 15: 61, 16: 45, 17: 51, 18: 33, 19: 46, 20: 48,
    21: 53, 22: 49, 23: 37, 24: 43, 25: 44, 26: 71, 27: 72, 28: 66, 30: 29,
    31: 47, 32: 32, 33: 34, 34: 35, 35: 36, 36: 38, 37: 39, 38: 40, 39: 74,
    40: 75, 41: 68, 43: 73, 44: 54, 45: 52, 46: 31, 47: 50, 48: 30, 49: 42,
    50: 41, 51: 55, 52: 56, 53: 76, 57: 62, 102: 122, 103: 19, 104: 92,
    105: 21, 106: 22, 107: 123, 108: 20, 109: 93, 111: 112, 114: 25, 115: 24, 116: 26,
}


def find_keyboard_dev():
    for by_id in sorted(glob.glob("/dev/input/by-id/*-event-kbd")):
        return by_id
    for ev in sorted(glob.glob("/dev/input/event*")):
        return ev
    return None


def main():
    if len(sys.argv) < 2:
        print("Usage: sudo python3 s6_kbd_forwarder.py <THIN_CLIENT_IP> [port=9877]")
        sys.exit(1)
    host = sys.argv[1]
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 9877
    dev = sys.argv[3] if len(sys.argv) > 3 else find_keyboard_dev()
    if not dev or not os.path.exists(dev):
        print("No keyboard input device found under /dev/input/")
        sys.exit(1)

    sock = socket.create_connection((host, port), timeout=5)
    print(f"Forwarding keyboard {dev} -> {host}:{port} (Ctrl+C to stop)")
    fmt = "llHHI"
    sz = struct.calcsize(fmt)
    with open(dev, "rb") as f:
        while True:
            data = f.read(sz)
            if len(data) < sz:
                break
            _, _, ev_type, code, value = struct.unpack(fmt, data)
            if ev_type == EV_KEY and value == 1 and code in EVDEV_TO_ANDROID:
                sock.sendall(f"AK:{EVDEV_TO_ANDROID[code]}\n".encode())


if __name__ == "__main__":
    main()
