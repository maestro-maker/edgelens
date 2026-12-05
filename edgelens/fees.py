"""Taker fee models (per contract, $1 payout). Sources: Kalshi public fee schedule; Polymarket fee docs (rate*p*(1-p)),
crypto rates changed 2026-11-21 00:00 UTC (BTC 5m/15m 0.07->0.05, other crypto 0.07->0.01). See README 'Assumptions'."""
import math
PM_RATE_CHANGE_TS = 1795219140  # 2026-11-20 23:59 UTC
def kalshi_fee_pc(px, qty=100.0, coeff=0.07):
    raw = coeff * qty * px * (1 - px)
    return (math.ceil(raw * 100 - 1e-9) / 100) / qty if raw > 0 else 0.0
def pm_fee_pc(px, asset, ts):
    if ts < PM_RATE_CHANGE_TS: rate = 0.07
    else: rate = 0.05 if asset == "BTC" else 0.01
    return rate * px * (1 - px)
