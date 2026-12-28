import base64
import os
import queue
import shutil
import socket
import subprocess
import threading
import tkinter as tk
import traceback
from tkinter import ttk

DEFAULT_ADB = r"d:\samsung a12\work\scrcpy\scrcpy-win64-v5.0.1\adb.exe"
ADB = DEFAULT_ADB if os.path.exists(DEFAULT_ADB) else (shutil.which("adb") or "adb")
DEFAULT_SCRCPY = r"d:\samsung a12\work\scrcpy\scrcpy-win64-v5.0.1\scrcpy.exe"
SCRCPY = DEFAULT_SCRCPY if os.path.exists(DEFAULT_SCRCPY) else (shutil.which("scrcpy") or "scrcpy")
SSH = shutil.which("ssh") or "ssh"

ADB_KEY_MAP = {
    "Return": 66, "KP_Enter": 66, "BackSpace": 67, "Tab": 61,
    "Escape": 4, "Delete": 112, "Home": 122, "End": 123,
    "Up": 19, "Down": 20, "Left": 21, "Right": 22, "Prior": 92, "Next": 93,
}

# Linux input-event-codes (evdev) for SSH /dev/uinput
EVDEV_SPECIAL = {
    "Return": 28, "KP_Enter": 28, "BackSpace": 14, "Tab": 15,
    "Escape": 1, "Delete": 111, "Home": 102, "End": 107,
    "Up": 103, "Down": 108, "Left": 105, "Right": 106,
    "Prior": 104, "Next": 109,
    "ANDROID_HOME": 172, "ANDROID_BACK": 158, "VOL_UP": 115, "VOL_DOWN": 114, "POWER": 116,
}

# Remote Python uinput/wtype/xdotool receiver run on the postmarketOS phone over SSH
REMOTE_SSH_PY = r"""
import sys, os, fcntl, struct, subprocess, shutil
UI_SET_EVBIT = 0x40045564
UI_SET_KEYBIT = 0x40045565
UI_SET_RELBIT = 0x40045566
UI_DEV_SETUP = 0x405c5503
UI_DEV_CREATE = 0x5501
EV_SYN, EV_KEY, EV_REL = 0, 1, 2
REL_X, REL_Y, REL_WHEEL = 0, 1, 8
BTN_LEFT, BTN_RIGHT = 272, 273
KEY_LEFTSHIFT = 42
CHAR_MAP = {
    'a':30,'b':48,'c':46,'d':32,'e':18,'f':33,'g':34,'h':35,'i':23,'j':36,'k':37,'l':38,'m':50,
    'n':49,'o':24,'p':25,'q':16,'r':19,'s':31,'t':20,'u':22,'v':47,'w':17,'x':45,'y':21,'z':44,
    '1':2,'2':3,'3':4,'4':5,'5':6,'6':7,'7':8,'8':9,'9':10,'0':11,
    '-':12,'=':13,'[':26,']':27,';':39,"'":40,'`':41,'\\':43,',':51,'.':52,'/':53,' ':57,'\n':28,'\t':15,
}
SHIFT_MAP = {
    '!':'1','@':'2','#':'3','$':'4','%':'5','^':'6','&':'7','*':'8','(':'9',')':'0',
    '_':'-','+':'=','{':'[','}':']',':':';','\"':"'",'~':'`','|':'\\','<':',','>':'.','?':'/',
}
fd = None
for dev in ('/dev/uinput', '/dev/input/uinput'):
    if os.path.exists(dev):
        try:
            fd = os.open(dev, os.O_WRONLY | os.O_NONBLOCK)
            fcntl.ioctl(fd, UI_SET_EVBIT, EV_KEY)
            fcntl.ioctl(fd, UI_SET_EVBIT, EV_REL)
            for r in (REL_X, REL_Y, REL_WHEEL):
                fcntl.ioctl(fd, UI_SET_RELBIT, r)
            for k in range(1, 200):
                fcntl.ioctl(fd, UI_SET_KEYBIT, k)
            for b in (BTN_LEFT, BTN_RIGHT):
                fcntl.ioctl(fd, UI_SET_KEYBIT, b)
            setup = struct.pack('HHHH80sI', 3, 0x1234, 0x5678, 1, b'CarlitoSSHKbdMouse', 0)
            fcntl.ioctl(fd, UI_DEV_SETUP, setup)
            fcntl.ioctl(fd, UI_DEV_CREATE)
            print('UINPUT_READY', flush=True)
            break
        except Exception:
            if fd is not None:
                try: os.close(fd)
                except Exception: pass
                fd = None
if fd is None:
    print('FALLBACK_READY', flush=True)

def emit(t, c, v):
    os.write(fd, struct.pack('llHHI', 0, 0, t, c, v))

def tap_key(code, shift=False):
    if fd is not None:
        if shift: emit(EV_KEY, KEY_LEFTSHIFT, 1)
        emit(EV_KEY, code, 1); emit(EV_SYN, 0, 0)
        emit(EV_KEY, code, 0); emit(EV_SYN, 0, 0)
        if shift: emit(EV_KEY, KEY_LEFTSHIFT, 0); emit(EV_SYN, 0, 0)
    elif shutil.which('wtype'):
        subprocess.run(['wtype', '-k', str(code)], stderr=subprocess.DEVNULL)

for raw in sys.stdin:
    raw = raw.rstrip('\n')
    if raw.startswith('K:'):
        tap_key(int(raw[2:]))
    elif raw.startswith('M:') and fd is not None:
        dx, dy = [int(x) for x in raw[2:].split(',')]
        if dx: emit(EV_REL, REL_X, dx)
        if dy: emit(EV_REL, REL_Y, dy)
        emit(EV_SYN, 0, 0)
    elif raw.startswith('C:') and fd is not None:
        btn, val = [int(x) for x in raw[2:].split(',')]
        emit(EV_KEY, btn, val); emit(EV_SYN, 0, 0)
    elif raw.startswith('W:') and fd is not None:
        emit(EV_REL, REL_WHEEL, int(raw[2:])); emit(EV_SYN, 0, 0)
    elif raw.startswith('T:'):
        txt = raw[2:]
        if fd is not None:
            for ch in txt:
                if ch in CHAR_MAP:
                    tap_key(CHAR_MAP[ch], False)
                elif ch.lower() in CHAR_MAP and ch.isupper():
                    tap_key(CHAR_MAP[ch.lower()], True)
                elif ch in SHIFT_MAP:
                    tap_key(CHAR_MAP[SHIFT_MAP[ch]], True)
        elif shutil.which('wtype'):
            subprocess.run(['wtype', txt], stderr=subprocess.DEVNULL)
        elif shutil.which('xdotool'):
            subprocess.run(['xdotool', 'type', '--', txt], stderr=subprocess.DEVNULL)
""".strip()


def list_adb_devices():
    try:
        out = subprocess.check_output([ADB, "devices", "-l"], text=True, stderr=subprocess.STDOUT, timeout=4)
    except Exception:
        return []
    devs = []
    for line in out.splitlines()[1:]:
        line = line.strip()
        if not line or "offline" in line:
            continue
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            serial = parts[0]
            model = ""
            for p in parts[2:]:
                if p.startswith("model:"):
                    model = p.split(":", 1)[1]
            devs.append((serial, model or "Android"))
    return devs


class KeyboardBridgeApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Carlito Keyboard Bridge (Thin Client / PC -> Samsung S6)")
        self.root.geometry("680x440")
        self.root.configure(bg="#0B1220")

        self.cmd_queue = queue.Queue()
        self.mode_var = tk.StringVar(value="SSH (Linux / S6)")
        self.ssh_target_var = tk.StringVar(value="user@172.16.42.1")
        self.serial_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Choose SSH (for postmarketOS S6) or ADB, connect, and type below.")
        self.text_buf = []
        self.buf_lock = threading.Lock()
        self.flush_job = None
        self.ssh_proc = None
        self.pmos_clients = []

        self._build_ui()
        self.refresh_devices()
        threading.Thread(target=self._worker, daemon=True).start()
        threading.Thread(target=self._tcp_relay_server, daemon=True).start()
        threading.Thread(target=self._pmos_out_server, daemon=True).start()

    def _build_ui(self):
        mode_row = tk.Frame(self.root, bg="#0B1220")
        mode_row.pack(fill="x", padx=14, pady=(12, 6))
        tk.Label(mode_row, text="Mode:", fg="#7DD3FC", bg="#0B1220", font=("Segoe UI", 10, "bold")).pack(side="left")
        ttk.Combobox(mode_row, textvariable=self.mode_var, values=["SSH (Linux / S6)", "ADB (Android)"],
                     width=18, state="readonly").pack(side="left", padx=8)

        tk.Label(mode_row, text="SSH:", fg="#94A3B8", bg="#0B1220", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(10, 4))
        tk.Entry(mode_row, textvariable=self.ssh_target_var, bg="#111C2E", fg="white", insertbackground="#38BDF8",
                 relief="flat", width=20).pack(side="left", padx=4)
        tk.Button(mode_row, text="Connect SSH", command=self.connect_ssh,
                  bg="#0284C7", fg="white", relief="flat", padx=10).pack(side="left", padx=4)
        tk.Button(mode_row, text="ThinClient Relay", command=self.start_thinclient_relay,
                  bg="#059669", fg="white", relief="flat", padx=10).pack(side="left", padx=4)
        tk.Button(mode_row, text="OTG Mode", command=self.launch_otg,
                  bg="#1E293B", fg="white", relief="flat", padx=8).pack(side="right")

        adb_row = tk.Frame(self.root, bg="#0B1220")
        adb_row.pack(fill="x", padx=14, pady=(0, 6))
        tk.Label(adb_row, text="ADB Device:", fg="#94A3B8", bg="#0B1220", font=("Segoe UI", 9)).pack(side="left")
        self.dev_combo = ttk.Combobox(adb_row, textvariable=self.serial_var, width=34, state="readonly")
        self.dev_combo.pack(side="left", padx=8)
        tk.Button(adb_row, text="Refresh ADB", command=self.refresh_devices,
                  bg="#1E293B", fg="white", relief="flat", padx=10).pack(side="left")

        btns = tk.Frame(self.root, bg="#0B1220")
        btns.pack(fill="x", padx=14, pady=4)
        for label, adb_c, ev_c in [
            ("Home", 3, 172), ("Back", 4, 1), ("Enter", 66, 28),
            ("Tab", 61, 15), ("Power", 26, 116), ("Vol+", 24, 115), ("Vol-", 25, 114)
        ]:
            tk.Button(btns, text=label, command=lambda a=adb_c, e=ev_c: self.send_special(a, e),
                      bg="#1E293B", fg="#E2E8F0", relief="flat", padx=9, pady=5).pack(side="left", padx=3)
        tk.Button(btns, text="Paste (Ctrl+V)", command=self.paste_clipboard,
                  bg="#0EA5E9", fg="#050811", relief="flat", padx=10, pady=5).pack(side="right")

        tk.Label(self.root, text="Live Keyboard Box (left) & Mouse Trackpad (right) — streams to your phone:",
                 fg="#94A3B8", bg="#0B1220", font=("Segoe UI", 9)).pack(anchor="w", padx=14, pady=(8, 4))

        mid = tk.Frame(self.root, bg="#0B1220")
        mid.pack(fill="both", expand=True, padx=14, pady=(0, 8))

        self.box = tk.Text(mid, bg="#111C2E", fg="#F8FAFC", insertbackground="#38BDF8",
                           font=("Consolas", 12), relief="flat", wrap="word", height=10, width=36)
        self.box.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.box.bind("<KeyPress>", self.on_key_press)
        self.box.bind("<Control-v>", lambda e: (self.paste_clipboard(), "break")[1])
        self.box.focus_set()

        self.pad = tk.Canvas(mid, bg="#0F172A", highlightthickness=1, highlightbackground="#38BDF8", width=240, height=200)
        self.pad.pack(side="right", fill="both", expand=False)
        self.pad.create_text(120, 100, text="MOUSE TRACKPAD\nDrag = Move\nLeft/Right Click\nWheel = Scroll",
                             fill="#64748B", font=("Segoe UI", 10, "bold"), justify="center")
        self._last_mx, self._last_my = None, None
        self.pad.bind("<ButtonPress-1>", lambda e: (setattr(self, "_last_mx", e.x), setattr(self, "_last_my", e.y), self.send_raw("C:272,1")))
        self.pad.bind("<ButtonRelease-1>", lambda e: (setattr(self, "_last_mx", None), self.send_raw("C:272,0")))
        self.pad.bind("<ButtonPress-3>", lambda e: self.send_raw("C:273,1"))
        self.pad.bind("<ButtonRelease-3>", lambda e: self.send_raw("C:273,0"))
        self.pad.bind("<Motion>", self._on_pad_motion)
        self.pad.bind("<MouseWheel>", lambda e: self.send_raw(f"W:{1 if e.delta > 0 else -1}"))

        tk.Label(self.root, textvariable=self.status_var, fg="#38BDF8", bg="#0B1220", font=("Segoe UI", 9)).pack(anchor="w", padx=14, pady=(0, 10))

    def start_thinclient_relay(self):
        target = self.ssh_target_var.get().strip() or "carlito-prtivate@10.100.11.238"
        try:
            subprocess.Popen(["cmd.exe", "/k", "ssh", "-t", "-R", "9878:127.0.0.1:9877", target,
                              "sudo python3 -u thinclient_kbd.py 127.0.0.1 9878 ; echo DONE; sleep 30"])
            self.status_var.set(f"Opened SSH relay terminal to {target} (enter password in terminal)")
        except Exception as ex:
            self.status_var.set("Relay launch failed: " + str(ex))

    def _on_pad_motion(self, event):
        if self._last_mx is not None and self._last_my is not None:
            dx = int((event.x - self._last_mx) * 2)
            dy = int((event.y - self._last_my) * 2)
            if dx != 0 or dy != 0:
                self.send_raw(f"M:{dx},{dy}")
            self._last_mx, self._last_my = event.x, event.y

    def send_raw(self, line):
        msg = (line + "\n").encode("utf-8")
        for c in list(self.pmos_clients):
            try:
                c.sendall(msg)
            except Exception:
                pass

    def _pmos_out_server(self):
        try:
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind(("127.0.0.1", 9879))
            srv.listen(4)
        except Exception:
            return
        while True:
            try:
                conn, _ = srv.accept()
                self.pmos_clients.append(conn)
                self.root.after(0, lambda: self.status_var.set("postmarketOS phone connected! Type in the box above."))
            except Exception:
                break

    def connect_ssh(self):
        target = self.ssh_target_var.get().strip()
        if not target:
            return
        pmos_receiver = (
            "import socket\n"
            + REMOTE_SSH_PY.replace("for raw in sys.stdin:", "s=socket.create_connection(('127.0.0.1',9879),timeout=5)\nfor raw in s.makefile('r'):")
        )
        b64 = base64.b64encode(pmos_receiver.encode("utf-8")).decode("ascii")
        remote_cmd = f"sudo python3 -u -c \"import base64;exec(base64.b64decode('{b64}'))\""
        try:
            subprocess.Popen(["cmd.exe", "/k", "ssh", "-t", "-R", "9879:127.0.0.1:9879", target, remote_cmd])
            self.status_var.set(f"Opened SSH terminal for {target} — enter password there, then type in box!")
        except Exception as ex:
            self.status_var.set("SSH failed: " + str(ex))

    def _read_ssh_out(self):
        if not self.ssh_proc or not self.ssh_proc.stdout:
            return
        for line in self.ssh_proc.stdout:
            s = line.strip()
            if "UINPUT_READY" in s:
                self.root.after(0, lambda: self.status_var.set("SSH Connected! (/dev/uinput virtual keyboard active)"))
            elif "FALLBACK_READY" in s:
                self.root.after(0, lambda: self.status_var.set("SSH Connected! (wtype/xdotool mode)"))
            elif s:
                self.root.after(0, lambda m=s: self.status_var.set("SSH: " + m[:90]))

    def refresh_devices(self):
        devs = list_adb_devices()
        items = [f"{s} ({m})" for s, m in devs]
        self.dev_combo["values"] = items
        if items:
            self.dev_combo.current(0)

    def _current_serial(self):
        val = self.serial_var.get().strip()
        return val.split(" ", 1)[0] if val else ""

    def _tcp_relay_server(self):
        try:
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind(("0.0.0.0", 9877))
            srv.listen(4)
        except Exception:
            return
        while True:
            try:
                conn, addr = srv.accept()
                self.root.after(0, lambda ip=addr[0]: self.status_var.set(f"S6 keyboard connected from {ip}:9877 -> Phone"))
                threading.Thread(target=self._handle_relay_client, args=(conn,), daemon=True).start()
            except Exception:
                break

    def _handle_relay_client(self, conn):
        serial = self._current_serial()
        adb_sh = None
        if serial:
            try:
                adb_sh = subprocess.Popen([ADB, "-s", serial, "shell"], stdin=subprocess.PIPE,
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, text=True)
            except Exception:
                adb_sh = None
        with conn:
            buf = ""
            while True:
                data = conn.recv(1024)
                if not data:
                    break
                buf += data.decode("utf-8", errors="ignore")
                while "\n" in buf:
                    line, buf = buf.split("\n", 1)
                    line = line.strip()
                    if line.startswith("AK:"):
                        try:
                            ak = int(line[3:])
                            self.root.after(0, lambda k=ak: self.status_var.set(f"Relay keyevent {k} -> {serial}"))
                            if adb_sh and adb_sh.stdin and adb_sh.poll() is None:
                                adb_sh.stdin.write(f"input keyevent {ak}\n")
                                adb_sh.stdin.flush()
                            elif serial:
                                subprocess.run([ADB, "-s", serial, "shell", "input", "keyevent", str(ak)],
                                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=4)
                        except Exception:
                            pass
        if adb_sh:
            try:
                adb_sh.terminate()
            except Exception:
                pass

    def _worker(self):
        while True:
            kind, payload = self.cmd_queue.get()
            if self.mode_var.get().startswith("SSH"):
                msg = f"K:{payload[1]}\n" if kind == "key" else f"T:{payload}\n"
                dead = []
                for c in list(self.pmos_clients):
                    try:
                        c.sendall(msg.encode("utf-8"))
                    except Exception:
                        dead.append(c)
                for c in dead:
                    try:
                        self.pmos_clients.remove(c)
                        c.close()
                    except Exception:
                        pass
            else:
                serial = self._current_serial()
                if not serial:
                    continue
                try:
                    if kind == "key":
                        subprocess.run([ADB, "-s", serial, "shell", "input", "keyevent", str(payload[0])],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=4)
                    elif kind == "text":
                        escaped = self._escape_for_adb_input(payload)
                        if escaped:
                            subprocess.run([ADB, "-s", serial, "shell", "input", "text", escaped],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
                except Exception as ex:
                    self.root.after(0, lambda m=str(ex): self.status_var.set("Error: " + m))

    @staticmethod
    def _escape_for_adb_input(s):
        out = []
        for ch in s:
            if ch == " ":
                out.append("%s")
            elif ch in r"""\&|;<>()$`"'*?[]{}~#""":
                out.append("\\" + ch)
            elif 32 <= ord(ch) <= 126:
                out.append(ch)
        return "".join(out)

    def send_special(self, adb_code, evdev_code):
        self.cmd_queue.put(("key", (adb_code, evdev_code)))

    def on_key_press(self, event):
        ks = event.keysym
        if ks in ADB_KEY_MAP or ks in EVDEV_SPECIAL:
            self._flush_text_now()
            self.cmd_queue.put(("key", (ADB_KEY_MAP.get(ks, 66), EVDEV_SPECIAL.get(ks, 28))))
            return
        ch = event.char
        if ch and len(ch) == 1 and 32 <= ord(ch) <= 126:
            with self.buf_lock:
                self.text_buf.append(ch)
            if self.flush_job is not None:
                self.root.after_cancel(self.flush_job)
            self.flush_job = self.root.after(35, self._flush_text_now)

    def _flush_text_now(self):
        self.flush_job = None
        with self.buf_lock:
            if not self.text_buf:
                return
            chunk = "".join(self.text_buf)
            self.text_buf.clear()
        self.cmd_queue.put(("text", chunk))

    def paste_clipboard(self):
        try:
            clip = self.root.clipboard_get()
        except Exception:
            return
        if clip:
            for line_idx, line in enumerate(clip.splitlines()):
                if line_idx > 0:
                    self.cmd_queue.put(("key", (66, 28)))
                if line:
                    self.cmd_queue.put(("text", line))
            self.status_var.set(f"Pasted {len(clip)} chars to phone")

    def launch_otg(self):
        serial = self._current_serial()
        cmd = [SCRCPY, "-s", serial, "--otg"] if serial else [SCRCPY, "--otg"]
        try:
            subprocess.Popen(cmd)
            self.status_var.set("Launched scrcpy --otg")
        except Exception as ex:
            self.status_var.set("OTG launch failed: " + str(ex))


if __name__ == "__main__":
    try:
        root = tk.Tk()
        KeyboardBridgeApp(root)
        root.mainloop()
    except Exception:
        with open(os.path.join(os.path.dirname(__file__), "kbd_err.txt"), "w") as f:
            traceback.print_exc(file=f)
        raise
