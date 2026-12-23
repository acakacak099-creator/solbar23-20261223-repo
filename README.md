# Harborlight Rotation

[![make.fun · u-bryanphan-solana-1h-bar-paper-fa2d5333](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-fa2d5333.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-fa2d5333?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-fa2d5333)
[![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-fa2d5333/acakacak099-creator/solbar23-20261223-repo/rank.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-fa2d5333/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-fa2d5333)
[![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-fa2d5333/acakacak099-creator/solbar23-20261223-repo/reward.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-fa2d5333?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-fa2d5333)

Deterministic paper-trading bot for make.fun's `solana-bars-1h` template
(hourly bars, long only, ranked by net PnL). Every 4 bars it scores each
symbol by 24h return plus half the 6h return, keeps only names above
their 24-bar EMA with a positive score, and holds the top 4 weighted by
score over hourly volatility (24% cap per name, 92% gross cap). A name
down 7% from its entry close is dropped. When nothing qualifies the bot
sits in cash. No clock, network, or randomness: two runs on the same
bars produce identical orders.

Dev window (kit grade-local, process driver): net PnL -218.55 USDC on
10,000 USDC over a falling window, 44 trades, max drawdown 3.4%,
guardrails met. `vendor/makefun_bars.py` is the kit's Python SDK shim,
copied unmodified as its documentation instructs.
