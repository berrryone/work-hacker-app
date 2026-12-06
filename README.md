# work

A small black window with green text. Notes, a to-do list and a session timer for REAPER, on desktop.

One `.py` file.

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

close the window with the `x` in the top right corner. Your data is saved when you close it.

#### Auto mode

When auto mode is on, time counts only while `reaper.exe` is the active window. Switch to a browser and the clock stops. The status line says `waiting for REAPER`.

When auto mode is off, the clock runs as long as it is started.

#### One hour sessions

When the clock reaches 1:00:00, the session is saved automatically with `(1h)` added to its name. The clock then starts again from zero as the next session. Long mix days are logged without any clicks.

#### Session list

The list at the bottom shows the last 10 sessions, newest first

### Moving and resizing

Drag the window by the top bar. Resize it with the small grip in the bottom right corner. Position and size are saved.

---

## Where your data lives

```text
%APPDATA%\work\notes.json
```

The file holds your notes, todos, timer state, saved sessions, and the window position and size. Copy it to another PC or back it up like any other file.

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
