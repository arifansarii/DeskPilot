"""DeskPilot tools: chhote, safe functions jo asli kaam karte hain."""
import os
import platform
import shutil
import subprocess
from pathlib import Path

HOME = Path.home()
# Sirf in folders ke andar kaam hoga (safety)
ALLOWED_ROOTS = [HOME / name for name in ("Downloads", "Documents", "Desktop", "Pictures")]

# App ka naam -> har OS ka command
APPS = {
    "chrome": {"Windows": "chrome", "Darwin": "Google Chrome", "Linux": "google-chrome"},
    "notepad": {"Windows": "notepad", "Darwin": "TextEdit", "Linux": "gedit"},
    "calculator": {"Windows": "calc", "Darwin": "Calculator", "Linux": "gnome-calculator"},
    "vscode": {"Windows": "code", "Darwin": "Visual Studio Code", "Linux": "code"},
    "explorer": {"Windows": "explorer", "Darwin": "Finder", "Linux": "xdg-open"},
}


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


TOOL_FUNCS = {"open_app": open_app, "list_files": list_files, "open_folder": open_folder}


def run_tool(name: str, args: dict) -> str:
    func = TOOL_FUNCS.get(name)
    if not func:
        return f"Unknown tool: {name}"
    try:
        return func(**args)
    except TypeError as e:
        return f"Galat arguments: {e}"
