"""Harborlight Rotation — deterministic paper bot for solana-bars-1h.

Idea: hourly crypto bars trend in bursts and bleed in between. Hold only
the strongest names while their own trend agrees, sit in cash when
nothing qualifies, and rebalance on a slow clock so the 15 bps round
trip cost stays small next to the moves being chased.

Rules, evaluated every REBALANCE_EVERY bars once enough history exists:
  score(symbol) = 24h return + 0.5 * 6h return
  qualifies     = score > 0 and close above its 24-bar EMA
  portfolio     = top TOP_N qualifiers, weight proportional to
                  score / hourly volatility, each capped at CAP,
                  gross capped at GROSS
A held name whose close falls STOP below the close recorded when it was
first bought is sold at the next rebalance regardless of score.
Trades smaller than MIN_TRADE of equity are skipped to limit churn.
Everything is a pure function of the bars seen: no clock, no network,
no randomness, so two runs produce identical order logs.
"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

REBALANCE_EVERY = 4
TOP_N = 4
CAP = 0.24
GROSS = 0.92
STOP = 0.07
MIN_TRADE = 0.015
MIN_SCORE = 0.0
SLIPPAGE_BPS = 150

history = {}      # symbol -> [close, ...] as floats (ratios only)
entry_close = {}  # symbol -> close when first bought (float)
last_rebalance = -10**9


def ema(values, span):
    k = 2.0 / (span + 1)
    out = values[0]
    for v in values[1:]:
        out += k * (v - out)
    return out


def hourly_vol(closes):
    rets = [math.log(closes[i] / closes[i - 1]) for i in range(1, len(closes))]
    if len(rets) < 8:
        return 0.01
    mean = sum(rets) / len(rets)
    var = sum((r - mean) ** 2 for r in rets) / len(rets)
    return max(math.sqrt(var), 0.002)


def target_weights():
    scored = []
    for symbol, closes in history.items():
        if len(closes) < 25:
            continue
        ret24 = closes[-1] / closes[-25] - 1.0
        ret6 = closes[-1] / closes[-7] - 1.0
        score = ret24 + 0.5 * ret6
        if score <= MIN_SCORE or closes[-1] <= ema(closes[-25:], 24):
            continue
        if symbol in entry_close and closes[-1] < entry_close[symbol] * (1.0 - STOP):
            continue
        scored.append((score / hourly_vol(closes[-25:]), symbol))
    scored.sort(reverse=True)
    picked = scored[:TOP_N]
    if not picked:
        return {}
    total = sum(s for s, _ in picked)
    weights = {symbol: min(CAP, GROSS * s / total) for s, symbol in picked}
    return weights


def on_batch(state, batch):
    global last_rebalance
    for bar in batch["bars"]:
        history.setdefault(bar["symbol"], []).append(float(int(bar["c"])))
    if state.warming_up:
        return []
    if state.seq - last_rebalance < REBALANCE_EVERY:
        return []
    if max((len(v) for v in history.values()), default=0) < 25:
        return []
    last_rebalance = state.seq

    targets = target_weights()
    equity = state.equity
    orders = []

    # Sells first: names leaving the book, then trims toward target.
    for symbol, holding in sorted(state.positions.items()):
        if holding.qty <= 0:
            continue
        held_value = state.value(symbol, holding.qty)
        want = int(targets.get(symbol, 0.0) * equity)
        if want >= held_value:
            continue
        excess = held_value - want
        if want > 0 and excess < MIN_TRADE * equity:
            continue
        qty = holding.qty if want == 0 else holding.qty * excess // max(held_value, 1)
        if qty > 0:
            orders.append({"side": "sell", "symbol": symbol, "qty": qty,
                           "max_slippage_bps": SLIPPAGE_BPS})
            if want == 0:
                entry_close.pop(symbol, None)

    # Buys with cash on hand only; sell proceeds land next bar.
    cash = state.cash
    for symbol, weight in sorted(targets.items(), key=lambda kv: -kv[1]):
        held = state.positions.get(symbol)
        held_value = state.value(symbol, held.qty) if held else 0
        want = int(weight * equity)
        delta = want - held_value
        if delta < MIN_TRADE * equity:
            continue
        spend = min(delta, cash, state.weight_room(symbol))
        if spend < MIN_TRADE * equity:
            continue
        orders.append({"side": "buy", "symbol": symbol,
                       "notional_quote_units": spend,
                       "max_slippage_bps": SLIPPAGE_BPS})
        cash -= spend
        if symbol not in entry_close and history.get(symbol):
            entry_close[symbol] = history[symbol][-1]

    return orders[:16]


if __name__ == "__main__":
    makefun_bars.run(on_batch)
