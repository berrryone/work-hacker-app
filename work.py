import ctypes
import json
import os
import sys
import tkinter as tk
from ctypes import wintypes
from datetime import datetime

try:
    import winreg
except ImportError:
    winreg = None

STICK_TO_DESKTOP = False

APP_NAME = "work"
TITLE = "work"
APP_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), APP_NAME)
DATA_FILE = os.path.join(APP_DIR, "notes.json")
os.makedirs(APP_DIR, exist_ok=True)

BG = "#000000"
BG_BAR = "#0a0a0a"
FG = "#00ff41"
FG_DIM = "#0d7a2a"
FG_DONE = "#1f5c2e"
FONT = ("Consolas", 11)
FONT_SMALL = ("Consolas", 9)
FONT_CLOCK = ("Consolas", 28)
MIN_W, MIN_H = 220, 160

SESSION_LIMIT = 3600
REAPER_EXES = ("reaper.exe",)

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
user32.FindWindowW.restype = wintypes.HWND
user32.FindWindowExW.restype = wintypes.HWND
user32.GetParent.restype = wintypes.HWND
user32.SetParent.argtypes = [wintypes.HWND, wintypes.HWND]
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
kernel32.CreateMutexW.restype = wintypes.HANDLE
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.QueryFullProcessImageNameW.argtypes = [
    wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

DEFAULT_DATA = {
    "notes": "",
    "todos": [],
    "mode": "notes",
    "geometry": {"x": 80, "y": 80, "w": 320, "h": 380},
    "timer": {"elapsed": 0, "name": "", "auto": True},
    "sessions": [],
}


def load_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        for key, value in DEFAULT_DATA.items():
            data.setdefault(key, json.loads(json.dumps(value)))
        return data
    except (OSError, ValueError):
        return json.loads(json.dumps(DEFAULT_DATA))


def save_data(data):
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, DATA_FILE)


def attach_to_desktop(hwnd):
    progman = user32.FindWindowW("Progman", None)
    user32.SendMessageTimeoutW(progman, 0x052C, 0, 0, 0, 1000, None)

    found = []
    EnumProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def _cb(top, _):
        if user32.FindWindowExW(top, None, "SHELLDLL_DefView", None):
            found.append(user32.FindWindowExW(None, top, "WorkerW", None))
        return True

    user32.EnumWindows(EnumProc(_cb), 0)
    worker = found[0] if found else 0
    if worker:
        user32.SetParent(hwnd, worker)
        return True
    return False


def foreground_exe():
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return ""
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    handle = kernel32.OpenProcess(0x1000, False, pid.value)
    if not handle:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(1024)
        if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return os.path.basename(buf.value).lower()
        return ""
    finally:
        kernel32.CloseHandle(handle)


def already_running():
    global _mutex
    _mutex = kernel32.CreateMutexW(None, False, "Local\\work_sticky_single")
    return kernel32.GetLastError() == 183


def autostart(enable):
    if winreg is None:
        return
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
        if enable:
            if getattr(sys, "frozen", False):
                cmd = f'"{sys.executable}"'
            else:
                exe = sys.executable
                if exe.lower().endswith("python.exe"):
                    exe = exe[:-len("python.exe")] + "pythonw.exe"
                cmd = f'"{exe}" "{os.path.abspath(__file__)}"'
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass


class TodoRow(tk.Frame):
    def __init__(self, master, app, item):
        super().__init__(master, bg=BG)
        self.app = app
        self.item = item

        self.box = tk.Canvas(self, width=16, height=16, bg=BG,
                             highlightthickness=0, cursor="hand2")
        self.box.pack(side="left", padx=(6, 8), pady=4)
        self.box.bind("<Button-1>", self.toggle)

        self.entry = tk.Entry(self, font=FONT, bg=BG, fg=FG, insertbackground=FG,
                              relief="flat", highlightthickness=0,
                              selectbackground=FG, selectforeground=BG)
        self.entry.insert(0, item["text"])
        self.entry.pack(side="left", fill="x", expand=True, pady=2)
        self.entry.bind("<KeyRelease>", self.on_edit)
        self.entry.bind("<Return>", lambda e: self.app.focus_new_task())
        self.entry.bind("<BackSpace>", self.on_backspace)

        delete = tk.Label(self, text="x", font=FONT_SMALL, bg=BG, fg=FG_DIM, cursor="hand2")
        delete.pack(side="right", padx=6)
        delete.bind("<Button-1>", lambda e: self.app.delete_todo(self))

        self.draw()

    def draw(self):
        c = self.box
        c.delete("all")
        c.create_rectangle(2, 2, 14, 14, outline=FG, width=1)
        if self.item["done"]:
            c.create_line(4, 8, 7, 12, fill=FG, width=2)
            c.create_line(7, 12, 12, 4, fill=FG, width=2)
        self.entry.config(fg=FG_DONE if self.item["done"] else FG)

    def toggle(self, _=None):
        self.item["done"] = not self.item["done"]
        self.draw()
        self.app.schedule_save()

    def on_edit(self, _=None):
        self.item["text"] = self.entry.get()
        self.app.schedule_save()

    def on_backspace(self, _=None):
        if not self.entry.get():
            self.app.delete_todo(self)
            return "break"


class WorkApp:
    def __init__(self, root):
        self.root = root
        self.data = load_data()
        self.save_job = None
        self.drag = None
        self.rs = None

        root.title(TITLE)
        root.configure(bg=BG)
        root.overrideredirect(True)
        root.minsize(MIN_W, MIN_H)
        g = self.data["geometry"]
        root.geometry(f"{g['w']}x{g['h']}+{g['x']}+{g['y']}")
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind_all("<MouseWheel>", self.on_wheel)

        t = self.data["timer"]
        self.t_elapsed = int(t.get("elapsed", 0))
        self.t_state = "paused" if self.t_elapsed > 0 else "idle"
        self.t_auto = bool(t.get("auto", True))

        self.build_ui()
        self.show_mode(self.data["mode"])
        self.refresh_timer()
        self.refresh_log()
        root.after(200, self.start)
        root.after(1000, self.tick)

    def start(self):
        if STICK_TO_DESKTOP:
            self.root.update_idletasks()
            hwnd = user32.GetParent(self.root.winfo_id()) or self.root.winfo_id()
            attach_to_desktop(hwnd)
        g = self.data["geometry"]
        self.root.after(100, lambda: self.root.geometry(
            f"{g['w']}x{g['h']}+{g['x']}+{g['y']}"))
        self.root.after(150, self.focus_current)

    def focus_current(self):
        self.root.focus_force()
        mode = self.data["mode"]
        {"notes": self.text, "todo": self.new_entry, "timer": self.sess_name}[mode].focus_set()

    def build_ui(self):
        root = self.root

        bar = tk.Frame(root, bg=BG_BAR, height=26)
        bar.pack(side="top", fill="x")
        bar.pack_propagate(False)

        self.title_lbl = tk.Label(bar, text=TITLE, font=FONT_SMALL, bg=BG_BAR, fg=FG_DIM)
        self.title_lbl.pack(side="left", padx=8)

        close = tk.Label(bar, text="x", font=FONT_SMALL, bg=BG_BAR, fg=FG_DIM, cursor="hand2")
        close.pack(side="right", padx=8)
        close.bind("<Button-1>", lambda e: self.close())

        self.tab_timer = self.make_tab(bar, "[timer]", "timer")
        self.tab_todo = self.make_tab(bar, "[todo]", "todo")
        self.tab_notes = self.make_tab(bar, "[notes]", "notes")
        self.tabs = {"notes": self.tab_notes, "todo": self.tab_todo, "timer": self.tab_timer}

        for w in (bar, self.title_lbl):
            w.bind("<ButtonPress-1>", self.drag_start)
            w.bind("<B1-Motion>", self.drag_move)
            w.bind("<ButtonRelease-1>", self.drag_end)

        self.body = tk.Frame(root, bg=BG)
        self.body.pack(side="top", fill="both", expand=True)

        self.text = tk.Text(self.body, font=FONT, bg=BG, fg=FG, insertbackground=FG,
                            insertwidth=8, selectbackground=FG, selectforeground=BG,
                            relief="flat", bd=0, highlightthickness=1,
                            highlightbackground=FG_DIM, highlightcolor=FG_DIM,
                            wrap="word", padx=8, pady=6, undo=True)
        self.text.insert("1.0", self.data["notes"])
        self.text.bind("<KeyRelease>", lambda e: self.schedule_save())

        self.todo_frame = tk.Frame(self.body, bg=BG)

        add_row = tk.Frame(self.todo_frame, bg=BG_BAR)
        add_row.pack(side="bottom", fill="x")
        tk.Label(add_row, text="+", font=FONT, bg=BG_BAR, fg=FG).pack(side="left", padx=(8, 4))
        self.new_entry = tk.Entry(add_row, font=FONT, bg=BG_BAR, fg=FG,
                                  insertbackground=FG, relief="flat", highlightthickness=0)
        self.new_entry.pack(side="left", fill="x", expand=True, pady=4)
        self.new_entry.bind("<Return>", self.add_todo)

        self.scroll = tk.Scrollbar(self.todo_frame, orient="vertical", bg=BG,
                                   troughcolor=BG, activebackground=FG_DIM, bd=0, width=10)
        self.scroll.pack(side="right", fill="y")

        self.canvas = tk.Canvas(self.todo_frame, bg=BG, highlightthickness=0)
        self.canvas.pack(side="top", fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=BG)
        self.win_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(
            self.win_id, width=e.width))
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.scroll.configure(command=self.canvas.yview)

        for item in self.data["todos"]:
            TodoRow(self.inner, self, item).pack(fill="x")

        self.build_timer()

        grip = tk.Canvas(root, width=14, height=14, bg=BG, highlightthickness=0, cursor="sizing")
        grip.place(relx=1.0, rely=1.0, anchor="se")
        grip.create_line(13, 4, 4, 13, fill=FG_DIM)
        grip.create_line(13, 9, 9, 13, fill=FG_DIM)
        grip.bind("<ButtonPress-1>", self.resize_start)
        grip.bind("<B1-Motion>", self.resize_move)
        grip.bind("<ButtonRelease-1>", lambda e: self.save_geometry())

    def make_tab(self, parent, text, mode):
        lbl = tk.Label(parent, text=text, font=FONT_SMALL, bg=BG_BAR, fg=FG_DIM, cursor="hand2")
        lbl.pack(side="right", padx=4)
        lbl.bind("<Button-1>", lambda e: self.show_mode(mode))
        return lbl

    def make_btn(self, parent, text, command):
        lbl = tk.Label(parent, text=text, font=FONT_SMALL, bg=BG, fg=FG, cursor="hand2")
        lbl.pack(side="left", padx=6)
        lbl.bind("<Button-1>", lambda e: command())
        return lbl

    def build_timer(self):
        self.timer_frame = tk.Frame(self.body, bg=BG)

        tk.Label(self.timer_frame, text="nazwa sesji:", font=FONT_SMALL, bg=BG,
                 fg=FG_DIM, anchor="w").pack(fill="x", padx=10, pady=(10, 0))
        self.sess_name = tk.Entry(self.timer_frame, font=FONT, bg=BG_BAR, fg=FG,
                                  insertbackground=FG, relief="flat", highlightthickness=0)
        self.sess_name.insert(0, self.data["timer"].get("name", ""))
        self.sess_name.pack(fill="x", padx=10, pady=4)
        self.sess_name.bind("<KeyRelease>", lambda e: self.schedule_save())

        self.clock = tk.Label(self.timer_frame, text="00:00:00", font=FONT_CLOCK,
                              bg=BG, fg=FG)
        self.clock.pack(pady=(8, 0))
        self.status = tk.Label(self.timer_frame, text="", font=FONT_SMALL, bg=BG, fg=FG_DIM)
        self.status.pack()

        btns = tk.Frame(self.timer_frame, bg=BG)
        btns.pack(pady=8)
        self.btn_run = self.make_btn(btns, "[start]", self.t_toggle)
        self.make_btn(btns, "[zapisz]", self.t_save)
        self.btn_auto = self.make_btn(btns, "", self.t_toggle_auto)

        tk.Label(self.timer_frame, text="ostatnie sesje:", font=FONT_SMALL, bg=BG,
                 fg=FG_DIM, anchor="w").pack(fill="x", padx=10)
        self.log = tk.Text(self.timer_frame, height=6, font=FONT_SMALL, bg=BG, fg=FG_DIM,
                           relief="flat", bd=0, highlightthickness=0, wrap="word",
                           state="disabled", cursor="arrow")
        self.log.pack(fill="both", expand=True, padx=10, pady=(2, 8))

    def show_mode(self, mode):
        self.data["mode"] = mode
        frames = {"notes": self.text, "todo": self.todo_frame, "timer": self.timer_frame}
        for name, widget in frames.items():
            if name == mode:
                widget.pack(in_=self.body, fill="both", expand=True)
            else:
                widget.pack_forget()
        for name, lbl in self.tabs.items():
            lbl.config(fg=FG if name == mode else FG_DIM)
        focus = {"notes": self.text, "todo": self.new_entry, "timer": self.sess_name}[mode]
        focus.focus_set()
        self.schedule_save()

    def add_todo(self, _=None):
        text = self.new_entry.get().strip()
        if text:
            item = {"text": text, "done": False}
            self.data["todos"].append(item)
            TodoRow(self.inner, self, item).pack(fill="x")
            self.new_entry.delete(0, "end")
            self.schedule_save()
            self.root.after(50, lambda: self.canvas.yview_moveto(1.0))
        return "break"

    def focus_new_task(self):
        self.new_entry.focus_set()
        return "break"

    def delete_todo(self, row):
        self.data["todos"] = [i for i in self.data["todos"] if i is not row.item]
        row.destroy()
        self.schedule_save()

    def on_wheel(self, e):
        if self.todo_frame.winfo_ismapped():
            self.canvas.yview_scroll(int(-e.delta / 120) * 2, "units")

    def t_toggle(self, _=None):
        if self.t_state == "running":
            self.t_state = "paused"
        else:
            self.t_state = "running"
        self.refresh_timer()
        self.schedule_save()

    def t_toggle_auto(self, _=None):
        self.t_auto = not self.t_auto
        self.refresh_timer()
        self.schedule_save()

    def t_save(self, _=None, auto=False):
        if self.t_elapsed <= 0:
            return
        base = self.sess_name.get().strip() or "sesja"
        name = f"{base} (1h)" if auto else base
        self.data["sessions"].insert(0, {
            "name": name,
            "seconds": self.t_elapsed,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })
        self.t_elapsed = 0
        if not auto:
            self.t_state = "idle"
            self.sess_name.delete(0, "end")
        self.refresh_log()
        self.refresh_timer()
        self.schedule_save()

    def tick(self):
        if self.t_state == "running":
            if not self.t_auto or foreground_exe() in REAPER_EXES:
                self.t_elapsed += 1
                if self.t_elapsed >= SESSION_LIMIT:
                    self.t_save(auto=True)
            if self.t_elapsed % 15 == 0:
                self.schedule_save()
        self.refresh_timer()
        self.root.after(1000, self.tick)

    def refresh_timer(self):
        e = self.t_elapsed
        self.clock.config(text=f"{e // 3600:02d}:{(e % 3600) // 60:02d}:{e % 60:02d}")

        if self.t_state == "running":
            if self.t_auto and foreground_exe() not in REAPER_EXES:
                msg = "czeka na REAPER"
            else:
                msg = "liczy"
        elif self.t_state == "paused":
            msg = "pauza"
        else:
            msg = "gotowy"
        left = max(0, SESSION_LIMIT - e)
        self.status.config(text=f"{msg}  |  do 1h: {left // 60:02d}:{left % 60:02d}")

        self.btn_run.config(text="[pauza]" if self.t_state == "running" else "[start]")
        self.btn_auto.config(text="[auto: reaper]" if self.t_auto else "[auto: off]",
                             fg=FG if self.t_auto else FG_DIM)

    def refresh_log(self):
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        for s in self.data["sessions"][:10]:
            h, rem = divmod(s["seconds"], 3600)
            m, sec = divmod(rem, 60)
            self.log.insert("end", f"{s['date']}  {h:02d}:{m:02d}:{sec:02d}  {s['name']}\n")
        self.log.config(state="disabled")

    def drag_start(self, e):
        self.drag = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())

    def drag_move(self, e):
        if self.drag:
            self.root.geometry(f"+{e.x_root - self.drag[0]}+{e.y_root - self.drag[1]}")

    def drag_end(self, _=None):
        self.drag = None
        self.save_geometry()

    def resize_start(self, e):
        self.rs = (e.x_root, e.y_root, self.root.winfo_width(), self.root.winfo_height())

    def resize_move(self, e):
        x0, y0, w0, h0 = self.rs
        w = max(MIN_W, w0 + e.x_root - x0)
        h = max(MIN_H, h0 + e.y_root - y0)
        self.root.geometry(f"{w}x{h}")

    def save_geometry(self):
        r = self.root
        self.data["geometry"] = {"x": r.winfo_x(), "y": r.winfo_y(),
                                 "w": r.winfo_width(), "h": r.winfo_height()}
        self.schedule_save()

    def schedule_save(self):
        if self.save_job:
            self.root.after_cancel(self.save_job)
        self.save_job = self.root.after(400, self.save_now)

    def save_now(self):
        self.save_job = None
        self.data["notes"] = self.text.get("1.0", "end-1c")
        self.data["timer"] = {
            "elapsed": self.t_elapsed,
            "name": self.sess_name.get(),
            "auto": self.t_auto,
        }
        save_data(self.data)

    def close(self):
        self.save_geometry()
        self.save_now()
        self.root.destroy()


if __name__ == "__main__":
    if "--install" in sys.argv:
        autostart(True)
        sys.exit(0)
    if "--uninstall" in sys.argv:
        autostart(False)
        sys.exit(0)
    if already_running():
        sys.exit(0)

    root = tk.Tk()
    WorkApp(root)
    root.mainloop()

__credits__ = "by berrryone"
