"""DeskPilot UI: ek text box, send button aur command history."""
import tkinter as tk
from tkinter import scrolledtext

from brain import HELP, handle


class App:
    def __init__(self, root: tk.Tk):
        root.title("DeskPilot")
        root.geometry("640x480")

        self.log = scrolledtext.ScrolledText(root, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True, padx=8, pady=8)

        row = tk.Frame(root)
        row.pack(fill="x", padx=8, pady=(0, 8))
        self.entry = tk.Entry(row)
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", lambda e: self.send())
        tk.Button(row, text="Send", command=self.send).pack(side="left", padx=(6, 0))
        self.entry.focus()

        self.say("DeskPilot", "Ready!\n" + HELP)

    def say(self, who: str, text: str):
        self.log.config(state="normal")
        self.log.insert("end", f"{who}: {text}\n\n")
        self.log.config(state="disabled")
        self.log.see("end")

    def send(self):
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self.say("Aap", text)
        self.say("DeskPilot", handle(text))


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
