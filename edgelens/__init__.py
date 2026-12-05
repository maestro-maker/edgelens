"""EdgeLens: read-only cross-venue prediction-market edge scanner (Kalshi / Polymarket via Jupiter Predict / Jupiter Forecast on Solana)
with backtested calibration. Paper/read-only: no keys, no wallets, no signing, no orders."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
# Recorded public order books (Nov 20 - Dec 4, 2026), snapshotted into data/recorded/ from the pre-existing paper recorder.
BOOKS = os.environ.get("EDGELENS_BOOKS", os.path.join(DATA, "recorded", "books"))
SETTLEMENTS = os.environ.get("EDGELENS_SETTLEMENTS", os.path.join(DATA, "recorded", "kalshi_settlements.csv"))
