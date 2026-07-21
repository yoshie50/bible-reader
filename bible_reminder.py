#!/usr/bin/env python3
"""
Bible Reminder — pops up at startup asking:
1. "Did you read your Bible today?" (mandatory "yes" to proceed)
2. "What book and chapter?" (logged)

Only asks once per day. Can't be dismissed without answering.
"""

import tkinter as tk
from tkinter import messagebox
import datetime
import json
import os
import sys
from pathlib import Path

# ── User data ──────────────────────────────────────────────────────────────
CONFIG_DIR = Path(os.path.expanduser("~")) / ".bible_reminder"
STATE_FILE = CONFIG_DIR / "state.json"
LOG_FILE   = CONFIG_DIR / "log.txt"
LOCK_FILE  = CONFIG_DIR / "lock.pid"


def _check_single_instance() -> bool:
    """Return True if another instance is already running. If stale lock, clean it."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if LOCK_FILE.exists():
        try:
            old_pid = int(LOCK_FILE.read_text().strip())
            # Check if a process with that PID is actually running
            import ctypes
            PROCESS_QUERY_INFORMATION = 0x0400
            handle = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_INFORMATION, False, old_pid)
            if handle:
                ctypes.windll.kernel32.CloseHandle(handle)
                # Process exists — another instance is running
                return False
            else:
                # Stale lock — remove it
                LOCK_FILE.unlink(missing_ok=True)
        except (ValueError, OSError):
            LOCK_FILE.unlink(missing_ok=True)
    # Write our PID
    LOCK_FILE.write_text(str(os.getpid()))
    return True


class BibleReminder:
    """A persistent modal window that won't go away until you say yes."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Daily Bible Reading")
        self.root.attributes("-fullscreen", True)
        self.root.configure(bg="#f5f0e8")

        # Always on top
        self.root.attributes("-topmost", True)

        # Kill attempts to close / escape
        self.root.protocol("WM_DELETE_WINDOW", self.prevent_close)
        self.root.bind("<Alt-F4>",       lambda e: "break")
        self.root.bind("<Control-w>",     lambda e: "break")
        self.root.bind("<Control-q>",     lambda e: "break")
        self.root.bind("<Escape>",        lambda e: "break")
        # Prevent minimize (taskbar click, Win+Down, show desktop)
        self.root.bind("<Unmap>",         self._restore_minimize, "+")
        # Prevent moving — re-center if dragged
        self.root.bind("<Configure>",      self._force_center, "+")

        # Keep focus locked on our window
        self.root.grab_set()

        # Center on screen
        self._center_x = None
        self._center_y = None
        self.root.eval("tk::PlaceWindow . center")
        self.root.update_idletasks()
        self._save_center()

        # Aggressive focus stealing loop
        self._focus_loop()

        # ── stage 1 ──────────────────────────────────────────────────────
        self._stage = 1
        self._build_stage1()

    def _save_center(self):
        # Fullscreen — no centering needed
        pass

    def _force_center(self, event=None):
        # Fullscreen — can't drag, no need to re-center
        pass

    def _restore_minimize(self, event=None):
        """Immediately undo any minimize / hide attempt."""
        self.root.after(50, self._unhide)

    def _unhide(self):
        try:
            if self.root.winfo_exists():
                self.root.attributes("-topmost", True)
                self.root.deiconify()
                self.root.lift()
                self.root.focus_force()
                self.root.grab_set()
                self._force_center()
        except Exception:
            pass

    def _focus_loop(self):
        """Keep window on top without disrupting the text cursor."""
        try:
            if self.root.winfo_exists():
                self.root.lift()
                # Focus the active entry directly instead of the root —
                # focus_force on root kills the text cursor caret.
                active = getattr(self, "_entry", None) or getattr(self, "_entry2", None)
                if active and active.winfo_exists():
                    active.focus_set()
                else:
                    self.root.focus_set()
                self.root.after(2000, self._focus_loop)
        except Exception:
            pass

    # ── helpers ──────────────────────────────────────────────────────────

    def _wipe(self):
        for w in self.root.winfo_children():
            w.destroy()
        # Clear destroyed widget references so _focus_loop doesn't
        # pick up a stale Entry object whose winfo_exists() is False.
        self._entry = None
        self._entry2 = None

    def _styled_btn(self, parent, text, command):
        return tk.Button(
            parent,
            text=text,
            font=("Segoe UI", 12, "bold"),
            bg="#4a6fa5",
            fg="white",
            activebackground="#3a5a8a",
            activeforeground="white",
            relief="flat",
            padx=24,
            pady=8,
            cursor="hand2",
            command=command,
        )

    # ── stage 1: "Did you read your Bible today?" ───────────────────────

    def _build_stage1(self):
        self._wipe()
        f = tk.Frame(self.root, bg="#f5f0e8", padx=40, pady=40)
        f.pack(expand=True, fill="both")

        tk.Label(f, text="📖", font=("Segoe UI", 44), bg="#f5f0e8").pack(pady=(0, 5))
        tk.Label(
            f,
            text="Daily Bible Reading",
            font=("Segoe UI", 18, "bold"),
            bg="#f5f0e8",
            fg="#2c3e50",
        ).pack(pady=(0, 25))

        tk.Label(
            f,
            text="Did you read your Bible today?",
            font=("Segoe UI", 14),
            bg="#f5f0e8",
            fg="#34495e",
        ).pack(pady=(0, 18))

        self._entry = tk.Entry(
            f,
            font=("Segoe UI", 13),
            width=30,
            justify="center",
            relief="solid",
            bd=1,
        )
        self._entry.pack(pady=(0, 12))
        self._entry.focus_set()
        self._entry.bind("<Return>", lambda e: self._check_stage1())

        self._styled_btn(f, "Submit", self._check_stage1).pack(pady=(0, 5))

        tk.Label(
            f,
            text='Type "yes" and press Enter',
            font=("Segoe UI", 9),
            bg="#f5f0e8",
            fg="#95a5a6",
        ).pack()

    def _check_stage1(self):
        ans = self._entry.get().strip().lower()
        if ans in ("yes", "y", "yeah", "yes i have", "yep", "sure"):
            self._stage = 2
            self._build_stage2()
        else:
            messagebox.showwarning(
                "🙏 Reminder",
                "Please read your Bible today before continuing!",
            )
            self._entry.delete(0, "end")

    # ── stage 2: "What book and chapter?" ───────────────────────────────

    def _build_stage2(self):
        self._wipe()
        f = tk.Frame(self.root, bg="#f5f0e8", padx=40, pady=40)
        f.pack(expand=True, fill="both")

        tk.Label(f, text="✍️", font=("Segoe UI", 44), bg="#f5f0e8").pack(pady=(0, 5))
        tk.Label(
            f,
            text="What did you read?",
            font=("Segoe UI", 16, "bold"),
            bg="#f5f0e8",
            fg="#2c3e50",
        ).pack(pady=(0, 8))

        tk.Label(
            f,
            text="Enter the book and chapter(s)",
            font=("Segoe UI", 11),
            bg="#f5f0e8",
            fg="#7f8c8d",
        ).pack()

        tk.Label(
            f,
            text='e.g.  "John 3",  "Psalms 23",  "Romans 8:1-17"',
            font=("Segoe UI", 10),
            bg="#f5f0e8",
            fg="#bdc3c7",
        ).pack(pady=(0, 18))

        self._entry2 = tk.Entry(
            f,
            font=("Segoe UI", 13),
            width=35,
            justify="center",
            relief="solid",
            bd=1,
        )
        self._entry2.pack(pady=(0, 12))
        self._entry2.focus_set()
        self._entry2.bind("<Return>", lambda e: self._finish())

        self._styled_btn(f, "Done", self._finish).pack()

    def _finish(self):
        reading = self._entry2.get().strip()
        if not reading:
            messagebox.showwarning("", "Enter what you read (e.g. John 3)")
            return
        self._save_reading(reading)
        self._show_done(reading)

    # ── completion screen ────────────────────────────────────────────────

    def _show_done(self, reading):
        self._wipe()
        f = tk.Frame(self.root, bg="#f5f0e8", padx=40, pady=50)
        f.pack(expand=True, fill="both")

        tk.Label(f, text="🙏", font=("Segoe UI", 56), bg="#f5f0e8").pack(pady=(0, 10))
        tk.Label(
            f,
            text=f"Great — {reading}!",
            font=("Segoe UI", 14, "bold"),
            bg="#f5f0e8",
            fg="#2c3e50",
            wraplength=420,
        ).pack(pady=(0, 6))
        tk.Label(
            f,
            text="God bless you ✨",
            font=("Segoe UI", 16),
            bg="#f5f0e8",
            fg="#4a6fa5",
        ).pack(pady=(0, 20))

        # Release the grab so auto-close works cleanly
        self.root.grab_release()
        self._cleanup_lock()
        self.root.after(2500, self.root.destroy)

    # ── persistence ──────────────────────────────────────────────────────

    def _save_reading(self, reading):
        today = datetime.date.today().isoformat()
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)

        # Mark today as done so we don't ask again
        with open(STATE_FILE, "w") as f:
            json.dump({"last_read_date": today}, f)

        # Append to running log
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            f.write(f"[{timestamp}] {reading}\n")

    # ── close guard ──────────────────────────────────────────────────────

    def prevent_close(self):
        messagebox.showwarning(
            "🙏 Hold on!",
            "Please answer the question first.",
        )
        if self._stage == 1:
            self._entry.focus_set()
        else:
            self._entry2.focus_set()

    def _cleanup_lock(self):
        try:
            if LOCK_FILE.exists():
                LOCK_FILE.unlink(missing_ok=True)
        except Exception:
            pass

    # ── entry point ──────────────────────────────────────────────────────

    def run(self):
        self.root.mainloop()


def should_ask_today() -> bool:
    """Return False if the user already logged their reading today."""
    if STATE_FILE.exists():
        try:
            with open(STATE_FILE) as f:
                state = json.load(f)
            return state.get("last_read_date") != datetime.date.today().isoformat()
        except Exception:
            return True
    return True


# ── main ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    if not _check_single_instance():
        sys.exit(0)
    if should_ask_today():
        app = BibleReminder()
        app.run()
    else:
        # Already answered today — silently exit
        _cleanup_lock = lambda: None
        try:
            if LOCK_FILE.exists():
                LOCK_FILE.unlink(missing_ok=True)
        except Exception:
            pass
        sys.exit(0)
