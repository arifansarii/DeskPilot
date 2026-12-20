"""DeskPilot brain (bina AI): command mein keywords dhundh kar tool chunta hai.

Baad mein is file ki jagah Claude ya Ollama laga sakte ho. Baaki code (UI, tools)
waisa hi rahega, bas parse() ka kaam AI karega.

Move aur delete se pehle confirmation poochha jata hai (_pending mein plan rakha jata hai).
"""
import re
import unicodedata

import tools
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
CLOSE_WORDS = {"band", "bandh", "close", "kill", "exit", "quit"}
MAKE_WORDS = {"banao", "bana", "banado", "create", "make", "new"}
MOVE_WORDS = {"move", "daal", "dal", "daalo", "rakh", "rakho", "shift", "bhej", "bhejo", "transfer"}
DELETE_WORDS = {"delete", "hatao", "hata", "remove", "mita", "mitao", "trash"}
SHOT_WORDS = {"screenshot", "screenshots", "ss"}
REMINDER_WORDS = {"yaad", "yad", "reminder", "alarm"}

VOL_UP = {"badhao", "badha", "zyada", "increase", "up", "tez", "loud", "upar"}
VOL_DOWN = {"kam", "ghatao", "ghata", "decrease", "down", "dheema", "halka", "low", "neeche"}
OFF_WORDS = {"off", "band", "disable", "bandh"}
ON_WORDS = {"on", "chalu", "enable", "connect"}
STOP_WORDS = {"cancel", "rok", "roko", "abort", "stop"}
CLEAR_WORDS = {"clear", "saaf", "delete", "hatao", "hata", "mitao", "mita", "remove", "reset", "khali"}

YES_WORDS = {"haan", "han", "ha", "haa", "yes", "y", "ok", "okay", "confirm", "theek", "sahi"}
NO_WORDS = {"nahi", "nahin", "no", "n", "cancel", "ruko", "mat", "stop"}

# Folder ke naam se hata diye jane wale shabd
CREATE_FILLER = {
    "naya", "nayi", "new", "folder", "directory", "banao", "bana", "banado", "create", "make",
    "do", "mein", "me", "main", "par", "pe", "on", "in", "ke", "ka", "ki", "ko", "naam", "name",
    "named", "se", "andar", "ek", "kar", "karo", "kro", "please", "plz",
}

# Folder delete ke command se folder ka naam nikalne ke liye, hata diye jane wale shabd
DELETE_FOLDER_FILLER = {
    "folder", "directory", "delete", "hatao", "hata", "remove", "mita", "mitao", "trash",
    "do", "mein", "me", "main", "par", "pe", "on", "in", "ke", "ka", "ki", "ko", "naam", "name",
    "se", "andar", "ek", "kar", "karo", "kro", "please", "plz", "wala", "wali", "poora", "pura",
}

MOVE_VERBS = r"(?:move|daal|dal|daalo|rakh|rakho|shift|bhej|bhejo|transfer)"

HELP = (
    "Main ye kar sakta hoon:\n"
    "- App kholna: 'chrome kholo', 'notepad kholo', 'calculator chalao'\n"
    "- App band karna: 'chrome band karo', 'notepad close karo'\n"
    "- Files dikhana: 'Downloads ki files dikhao', 'Documents mein pdf files dikhao'\n"
    "- Folder kholna: 'Downloads kholo', 'Desktop open'\n"
    "- Folder banana: 'Desktop par Projects folder banao'\n"
    "- Files move karna: 'Downloads ki pdf files PDFs folder mein daal do' "
    "ya 'Downloads ki pdf files ko Documents/PDFs mein move karo'\n"
    "- Files hatana: 'Downloads ki txt files delete karo' (Trash folder mein jati hain)\n"
    "- Poora folder delete karna: 'Desktop se Projects folder delete karo' (Windows ke Recycle Bin mein jata hai)\n"
    "- Screenshot: 'screenshot lo'\n"
    "- History: 'history saaf karo' ya 'clear history'\n"
    "- Volume: 'volume 30% karo', 'volume badhao', 'volume kam karo', 'mute karo'\n"
    "- Brightness: 'brightness 50 karo', 'brightness kam karo'\n"
    "- WiFi: 'wifi off karo', 'wifi on karo'\n"
    "- Lock: 'screen lock karo'\n"
    "- Battery: 'battery kitna hai', 'battery status'\n"
    "- RAM: 'ram kitni use ho rahi hai', 'memory status'\n"
    "- Disk space: 'disk space batao', 'C drive kitna bhara hai'\n"
    "- Sab system info: 'system info dikhao'\n"
    "- Reminder/Alarm: '5 minute baad yaad dilao paani piyo', '2 ghante baad meeting ka alarm lagao'\n"
    "- Power: 'shutdown karo', 'restart karo', 'shutdown cancel' (30 second ka time milta hai)\n"
    "Move, delete, shutdown, restart, wifi off aur history saaf se pehle main poochta hoon, 'haan' ya 'nahi' likhna ya bolna.\n"
    "Awaaz se: 'Mic: bolo' dabao aur upar wali koi bhi command bolo (internet chahiye).\n"
    "Supported apps: chrome, notepad, calculator, vscode, explorer\n"
    "Allowed folders: Downloads, Documents, Desktop, Pictures"
)

_pending = None  # confirmation ka intezaar karta hua plan

# Jo kaam window (UI) ke haath mein hain, unke liye main.py yahan function jodta hai.
# Jaise HOOKS["clear_history"] = window ki history saaf karne wala function.
HOOKS = {}


def _run(kind: str, args: dict) -> str:
    if kind in HOOKS:
        return HOOKS[kind](**args)
    return run_tool(kind, args)

# Awaaz se kabhi kabhi Devanagari mein text aata hai (hi-IN). Use roman Hinglish mein badalte hain.
_HINDI = {
    "खोलो": "kholo", "खोलिए": "kholo", "खोल": "kholo", "चलाओ": "chalao", "चलाइए": "chalao",
    "दिखाओ": "dikhao", "दिखाइए": "dikhao", "दिखा": "dikhao", "बनाओ": "banao", "बनाइए": "banao",
    "डिलीट": "delete", "हटाओ": "hatao", "मिटाओ": "mitao", "करो": "karo", "कीजिए": "karo",
    "कर": "karo", "दो": "do", "डालो": "daal", "डाल": "daal", "मूव": "move",
    "आवाज़": "awaaz", "आवाज": "awaaz", "वॉल्यूम": "volume", "वोल्यूम": "volume",
    "ब्राइटनेस": "brightness", "वाईफाई": "wifi", "वाइफाई": "wifi", "वाई-फाई": "wifi",
    "बंद": "band", "चालू": "chalu", "ऑन": "on", "ऑफ": "off", "कम": "kam",
    "बढ़ाओ": "badhao", "बढाओ": "badhao", "बढ़ा": "badhao", "घटाओ": "ghatao", "ज़्यादा": "zyada",
    "ज्यादा": "zyada", "तेज़": "tez", "तेज": "tez", "धीमा": "dheema",
    "क्रोम": "chrome", "नोटपैड": "notepad", "कैलकुलेटर": "calculator", "ब्राउज़र": "browser",
    "ब्राउजर": "browser", "कोड": "code", "डाउनलोड": "downloads", "डाउनलोड्स": "downloads",
    "डॉक्यूमेंट": "documents", "डॉक्यूमेंट्स": "documents", "डॉक्स": "documents",
    "डेस्कटॉप": "desktop", "पिक्चर्स": "pictures", "फोटोज़": "pictures", "फोटो": "pictures",
    "फोल्डर": "folder", "फ़ोल्डर": "folder", "फाइल": "files", "फाइल्स": "files",
    "फ़ाइल": "files", "फाइलें": "files", "फ़ाइलें": "files", "पीडीएफ": "pdf",
    "स्क्रीनशॉट": "screenshot", "स्क्रीन": "screen", "लॉक": "lock", "शटडाउन": "shutdown",
    "रीस्टार्ट": "restart", "म्यूट": "mute", "अनम्यूट": "unmute", "कैंसल": "cancel", "रोको": "roko",
    "हाँ": "haan", "हां": "haan", "हा": "haan", "नहीं": "nahi", "नही": "nahi",
    "में": "mein", "की": "ki", "को": "ko", "पर": "par", "नाम": "naam", "का": "ka",
    "नया": "naya", "सारी": "saari", "सब": "saari",
    "हिस्ट्री": "history", "हिस्टरी": "history", "साफ": "saaf", "क्लियर": "clear",
    "बैटरी": "battery", "रैम": "ram", "डिस्क": "disk", "स्पेस": "space",
    "कितना": "kitna", "कितनी": "kitni",
    "रिमाइंडर": "reminder", "अलार्म": "alarm", "घंटे": "ghante", "घंटा": "ghanta",
    "मिनट": "minute",
}
_HINDI = {unicodedata.normalize("NFC", k): v for k, v in _HINDI.items()}
_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def normalize(text: str) -> str:
    """Devanagari shabdon aur ankon ko roman Hinglish mein badalta hai. Roman text jaisa hai waisa rehta hai."""
    text = unicodedata.normalize("NFC", text).translate(_DIGITS)
    out = []
    for tok in text.split():
        core = tok.strip(".,।?!")
        out.append(_HINDI.get(core, tok))
    return " ".join(out)


def best_candidate(candidates: list) -> str:
    """Awaaz ke alag-alag transcripts mein se wo chunta hai jo asli command lagti hai."""
    norm = [normalize(c) for c in candidates]
    if _pending is not None:  # haan/nahi ka intezaar ho toh wahi dhundo
        for c in norm:
            ws = _words(c)
            if len(ws) <= 4 and set(ws) & (YES_WORDS | NO_WORDS):
                return c
    for c in norm:
        parsed = parse(c)
        if parsed is not None and parsed[0] != "error":
            return c
    return norm[0]


def _words(text: str) -> list:
    return re.findall(r"[a-z0-9]+", text.lower())


def _find_folder(ws: list):
    return next((FOLDERS[w] for w in ws if w in FOLDERS), None)


def _find_pattern(ws: list):
    for w in ws:
        if w in EXTENSIONS:
            return EXTENSIONS[w]
        if w.endswith("s") and w[:-1] in EXTENSIONS:  # "pdfs" -> "pdf"
            return EXTENSIONS[w[:-1]]
    return None


def _find_dest(text: str):
    """Move command mein destination ka text aur uski position nikalta hai."""
    m = re.search(
        rf"\b(?:ko|to|into)\s+(.+?)(?:\s+folder)?(?:\s+(?:mein|me|main|par|ke\s+andar))?"
        rf"(?:\s+{MOVE_VERBS}\b.*)?$",
        text, re.I,
    )
    if m:
        return m.group(1), m.start(1)
    m = re.search(
        rf"\bfiles?\s+(.+?)(?:\s+folder)?\s+(?:mein|me|main)\s+{MOVE_VERBS}\b", text, re.I
    )
    if m:
        return m.group(1), m.start(1)
    return None, None


def _parse_move(text: str):
    dest_text, dest_pos = _find_dest(text)
    if not dest_text:
        return ("error", "Kahan daalna hai samajh nahi aaya. Aise likho: "
                         "'Downloads ki pdf files PDFs folder mein daal do'")
    before = _words(text[:dest_pos])
    source = _find_folder(before)
    if not source:
        return ("error", "Kis folder se? Jaise: 'Downloads ki pdf files PDFs folder mein daal do'")
    pattern = _find_pattern(before)
    if not pattern:
        return ("error", "Kaun si files? File type bhi likho, jaise pdf, txt, png, docx.")

    dest_text = re.sub(r"\b(?:ek|naye|naya|new|apne)\b\s*", "", dest_text, flags=re.I).strip()
    parts = [p.strip() for p in re.split(r"[\\/]", dest_text) if p.strip()]
    if not parts:
        return ("error", "Destination folder ka naam samajh nahi aaya.")
    try:
        if parts[0].lower() in FOLDERS:  # "Documents/PDFs" ya sirf "Documents"
            root = FOLDERS[parts[0].lower()]
            dest = "/".join([root] + [tools.clean_name(p) for p in parts[1:]])
        else:  # source folder ke andar
            dest = "/".join([source] + [tools.clean_name(p) for p in parts])
    except ValueError:
        return ("error", "Destination folder ka naam sahi nahi hai.")
    return ("move", {"source": source, "pattern": pattern, "dest": dest})


def _parse_delete(text: str):
    ws = _words(text)
    if "folder" in ws or "directory" in ws:
        return _parse_delete_folder(text)
    source = _find_folder(ws)
    if not source:
        return ("error", "Kis folder se? Jaise: 'Downloads ki txt files delete karo'")
    pattern = _find_pattern(ws)
    if not pattern:
        return ("error", "Kaun si files? File type bhi likho, jaise pdf, txt, png, docx.")
    return ("delete", {"source": source, "pattern": pattern})


def _parse_delete_folder(text: str):
    """'Desktop se Projects folder delete karo' jaisa command: (parent, name) nikalta hai."""
    parent, rest = None, []
    for w in text.split():  # split() se Devanagari naam bhi poora rehta hai
        w = w.strip(".,!?")
        lw = w.lower()
        if not w:
            continue
        if parent is None and lw in FOLDERS:
            parent = FOLDERS[lw]
        elif lw not in DELETE_FOLDER_FILLER:
            rest.append(w)
    name = " ".join(rest)
    if not name:
        return ("error", "Kaunsa folder delete karna hai, naam batao. "
                         "Jaise: 'Desktop se Projects folder delete karo'")
    return ("delete_folder", {"parent": parent or "Desktop", "name": name})


def _parse_create(text: str):
    parent, rest = None, []
    for w in text.split():  # split() se Devanagari naam bhi poora rehta hai
        w = w.strip(".,!?")
        lw = w.lower()
        if not w:
            continue
        if parent is None and lw in FOLDERS:
            parent = FOLDERS[lw]
        elif lw not in CREATE_FILLER:
            rest.append(w)
    name = " ".join(rest)
    if not name:
        return ("error", "Folder ka naam batao, jaise: 'Desktop par Projects folder banao'")
    return ("create_folder", {"parent": parent or "Desktop", "name": name})


# Hinglish mein spelling bahut alag-alag likhi jaati hai (minut/minute/minuts, bad/baad,
# yad/yaad), isliye unit aur filler regex dono lenient rakhe hain.
_REMINDER_NUM_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(ghante?|ghanta|hours?|hrs?|minut(?:e)?s?|mins?)", re.I
)
_REMINDER_FILLER_RE = re.compile(
    r"\b(baad|bad|mein|me|ke|ka|ki|minut(?:e)?s?|mins?|ghante?|ghanta|hours?|hrs?|"
    r"yaad|yad|reminder|alarm|dilao|dila|dilaana|dilana|lagao|lagado|lagana|set|karo|kro|please|plz)\b",
    re.I,
)


def _parse_reminder(text: str):
    """'5 minute baad yaad dilao paani piyo' jaisa command: (minutes, message) nikalta hai."""
    m = _REMINDER_NUM_RE.search(text)
    if not m:
        return ("error", "Kitne minute (ya ghante) baad yaad dilana hai, bhi batao. "
                         "Jaise: '5 minute baad yaad dilao paani piyo'")
    qty = float(m.group(1))
    unit = m.group(2).lower()
    minutes = qty * 60 if unit.startswith(("ghant", "hour", "hr")) else qty

    rest = text[: m.start()] + " " + text[m.end():]
    message = _REMINDER_FILLER_RE.sub(" ", rest)
    message = re.sub(r"\s+", " ", message).strip(" ,.")
    return ("set_reminder", {"minutes": minutes, "message": message})


def _parse_system(text: str, wset: set):
    """Volume, brightness, wifi, lock, shutdown, restart. Match na ho toh None."""
    t = text.lower()
    number = re.search(r"\b(\d{1,3})\b", t)
    n = min(int(number.group(1)), 100) if number else None
    up, down = bool(wset & VOL_UP), bool(wset & VOL_DOWN)

    if re.search(r"\bshut\s*down\b", t) or "shutdown" in wset or wset & {"restart", "reboot"}:
        if wset & STOP_WORDS:
            return ("cancel_shutdown", {})
        return ("restart", {}) if wset & {"restart", "reboot"} else ("shutdown", {})

    if "lock" in wset:
        return ("lock_screen", {})

    if re.search(r"wi-?fi", t):
        if wset & OFF_WORDS and not wset & ON_WORDS:
            return ("set_wifi", {"state": "off"})
        if wset & ON_WORDS:
            return ("set_wifi", {"state": "on"})
        return ("error", "WiFi on karna hai ya off? Jaise: 'wifi off karo'")

    if wset & {"volume", "awaaz", "sound", "mute", "unmute"}:
        if wset & {"mute", "unmute"} or wset & OFF_WORDS:
            return ("toggle_mute", {})
        if n is not None and (up or down):
            return ("change_volume", {"delta": n if up else -n})
        if n is not None:
            return ("set_volume", {"level": n})
        if up or down:
            return ("change_volume", {"delta": 10 if up else -10})
        return ("error", "Volume kitna? Jaise: 'volume 30% karo' ya 'volume badhao'")

    if wset & {"brightness", "roshni"}:
        if n is not None and (up or down):
            return ("change_brightness", {"delta": n if up else -n})
        if n is not None:
            return ("set_brightness", {"level": n})
        if up or down:
            return ("change_brightness", {"delta": 20 if up else -20})
        return ("error", "Brightness kitni? Jaise: 'brightness 50 karo' ya 'brightness kam karo'")

    if wset & {"battery", "charge", "charging"}:
        return ("battery_status", {})

    if wset & {"ram", "memory"}:
        return ("ram_status", {})

    if wset & {"disk", "storage", "space"}:
        m = re.search(r"\b([a-zA-Z]):?\s*drive\b", t) or re.search(r"\b([a-zA-Z]):\\", t)
        if m:
            return ("disk_status", {"drive": m.group(1).upper()})
        return ("disk_status", {})

    if wset & {"system"} and wset & {"info", "status", "detail", "details"}:
        return ("system_info", {})

    return None


def parse(text: str):
    """Command se (kind, args) nikalta hai. Samajh na aaye toh None."""
    ws = _words(text)
    wset = set(ws)
    folder = _find_folder(ws)
    pattern = _find_pattern(ws)

    if "history" in wset and wset & CLEAR_WORDS:
        return ("clear_history", {})
    if wset & SHOT_WORDS:
        return ("take_screenshot", {})
    if wset & REMINDER_WORDS:
        if re.search(r"\d", text):
            return _parse_reminder(text)
        return ("error", "Kitne minute (ya ghante) baad yaad dilana hai, bhi batao. "
                         "Jaise: '5 minute baad yaad dilao paani piyo'")
    system = _parse_system(text, wset)
    if system:
        return system
    if wset & DELETE_WORDS:
        return _parse_delete(text)
    if wset & MOVE_WORDS:
        return _parse_move(text)
    if wset & MAKE_WORDS and wset & {"folder", "directory"}:
        return _parse_create(text)

    app = None
    for alias in sorted(APP_ALIASES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(alias)}\b", text.lower()):
            app = APP_ALIASES[alias]
            break

    # App band/close karna hai ya kholna hai, dono alag command hain — app pehle match
    # hone ke baad check karte hain ki kaunsa verb (open/close) use hua hai.
    if app and wset & CLOSE_WORDS:
        return ("close_app", {"name": app})

    if folder and (wset & LIST_WORDS or pattern):
        return ("list_files", {"folder": folder, "pattern": pattern or "*"})
    if folder and wset & OPEN_WORDS:
        return ("open_folder", {"folder": folder})
    if app:
        return ("open_app", {"name": app})
    if folder:
        return ("list_files", {"folder": folder, "pattern": pattern or "*"})
    return None


def _confirm_message(kind: str, args: dict):
    """Jin kaamon se pehle user se poochna hai, unka sawal. Baaki ke liye None."""
    if kind == "clear_history":
        return "Saari purani commands (history) hat jayengi."
    if kind == "shutdown":
        return "Computer 30 second baad band ho jayega. Pehle apna kaam save kar lo."
    if kind == "restart":
        return "Computer 30 second baad restart hoga. Pehle apna kaam save kar lo."
    if kind == "set_wifi" and args.get("state") == "off":
        return "WiFi band karne par internet chala jayega."
    return None


def _confirm_text(message: str) -> str:
    return message + "\n\nKarna hai? 'haan' likho, ya 'nahi' likho cancel ke liye."


def handle(text: str) -> str:
    global _pending
    text = normalize(text.strip())
    if not text:
        return ""
    ws = _words(text)
    prefix = ""

    if _pending is not None:
        short = len(ws) <= 4
        if short and set(ws) & NO_WORDS:
            _pending = None
            return "Theek hai, cancel kar diya. Kuch nahi hua."
        if short and set(ws) & YES_WORDS:
            plan, _pending = _pending, None
            if plan["kind"] == "move":
                return tools.do_move(plan)
            if plan["kind"] == "delete":
                return tools.do_delete(plan)
            if plan["kind"] == "delete_folder":
                return tools.do_delete_folder(plan)
            return _run(plan["tool"], plan["args"])
        _pending = None
        prefix = "(Pichla kaam cancel ho gaya.)\n\n"

    if re.search(r"\b(help|madad)\b", text.lower()) or "kya kar sakte" in text.lower():
        return prefix + HELP

    parsed = parse(text)
    if parsed is None:
        return prefix + "Ye command samajh nahi aayi.\n\n" + HELP

    kind, args = parsed
    if kind == "error":
        return prefix + args
    if kind in ("move", "delete", "delete_folder"):
        if kind == "move":
            plan, msg = tools.plan_move(**args)
        elif kind == "delete":
            plan, msg = tools.plan_delete(**args)
        else:
            plan, msg = tools.plan_delete_folder(**args)
        if plan is None:
            return prefix + msg
        _pending = plan
        return prefix + _confirm_text(msg)
    question = _confirm_message(kind, args)
    if question:
        _pending = {"kind": "action", "tool": kind, "args": args}
        return prefix + _confirm_text(question)
    return prefix + _run(kind, args)