"""DeskPilot UI: chat jaisi window, command history (arrow keys), bada Mic button aur status bar."""
import queue
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, scrolledtext

import brain
import voice
from history import History

FONT = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
BG = "#f5f6f8"
BAR = "#e4e6eb"
USER = "#1a56db"      # aapke messages
BOT = "#0b7a3b"       # DeskPilot ke messages
DIM = "#8a8f98"
MIC_IDLE, MIC_IDLE_HOVER = "#0f9d58", "#0c7d46"
MIC_LIVE = "#d93025"

GREETING = "Ready! Command likho, ya 'Mic: bolo' dabake bolo. Saari commands dekhne ke liye 'help' likho."


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.history = History(Path(__file__).resolve().with_name("history.json"))
        self.listening = False
        self._voice_q = queue.Queue()

        root.title("DeskPilot")
        root.geometry("720x580")
        root.minsize(520, 400)
        root.configure(bg=BG)

        # Status bar (sabse neeche)
        bar = tk.Frame(root, bg=BAR)
        bar.pack(side="bottom", fill="x")
        self.status = tk.Label(bar, text="Ready", anchor="w", font=FONT, bg=BAR, fg="#333", padx=10, pady=5)
        self.status.pack(side="left", fill="x", expand=True)
        tk.Button(bar, text="History saaf karo", font=("Segoe UI", 9), relief="flat", bg=BAR,
                  activebackground="#d3d6dc", command=self.clear_history).pack(side="right", padx=6)
        self.count = tk.Label(bar, text="", font=("Segoe UI", 9), bg=BAR, fg=DIM)
        self.count.pack(side="right")

        # Input row
        row = tk.Frame(root, bg=BG)
        row.pack(side="bottom", fill="x", padx=10, pady=(4, 8))
        self.entry = tk.Entry(row, font=("Segoe UI", 11), relief="solid", bd=1)
        self.entry.pack(side="left", fill="x", expand=True, ipady=8)
        self.entry.bind("<Return>", lambda e: self.send())
        self.entry.bind("<Up>", self._on_up)
        self.entry.bind("<Down>", self._on_down)
        tk.Button(row, text="Send", font=FONT_BOLD, padx=16, pady=6, command=self.send).pack(side="left", padx=(8, 0))
        self.mic = tk.Button(
            row, text="Mic: bolo", font=("Segoe UI", 11, "bold"), bg=MIC_IDLE, fg="white",
            activebackground=MIC_IDLE_HOVER, activeforeground="white", relief="flat",
            padx=22, pady=8, cursor="hand2", command=self.listen,
        )
        self.mic.pack(side="left", padx=(8, 0))

        # Chat log
        self.log = scrolledtext.ScrolledText(
            root, state="disabled", wrap="word", font=FONT, bg="white", relief="flat",
            padx=14, pady=10, spacing3=2,
        )
        self.log.pack(side="top", fill="both", expand=True, padx=10, pady=(10, 4))
        self.log.tag_config("you_label", foreground=USER, font=FONT_BOLD)
        self.log.tag_config("you_text", foreground="#10253f")
        self.log.tag_config("bot_label", foreground=BOT, font=FONT_BOLD)
        self.log.tag_config("bot_text", foreground="#1f2933")
        self.log.tag_config("dim_label", foreground=DIM, font=FONT_BOLD)
        self.log.tag_config("dim_text", foreground=DIM)
        self.log.tag_config("stamp", foreground=DIM, font=("Segoe UI", 8))

        brain.HOOKS["clear_history"] = self._clear_history_command
        self.update_count()
        self.say("DeskPilot", GREETING, "bot")
        recent = self.history.recent(8)
        if recent:
            lines = "\n".join(f"  {c}" for c in recent)
            self.say("Pichli commands", f"{lines}\n(Upar wala arrow dabake inhe wapas la sakte ho)", "dim")
        self.entry.focus()

    # ---------- display ----------

    def say(self, who: str, text: str, kind: str = "bot"):
        self.log.config(state="normal")
        self.log.insert("end", who, f"{kind}_label")
        self.log.insert("end", f"   {datetime.now():%H:%M}\n", "stamp")
        self.log.insert("end", f"{text}\n\n", f"{kind}_text")
        self.log.config(state="disabled")
        self.log.see("end")

    def set_status(self, text: str):
        self.status.config(text=text)

    def update_count(self):
        self.count.config(text=f"{len(self.history)} commands saved")

    # ---------- commands ----------

    def run_command(self, who: str, text: str):
        self.history.add(text)
        self.update_count()
        self.say(who, text, "you")
        self.set_status("Kaam chal raha hai...")
        self.root.update_idletasks()
        try:
            reply = brain.handle(text)
        except Exception as e:
            reply = f"Error: {e}"
        self.say("DeskPilot", reply, "bot")
        self.update_count()  # command history badal sakti hai (jaise 'history saaf karo')
        self.set_status("Ready")

    def send(self):
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self.run_command("Aap", text)

    # ---------- history (arrow keys) ----------

    def _set_entry(self, text: str):
        self.entry.delete(0, "end")
        self.entry.insert(0, text)
        self.entry.icursor("end")

    def _on_up(self, _event):
        text = self.history.up(self.entry.get())
        if text is not None:
            self._set_entry(text)
        return "break"

    def _on_down(self, _event):
        text = self.history.down()
        if text is not None:
            self._set_entry(text)
        return "break"

    def _clear_history_command(self) -> str:
        """'history saaf karo' command ke liye (confirmation brain pehle hi le chuka hota hai)."""
        self.history.clear()
        return "History saaf kar di."

    def clear_history(self):
        if not len(self.history):
            self.set_status("History pehle se khali hai")
            return
        if messagebox.askyesno("History saaf karo", "Saari purani commands hata dein?"):
            self.history.clear()
            self.update_count()
            self.say("DeskPilot", "History saaf kar di.", "bot")

    # ---------- voice ----------

    def listen(self):
        if self.listening:
            return
        self.listening = True
        self.mic.config(text="Sun raha hoon...", bg=MIC_LIVE, activebackground=MIC_LIVE)
        self.set_status("Sun raha hoon... ab bolo")
        threading.Thread(target=self._listen_worker, daemon=True).start()
        self.root.after(100, self._poll_voice)

    def _listen_worker(self):
        # Background thread window ko haath nahi lagati, bas queue mein jawab rakhti hai.
        try:
            text = brain.best_candidate(voice.listen())
            error = None
        except voice.VoiceError as e:
            text, error = None, str(e)
        except Exception as e:
            text, error = None, f"Voice mein error: {e}"
        self._voice_q.put((text, error))

    def _poll_voice(self):
        try:
            text, error = self._voice_q.get_nowait()
        except queue.Empty:
            self.root.after(100, self._poll_voice)
            return
        self._listen_done(text, error)

    def _listen_done(self, text, error):
        self.listening = False
        self.mic.config(text="Mic: bolo", bg=MIC_IDLE, activebackground=MIC_IDLE_HOVER)
        self.set_status("Ready")
        if error:
            self.say("DeskPilot", error, "bot")
        else:
            self.run_command("You (speech)", text)
        self.entry.focus()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()