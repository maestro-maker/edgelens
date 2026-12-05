"""Settlement-aware fair value for 15-minute crypto up/down markets.
Ported from bless's pre-hackathon paper bot (prediction-bot/pbot/model.py); unchanged math.
P(final 60s average >= strike) under lognormal diffusion, with the part of the averaging window already printed."""
import math
from decimal import Decimal, ROUND_HALF_UP
def ncdf(x): return 0.5 * (1 + math.erf(x / math.sqrt(2)))
def tick_of(decimals): return 10.0 ** (-decimals) if decimals is not None else 0.0
def round_settle(x, decimals):
    if decimals is None: return x
    return float(Decimal(repr(x)).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP))
def settles_up(avg, K, decimals): return round_settle(avg, decimals) >= round_settle(float(K), decimals)
def prob_up(S, K, tau, sigma, known_avg=None, n_known=0, proxy_err=0.0, decimals=None):
    if S is None or K is None or sigma is None or tau is None: return None
    Keff = float(K) - tick_of(decimals) / 2.0
    tau = max(tau, 0.0)
    if tau > 60:
        var_log = sigma ** 2 * ((tau - 60) + 20.0)
        mean = S; sd = S * math.sqrt(var_log)
    else:
        w_known = (60 - tau) / 60.0
        A = known_avg if (known_avg is not None and n_known > 0) else S
        mean = w_known * A + (1 - w_known) * S
        sd = (tau / 60.0) * S * sigma * math.sqrt(tau / 3.0)
    sd = math.sqrt(sd ** 2 + proxy_err ** 2)
    if sd <= 0: return 1.0 if settles_up(mean, K, decimals) else 0.0
    return ncdf((mean - Keff) / sd)
