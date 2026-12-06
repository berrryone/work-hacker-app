# work

A small black window with green text. Notes, a to-do list and a session timer for REAPER, on desktop.

No installer, no account, no cloud. One `.py` file.

---

## What it is

`work` has three tabs:

- **notes** - a plain text pad that saves itself
- **todo** - a checklist. click the box to tick a task
- **timer** - a session timer that can count only while REAPER is the active windoww

I built it because I kept losing track of how long I spent in reaper bcz of my work, and I wanted a notepad that does not get in the way.

---

## Installation

You need Windows 10 and Python 3.8 or newer. Everything below runs in powershell and also admin rights are not needed.

### 1. Install Python

Open PowerShell (`Win + X`, then **Windows PowerShell**) and check if Python is already there:

```powershell
py --version
```

If you see `Python 3.x.x`, go to step 2. If not, install it:

```powershell
winget install -e --id Python.Python.3.12 --scope user
```

Close PowerShell and open it again, then check `py --version` once more.

### 2. Check that tkinter works

`work` uses tkinter, which comes with Python. Check it:

```powershell
py -c "import tkinter; print('tkinter OK', tkinter.TkVersion)"
```

You should see `tkinter OK 8.6`. If you get `ModuleNotFoundError`, install Python from [python.org](https://www.python.org/downloads/) and tick **tcl/tk and IDLE** and **Add Python to PATH**.

### 3. Create the folder and the file

```powershell
New-Item -ItemType Directory -Force -Path C:\work | Out-Null
```

Copy `work.py` into `C:\work`. You can paste it with `Set-Content` or copy it from Explorer.

Check the file size. It should be tens of KB:

```powershell
Get-Item C:\work\work.py | Select-Object Name, Length
```

### 4. Run it

```powershell
pyw C:\work\work.py
```

`pyw` starts the window without a console. To see errors, use `py C:\work\work.py` instead.

### 5. Turn on autostart (optional)

```powershell
pyw C:\work\work.py --install
```

This adds an entry to `HKCU\...\Run`. It does not need admin rights. Check it:

```powershell
Get-ItemProperty -Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run" -Name work
```

If you move `work.py` later, run `--install` again, because the path is stored in the registry.

### 6. Optional: pin it to the taskbar

Right-click `work.lnk` in `C:\work` and choose **Pin to taskbar**. To create the shortcut:

```powershell
$py = (py -c "import sys; print(sys.executable)") -replace 'python\.exe$', 'pythonw.exe'
$s = (New-Object -ComObject WScript.Shell).CreateShortcut("C:\work\work.lnk")
$s.TargetPath = $py
$s.Arguments = '"C:\work\work.py"'
$s.WorkingDirectory = "C:\work"
$s.Save()
```

For a custom icon, point `IconLocation` to any `.ico` file.

---

## Usage

Close the window with the `x` in the top right corner. Your data is saved when you close it.

### Tabs

Click a tab name in the top bar.

| Tab       | What you get                                                |
|-----------|-------------------------------------------------------------|
| `[notes]` | a text area. Changes are saved about half a second after you stop typing |
| `[todo]`  | a task list with a `+` line at the bottom                   |
| `[timer]` | session name, clock, start/pause, save, auto mode, last 10 sessions |

### Notes

Just type. The text is stored in `notes.json` and comes back after a restart.

### Todo

- Type a task in the `+` line and press **Enter**. The cursor goes back to the `+` line, so you can keep adding.
- Click the box on the left to tick a task. It goes dim.
- Click the `x` on the right to delete it.
- Empty a task and press **Backspace** to delete it fast.
- Use the mouse wheel to scroll a long list.

### Timer

- **`[start]`** starts the clock. It changes to **`[pause]`** while running. Pausing keeps the time.
- **`[save]`** writes the session to the list with its name and time, then resets the clock to zero.
- **`[auto: reaper]`** switches the auto mode on or off. See below.
- **Session name** is the text field at the top. Name the session before you save it, for example `mix track 2`.

#### Auto mode

When auto mode is on, time counts only while `reaper.exe` is the active window. Switch to a browser and the clock stops. The status line says `waiting for REAPER`.

When auto mode is off, the clock runs as long as it is started.

#### One hour sessions

When the clock reaches 1:00:00, the session is saved automatically with `(1h)` added to its name. The clock then starts again from zero as the next session. Long mix days are logged without any clicks.

#### Session list

The list at the bottom shows the last 10 sessions, newest first:

```text
2026-12-06 14:20  01:00:00  mix track 2 (1h)
2026-12-06 13:10  00:42:17  mix track 2
```

### Moving and resizing

Drag the window by the top bar. Resize it with the small grip in the bottom right corner. Position and size are saved.

---

## Where your data lives

```text
%APPDATA%\work\notes.json
```

The file holds your notes, todos, timer state, saved sessions, and the window position and size. Copy it to another PC or back it up like any other file.

---

## Settings

Change these at the top of `work.py`:

| Setting            | Default             | What it does                                       |
|--------------------|---------------------|----------------------------------------------------|
| `STICK_TO_DESKTOP` | `False`             | pin the window under the desktop icons (experimental) |
| `SESSION_LIMIT`    | `3600`              | length of one session in seconds                   |
| `REAPER_EXES`      | `("reaper.exe",)`   | process names that count as REAPER                 |
| `FONT`             | `("Consolas", 11)`  | main font                                          |

`STICK_TO_DESKTOP = True` made the window unresponsive to the keyboard in our tests, so it stays off unless you want to try it.

---

## Running only one copy

If `work` is already open, a second start exits without a message. Close the first window with `x` and start it again.

---

## Known limits

- **The clock runs only while the window is open.** Closing `work` saves the timer state. Starting it again continues from the saved time.
- **Auto mode uses the process name.** If your REAPER build has another `.exe` name, add it to `REAPER_EXES`.
- **Windows only.** The window and focus code use Windows APIs.
- **Close with `x`.** Killing the process in Task Manager can lose the last changes, because saving happens about half a second after you stop typing.

---

## Uninstall

```powershell
pyw C:\work\work.py --uninstall
Remove-Item -Recurse -Force C:\work
Remove-Item -Recurse -Force $env:APPDATA\work
```

---

## License

idk

---

by **berrryone**
