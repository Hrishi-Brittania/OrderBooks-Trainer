# Order Books Trainer

![Menu](Screenshot%202026-12-15%20102235.png)

![Training Mode Board](Screenshot%202026-12-15%20102247.png)

An unofficial practice tool for arbitrage-style order book assessments. Each board shows a set of BUY and SELL cards. Pick the trades that lock in the maximum cash profit, with every sale covered by something you bought, before the timer runs out.

## Features

- **Procedurally generated boards** across three difficulty levels, from simple spreads to bundle building and breaking, weighted ratios, and overlapping pair arbitrage
- **Exact brute-force solver**, so every board has a guaranteed optimal answer and you see the best trade set after each submission
- **Four modes**: Training (live cash and position readout), Sprint, Full mock, and Hard only
- **Speed-weighted scoring** that penalises uncovered sales and unprofitable picks
- **Local high score tables** per mode, saved to JSON
- **Standard library only**, with no installs needed

## Quick start

```bash
python orderbooks_trainer.py
```

Left-click a card to add a trade, right-click to remove one. **Enter** submits or advances, **S** skips, and **C** clears.

## License

MIT. See [LICENSE](LICENSE).

*Not affiliated with or endorsed by any firm. Boards are original puzzles inspired by the general format of assessments.*

