#!/usr/bin/env python3
"""
Headless Linux Thin-Client Keyboard Bridge (no GUI / no tkinter required).
Run on the thin client (e.g. 10.100.11.238):
  - Thin client keyboard -> postmarketOS phone plugged into thin client:
      sudo python3 thinclient_kbd.py --pmos user@172.16.42.1
  - Thin client keyboard -> PC relay (port 9877) -> Android phone:
      sudo python3 thinclient_kbd.py 10.100.11.212 9877
  - Thin client keyboard -> local ADB phone:
      sudo python3 thinclient_kbd.py --adb
"""
import base64
import glob
import os
import select
import shutil
import socket
import struct
import subprocess
import sys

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


def find_keyboard_devs():
    devs = []
    # Check /proc/bus/input/devices for all devices with kbd handler
    if os.path.exists("/proc/bus/input/devices"):
        with open("/proc/bus/input/devices", "r", errors="ignore") as f:
            for block in f.read().split("\n\n"):
                if "kbd" in block and "event" in block:
                    for token in block.split():
                        if token.startswith("event"):
                            p = f"/dev/input/{token}"
                            if os.path.exists(p) and p not in devs:
                                devs.append(p)
    for p in sorted(glob.glob("/dev/input/by-id/*-event-kbd")):
        rp = os.path.realpath(p)
        if os.path.exists(rp) and rp not in devs:
            devs.append(rp)
    if not devs:
        devs = sorted(glob.glob("/dev/input/event*"))
    return devs


def main():
    use_adb = "--adb" in sys.argv
    pmos_target = None
    args = []
    i = 1
    while i < len(sys.argv):
        if sys.argv[i] == "--adb":
            i += 1
        elif sys.argv[i] == "--pmos" and i + 1 < len(sys.argv):
            pmos_target = sys.argv[i + 1]
            i += 2
        else:
            args.append(sys.argv[i])
            i += 1
    host = args[0] if len(args) >= 1 else "10.100.11.212"
    port = int(args[1]) if len(args) >= 2 else 9877
    devs = [args[2]] if len(args) >= 3 else find_keyboard_devs()

    files = []
    for d in devs:
        try:
            files.append(open(d, "rb"))
        except Exception:
            pass
    if not files:
        print("No readable /dev/input/event* devices (run with sudo).")
        sys.exit(1)

    sock = None
    pmos_conn = None
    adb = shutil.which("adb")
    if pmos_target:
        ssh_bin = shutil.which("ssh") or "ssh"
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", 9880))
        srv.listen(1)
        remote_py = (
            "import socket,os,fcntl,struct;"
            "fd=os.open('/dev/uinput',os.O_WRONLY|os.O_NONBLOCK);"
            "fcntl.ioctl(fd,0x40045564,1);"
            "[fcntl.ioctl(fd,0x40045565,k) for k in range(1,200)];"
            "fcntl.ioctl(fd,0x405c5503,struct.pack('HHHH80sI',3,0x1234,0x5678,1,b'ThinClientKbd',0));"
            "fcntl.ioctl(fd,0x5501);"
            "s=socket.create_connection(('127.0.0.1',9880),timeout=10);"
            "print('PMOS_READY',flush=True)\n"
            "for l in s.makefile('r'):\n"
            " c,v=[int(x) for x in l.split(',')]\n"
            " os.write(fd,struct.pack('llHHI',0,0,1,c,v));os.write(fd,struct.pack('llHHI',0,0,0,0,0))"
        )
        b64 = base64.b64encode(remote_py.encode("utf-8")).decode("ascii")
        subprocess.Popen([ssh_bin, "-t", "-R", "9880:127.0.0.1:9880", pmos_target,
                          f"sudo python3 -u -c 'import base64;exec(base64.b64decode(\"{b64}\"))'"])
        print(f"Waiting for {pmos_target} (enter SSH/sudo password if asked)...")
        pmos_conn, _ = srv.accept()
        print(f"Connected! Forwarding {len(files)} keyboard(s) -> {pmos_target}")
    elif use_adb:
        if not adb:
            print("adb not found on thin client.")
            sys.exit(1)
        print(f"Listening on {len(files)} keyboard(s) -> local ADB phone (Ctrl+C to stop)")
    else:
        print(f"Connecting to {host}:{port}...")
        sock = socket.create_connection((host, port), timeout=5)
        print(f"Connected! Listening on {len(files)} keyboard(s) {devs} -> {host}:{port}")

    fmt = "llHHI"
    sz = struct.calcsize(fmt)
    try:
        while True:
            r, _, _ = select.select(files, [], [])
            for f in r:
                data = f.read(sz)
                if len(data) < sz:
                    continue
                _, _, ev_type, code, value = struct.unpack(fmt, data)
                if ev_type == EV_KEY and pmos_conn and value in (0, 1, 2):
                    pmos_conn.sendall(f"{code},{value}\n".encode())
                    continue
                if ev_type == EV_KEY and value == 1:
                    print(f"[KEY] {f.name} code={code}", flush=True)
                if ev_type == EV_KEY and value == 1 and code in EVDEV_TO_ANDROID:
                    ak = EVDEV_TO_ANDROID[code]
                    if use_adb:
                        subprocess.Popen([adb, "shell", "input", "keyevent", str(ak)],
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    else:
                        sock.sendall(f"AK:{ak}\n".encode())
    finally:
        for f in files:
            f.close()


if __name__ == "__main__":
    main()
