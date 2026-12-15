"""Order Books trainer: unofficial practice for arbitrage-style assessment puzzles.

Run:  python orderbooks_trainer.py      (standard library only)
Click a card to add one trade (click past the limit to reset, right-click to remove).
Enter = submit / next board, S = skip, C = clear.
"""
import itertools
import json
import random
import time
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import simpledialog

SCORES = Path(__file__).with_name("orderbooks_scores.json")
ITEMS = ["Oil", "Copper", "Silver", "Gold", "Wheat"]
# name: (boards, total seconds, seconds per board, levels, show live position)
MODES = {
    "Training": (10, 1200, 120, (1, 2, 3), True),
    "Sprint": (6, 180, 45, (1, 2, 3), False),
    "Full mock": (20, 900, 60, (1, 2, 3), False),
    "Hard only": (12, 480, 45, (3,), False),
}
BG, CARD, FG, BUY, SELL, GOLD = "#10151c", "#1d2632", "#e8edf3", "#35c48b", "#ff6b6b", "#ffd166"


def label(bundle):
    return " + ".join(f"{q} {i}" for i, q in sorted(bundle.items()))


def make_card(side, bundle, price, limit=1):
    return {"side": side, "items": bundle, "price": price, "limit": limit}


def evaluate(cards, picks):
    """Return (cash profit, net position per item)."""
    cash, pos = 0, {}
    for card, n in zip(cards, picks):
        sign = 1 if card["side"] == "BUY" else -1
        cash -= sign * n * card["price"]
        for item, q in card["items"].items():
            pos[item] = pos.get(item, 0) + sign * n * q
    return cash, pos


def solve(cards):
    """Brute force the most profitable set of trades with every sale covered."""
    best, best_picks = 0, [0] * len(cards)
    for picks in itertools.product(*(range(c["limit"] + 1) for c in cards)):
        cash, pos = evaluate(cards, picks)
        if cash > best and min(pos.values()) >= 0:
            best, best_picks = cash, list(picks)
    return best, best_picks


def plant(level, fair, names):
    """Cards containing a deliberate mispricing."""
    edge = random.randint(1, 3)
    value = lambda b: sum(fair[i] * q for i, q in b.items())
    if level == 1:
        a = names[0]
        return [make_card("BUY", {a: 1}, fair[a]), make_card("SELL", {a: 1}, fair[a] + edge)]
    if level == 2:
        parts = names[:random.choice([2, 3])]
        whole = {i: 1 for i in parts}
        if random.random() < 0.5:  # build the bundle
            return [make_card("BUY", {i: 1}, fair[i]) for i in parts] + [
                make_card("SELL", whole, value(whole) + edge)]
        return [make_card("BUY", whole, value(whole) - edge)] + [  # break it up
            make_card("SELL", {i: 1}, fair[i]) for i in parts]
    a, b, c = names[:3]
    qa = random.choice([2, 3])
    shape = random.choice(["ratio", "chain", "cross"])
    if shape == "ratio":  # buy singles in quantity, sell a weighted bundle
        whole = {a: qa, b: 1}
        return [make_card("BUY", {a: 1}, fair[a], qa), make_card("BUY", {b: 1}, fair[b]),
                make_card("SELL", whole, value(whole) + edge)]
    if shape == "chain":  # buy a pair plus a third, sell the trio
        pair, trio = {a: 1, b: 1}, {a: 1, b: 1, c: 1}
        return [make_card("BUY", pair, value(pair)), make_card("BUY", {c: 1}, fair[c]),
                make_card("SELL", trio, value(trio) + edge)]
    ab, bc, ac = {a: 1, b: 1}, {b: 1, c: 1}, {a: 1, c: 1}  # three overlapping pairs
    double = {a: 2, b: 2, c: 2}
    return [make_card("BUY", p, value(p)) for p in (ab, bc, ac)] + [
        make_card("SELL", double, value(double) + edge)]


def make_board(level):
    while True:
        names = random.sample(ITEMS, 3)
        fair = {i: random.randint(4, 20) for i in names}
        cards = plant(level, fair, names)
        used = {(c["side"], label(c["items"])) for c in cards}
        target = {1: 6, 2: 7, 3: 8}[level]
        while len(cards) < target:  # decoys are priced so they cannot make money alone
            pool = names[:2] if level == 1 else names
            bundle = {i: random.choice([1, 1, 2]) if level == 3 else 1
                      for i in random.sample(pool, random.choice([1, 1, 2]))}
            side = random.choice(["BUY", "SELL"])
            if (side, label(bundle)) in used:
                continue
            used.add((side, label(bundle)))
            fv = sum(fair[i] * q for i, q in bundle.items())
            spread = random.randint(1, 3)
            price = fv + spread if side == "BUY" else fv - spread
            cards.append(make_card(side, bundle, price, random.choice([1, 1, 2])))
        best, picks = solve(cards)
        if best > 0:
            order = random.sample(range(len(cards)), len(cards))
            return [cards[k] for k in order], best, [picks[k] for k in order]


def load_scores():
    try:
        return json.loads(SCORES.read_text())
    except (OSError, ValueError):
        return {}


class Game:
    def __init__(self, root):
        self.root = root
        root.title("Order Books Trainer")
        root.geometry("900x640")
        root.configure(bg=BG)
        self.state = "menu"
        root.bind("<Return>", lambda e: self.enter())
        root.bind("s", lambda e: self.submit(skip=True))
        root.bind("c", lambda e: self.clear())
        self.menu()
        self.tick()

    def text(self, parent, value, size=13, colour=FG, **pack):
        w = tk.Label(parent, text=value, font=("Helvetica", size), fg=colour,
                     bg=parent["bg"], justify="left", wraplength=840)
        w.pack(**(pack or {"pady": 4}))
        return w

    def button(self, parent, value, command, **pack):
        w = tk.Button(parent, text=value, command=command, font=("Helvetica", 13), padx=12, pady=4)
        w.pack(**(pack or {"pady": 5}))
        return w

    def reset(self):
        for w in self.root.winfo_children():
            w.destroy()

    def menu(self):
        self.state = "menu"
        self.reset()
        self.text(self.root, "ORDER BOOKS TRAINER", 26, GOLD, pady=18)
        self.text(self.root, "BUY = you pay the price and receive the items. SELL = you deliver the items "
                  "and get paid.\nSell no more of any item than you buy, and finish with cash profit. "
                  "Maximise it, fast.")
        scores = load_scores()
        for name, (n, total, each, _, _) in MODES.items():
            self.button(self.root, f"{name}: {n} boards, {total // 60} min ({each}s max each)",
                        lambda m=name: self.start(m))
        for name in MODES:
            top = scores.get(name, [])[:3]
            line = "   ".join(f"{s['name']} {s['score']} ({s['date']})" for s in top) or "no scores yet"
            self.text(self.root, f"{name}:  {line}", 11, GOLD, pady=1)

    def start(self, mode):
        self.mode = mode
        self.boards, total, self.per_board, self.levels, self.live = MODES[mode]
        self.time_left = total
        self.number = self.score = self.correct = self.optimal = 0
        self.next_board()

    def next_board(self):
        if self.number >= self.boards or self.time_left <= 0:
            return self.finish()
        level = self.levels[self.number * len(self.levels) // self.boards]
        self.number += 1
        self.cards, self.best, self.solution = make_board(level)
        self.picks = [0] * len(self.cards)
        self.reset()
        self.header = self.text(self.root, "", 15, GOLD, pady=8)
        grid = tk.Frame(self.root, bg=BG)
        grid.pack()
        self.tiles = []
        for k in range(len(self.cards)):
            tile = tk.Label(grid, width=24, height=5, font=("Helvetica", 13, "bold"), bg=CARD,
                            highlightthickness=3, wraplength=220, cursor="hand2")
            tile.grid(row=k // 3, column=k % 3, padx=6, pady=6)
            tile.bind("<Button-1>", lambda e, k=k: self.pick(k, 1))
            for right in ("<Button-2>", "<Button-3>"):
                tile.bind(right, lambda e, k=k: self.pick(k, -1))
            self.tiles.append(tile)
        self.status = self.text(self.root, "", 13)
        self.bar = tk.Frame(self.root, bg=BG)
        self.bar.pack()
        self.button(self.bar, "Submit (Enter)", self.submit, side="left", padx=5)
        self.button(self.bar, "Clear (C)", self.clear, side="left", padx=5)
        self.button(self.bar, "Skip (S)", lambda: self.submit(skip=True), side="left", padx=5)
        self.state = "play"
        self.started = self.last = time.monotonic()
        self.draw()

    def draw(self):
        for card, n, tile in zip(self.cards, self.picks, self.tiles):
            colour = BUY if card["side"] == "BUY" else SELL
            tile.config(text=f"{card['side']} @ {card['price']}\n{label(card['items'])}\n"
                             f"selected {n} / {card['limit']}",
                        fg=colour, highlightbackground=GOLD if n else CARD,
                        bg="#3a4558" if n else CARD)
        if self.live:
            cash, pos = evaluate(self.cards, self.picks)
            held = ", ".join(f"{i} {q:+d}" for i, q in pos.items() if q) or "flat"
            self.status.config(text=f"Cash {cash:+d}    Position: {held}")

    def pick(self, k, step):
        if self.state == "play":
            self.picks[k] = (self.picks[k] + step) % (self.cards[k]["limit"] + 1)
            self.draw()

    def clear(self):
        if self.state == "play":
            self.picks = [0] * len(self.cards)
            self.draw()

    def tick(self):
        if self.state == "play":
            now = time.monotonic()
            self.time_left -= now - self.last
            self.last = now
            left = self.per_board - (now - self.started)
            m, s = divmod(max(0, int(self.time_left)), 60)
            self.header.config(text=f"{self.mode}   Board {self.number}/{self.boards}   "
                                    f"Board {max(0, int(left))}s   Total {m}:{s:02d}   Score {self.score}",
                               fg=SELL if left < 10 else GOLD)
            if left <= 0 or self.time_left <= 0:
                self.submit(timeout=True)
        self.root.after(100, self.tick)

    def submit(self, skip=False, timeout=False):
        if self.state != "play":
            return
        used = time.monotonic() - self.started
        cash, pos = evaluate(self.cards, self.picks)
        covered = all(q >= 0 for q in pos.values())
        points = 0
        if skip:
            verdict = "Skipped."
        elif not any(self.picks):
            verdict = "Time up, nothing selected." if timeout else "Nothing selected."
        elif not covered:
            points, verdict = -50, "Uncovered sale: you sold something you did not buy."
        elif cash <= 0:
            points, verdict = -50, f"No profit ({cash:+d})."
        else:
            speed = max(0, 1 - used / self.per_board)
            points = round(cash / self.best * (100 + 50 * speed))
            self.correct += 1
            self.optimal += cash == self.best
            verdict = f"Profit {cash} of a possible {self.best}."
        self.score += points
        self.state = "review"
        self.bar.destroy()
        best_trades = "\n".join(
            f"{c['side']} {n} x [{label(c['items'])}] @ {c['price']}"
            for c, n in zip(self.cards, self.solution) if n)
        self.header.config(text=f"{verdict}   {points:+d} points   ({used:.1f}s)", fg=GOLD)
        self.status.config(text=f"Best trade set (+{self.best}):\n{best_trades}")
        self.button(self.root, "Next (Enter)", self.next_board)

    def enter(self):
        if self.state == "play":
            self.submit()
        elif self.state == "review":
            self.next_board()

    def finish(self):
        self.state = "done"
        self.reset()
        scores = load_scores()
        table = scores.get(self.mode, [])
        if self.score > 0 and (len(table) < 10 or self.score > table[-1]["score"]):
            name = simpledialog.askstring("High score!", "Your name:", parent=self.root) or "Player"
            table.append({"name": name[:12], "score": self.score, "date": date.today().isoformat()})
            scores[self.mode] = sorted(table, key=lambda s: -s["score"])[:10]
            try:
                SCORES.write_text(json.dumps(scores, indent=2))
            except OSError:
                self.text(self.root, "Could not save the high score.", colour=SELL)
        self.text(self.root, f"Final score: {self.score}", 28, GOLD, pady=25)
        self.text(self.root, f"Boards seen {self.number}/{self.boards}\nProfitable {self.correct}\n"
                             f"Optimal {self.optimal}", 16)
        for rank, s in enumerate(scores.get(self.mode, []), 1):
            self.text(self.root, f"{rank}. {s['name']}  {s['score']}  {s['date']}", 12, pady=1)
        self.button(self.root, "Main menu", self.menu, pady=15)


if __name__ == "__main__":
    window = tk.Tk()
    Game(window)
    window.mainloop()
