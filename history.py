"""DeskPilot command history: file mein save hoti hai, taaki window band karne par bhi bachi rahe."""
import json
from pathlib import Path


class History:
    def __init__(self, path: Path, limit: int = 200):
        self.path = Path(path)
        self.limit = limit
        self.items = []
        self._pos = None   # None = abhi history mein nahi chal rahe
        self._draft = ""   # arrow dabane se pehle jo likha tha
        self._load()

    def __len__(self) -> int:
        return len(self.items)

    # ---------- file ----------

    def _load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return  # file nahi hai ya kharab hai: khali history se shuru
        if isinstance(data, list):
            self.items = [s for s in data if isinstance(s, str) and s.strip()][-self.limit:]

    def _save(self):
        try:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.items, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.path)
        except OSError:
            pass  # save na ho paaye toh bhi program chalta rahe

    # ---------- commands ----------

    def add(self, text: str):
        text = text.strip()
        self.reset_nav()
        if not text:
            return
        if not self.items or self.items[-1] != text:  # lagatar same command dobara nahi jodte
            self.items.append(text)
            self.items = self.items[-self.limit:]
            self._save()

    def clear(self):
        self.items = []
        self.reset_nav()
        self._save()

    def recent(self, n: int = 8) -> list:
        return self.items[-n:]

    # ---------- arrow keys ----------

    def reset_nav(self):
        self._pos = None
        self._draft = ""

    def up(self, current: str):
        """Upar arrow: pichli command. History khali ho toh None."""
        if not self.items:
            return None
        if self._pos is None:
            self._draft = current
            self._pos = len(self.items)
        if self._pos > 0:
            self._pos -= 1
        return self.items[self._pos]

    def down(self):
        """Neeche arrow: agli command, aakhir mein wapas jo likh rahe the wo."""
        if self._pos is None:
            return None
        if self._pos < len(self.items) - 1:
            self._pos += 1
            return self.items[self._pos]
        draft = self._draft
        self.reset_nav()
        return draft