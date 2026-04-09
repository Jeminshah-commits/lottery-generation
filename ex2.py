"""
╔══════════════════════════════════════════════════════════╗
║          LUCKY DRAW CASINO  —  Pure Python               ║
║          Creative Coding in Python  |  Mini Project      ║
╚══════════════════════════════════════════════════════════╝

Run:  python lottery_casino.py
Requires: Python 3.8+  (tkinter ships with standard Python)
"""

import tkinter as tk
from tkinter import ttk, font as tkfont
import random
import statistics
import json
import os
import time
import threading
from datetime import datetime

# ─────────────────────────────────────────────────────────────────────────────
#  CONSTANTS
# ─────────────────────────────────────────────────────────────────────────────
SAVE_FILE = "lucky_draw_save.json"
STARTING_BALANCE = 10_000

# Colour palette  (casino dark-gold)
C = {
    "bg":        "#0A0A0F",
    "surface":   "#111118",
    "surface2":  "#1A1A24",
    "surface3":  "#22222F",
    "border":    "#2A2A3A",
    "gold":      "#D4AF37",
    "gold_lt":   "#F0D060",
    "gold_dim":  "#8B7120",
    "text":      "#F0EDE8",
    "dim":       "#888899",
    "green":     "#2ECC71",
    "red":       "#E84545",
    "blue":      "#4EADFF",
    "purple":    "#9B6DFF",
}

MODES = {
    "Classic Lotto":  {"pick": 6, "pool": 49, "bonus": True,  "bonus_pool": None},
    "Powerball":      {"pick": 5, "pool": 69, "bonus": True,  "bonus_pool": 26},
    "Mega Millions":  {"pick": 5, "pool": 70, "bonus": True,  "bonus_pool": 25},
    "Quick Pick":     {"pick": 5, "pool": 36, "bonus": False, "bonus_pool": None},
}

WAGER_OPTS = [50, 100, 250, 500, 1000]

PRIZE_TIERS = {
    7: ("🏆 JACKPOT!",   5000),
    6: ("💎 Division 1", 1000),
    5: ("🥇 Division 2",  200),
    4: ("🥈 Division 3",   50),
    3: ("🥉 Division 4",   20),
    2: ("✨ Division 5",    5),
    1: ("✨ Division 6",    2),
    0: ("No Prize",          0),
}


# ─────────────────────────────────────────────────────────────────────────────
#  CORE LOGIC  (pure Python, no GUI dependencies)
# ─────────────────────────────────────────────────────────────────────────────
def generate_draw(mode_name: str, user_numbers: list = None) -> dict:
    m = MODES[mode_name]
    pool = list(range(1, m["pool"] + 1))
    drawn = sorted(random.sample(pool, m["pick"]))

    bonus = None
    if m["bonus"]:
        bp_size = m["bonus_pool"] or m["pool"]
        bp = list(range(1, bp_size + 1))
        if not m["bonus_pool"]:
            bp = [n for n in bp if n not in drawn]
        bonus = random.choice(bp)

    matches, bonus_match, prize, tier = [], False, "No Prize", 0
    if user_numbers:
        us = set(user_numbers)
        matches = sorted([n for n in drawn if n in us])
        bonus_match = bonus in us if bonus else False
        mc = len(matches)
        pick = m["pick"]
        if   mc == pick and (not m["bonus"] or bonus_match): tier = 7
        elif mc == pick:                                       tier = 6
        elif mc == pick - 1 and bonus_match:                  tier = 5
        elif mc == pick - 1:                                   tier = 4
        elif mc == pick - 2 and bonus_match:                   tier = 3
        elif mc >= 3:                                          tier = max(1, mc - 1)
        prize = PRIZE_TIERS[tier][0]

    return {
        "mode": mode_name,
        "drawn": drawn,
        "bonus": bonus,
        "user_numbers": user_numbers or [],
        "matches": matches,
        "bonus_match": bonus_match,
        "prize": prize,
        "tier": tier,
        "match_count": len(matches),
        "timestamp": datetime.now().strftime("%H:%M:%S"),
    }


def evaluate_prize(tier: int, wager: int) -> int:
    mult = PRIZE_TIERS[tier][1]
    return wager * mult if mult > 0 else 0


def run_simulation(mode_name: str, runs: int) -> dict:
    m = MODES[mode_name]
    tally = {}
    total_matches = 0
    max_matches = 0
    for _ in range(runs):
        pool = list(range(1, m["pool"] + 1))
        drawn = set(random.sample(pool, m["pick"]))
        user  = set(random.sample(pool, m["pick"]))
        mc = len(drawn & user)
        total_matches += mc
        max_matches = max(max_matches, mc)
        key = f"{mc} match{'es' if mc != 1 else ''}"
        tally[key] = tally.get(key, 0) + 1
    return {
        "tally": tally,
        "avg": round(total_matches / runs, 2),
        "max": max_matches,
        "runs": runs,
    }


# ─────────────────────────────────────────────────────────────────────────────
#  SAVE / LOAD
# ─────────────────────────────────────────────────────────────────────────────
def load_save() -> dict:
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE) as f:
                return json.load(f)
        except Exception:
            pass
    return {"balance": STARTING_BALANCE, "history": []}


def write_save(data: dict):
    try:
        with open(SAVE_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass


# ─────────────────────────────────────────────────────────────────────────────
#  GUI HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def make_label(parent, text="", size=12, weight="normal", color=None, **kw):
    color = color or C["text"]
    return tk.Label(parent, text=text, font=("Georgia", size, weight),
                    fg=color, bg=kw.pop("bg", C["bg"]), **kw)


def make_btn(parent, text, command, style="primary", width=None, **kw):
    styles = {
        "primary": {"bg": C["gold"],    "fg": "#000000", "activebackground": C["gold_lt"]},
        "ghost":   {"bg": C["surface2"],"fg": C["dim"],  "activebackground": C["surface3"]},
        "danger":  {"bg": C["red"],     "fg": "#ffffff", "activebackground": "#FF6666"},
        "green":   {"bg": C["green"],   "fg": "#000000", "activebackground": "#55EE99"},
    }
    s = styles.get(style, styles["ghost"])
    cfg = dict(text=text, command=command, font=("Courier", 11, "bold"),
               relief="flat", cursor="hand2", padx=14, pady=8, bd=0)
    cfg.update(s)
    cfg.update(kw)
    if width:
        cfg["width"] = width
    return tk.Button(parent, **cfg)


def separator(parent, color=None):
    color = color or C["border"]
    return tk.Frame(parent, bg=color, height=1)


# ─────────────────────────────────────────────────────────────────────────────
#  MAIN APPLICATION WINDOW
# ─────────────────────────────────────────────────────────────────────────────
class LuckyDrawApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("🎰 Lucky Draw Casino")
        self.configure(bg=C["bg"])
        self.resizable(True, True)
        self.minsize(860, 660)

        # Fit the screen
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{sw}x{sh}+0+0")
        try:
            self.state('zoomed')
        except tk.TclError:
            pass

        # State
        save = load_save()
        self.balance    = save.get("balance", STARTING_BALANCE)
        self.history    = save.get("history", [])
        self.wager      = tk.IntVar(value=50)
        self.mode_var   = tk.StringVar(value="Classic Lotto")
        self.selected   = set()          # user-chosen numbers
        self.draw_busy  = False

        self._build_ui()
        self._refresh_balance()

    # ── PERSIST ──────────────────────────────────────────────────────────────
    def _save(self):
        write_save({"balance": self.balance, "history": self.history[-100:]})

    # ── BUILD TOP-LEVEL UI ───────────────────────────────────────────────────
    def _build_ui(self):
        self._build_header()
        self._build_tabs()

    def _build_header(self):
        hdr = tk.Frame(self, bg=C["bg"], pady=16)
        hdr.pack(fill="x", padx=0)

        badge = tk.Label(hdr, text="✦  Creative Coding in Python  ✦",
                         font=("Courier", 9, "bold"), fg=C["gold_dim"],
                         bg=C["surface2"], relief="flat", padx=10, pady=4)
        badge.pack()

        tk.Label(hdr, text="LUCKY DRAW", font=("Georgia", 38, "bold"),
                 fg=C["gold"], bg=C["bg"]).pack()

        tk.Label(hdr, text="Casino-Grade Lottery  ·  Random Number Simulation",
                 font=("Courier", 10), fg=C["dim"], bg=C["bg"]).pack()

        separator(hdr, C["border"]).pack(fill="x", pady=(14, 0))

    # ── TAB BAR ──────────────────────────────────────────────────────────────
    def _build_tabs(self):
        self._tab_frames = {}
        self._tab_btns   = {}
        self._active_tab = tk.StringVar(value="play")

        nav = tk.Frame(self, bg=C["surface"], pady=6)
        nav.pack(fill="x", padx=20, pady=(10, 0))

        tabs = [("🎰  Play", "play"), ("📜  History", "history"),
                ("📊  Stats", "stats"), ("🔬  Simulate", "simulate")]

        for label, key in tabs:
            b = tk.Button(nav, text=label, font=("Courier", 11, "bold"),
                          relief="flat", bd=0, padx=20, pady=8, cursor="hand2",
                          command=lambda k=key: self._switch_tab(k))
            b.pack(side="left")
            self._tab_btns[key] = b

        # Content area
        self._content = tk.Frame(self, bg=C["bg"])
        self._content.pack(fill="both", expand=True, padx=20, pady=10)

        # Build each panel
        self._panel_play     = self._build_play_panel()
        self._panel_history  = self._build_history_panel()
        self._panel_stats    = self._build_stats_panel()
        self._panel_simulate = self._build_simulate_panel()

        self._switch_tab("play")

    def _switch_tab(self, key):
        for k, f in self._tab_frames.items():
            f.pack_forget()
        self._tab_frames[key].pack(fill="both", expand=True)
        self._active_tab.set(key)

        for k, b in self._tab_btns.items():
            if k == key:
                b.config(bg=C["gold"], fg="#000")
            else:
                b.config(bg=C["surface"], fg=C["dim"])

        if key == "history":  self._refresh_history()
        if key == "stats":    self._refresh_stats()

    def _reg_panel(self, key, frame):
        self._tab_frames[key] = frame
        return frame

    # ── PLAY PANEL ───────────────────────────────────────────────────────────
    def _build_play_panel(self):
        outer = tk.Frame(self._content, bg=C["bg"])

        self._build_wallet_bar(outer)
        self._build_mode_selector(outer)
        self._build_number_picker(outer)
        self._build_result_area(outer)

        return self._reg_panel("play", outer)

    # ── WALLET BAR ───────────────────────────────────────────────────────────
    def _build_wallet_bar(self, parent):
        bar = tk.Frame(parent, bg=C["surface"], pady=12, padx=20)
        bar.pack(fill="x", pady=(0, 10))

        # Balance
        left = tk.Frame(bar, bg=C["surface"])
        left.pack(side="left")
        tk.Label(left, text="YOUR BALANCE", font=("Courier", 8, "bold"),
                 fg=C["dim"], bg=C["surface"]).pack(anchor="w")
        self._bal_label = tk.Label(left, text="10,000 pts",
                                   font=("Georgia", 26, "bold"),
                                   fg=C["gold"], bg=C["surface"])
        self._bal_label.pack(anchor="w")

        # Wager chips
        mid = tk.Frame(bar, bg=C["surface"])
        mid.pack(side="left", padx=30)
        tk.Label(mid, text="WAGER", font=("Courier", 8, "bold"),
                 fg=C["dim"], bg=C["surface"]).pack(anchor="w")

        chip_row = tk.Frame(mid, bg=C["surface"])
        chip_row.pack(anchor="w")
        self._chip_btns = []

        for amt in WAGER_OPTS:
            lbl = f"{amt//1000}K" if amt >= 1000 else str(amt)
            b = tk.Button(chip_row, text=lbl, font=("Courier", 10, "bold"),
                          relief="flat", padx=10, pady=5, cursor="hand2",
                          command=lambda a=amt: self._set_wager(a))
            b.pack(side="left", padx=3)
            self._chip_btns.append((amt, b))

        # All-in
        self._allin_btn = tk.Button(chip_row, text="ALL IN",
                                    font=("Courier", 10, "bold"),
                                    bg=C["red"], fg="white", relief="flat",
                                    padx=10, pady=5, cursor="hand2",
                                    command=self._set_wager_allin)
        self._allin_btn.pack(side="left", padx=3)

        # Reset
        right = tk.Frame(bar, bg=C["surface"])
        right.pack(side="right")
        make_btn(right, "↺ Reset", self._reset_wallet, style="ghost").pack()

        self._set_wager(50)

    def _set_wager(self, amount):
        self.wager.set(min(amount, max(1, self.balance)))
        self._highlight_chip(amount)
        self._update_draw_btn_label()
        if hasattr(self, "_payout_frame"):
            self._refresh_payout_table()

    def _set_wager_allin(self):
        self.wager.set(max(1, self.balance))
        for _, b in self._chip_btns:
            b.config(bg=C["surface3"], fg=C["dim"])
        self._allin_btn.config(bg=C["gold"], fg="#000")
        self._update_draw_btn_label()
        if hasattr(self, "_payout_frame"):
            self._refresh_payout_table()

    def _highlight_chip(self, selected):
        for amt, b in self._chip_btns:
            if amt == selected:
                b.config(bg=C["gold"], fg="#000")
            else:
                b.config(bg=C["surface3"], fg=C["dim"])
        self._allin_btn.config(bg=C["red"], fg="white")

    def _update_draw_btn_label(self):
        if hasattr(self, "_draw_btn"):
            w = self.wager.get()
            lbl = f"{w//1000}K" if w >= 1000 else str(w)
            self._draw_btn.config(text=f"🎲  Draw  &  Wager  {lbl} pts")

    def _reset_wallet(self):
        self.balance = STARTING_BALANCE
        self._refresh_balance()
        self._set_wager(50)
        self._save()
        self._flash_balance(C["gold"])

    def _refresh_balance(self):
        self._bal_label.config(text=f"{self.balance:,} pts")

    def _flash_balance(self, color, steps=6):
        orig = C["gold"]
        colors = [color, orig] * (steps // 2)

        def _step(i=0):
            if i < len(colors):
                self._bal_label.config(fg=colors[i])
                self.after(120, lambda: _step(i + 1))
        _step()

    # ── MODE SELECTOR ────────────────────────────────────────────────────────
    def _build_mode_selector(self, parent):
        sec = tk.Frame(parent, bg=C["bg"])
        sec.pack(fill="x", pady=(0, 10))

        tk.Label(sec, text="SELECT LOTTERY MODE", font=("Courier", 9, "bold"),
                 fg=C["gold_dim"], bg=C["bg"]).pack(anchor="w", pady=(0, 6))

        row = tk.Frame(sec, bg=C["bg"])
        row.pack(fill="x")
        self._mode_btns = {}

        for mode_name, info in MODES.items():
            card = tk.Frame(row, bg=C["surface"], padx=14, pady=10,
                            relief="flat", bd=1)
            card.pack(side="left", fill="both", expand=True, padx=4)

            tk.Label(card, text=mode_name, font=("Georgia", 12, "bold"),
                     fg=C["gold"], bg=C["surface"]).pack(anchor="w")
            tk.Label(card, text=f"Pick {info['pick']} from {info['pool']}",
                     font=("Courier", 9), fg=C["dim"], bg=C["surface"]).pack(anchor="w")

            # Clickable overlay
            card.bind("<Button-1>", lambda e, m=mode_name: self._select_mode(m))
            for w in card.winfo_children():
                w.bind("<Button-1>", lambda e, m=mode_name: self._select_mode(m))

            self._mode_btns[mode_name] = card

        self._select_mode("Classic Lotto")

    def _select_mode(self, mode_name):
        self.mode_var.set(mode_name)
        self.selected.clear()
        for name, card in self._mode_btns.items():
            bg = C["surface2"] if name == mode_name else C["surface"]
            relief = "groove" if name == mode_name else "flat"
            card.config(bg=bg, relief=relief)
            for w in card.winfo_children():
                w.config(bg=bg)
        
        if hasattr(self, "_num_grid_frame"):
            self._build_number_buttons()
            self._update_pick_label()
            
        if hasattr(self, "_payout_frame"):
            self._refresh_payout_table()

    # ── NUMBER PICKER ────────────────────────────────────────────────────────
    def _build_number_picker(self, parent):
        sec = tk.Frame(parent, bg=C["surface"], padx=16, pady=4)
        sec.pack(fill="x", pady=(0, 5))

        top = tk.Frame(sec, bg=C["surface"])
        top.pack(fill="x")
        tk.Label(top, text="CHOOSE YOUR NUMBERS", font=("Courier", 9, "bold"),
                 fg=C["gold_dim"], bg=C["surface"]).pack(side="left")
        self._pick_label = tk.Label(top, text="", font=("Courier", 9),
                                    fg=C["dim"], bg=C["surface"])
        self._pick_label.pack(side="left", padx=8)

        # Middle row for grid and payout side-by-side to save space!
        mid_row = tk.Frame(sec, bg=C["surface"])
        mid_row.pack(fill="x", pady=4)

        # Grid frame on the left
        self._num_grid_frame = tk.Frame(mid_row, bg=C["surface"])
        self._num_grid_frame.pack(side="left", anchor="nw")

        # Payout table on the right
        self._payout_frame = tk.Frame(mid_row, bg=C["surface2"], padx=12, pady=4)
        self._payout_frame.pack(side="right", anchor="ne", padx=(20, 0))
        self._refresh_payout_table()

        # Buttons row
        btn_row = tk.Frame(sec, bg=C["surface"])
        btn_row.pack(fill="x", pady=(5, 0))

        self._draw_btn = make_btn(btn_row, "🎲  Draw  &  Wager  50 pts",
                                  self._run_draw, style="primary")
        self._draw_btn.pack(side="left", padx=(0, 8))

        make_btn(btn_row, "Clear", self._clear_numbers, style="ghost").pack(side="left", padx=4)
        make_btn(btn_row, "🍀 Lucky Dip", self._lucky_dip, style="ghost").pack(side="left", padx=4)

        self._sel_label = tk.Label(btn_row, text="0 / 0 selected",
                                   font=("Courier", 10), fg=C["gold"],
                                   bg=C["surface2"], padx=10, pady=6)
        self._sel_label.pack(side="right")

        self._build_number_buttons()

    def _build_number_buttons(self):
        for w in self._num_grid_frame.winfo_children():
            w.destroy()
        self._num_btns = {}
        mode_name = self.mode_var.get()
        pool = MODES[mode_name]["pool"]

        cols = 12
        for n in range(1, pool + 1):
            r, c = divmod(n - 1, cols)
            btn = tk.Button(
                self._num_grid_frame,
                text=str(n), width=3, height=1,
                font=("Courier", 9, "bold"),
                relief="flat", bd=0, cursor="hand2",
                command=lambda num=n: self._toggle_number(num)
            )
            btn.grid(row=r, column=c, padx=2, pady=2)
            self._num_btns[n] = btn

        self._refresh_num_buttons()
        self._update_pick_label()

    def _toggle_number(self, n):
        mode_name = self.mode_var.get()
        pick = MODES[mode_name]["pick"]
        if n in self.selected:
            self.selected.discard(n)
        else:
            if len(self.selected) >= pick:
                return  # max reached
            self.selected.add(n)
        self._refresh_num_buttons()
        self._update_pick_label()

    def _refresh_num_buttons(self):
        for n, btn in self._num_btns.items():
            if n in self.selected:
                btn.config(bg=C["gold"], fg="#000000")
            else:
                btn.config(bg=C["surface3"], fg=C["dim"])

    def _update_pick_label(self):
        mode_name = self.mode_var.get()
        pick = MODES[mode_name]["pick"]
        self._pick_label.config(text=f"— pick {pick}")
        self._sel_label.config(text=f"{len(self.selected)} / {pick} selected")

    def _clear_numbers(self):
        self.selected.clear()
        self._refresh_num_buttons()
        self._update_pick_label()

    def _lucky_dip(self):
        self._clear_numbers()
        mode_name = self.mode_var.get()
        pool = MODES[mode_name]["pool"]
        pick = MODES[mode_name]["pick"]
        self.selected = set(random.sample(range(1, pool + 1), pick))
        self._refresh_num_buttons()
        self._update_pick_label()

    def _refresh_payout_table(self):
        for w in self._payout_frame.winfo_children():
            w.destroy()
        wager = self.wager.get()
        mode_name = self.mode_var.get()
        pick = MODES[mode_name]["pick"]
        has_bonus = MODES[mode_name]["bonus"]

        tk.Label(self._payout_frame,
                 text=f"PAYOUT TABLE  ·  WAGER: {wager:,} pts",
                 font=("Courier", 8, "bold"), fg=C["gold_dim"],
                 bg=C["surface2"]).grid(row=0, column=0, columnspan=3,
                                        sticky="w", pady=(0, 4))

        rows = [
            (f"{pick} match{'+ Bonus' if has_bonus else ''}",  7),
            (f"{pick} matches",      6),
            (f"{pick-1} match + Bonus", 5),
            (f"{pick-1} matches",    4),
            (f"{pick-2} match + Bonus", 3),
            ("3 matches",            2),
            ("2 matches",            1),
        ]

        for i, (desc, tier) in enumerate(rows, start=1):
            mult = PRIZE_TIERS[tier][1]
            prize_name = PRIZE_TIERS[tier][0]
            payout = mult * wager
            tk.Label(self._payout_frame, text=prize_name,
                     font=("Courier", 9), fg=C["text"], bg=C["surface2"],
                     width=14, anchor="w").grid(row=i, column=0, sticky="w", padx=(0, 8))
            tk.Label(self._payout_frame, text=desc,
                     font=("Courier", 9), fg=C["dim"], bg=C["surface2"],
                     anchor="w").grid(row=i, column=1, sticky="w", padx=8)
            tk.Label(self._payout_frame,
                     text=f"×{mult:,}  =  {payout:,} pts",
                     font=("Courier", 9, "bold"), fg=C["gold"],
                     bg=C["surface2"]).grid(row=i, column=2, sticky="e", padx=(16, 0))

        n = len(rows) + 1
        tk.Label(self._payout_frame, text="No Prize", font=("Courier", 9),
                 fg=C["dim"], bg=C["surface2"], width=14, anchor="w"
                 ).grid(row=n, column=0, sticky="w")
        tk.Label(self._payout_frame, text="0 matches", font=("Courier", 9),
                 fg=C["dim"], bg=C["surface2"]
                 ).grid(row=n, column=1, sticky="w", padx=8)
        tk.Label(self._payout_frame, text=f"−{wager:,} pts",
                 font=("Courier", 9, "bold"), fg=C["red"],
                 bg=C["surface2"]).grid(row=n, column=2, sticky="e", padx=(16, 0))

    # ── RESULT AREA ──────────────────────────────────────────────────────────
    def _build_result_area(self, parent):
        self._result_frame = tk.Frame(parent, bg=C["surface"], padx=20, pady=12)
        # Hidden initially — shown after first draw

        self._result_lbl_mode = tk.Label(self._result_frame, text="",
                                         font=("Courier", 9, "bold"),
                                         fg=C["gold_dim"], bg=C["surface"])
        self._result_lbl_mode.pack(anchor="w", pady=(0, 4))

        # Large drawn balls
        self._result_balls_frame = tk.Frame(self._result_frame, bg=C["surface"])
        self._result_balls_frame.pack(anchor="w", pady=(0, 6))

        # Your numbers row
        self._result_yours_lbl = tk.Label(self._result_frame, text="",
                                          font=("Courier", 8, "bold"),
                                          fg=C["dim"], bg=C["surface"])
        self._result_yours_lbl.pack(anchor="w")
        self._result_yours_frame = tk.Frame(self._result_frame, bg=C["surface"])
        self._result_yours_frame.pack(anchor="w", pady=(2, 6))

        self._result_prize_lbl = tk.Label(self._result_frame, text="",
                                          font=("Georgia", 22, "bold"),
                                          fg=C["gold"], bg=C["surface"])
        self._result_prize_lbl.pack(anchor="w")

        self._result_info_lbl = tk.Label(self._result_frame, text="",
                                         font=("Courier", 10), fg=C["dim"],
                                         bg=C["surface"])
        self._result_info_lbl.pack(anchor="w", pady=(2, 0))

    def _show_result(self, result: dict, has_user_nums: bool, wager_delta: int):
        self._result_frame.pack(fill="x", pady=(8, 0))

        mode_name = result["mode"]
        self._result_lbl_mode.config(text=f"DRAWN NUMBERS  ·  {mode_name.upper()}")

        # Clear old balls
        for w in self._result_balls_frame.winfo_children():
            w.destroy()
        for w in self._result_yours_frame.winfo_children():
            w.destroy()

        drawn   = result["drawn"]
        matches = set(result["matches"])
        bonus   = result["bonus"]
        bonus_m = result["bonus_match"]

        def _ball(parent, number, color_bg, color_fg, size=52):
            frm = tk.Frame(parent, bg=color_bg, width=size, height=size)
            frm.pack_propagate(False)
            frm.pack(side="left", padx=3)
            tk.Label(frm, text=str(number), font=("Georgia", 14, "bold"),
                     fg=color_fg, bg=color_bg).place(relx=0.5, rely=0.5, anchor="center")
            return frm

        def _small_ball(parent, number, color_bg, color_fg):
            frm = tk.Frame(parent, bg=color_bg, width=36, height=36)
            frm.pack_propagate(False)
            frm.pack(side="left", padx=2)
            tk.Label(frm, text=str(number), font=("Courier", 10, "bold"),
                     fg=color_fg, bg=color_bg).place(relx=0.5, rely=0.5, anchor="center")

        # Animate drawn balls appearing one by one
        def _drop_balls(i=0):
            if i < len(drawn):
                n = drawn[i]
                is_match = has_user_nums and n in matches
                bg = C["green"] if is_match else C["surface3"]
                fg = "#000" if is_match else C["text"]
                _ball(self._result_balls_frame, n, bg, fg)
                self._result_balls_frame.update_idletasks()
                self.after(90, lambda: _drop_balls(i + 1))
            elif bonus is not None:
                tk.Label(self._result_balls_frame, text="+",
                         font=("Georgia", 18, "bold"), fg=C["gold"],
                         bg=C["surface"]).pack(side="left", padx=4)
                bg = C["red"] if (has_user_nums and bonus_m) else C["gold"]
                fg = "white" if (has_user_nums and bonus_m) else "#000"
                _ball(self._result_balls_frame, bonus, bg, fg)

        _drop_balls()

        # Your picked numbers (shown immediately)
        if has_user_nums:
            self._result_yours_lbl.config(text="YOUR NUMBERS")
            for n in result.get("user_numbers", []):
                is_m = n in matches
                bg = C["green"] if is_m else C["surface2"]
                fg = "#000" if is_m else C["dim"]
                _small_ball(self._result_yours_frame, n, bg, fg)
        else:
            self._result_yours_lbl.config(text="")

        if has_user_nums:
            tier = result["tier"]
            prize_name = result["prize"]
            mc = result["match_count"]
            self._result_prize_lbl.config(
                text=prize_name,
                fg=C["green"] if tier > 0 else C["dim"]
            )
            bonus_note = "  · Bonus matched!" if bonus_m else ""
            if wager_delta > 0:
                w_note = f"  +{wager_delta:,} pts"
                w_color = C["green"]
            elif wager_delta < 0:
                w_note = f"  {wager_delta:,} pts"
                w_color = C["red"]
            else:
                w_note = ""
                w_color = C["dim"]
            self._result_info_lbl.config(
                text=f"{mc} match{'es' if mc != 1 else ''}{bonus_note}{w_note}",
                fg=w_color if wager_delta != 0 else C["dim"]
            )
        else:
            self._result_prize_lbl.config(text="Draw Complete", fg=C["gold"])
            self._result_info_lbl.config(
                text="Select numbers before drawing to check for wins",
                fg=C["dim"]
            )

    # ── DRAW ACTION ──────────────────────────────────────────────────────────
    def _run_draw(self):
        if self.draw_busy:
            return
        if self.balance <= 0:
            self._result_prize_lbl.config(text="💸 No balance! Hit Reset.", fg=C["red"])
            self._result_frame.pack(fill="x", pady=(10, 0))
            return

        mode_name    = self.mode_var.get()
        pick         = MODES[mode_name]["pick"]
        user_nums    = sorted(self.selected)
        has_user     = len(user_nums) == pick
        wager_amount = self.wager.get()

        self.draw_busy = True
        self._draw_btn.config(state="disabled", text="Drawing…")

        result = generate_draw(mode_name, user_nums if has_user else None)

        # ── Apply wager ──
        wager_delta = 0
        if has_user:
            tier = result["tier"]
            mult = PRIZE_TIERS[tier][1]
            if mult > 0:
                winnings    = wager_amount * mult
                self.balance += winnings
                wager_delta  = winnings
                self._flash_balance(C["green"])
            else:
                self.balance -= wager_amount
                self.balance  = max(0, self.balance)
                wager_delta   = -wager_amount
                self._flash_balance(C["red"])
            self._refresh_balance()
            self._save()

            # Record to history
            entry = {**result, "wager": wager_amount, "delta": wager_delta,
                     "balance_after": self.balance}
            self.history.append(entry)

        self._show_result(result, has_user, wager_delta)

        # Clamp wager if balance dropped
        if self.wager.get() > self.balance and self.balance > 0:
            self.wager.set(self.balance)
            self._update_draw_btn_label()
            self._refresh_payout_table()

        self.after(300, lambda: (
            self._draw_btn.config(state="normal"),
            self._update_draw_btn_label(),
            setattr(self, "draw_busy", False)
        ))

    # ── HISTORY PANEL ────────────────────────────────────────────────────────
    def _build_history_panel(self):
        outer = tk.Frame(self._content, bg=C["bg"])

        hdr = tk.Frame(outer, bg=C["bg"])
        hdr.pack(fill="x", pady=(0, 8))
        tk.Label(hdr, text="DRAW HISTORY", font=("Courier", 9, "bold"),
                 fg=C["gold_dim"], bg=C["bg"]).pack(side="left")
        make_btn(hdr, "Clear All", self._clear_history, style="ghost").pack(side="right")

        # Scrollable list
        frame = tk.Frame(outer, bg=C["bg"])
        frame.pack(fill="both", expand=True)
        self._hist_canvas = tk.Canvas(frame, bg=C["bg"], highlightthickness=0)
        sb = ttk.Scrollbar(frame, orient="vertical", command=self._hist_canvas.yview)
        self._hist_inner = tk.Frame(self._hist_canvas, bg=C["bg"])
        self._hist_inner.bind("<Configure>",
            lambda e: self._hist_canvas.configure(scrollregion=self._hist_canvas.bbox("all")))
        self._hist_canvas.create_window((0, 0), window=self._hist_inner, anchor="nw")
        self._hist_canvas.configure(yscrollcommand=sb.set)
        self._hist_canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        return self._reg_panel("history", outer)

    def _refresh_history(self):
        for w in self._hist_inner.winfo_children():
            w.destroy()

        if not self.history:
            tk.Label(self._hist_inner, text="\n\n🎰   No draws yet — go play!\n\n",
                     font=("Georgia", 14), fg=C["dim"], bg=C["bg"]).pack()
            return

        for i, r in enumerate(reversed(self.history[-40:])):
            row = tk.Frame(self._hist_inner, bg=C["surface"], pady=8, padx=14)
            row.pack(fill="x", pady=3)

            tk.Label(row, text=f"#{len(self.history)-i:>3}",
                     font=("Courier", 10), fg=C["gold_dim"],
                     bg=C["surface"], width=4).pack(side="left")

            # Balls
            for n in r["drawn"]:
                is_m = n in r.get("matches", [])
                bg = C["green"] if is_m else C["surface3"]
                fg = "#000" if is_m else C["dim"]
                lbl = tk.Label(row, text=f"{n:2}", font=("Courier", 9, "bold"),
                               fg=fg, bg=bg, padx=4, pady=2)
                lbl.pack(side="left", padx=2)

            if r.get("bonus") is not None:
                tk.Label(row, text="+", font=("Courier", 9),
                         fg=C["gold"], bg=C["surface"]).pack(side="left", padx=2)
                bm = r.get("bonus_match", False)
                bg2 = C["red"] if bm else C["gold_dim"]
                fg2 = "white" if bm else "#000"
                tk.Label(row, text=f"B{r['bonus']}", font=("Courier", 9, "bold"),
                         fg=fg2, bg=bg2, padx=4, pady=2).pack(side="left", padx=2)

            # Prize & delta
            prize = r.get("prize", "—")
            delta = r.get("delta", 0)
            d_color = C["green"] if delta > 0 else (C["red"] if delta < 0 else C["dim"])
            d_text  = (f"+{delta:,}" if delta > 0 else str(delta)) + " pts" if delta else ""

            tk.Label(row, text=prize, font=("Courier", 10),
                     fg=C["gold"] if r.get("tier", 0) > 0 else C["dim"],
                     bg=C["surface"]).pack(side="right", padx=8)
            if d_text:
                tk.Label(row, text=d_text, font=("Courier", 10, "bold"),
                         fg=d_color, bg=C["surface"]).pack(side="right", padx=4)
            tk.Label(row, text=r.get("timestamp", ""), font=("Courier", 9),
                     fg=C["dim"], bg=C["surface"]).pack(side="right", padx=8)

    def _clear_history(self):
        self.history.clear()
        self._save()
        self._refresh_history()

    # ── STATS PANEL ──────────────────────────────────────────────────────────
    def _build_stats_panel(self):
        outer = tk.Frame(self._content, bg=C["bg"])
        self._stats_outer = outer
        return self._reg_panel("stats", outer)

    def _refresh_stats(self):
        for w in self._stats_outer.winfo_children():
            w.destroy()

        if not self.history:
            tk.Label(self._stats_outer, text="\n\n📊   Play some draws to see statistics\n\n",
                     font=("Georgia", 14), fg=C["dim"], bg=C["bg"]).pack()
            return

        total  = len(self.history)
        wins   = sum(1 for r in self.history if r.get("tier", 0) > 0)
        total_wagered = sum(r.get("wager", 0) for r in self.history)
        net_delta = sum(r.get("delta", 0) for r in self.history)

        # Stat cards
        cards = tk.Frame(self._stats_outer, bg=C["bg"])
        cards.pack(fill="x", pady=(0, 16))

        def stat_card(parent, label, value, color=None):
            f = tk.Frame(parent, bg=C["surface"], padx=18, pady=14)
            f.pack(side="left", fill="both", expand=True, padx=4)
            tk.Label(f, text=label, font=("Courier", 8, "bold"),
                     fg=C["dim"], bg=C["surface"]).pack(anchor="w")
            tk.Label(f, text=value, font=("Georgia", 22, "bold"),
                     fg=color or C["gold"], bg=C["surface"]).pack(anchor="w")

        wr = round(wins / total * 100, 1) if total else 0
        n_color = C["green"] if net_delta >= 0 else C["red"]
        net_str = f"+{net_delta:,}" if net_delta >= 0 else f"{net_delta:,}"

        stat_card(cards, "TOTAL DRAWS",   str(total))
        stat_card(cards, "TOTAL WINS",    str(wins),          C["green"])
        stat_card(cards, "WIN RATE",      f"{wr}%")
        stat_card(cards, "NET P&L (pts)", net_str,            n_color)

        # Hot / cold numbers
        freq = {}
        for r in self.history:
            for n in r.get("drawn", []):
                freq[n] = freq.get(n, 0) + 1

        if freq:
            hc_row = tk.Frame(self._stats_outer, bg=C["bg"])
            hc_row.pack(fill="x")

            sorted_freq = sorted(freq.items(), key=lambda x: x[1], reverse=True)
            hot  = sorted_freq[:8]
            cold = sorted_freq[-8:][::-1]
            max_cnt = max(freq.values()) or 1

            def freq_section(parent, title, title_color, items):
                f = tk.Frame(parent, bg=C["surface"], padx=16, pady=14)
                f.pack(side="left", fill="both", expand=True, padx=4)
                tk.Label(f, text=title, font=("Georgia", 13, "bold"),
                         fg=title_color, bg=C["surface"]).pack(anchor="w", pady=(0, 8))
                for num, cnt in items:
                    row = tk.Frame(f, bg=C["surface"])
                    row.pack(fill="x", pady=2)
                    tk.Label(row, text=f"{num:3}", font=("Courier", 11, "bold"),
                             fg=C["text"], bg=C["surface"], width=4).pack(side="left")
                    bar_bg = tk.Frame(row, bg=C["surface2"], height=10)
                    bar_bg.pack(side="left", fill="x", expand=True, padx=8)
                    bar_bg.update_idletasks()
                    w_frac = int(bar_bg.winfo_reqwidth() * cnt / max_cnt)
                    tk.Frame(bar_bg, bg=title_color, height=10,
                             width=max(4, w_frac)).place(x=0, y=0)
                    tk.Label(row, text=str(cnt), font=("Courier", 9),
                             fg=C["dim"], bg=C["surface"]).pack(side="right")

            freq_section(hc_row, "🔥 Hot Numbers", C["red"],  hot)
            freq_section(hc_row, "❄️ Cold Numbers", C["blue"], cold)

    # ── SIMULATE PANEL ───────────────────────────────────────────────────────
    def _build_simulate_panel(self):
        outer = tk.Frame(self._content, bg=C["bg"])

        tk.Label(outer, text="MONTE CARLO SIMULATION",
                 font=("Courier", 9, "bold"), fg=C["gold_dim"],
                 bg=C["bg"]).pack(anchor="w", pady=(0, 4))
        tk.Label(outer,
                 text="Run thousands of random lottery draws to analyse\n"
                      "probability distributions and match frequencies.",
                 font=("Courier", 10), fg=C["dim"], bg=C["bg"], justify="left").pack(anchor="w")

        separator(outer).pack(fill="x", pady=10)

        ctrl = tk.Frame(outer, bg=C["surface"], padx=18, pady=16)
        ctrl.pack(fill="x")

        # Runs slider
        runs_row = tk.Frame(ctrl, bg=C["surface"])
        runs_row.pack(fill="x", pady=(0, 10))
        tk.Label(runs_row, text="NUMBER OF DRAWS", font=("Courier", 8, "bold"),
                 fg=C["dim"], bg=C["surface"]).pack(anchor="w")
        self._sim_runs_var = tk.IntVar(value=500)
        self._sim_runs_lbl = tk.Label(runs_row, text="500",
                                      font=("Georgia", 22, "bold"),
                                      fg=C["gold"], bg=C["surface"])
        self._sim_runs_lbl.pack(anchor="w")
        slider = tk.Scale(runs_row, from_=50, to=5000, resolution=50,
                          orient="horizontal", variable=self._sim_runs_var,
                          bg=C["surface"], fg=C["dim"], highlightthickness=0,
                          troughcolor=C["surface3"], activebackground=C["gold"],
                          length=400, showvalue=False,
                          command=lambda v: self._sim_runs_lbl.config(
                              text=f"{int(float(v)):,}"))
        slider.pack(anchor="w")

        # Mode picker
        tk.Label(ctrl, text="MODE", font=("Courier", 8, "bold"),
                 fg=C["dim"], bg=C["surface"]).pack(anchor="w", pady=(8, 4))
        self._sim_mode_var = tk.StringVar(value="Classic Lotto")
        mode_row = tk.Frame(ctrl, bg=C["surface"])
        mode_row.pack(anchor="w")
        for m in MODES:
            tk.Radiobutton(mode_row, text=m, variable=self._sim_mode_var,
                           value=m, font=("Courier", 10),
                           fg=C["text"], bg=C["surface"],
                           selectcolor=C["surface2"],
                           activebackground=C["surface"],
                           highlightthickness=0).pack(side="left", padx=6)

        make_btn(ctrl, "▶  Run Simulation", self._run_simulation,
                 style="primary").pack(anchor="w", pady=(14, 0))

        # Results area
        self._sim_results_frame = tk.Frame(outer, bg=C["bg"])
        self._sim_results_frame.pack(fill="both", expand=True, pady=(14, 0))

        return self._reg_panel("simulate", outer)

    def _run_simulation(self):
        runs = self._sim_runs_var.get()
        mode = self._sim_mode_var.get()

        for w in self._sim_results_frame.winfo_children():
            w.destroy()
        tk.Label(self._sim_results_frame, text="Running simulation…",
                 font=("Courier", 11), fg=C["dim"], bg=C["bg"]).pack()
        self.update_idletasks()

        # Run in same thread (fast enough for ≤5000)
        data = run_simulation(mode, runs)

        for w in self._sim_results_frame.winfo_children():
            w.destroy()

        tk.Label(self._sim_results_frame,
                 text=f"RESULTS  —  {data['runs']:,} DRAWS  ·  MODE: {mode}",
                 font=("Courier", 9, "bold"), fg=C["gold_dim"],
                 bg=C["bg"]).pack(anchor="w", pady=(0, 10))

        tally  = data["tally"]
        max_ct = max(tally.values()) if tally else 1
        colors = [C["blue"], C["green"], C["gold"], "#FF6B35", C["red"], C["purple"]]

        bar_frame = tk.Frame(self._sim_results_frame, bg=C["surface"],
                             padx=16, pady=14)
        bar_frame.pack(fill="x")

        sorted_tally = sorted(tally.items(), key=lambda x: int(x[0].split()[0]))

        for i, (label, count) in enumerate(sorted_tally):
            row = tk.Frame(bar_frame, bg=C["surface"])
            row.pack(fill="x", pady=4)

            tk.Label(row, text=label, font=("Courier", 10),
                     fg=C["dim"], bg=C["surface"], width=14,
                     anchor="w").pack(side="left")

            bar_bg = tk.Frame(row, bg=C["surface2"], height=22)
            bar_bg.pack(side="left", fill="x", expand=True, padx=8)
            bar_bg.update_idletasks()

            fill_w = max(4, int(300 * count / max_ct))
            color  = colors[i % len(colors)]
            fill   = tk.Frame(bar_bg, bg=color, height=22, width=fill_w)
            fill.place(x=0, y=0)
            if count > 5:
                tk.Label(fill, text=f" {count:,}", font=("Courier", 9, "bold"),
                         fg="#000", bg=color).place(x=4, y=2)

            pct = count / runs * 100
            tk.Label(row, text=f"{pct:5.1f}%", font=("Courier", 10),
                     fg=C["dim"], bg=C["surface"], width=7).pack(side="right")

        separator(bar_frame, C["border"]).pack(fill="x", pady=(10, 6))
        tk.Label(bar_frame,
                 text=f"Average matches per draw:  {data['avg']}   "
                      f"·   Max matches in run:  {data['max']}",
                 font=("Courier", 10), fg=C["gold"], bg=C["surface"]).pack()


# ─────────────────────────────────────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = LuckyDrawApp()
    app.mainloop()