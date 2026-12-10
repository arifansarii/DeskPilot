"""DeskPilot UI: text box, Send button, Mic button aur command history."""
import threading
import tkinter as tk
from tkinter import scrolledtext

import brain
import voice


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("DeskPilot")
        root.geometry("640x520")

        self.log = scrolledtext.ScrolledText(root, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True, padx=8, pady=8)

        self.status = tk.Label(root, text="", anchor="w", fg="#555")
        self.status.pack(fill="x", padx=10)

        row = tk.Frame(root)
        row.pack(fill="x", padx=8, pady=(0, 8))
        self.entry = tk.Entry(row)
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", lambda e: self.send())
        tk.Button(row, text="Send", command=self.send).pack(side="left", padx=(6, 0))
        self.mic = tk.Button(row, text="Mic: bolo", command=self.listen)
        self.mic.pack(side="left", padx=(6, 0))
        self.entry.focus()

        self.say("DeskPilot", "Ready! Likho ya 'Mic: bolo' dabake bolo.\n" + brain.HELP)

    def say(self, who: str, text: str):
        self.log.config(state="normal")
        self.log.insert("end", f"{who}: {text}\n\n")
        self.log.config(state="disabled")
        self.log.see("end")

    def run_command(self, who: str, text: str):
        self.say(who, text)
        self.say("DeskPilot", brain.handle(text))

    def send(self):
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self.run_command("Aap", text)

    # ---------- voice ----------

    def listen(self):
        self.mic.config(state="disabled")
        self.status.config(text="Sun raha hoon... ab bolo")
        threading.Thread(target=self._listen_worker, daemon=True).start()

    def _listen_worker(self):
        try:
            text = brain.best_candidate(voice.listen())
            error = None
        except voice.VoiceError as e:
            text, error = None, str(e)
        except Exception as e:
            text, error = None, f"Voice mein error: {e}"
        self.root.after(0, self._listen_done, text, error)

    def _listen_done(self, text, error):
        self.mic.config(state="normal")
        self.status.config(text="")
        if error:
            self.say("DeskPilot", error)
        else:
            self.run_command("Aap (awaaz)", text)
        self.entry.focus()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()