"""DeskPilot tools: chhote, safe functions jo asli kaam karte hain."""
import base64
import os
import platform
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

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


TOOL_FUNCS = {
    "open_app": open_app,
    "list_files": list_files,
    "open_folder": open_folder,
    "create_folder": create_folder,
    "take_screenshot": take_screenshot,
}


def run_tool(name: str, args: dict) -> str:
    func = TOOL_FUNCS.get(name)
    if not func:
        return f"Unknown tool: {name}"
    try:
        return func(**args)
    except TypeError as e:
        return f"Galat arguments: {e}"