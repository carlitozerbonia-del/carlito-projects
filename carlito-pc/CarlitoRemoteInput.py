import ctypes
import json
import socket
import subprocess
import threading
import tkinter as tk

ADB = r"d:\samsung a12\work\scrcpy\scrcpy-win64-v5.0.1\adb.exe"
PORT = 9876

user32 = ctypes.windll.user32
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_WHEEL = 0x0800
KEYEVENTF_UNICODE = 0x0004
KEYEVENTF_KEYUP = 0x0002
INPUT_MOUSE = 0
INPUT_KEYBOARD = 1


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_ulong),
                ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong), ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort), ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong), ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]


class INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("union", INPUT_UNION)]


def send_mouse(flags, dx=0, dy=0, data=0):
    inp = INPUT(type=INPUT_MOUSE, union=INPUT_UNION(mi=MOUSEINPUT(dx=dx, dy=dy, mouseData=data, dwFlags=flags, time=0, dwExtraInfo=None)))
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))


def send_vk(vk):
    for flags in (0, KEYEVENTF_KEYUP):
        inp = INPUT(type=INPUT_KEYBOARD, union=INPUT_UNION(ki=KEYBDINPUT(wVk=vk, wScan=0, dwFlags=flags, time=0, dwExtraInfo=None)))
        user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))


def send_unicode_text(text):
    for ch in text:
        code = ord(ch)
        for flags in (KEYEVENTF_UNICODE, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP):
            inp = INPUT(type=INPUT_KEYBOARD, union=INPUT_UNION(ki=KEYBDINPUT(wVk=0, wScan=code, dwFlags=flags, time=0, dwExtraInfo=None)))
            user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))


def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def handle_packet(msg, status_cb):
    t = msg.get("type")
    if t == "move":
        send_mouse(MOUSEEVENTF_MOVE, dx=int(msg.get("dx", 0)), dy=int(msg.get("dy", 0)))
    elif t == "click":
        btn = msg.get("btn", "left")
        if btn == "right":
            send_mouse(MOUSEEVENTF_RIGHTDOWN)
            send_mouse(MOUSEEVENTF_RIGHTUP)
        else:
            send_mouse(MOUSEEVENTF_LEFTDOWN)
            send_mouse(MOUSEEVENTF_LEFTUP)
        status_cb(f"Mouse {btn} click")
    elif t == "scroll":
        delta = int(msg.get("delta", 120))
        send_mouse(MOUSEEVENTF_WHEEL, data=ctypes.c_ulong(delta).value)
    elif t == "text":
        txt = msg.get("text", "")
        send_unicode_text(txt)
        status_cb(f"Typed: {txt}")
    elif t == "key":
        vk_map = {
            "ENTER": 0x0D, "BACK": 0x08, "SPACE": 0x20,
            "ESC": 0x1B, "TAB": 0x09, "WIN": 0x5B,
            "UP": 0x26, "DOWN": 0x28, "LEFT": 0x25, "RIGHT": 0x27,
        }
        k = msg.get("key", "").upper()
        if k in vk_map:
            send_vk(vk_map[k])
            status_cb(f"Key: {k}")


def start_servers(status_cb):
    try:
        subprocess.run([ADB, "reverse", f"tcp:{PORT}", f"tcp:{PORT}"], capture_output=True, timeout=5)
    except Exception:
        pass

    def udp_loop():
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.bind(("0.0.0.0", PORT))
        while True:
            data, _ = sock.recvfrom(4096)
            try:
                handle_packet(json.loads(data.decode("utf-8")), status_cb)
            except Exception:
                pass

    def tcp_loop():
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("0.0.0.0", PORT))
        srv.listen(8)
        while True:
            conn, _ = srv.accept()
            def client(c):
                with c:
                    buf = b""
                    while True:
                        chunk = c.recv(4096)
                        if not chunk:
                            break
                        buf += chunk
                        while b"\n" in buf:
                            line, buf = buf.split(b"\n", 1)
                            try:
                                handle_packet(json.loads(line.decode("utf-8")), status_cb)
                            except Exception:
                                pass
            threading.Thread(target=client, args=(conn,), daemon=True).start()

    threading.Thread(target=udp_loop, daemon=True).start()
    threading.Thread(target=tcp_loop, daemon=True).start()


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Carlito Remote Input (Phone -> PC Mouse & Keyboard)")
    root.geometry("460x220")
    root.configure(bg="#18110B")

    ip = get_local_ip()
    tk.Label(root, text="CARLITO REMOTE INPUT", fg="#F59E0B", bg="#18110B", font=("Segoe UI", 16, "bold")).pack(pady=(16, 4))
    tk.Label(root, text=f"Listening on UDP & TCP Port {PORT}", fg="#FEF3C7", bg="#18110B", font=("Segoe UI", 11)).pack()
    tk.Label(root, text=f"Wi-Fi IP: {ip}   |   USB: 127.0.0.1 (adb reverse)", fg="#38BDF8", bg="#18110B", font=("Consolas", 10, "bold")).pack(pady=8)

    status_var = tk.StringVar(value="Waiting for phone input...")
    tk.Label(root, textvariable=status_var, fg="#A8A29E", bg="#18110B", font=("Segoe UI", 10)).pack(pady=10)

    def set_status(s):
        root.after(0, lambda: status_var.set(s))

    start_servers(set_status)
    root.mainloop()
