import http.server
import os
import socket
import socketserver
import subprocess
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox

ADB = r"d:\samsung a12\work\scrcpy\scrcpy-win64-v5.0.1\adb.exe"
SCRCPY = r"d:\samsung a12\work\scrcpy\scrcpy-win64-v5.0.1\scrcpy.exe"
BASE_DIR = r"d:\samsung a12\CarlitoPC"
RECEIVED_DIR = os.path.join(BASE_DIR, "received")
SCREENSHOT_DIR = os.path.join(BASE_DIR, "screenshots")
os.makedirs(RECEIVED_DIR, exist_ok=True)
os.makedirs(SCREENSHOT_DIR, exist_ok=True)


def run_adb(*args):
    try:
        res = subprocess.run([ADB, *args], capture_output=True, text=True, timeout=30)
        return res.returncode, (res.stdout + res.stderr).strip()
    except Exception as e:
        return 1, str(e)


def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


class CarlitoPCApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Carlito PC - File Share & Remote Control")
        self.root.geometry("680x640")
        self.root.configure(bg="#18110B")
        self.httpd = None

        header = tk.Label(root, text="CARLITO PC HUB", fg="#F59E0B", bg="#18110B", font=("Segoe UI", 20, "bold"))
        header.pack(pady=(14, 2))

        self.status_var = tk.StringVar(value="Checking ADB device...")
        tk.Label(root, textvariable=self.status_var, fg="#FDE68A", bg="#18110B", font=("Segoe UI", 10)).pack(pady=(0, 10))

        # Remote Control Frame
        rc_frame = tk.LabelFrame(root, text=" Remote Control ", fg="#F59E0B", bg="#261B12", font=("Segoe UI", 10, "bold"), padx=10, pady=10)
        rc_frame.pack(fill="x", padx=16, pady=6)

        row1 = tk.Frame(rc_frame, bg="#261B12")
        row1.pack(fill="x", pady=4)
        self.btn(row1, "Mirror & Remote Screen (scrcpy)", "#D97706", self.launch_scrcpy).pack(side="left", expand=True, fill="x", padx=4)
        self.btn(row1, "Extend Desktop (1080p)", "#9333EA", self.launch_extend).pack(side="left", expand=True, fill="x", padx=4)
        self.btn(row1, "Screenshot", "#0284C7", self.take_screenshot).pack(side="left", expand=True, fill="x", padx=4)

        row2 = tk.Frame(rc_frame, bg="#261B12")
        row2.pack(fill="x", pady=4)
        for lbl, code in [("Back", "4"), ("Home", "3"), ("Recents", "187"), ("Wake/Power", "26"), ("Vol +", "24"), ("Vol -", "25")]:
            self.btn(row2, lbl, "#3F3F46", lambda c=code: self.send_key(c)).pack(side="left", expand=True, fill="x", padx=2)

        row3 = tk.Frame(rc_frame, bg="#261B12")
        row3.pack(fill="x", pady=(6, 0))
        self.text_entry = tk.Entry(row3, bg="#140E09", fg="#FFFFFF", insertbackground="#FFFFFF", font=("Segoe UI", 10))
        self.text_entry.pack(side="left", expand=True, fill="x", padx=(4, 6), ipady=4)
        self.btn(row3, "Type Text on Phone", "#059669", self.send_text).pack(side="left", padx=4)

        # File Sharing Frame
        fs_frame = tk.LabelFrame(root, text=" File Sharing (PC <-> Phone) ", fg="#F59E0B", bg="#261B12", font=("Segoe UI", 10, "bold"), padx=10, pady=10)
        fs_frame.pack(fill="both", expand=True, padx=16, pady=6)

        frow1 = tk.Frame(fs_frame, bg="#261B12")
        frow1.pack(fill="x", pady=4)
        self.btn(frow1, "Send File to Phone (/sdcard/Download)", "#7C3AED", self.send_file).pack(side="left", expand=True, fill="x", padx=4)
        self.btn(frow1, "Refresh Phone Downloads", "#334155", self.refresh_files).pack(side="left", expand=True, fill="x", padx=4)

        self.file_list = tk.Listbox(fs_frame, bg="#140E09", fg="#FEF3C7", selectbackground="#D97706", font=("Consolas", 10), height=9)
        self.file_list.pack(fill="both", expand=True, padx=4, pady=6)

        frow2 = tk.Frame(fs_frame, bg="#261B12")
        frow2.pack(fill="x", pady=2)
        self.btn(frow2, "Download Selected File to PC", "#0284C7", self.pull_selected).pack(side="left", expand=True, fill="x", padx=4)
        self.http_btn = self.btn(frow2, "Start Wi-Fi File Server (8765)", "#15803D", self.toggle_http)
        self.http_btn.pack(side="left", expand=True, fill="x", padx=4)

        self.log_var = tk.StringVar(value="Ready.")
        tk.Label(root, textvariable=self.log_var, fg="#A8A29E", bg="#18110B", font=("Segoe UI", 9)).pack(pady=(4, 10))

        self.refresh_device()
        self.refresh_files()

    def btn(self, parent, text, bg, cmd):
        return tk.Button(parent, text=text, bg=bg, fg="#FFFFFF", activebackground="#F59E0B", relief="flat", font=("Segoe UI", 9, "bold"), padx=8, pady=6, cursor="hand2", command=cmd)

    def refresh_device(self):
        rc, out = run_adb("devices")
        lines = [l for l in out.splitlines()[1:] if l.strip()]
        self.status_var.set("Connected: " + (", ".join(lines) if lines else "No ADB device"))
        self.root.after(4000, self.refresh_device)

    def launch_scrcpy(self):
        if os.path.exists(SCRCPY):
            subprocess.Popen([SCRCPY], creationflags=subprocess.DETACHED_PROCESS)
            self.log_var.set("Launched Mirror & Remote Screen (scrcpy).")
        else:
            messagebox.showerror("Error", f"scrcpy.exe not found at {SCRCPY}")

    def launch_extend(self):
        if os.path.exists(SCRCPY):
            subprocess.Popen([SCRCPY, "--new-display=1920x1080/180", "--mouse=sdk", "--keyboard=uhid", "--display-ime-policy=local", "--fullscreen", "--start-app=com.carlito.desktop"], creationflags=subprocess.DETACHED_PROCESS)
            self.log_var.set("Launched Extended Desktop (1920x1080/180) via scrcpy.")
        else:
            messagebox.showerror("Error", f"scrcpy.exe not found at {SCRCPY}")

    def send_key(self, code):
        threading.Thread(target=lambda: run_adb("shell", "input", "keyevent", code), daemon=True).start()
        self.log_var.set(f"Sent keyevent {code}")

    def send_text(self):
        txt = self.text_entry.get().strip()
        if not txt:
            return
        safe = txt.replace(" ", "%s")
        threading.Thread(target=lambda: run_adb("shell", "input", "text", safe), daemon=True).start()
        self.log_var.set(f"Sent text: {txt}")

    def take_screenshot(self):
        def task():
            fn = f"shot_{int(time.time())}.png"
            local = os.path.join(SCREENSHOT_DIR, fn)
            run_adb("shell", "screencap", "-p", "/sdcard/carlito_pc_shot.png")
            rc, out = run_adb("pull", "/sdcard/carlito_pc_shot.png", local)
            self.log_var.set(f"Screenshot saved: {local}" if rc == 0 else f"Screenshot error: {out}")
        threading.Thread(target=task, daemon=True).start()

    def send_file(self):
        path = filedialog.askopenfilename(title="Select file to send to phone")
        if not path:
            return
        name = os.path.basename(path)
        def task():
            self.log_var.set(f"Sending {name}...")
            rc, out = run_adb("push", path, f"/sdcard/Download/{name}")
            if rc == 0:
                run_adb("shell", "am", "start", "-n", "com.carlito.sync/.SyncActivity")
                self.log_var.set(f"Sent {name} -> /sdcard/Download/{name}")
                self.root.after(300, self.refresh_files)
            else:
                self.log_var.set(f"Send error: {out}")
        threading.Thread(target=task, daemon=True).start()

    def refresh_files(self):
        def task():
            rc, out = run_adb("shell", "ls", "-1", "/sdcard/Download")
            items = [l.strip() for l in out.splitlines() if l.strip() and "No such file" not in l]
            def upd():
                self.file_list.delete(0, tk.END)
                for it in items:
                    self.file_list.insert(tk.END, it)
            self.root.after(0, upd)
        threading.Thread(target=task, daemon=True).start()

    def pull_selected(self):
        sel = self.file_list.curselection()
        if not sel:
            return
        name = self.file_list.get(sel[0])
        def task():
            local = os.path.join(RECEIVED_DIR, name)
            self.log_var.set(f"Downloading {name}...")
            rc, out = run_adb("pull", f"/sdcard/Download/{name}", local)
            self.log_var.set(f"Saved to {local}" if rc == 0 else f"Pull error: {out}")
        threading.Thread(target=task, daemon=True).start()

    def toggle_http(self):
        if self.httpd is not None:
            self.httpd.shutdown()
            self.httpd.server_close()
            self.httpd = None
            self.http_btn.configure(text="Start Wi-Fi File Server (8765)", bg="#15803D")
            self.log_var.set("Wi-Fi File Server stopped.")
            return

        class Handler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=RECEIVED_DIR, **kwargs)

        def serve():
            with socketserver.ThreadingTCPServer(("0.0.0.0", 8765), Handler) as httpd:
                self.httpd = httpd
                httpd.serve_forever()

        threading.Thread(target=serve, daemon=True).start()
        ip = get_local_ip()
        self.http_btn.configure(text=f"Stop Wi-Fi Server ({ip}:8765)", bg="#DC2626")
        self.log_var.set(f"Wi-Fi File Server running at http://{ip}:8765 (folder: {RECEIVED_DIR})")


if __name__ == "__main__":
    root = tk.Tk()
    CarlitoPCApp(root)
    root.mainloop()
