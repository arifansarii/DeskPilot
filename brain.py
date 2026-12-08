"""DeskPilot brain (bina AI): command mein keywords dhundh kar tool chunta hai.

Baad mein is file ki jagah Claude ya Ollama laga sakte ho. Baaki code (UI, tools)
waisa hi rahega, bas parse() ka kaam AI karega.
"""
import re

from tools import run_tool

FOLDERS = {
    "downloads": "Downloads", "download": "Downloads",
    "documents": "Documents", "document": "Documents", "docs": "Documents",
    "desktop": "Desktop",
    "pictures": "Pictures", "photos": "Pictures",
}

APP_ALIASES = {
    "google chrome": "chrome", "chrome": "chrome", "browser": "chrome",
    "notepad": "notepad",
    "calculator": "calculator", "calc": "calculator",
    "visual studio code": "vscode", "vs code": "vscode", "vscode": "vscode", "code": "vscode",
    "file explorer": "explorer", "explorer": "explorer",
}

EXTENSIONS = {
    "pdf": "*.pdf", "txt": "*.txt", "text": "*.txt", "docx": "*.docx", "word": "*.docx",
    "xlsx": "*.xlsx", "excel": "*.xlsx", "pptx": "*.pptx", "ppt": "*.pptx",
    "jpg": "*.jpg", "jpeg": "*.jpg", "png": "*.png", "zip": "*.zip", "mp3": "*.mp3",
    "mp4": "*.mp4",
}

LIST_WORDS = {"files", "file", "dikhao", "dikha", "show", "list", "batao", "contents"}
OPEN_WORDS = {"kholo", "khol", "open", "chalao", "chala", "start", "launch", "run"}

HELP = (
    "Main ye kar sakta hoon:\n"
    "- App kholna: 'chrome kholo', 'notepad kholo', 'calculator chalao'\n"
    "- Files dikhana: 'Downloads ki files dikhao', 'Documents mein pdf files dikhao'\n"
    "- Folder kholna: 'Downloads kholo', 'Desktop open'\n"
    "Supported apps: chrome, notepad, calculator, vscode, explorer"
)


def parse(text: str):
    """Command se (tool_name, args) nikalta hai. Samajh na aaye toh None."""
    t = text.lower()
    tokens = set(re.findall(r"[a-z0-9]+", t))

    folder = next((FOLDERS[w] for w in re.findall(r"[a-z0-9]+", t) if w in FOLDERS), None)
    pattern = next((EXTENSIONS[w] for w in re.findall(r"[a-z0-9]+", t) if w in EXTENSIONS), None)

    app = None
    for alias in sorted(APP_ALIASES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(alias)}\b", t):
            app = APP_ALIASES[alias]
            break

    if folder and (tokens & LIST_WORDS or pattern):
        return "list_files", {"folder": folder, "pattern": pattern or "*"}
    if folder and tokens & OPEN_WORDS:
        return "open_folder", {"folder": folder}
    if app:
        return "open_app", {"name": app}
    if folder:
        return "list_files", {"folder": folder, "pattern": pattern or "*"}
    return None


def handle(text: str) -> str:
    text = text.strip()
    if not text:
        return ""
    if re.search(r"\b(help|madad|kya kar sakte)\b", text.lower()):
        return HELP
    parsed = parse(text)
    if parsed is None:
        return "Ye command samajh nahi aayi.\n\n" + HELP
    name, args = parsed
    return run_tool(name, args)
