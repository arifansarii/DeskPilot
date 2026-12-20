"""DeskPilot tools: chhote, safe functions jo asli kaam karte hain."""
import base64
import os
import platform
import re
import shutil
import subprocess
import threading
from datetime import datetime
from pathlib import Path

import psutil
import send2trash  # pip install send2trash -- OS ka asli Recycle Bin / Trash use karne ke liye

HOME = Path.home()
# Sirf in folders ke andar kaam hoga (safety)
ALLOWED_ROOTS = [HOME / name for name in ("Downloads", "Documents", "Desktop", "Pictures")]
# "Delete" asli mein yahan bhejta hai, permanently nahi hatata
TRASH = HOME / "Documents" / "DeskPilot_Trash"
SHOT_DIR = HOME / "Pictures" / "DeskPilot_Screenshots"
MAX_FILES = 200

# App ka naam -> har OS ka command
APPS = {
    "chrome": {"Windows": "chrome", "Darwin": "Google Chrome", "Linux": "google-chrome"},
    "notepad": {"Windows": "notepad", "Darwin": "TextEdit", "Linux": "gedit"},
    "calculator": {"Windows": "calc", "Darwin": "Calculator", "Linux": "gnome-calculator"},
    "vscode": {"Windows": "code", "Darwin": "Visual Studio Code", "Linux": "code"},
    "explorer": {"Windows": "explorer", "Darwin": "Finder", "Linux": "xdg-open"},
}

# App ka naam -> OS ke hisaab se process names jo close karte waqt match karne hain
APP_PROCESSES = {
    "chrome": {"Windows": ["chrome.exe"], "Darwin": ["Google Chrome"], "Linux": ["chrome", "google-chrome"]},
    "notepad": {"Windows": ["notepad.exe"], "Darwin": ["TextEdit"], "Linux": ["gedit"]},
    "calculator": {"Windows": ["CalculatorApp.exe", "Calculator.exe"], "Darwin": ["Calculator"], "Linux": ["gnome-calculator"]},
    "vscode": {"Windows": ["Code.exe"], "Darwin": ["Electron", "Code"], "Linux": ["code"]},
}


# ---------- Day 1 tools ----------

def open_app(name: str) -> str:
    key = name.strip().lower()
    if key not in APPS:
        return f"'{name}' abhi supported nahi hai. Supported: {', '.join(APPS)}"
    system = platform.system()
    target = APPS[key].get(system)
    if not target:
        return f"{system} par '{name}' ka command set nahi hai."
    try:
        if system == "Windows":
            subprocess.Popen(f'start "" "{target}"', shell=True)
        elif system == "Darwin":
            subprocess.Popen(["open", "-a", target])
        else:
            if not shutil.which(target):
                return f"'{target}' is system par install nahi mila."
            subprocess.Popen([target])
        return f"{name} khul gaya."
    except Exception as e:
        return f"{name} kholne mein error: {e}"


def close_app(name: str) -> str:
    key = name.strip().lower()
    if key == "explorer":
        return "File Explorer close karna risky hai (taskbar crash ho sakta hai), ye abhi supported nahi hai."
    if key not in APP_PROCESSES:
        return f"'{name}' ke liye close command abhi supported nahi hai. Supported: {', '.join(APP_PROCESSES)}"
    system = platform.system()
    targets = [t.lower() for t in APP_PROCESSES[key].get(system, [])]
    if not targets:
        return f"{system} par '{name}' close karne ka tareeka set nahi hai."

    closed = 0
    for proc in psutil.process_iter(["name"]):
        try:
            pname = (proc.info.get("name") or "").lower()
            if any(t in pname or pname in t for t in targets):
                proc.kill()
                closed += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    if closed:
        return f"{name} band kar diya."
    return f"{name} chal hi nahi raha tha."


def _resolve_allowed(folder: str) -> Path:
    """Folder ka naam ya path leke allowed path nikalta hai, warna error."""
    p = Path(folder).expanduser()
    if not p.is_absolute():
        p = HOME / folder
    p = p.resolve()
    for root in ALLOWED_ROOTS:
        if p == root.resolve() or root.resolve() in p.parents:
            return p
    raise PermissionError(
        "Ye folder allowed nahi hai. Allowed: " + ", ".join(r.name for r in ALLOWED_ROOTS)
    )


def list_files(folder: str = "Downloads", pattern: str = "*", limit: int = 50) -> str:
    try:
        path = _resolve_allowed(folder)
    except PermissionError as e:
        return str(e)
    if not path.exists():
        return f"Folder nahi mila: {path}"
    items = sorted(path.glob(pattern))[: int(limit)]
    if not items:
        return f"{path.name} mein koi file nahi mili ({pattern})."
    lines = [("[folder] " if i.is_dir() else "") + i.name for i in items]
    return f"{path}\n" + "\n".join(lines)


def open_folder(folder: str) -> str:
    try:
        path = _resolve_allowed(folder)
    except PermissionError as e:
        return str(e)
    if not path.exists():
        return f"Folder nahi mila: {path}"
    system = platform.system()
    try:
        if system == "Windows":
            os.startfile(path)  # type: ignore[attr-defined]
        elif system == "Darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
        return f"{path.name} folder khul gaya."
    except Exception as e:
        return f"Folder kholne mein error: {e}"


# ---------- Day 2 helpers ----------

def clean_name(name: str) -> str:
    """Folder/file ke naam se galat characters hatata hai."""
    name = re.sub(r'[<>:"/\\|?*]', "", name).strip().strip(".").strip()
    if not name:
        raise ValueError("Naam khali ya galat hai.")
    return name


def _unique(path: Path) -> Path:
    """Naam pehle se ho toh 'file (1).pdf' jaisa naya naam deta hai, overwrite nahi karta."""
    if not path.exists():
        return path
    n = 1
    while True:
        candidate = path.with_name(f"{path.stem} ({n}){path.suffix}")
        if not candidate.exists():
            return candidate
        n += 1


def _files(folder: Path, pattern: str) -> list:
    if re.search(r"[\\/]|\.\.", pattern):
        raise ValueError("Pattern galat hai.")
    return [p for p in sorted(folder.glob(pattern)) if p.is_file()]


def _preview(files: list, limit: int = 10) -> str:
    lines = [f"- {f.name}" for f in files[:limit]]
    if len(files) > limit:
        lines.append(f"- ...aur {len(files) - limit} files")
    return "\n".join(lines)


# ---------- Day 2 tools ----------

def create_folder(parent: str, name: str) -> str:
    try:
        base = _resolve_allowed(parent)
        path = _resolve_allowed(str(base / clean_name(name)))
    except (PermissionError, ValueError) as e:
        return str(e)
    if not base.exists():
        return f"{base.name} folder nahi mila: {base}"
    if path.exists():
        return f"'{path.name}' naam ka folder pehle se hai: {path}"
    try:
        path.mkdir()
        return f"Folder ban gaya: {path}"
    except OSError as e:
        return f"Folder banane mein error: {e}"


def plan_move(source: str, pattern: str, dest: str):
    """Move ka plan banata hai (kuch move nahi karta). Returns (plan, message)."""
    try:
        src = _resolve_allowed(source)
        dst = _resolve_allowed(dest)
        if not src.exists():
            return None, f"Folder nahi mila: {src}"
        files = [f for f in _files(src, pattern) if f.parent != dst]
    except (PermissionError, ValueError) as e:
        return None, str(e)
    if not files:
        return None, f"{src.name} mein '{pattern}' wali koi file nahi mili."
    if len(files) > MAX_FILES:
        return None, f"{len(files)} files bahut zyada hain (max {MAX_FILES}). Pattern chhota karo."
    msg = f"Ye {len(files)} files {src.name} se {dst} mein jayengi:\n{_preview(files)}"
    return {"kind": "move", "files": files, "dst": dst}, msg


def do_move(plan: dict) -> str:
    dst: Path = plan["dst"]
    moved, errors = 0, []
    try:
        dst.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        return f"Destination folder nahi ban paya: {e}"
    for f in plan["files"]:
        try:
            shutil.move(str(f), str(_unique(dst / f.name)))
            moved += 1
        except OSError as e:
            errors.append(f"{f.name}: {e}")
    out = f"{moved} files move ho gayi: {dst}"
    if errors:
        out += "\nYe files move nahi hui (shayad kisi app mein khuli hain):\n" + "\n".join(errors)
    return out


def plan_delete(source: str, pattern: str):
    """Delete ka plan banata hai. Files permanently nahi hatti, TRASH folder mein jati hain."""
    try:
        src = _resolve_allowed(source)
        if not src.exists():
            return None, f"Folder nahi mila: {src}"
        files = _files(src, pattern)
    except (PermissionError, ValueError) as e:
        return None, str(e)
    if not files:
        return None, f"{src.name} mein '{pattern}' wali koi file nahi mili."
    if len(files) > MAX_FILES:
        return None, f"{len(files)} files bahut zyada hain (max {MAX_FILES}). Pattern chhota karo."
    msg = (
        f"Ye {len(files)} files {src.name} se hatayi jayengi:\n{_preview(files)}\n"
        f"(Permanently delete nahi hongi, {TRASH} mein chali jayengi, wahan se wapas la sakte ho.)"
    )
    return {"kind": "delete", "files": files}, msg


def do_delete(plan: dict) -> str:
    moved, errors = 0, []
    try:
        TRASH.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        return f"Trash folder nahi ban paya: {e}"
    for f in plan["files"]:
        try:
            shutil.move(str(f), str(_unique(TRASH / f.name)))
            moved += 1
        except OSError as e:
            errors.append(f"{f.name}: {e}")
    out = f"{moved} files {TRASH} mein bhej di gayi."
    if errors:
        out += "\nYe files nahi hat paayi:\n" + "\n".join(errors)
    return out


def plan_delete_folder(parent: str, name: str):
    """Poora folder delete karne ka plan banata hai (kuch delete nahi karta). Returns (plan, message)."""
    try:
        base = _resolve_allowed(parent)
        target = _resolve_allowed(str(base / clean_name(name)))
    except (PermissionError, ValueError) as e:
        return None, str(e)
    if any(target == root.resolve() for root in (r.resolve() for r in ALLOWED_ROOTS)):
        return None, (
            "'" + target.name + "' ek allowed root folder hai "
            "(Downloads/Documents/Desktop/Pictures), ise delete nahi kar sakte."
        )
    if not target.exists():
        return None, f"Folder nahi mila: {target}"
    if not target.is_dir():
        return None, f"'{target.name}' ek folder nahi hai, file hai."
    count = sum(1 for _ in target.rglob("*"))
    extra = f" ({count} items iske andar hain)" if count else " (khali hai)"
    msg = (
        f"'{target.name}' folder{extra} {base.name} se hataya jayega.\n"
        f"(Permanently delete nahi hoga, Recycle Bin mein jayega, wahan se wapas la sakte ho.)"
    )
    return {"kind": "delete_folder", "target": target}, msg


def do_delete_folder(plan: dict) -> str:
    target: Path = plan["target"]
    try:
        send2trash.send2trash(str(target))
        return f"'{target.name}' folder Recycle Bin mein bhej diya gaya."
    except Exception as e:
        return f"Folder delete karne mein error: {e}"


_PS_SHOT = r"""
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition 'using System.Runtime.InteropServices; public class DPI { [DllImport("user32.dll")] public static extern bool SetProcessDPIAware(); }'
[DPI]::SetProcessDPIAware() | Out-Null
$b = [System.Windows.Forms.SystemInformation]::VirtualScreen
$bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($b.Left, $b.Top, 0, 0, $bmp.Size)
$bmp.Save('__PATH__', [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$bmp.Dispose()
"""


def take_screenshot() -> str:
    try:
        SHOT_DIR.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        return f"Screenshot folder nahi ban paya: {e}"
    path = SHOT_DIR / f"screenshot_{datetime.now():%Y%m%d_%H%M%S}.png"
    system = platform.system()
    try:
        if system == "Windows":
            script = _PS_SHOT.replace("__PATH__", str(path).replace("'", "''"))
            encoded = base64.b64encode(script.encode("utf-16-le")).decode()
            r = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded],
                capture_output=True, text=True, timeout=30,
            )
        elif system == "Darwin":
            r = subprocess.run(["screencapture", "-x", str(path)], capture_output=True, text=True, timeout=30)
        else:
            cmds = [
                ["gnome-screenshot", "-f", str(path)],
                ["scrot", str(path)],
                ["import", "-window", "root", str(path)],
            ]
            cmd = next((c for c in cmds if shutil.which(c[0])), None)
            if not cmd:
                return "Screenshot tool nahi mila (gnome-screenshot, scrot ya imagemagick install karo)."
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    except Exception as e:
        return f"Screenshot mein error: {e}"
    if path.exists():
        return f"Screenshot save ho gaya: {path}"
    lines = [l for l in (r.stderr or "").strip().splitlines() if l.strip()]
    return "Screenshot nahi ban paya. " + (lines[0][:200] if lines else "")


# ---------- Day 3: system settings (abhi sirf Windows) ----------

def _not_windows():
    if platform.system() != "Windows":
        return "Ye command abhi sirf Windows par supported hai."
    return None


def _ps(script: str, timeout: int = 30):
    """PowerShell script chalata hai (EncodedCommand se, taaki quotes ki dikkat na ho)."""
    encoded = base64.b64encode(script.encode("utf-16-le")).decode()
    return subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded],
        capture_output=True, text=True, timeout=timeout,
    )


def _last_line(r) -> str:
    lines = [l.strip() for l in (r.stdout or "").splitlines() if l.strip()]
    return lines[-1] if lines else ""


def _clamp(n, lo=0, hi=100) -> int:
    return max(lo, min(hi, int(n)))


def _press_key(vk: int, times: int = 1) -> None:
    """Keyboard ki media key dabata hai (volume up/down/mute)."""
    import ctypes
    import time

    user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    for _ in range(times):
        user32.keybd_event(vk, 0, 0, 0)  # key down
        user32.keybd_event(vk, 0, 2, 0)  # key up
        time.sleep(0.01)


_VK_MUTE, _VK_VOL_DOWN, _VK_VOL_UP = 0xAD, 0xAE, 0xAF  # har dabane par volume 2% badalta hai


def set_volume(level: int) -> str:
    msg = _not_windows()
    if msg:
        return msg
    level = _clamp(level)
    _press_key(_VK_VOL_DOWN, 50)  # pehle 0 par
    if level:
        _press_key(_VK_VOL_UP, round(level / 2))
    return f"Volume lagbhag {level}% kar diya."


def change_volume(delta: int) -> str:
    msg = _not_windows()
    if msg:
        return msg
    delta = int(delta)
    presses = max(1, round(abs(delta) / 2))
    _press_key(_VK_VOL_UP if delta > 0 else _VK_VOL_DOWN, presses)
    return f"Volume {'badha' if delta > 0 else 'kam kar'} diya (lagbhag {abs(delta)}%)."


def toggle_mute() -> str:
    msg = _not_windows()
    if msg:
        return msg
    _press_key(_VK_MUTE)
    return "Mute/unmute badal diya (ek hi key dono karti hai)."


_PS_BRIGHTNESS = r"""
$m = Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $m) { Write-Output 'NOSUPPORT'; exit 0 }
$cur = [int]$m.CurrentBrightness
$new = __EXPR__
$new = [Math]::Max(0, [Math]::Min(100, $new))
Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods | ForEach-Object { $_.WmiSetBrightness(1, [byte]$new) | Out-Null }
Write-Output $new
"""


def _brightness(expr: str) -> str:
    msg = _not_windows()
    if msg:
        return msg
    try:
        r = _ps(_PS_BRIGHTNESS.replace("__EXPR__", expr))
    except Exception as e:
        return f"Brightness badalne mein error: {e}"
    out = _last_line(r)
    if out == "NOSUPPORT":
        return ("Is screen ki brightness software se nahi badal sakti "
                "(external monitor ya desktop PC mein aisa hota hai).")
    if out.isdigit():
        return f"Brightness ab {out}% hai."
    return "Brightness nahi badal paayi. " + ((r.stderr or "").strip().splitlines() or [""])[0][:200]


def set_brightness(level: int) -> str:
    return _brightness(str(_clamp(level)))


def change_brightness(delta: int) -> str:
    return _brightness(f"$cur + ({int(delta)})")


_PS_WIFI = r"""
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    $netTask.Result
}
[Windows.Devices.Radios.Radio,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null
[Windows.Devices.Radios.RadioAccessStatus,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null
Await ([Windows.Devices.Radios.Radio]::RequestAccessAsync()) ([Windows.Devices.Radios.RadioAccessStatus]) | Out-Null
$radios = Await ([Windows.Devices.Radios.Radio]::GetRadiosAsync()) ([System.Collections.Generic.IReadOnlyList[Windows.Devices.Radios.Radio]])
$wifi = $radios | Where-Object { $_.Kind -eq 'WiFi' } | Select-Object -First 1
if (-not $wifi) { Write-Output 'NOWIFI'; exit 0 }
$r = Await ($wifi.SetStateAsync('__STATE__')) ([Windows.Devices.Radios.RadioAccessStatus])
Write-Output $r
"""


def set_wifi(state: str) -> str:
    msg = _not_windows()
    if msg:
        return msg
    state = "On" if str(state).lower() == "on" else "Off"
    try:
        r = _ps(_PS_WIFI.replace("__STATE__", state), timeout=40)
    except Exception as e:
        return f"WiFi badalne mein error: {e}"
    out = _last_line(r)
    if out == "NOWIFI":
        return "Is computer mein WiFi adapter nahi mila."
    if out == "Allowed":
        return f"WiFi {'chalu' if state == 'On' else 'band'} kar diya."
    if out.startswith("Denied"):
        return f"Windows ne WiFi badalne ki ijazat nahi di ({out})."
    return "WiFi nahi badal paya. " + ((r.stderr or "").strip().splitlines() or [out])[0][:200]


def lock_screen() -> str:
    msg = _not_windows()
    if msg:
        return msg
    subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"])
    return "Screen lock kar di."


def _power(flag: str, label: str) -> str:
    msg = _not_windows()
    if msg:
        return msg
    text = f"DeskPilot: 30 second mein {label}. Rokne ke liye DeskPilot mein 'shutdown cancel' likho."
    r = subprocess.run(["shutdown", flag, "/t", "30", "/c", text], capture_output=True, text=True)
    if r.returncode == 0:
        return f"Computer 30 second mein {label} hoga. Rokne ke liye 'shutdown cancel' likho."
    return f"{label} shuru nahi hua: " + (r.stderr or r.stdout or "").strip()[:200]


def shutdown() -> str:
    return _power("/s", "band")


def restart() -> str:
    return _power("/r", "restart")


def cancel_shutdown() -> str:
    msg = _not_windows()
    if msg:
        return msg
    r = subprocess.run(["shutdown", "/a"], capture_output=True, text=True)
    if r.returncode == 0:
        return "Shutdown/restart rok diya."
    return "Koi shutdown ya restart chal nahi raha."


# ---------- Day 4: system info (battery, RAM, disk) ----------

def _bytes_to_gb(n: int) -> float:
    return round(n / (1024 ** 3), 1)


def battery_status() -> str:
    try:
        batt = psutil.sensors_battery()
    except Exception as e:
        return f"Battery info nahi mil paayi: {e}"
    if batt is None:
        return "Is computer mein battery nahi mili (shayad desktop PC hai)."
    pct = round(batt.percent)
    if batt.power_plugged:
        state = "charging" if pct < 100 else "full, charger laga hai"
    else:
        state = "charger nahi laga hai"
    line = f"Battery {pct}% hai ({state})."
    if not batt.power_plugged and batt.secsleft and batt.secsleft > 0:
        mins = batt.secsleft // 60
        h, m = divmod(mins, 60)
        if h:
            line += f" Lagbhag {h} ghante {m} minute aur chalegi."
        else:
            line += f" Lagbhag {m} minute aur chalegi."
    return line


def ram_status() -> str:
    try:
        mem = psutil.virtual_memory()
    except Exception as e:
        return f"RAM info nahi mil paayi: {e}"
    return (
        f"RAM {mem.percent}% use ho rahi hai "
        f"({_bytes_to_gb(mem.used)} GB / {_bytes_to_gb(mem.total)} GB). "
        f"{_bytes_to_gb(mem.available)} GB free hai."
    )


def disk_status(drive: str = None) -> str:
    try:
        if drive:
            path = drive if re.match(r"^[A-Za-z]:\\?$", drive) else f"{drive.rstrip(':')}:\\"
            usage = psutil.disk_usage(path)
            return (
                f"{path} drive: {usage.percent}% bhara hai "
                f"({_bytes_to_gb(usage.used)} GB / {_bytes_to_gb(usage.total)} GB). "
                f"{_bytes_to_gb(usage.free)} GB free hai."
            )
        parts = psutil.disk_partitions(all=False)
        lines = []
        for p in parts:
            try:
                usage = psutil.disk_usage(p.mountpoint)
            except (PermissionError, OSError):
                continue
            lines.append(
                f"{p.device} {usage.percent}% bhara "
                f"({_bytes_to_gb(usage.used)} GB / {_bytes_to_gb(usage.total)} GB, "
                f"{_bytes_to_gb(usage.free)} GB free)"
            )
        if not lines:
            return "Disk info nahi mil paayi."
        return "\n".join(lines)
    except Exception as e:
        return f"Disk info nahi mil paayi: {e}"


def system_info() -> str:
    return "\n".join([battery_status(), ram_status(), "", disk_status()])


# ---------- Day 5: reminders / alarm ----------

# Timer objects ko yahan rakhte hain taaki garbage collect na ho jaayen
# (program chalte waqt bas isi list ka reference inhe zinda rakhta hai).
_REMINDER_TIMERS = []


def _notify(title: str, message: str) -> None:
    """System ka native popup/notification dikhata hai (GUI thread ko block nahi karta)."""
    system = platform.system()
    try:
        if system == "Windows":
            import ctypes
            MB_ICONINFORMATION = 0x40
            MB_SYSTEMMODAL = 0x1000  # taaki popup sabke upar dikhe, chahe app minimized ho
            ctypes.windll.user32.MessageBoxW(  # type: ignore[attr-defined]
                0, message, title, MB_ICONINFORMATION | MB_SYSTEMMODAL
            )
        elif system == "Darwin":
            script = f'display notification {message!r} with title {title!r} sound name "Glass"'
            subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
        else:
            if shutil.which("notify-send"):
                subprocess.run(["notify-send", title, message])
            else:
                print(f"[{title}] {message}")
    except Exception:
        print(f"[{title}] {message}")


def set_reminder(minutes: float, message: str = "") -> str:
    try:
        minutes = float(minutes)
    except (TypeError, ValueError):
        return "Kitne minute baad yaad dilana hai, samajh nahi aaya."
    if minutes <= 0:
        return "Minute 0 se zyada hona chahiye."

    text = (message or "").strip() or "Tumhara reminder!"
    seconds = minutes * 60

    def fire():
        _notify("DeskPilot Reminder", text)

    timer = threading.Timer(seconds, fire)
    timer.daemon = True
    timer.start()
    _REMINDER_TIMERS.append(timer)

    if minutes == int(minutes):
        when = f"{int(minutes)} minute"
    else:
        when = f"{minutes:g} minute"
    return f"Theek hai, {when} baad yaad dila dunga: '{text}'"


TOOL_FUNCS = {
    "open_app": open_app,
    "close_app": close_app,
    "list_files": list_files,
    "open_folder": open_folder,
    "create_folder": create_folder,
    "take_screenshot": take_screenshot,
    "set_volume": set_volume,
    "change_volume": change_volume,
    "toggle_mute": toggle_mute,
    "set_brightness": set_brightness,
    "change_brightness": change_brightness,
    "set_wifi": set_wifi,
    "lock_screen": lock_screen,
    "shutdown": shutdown,
    "restart": restart,
    "cancel_shutdown": cancel_shutdown,
    "battery_status": battery_status,
    "ram_status": ram_status,
    "disk_status": disk_status,
    "system_info": system_info,
    "set_reminder": set_reminder,
}


def run_tool(name: str, args: dict) -> str:
    func = TOOL_FUNCS.get(name)
    if not func:
        return f"Unknown tool: {name}"
    try:
        return func(**args)
    except TypeError as e:
        return f"Galat arguments: {e}"
    except Exception as e:
        return f"Error: {e}"