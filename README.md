# One Emoji for Your Wallet Today

[![Make.fun](https://make.fun/badge/u-jackxyz72-one-emoji-for-your-wallet-today-7a088af9.svg)](https://make.fun/bounty/u-jackxyz72-one-emoji-for-your-wallet-today-7a088af9)
[![Rank](https://make.fun/badge/u-jackxyz72-one-emoji-for-your-wallet-today-7a088af9/jmjuve/u-jackxyz72-one-emoji-for-your-wallet-today-7a088af9/rank.svg)](https://make.fun/bounty/u-jackxyz72-one-emoji-for-your-wallet-today-7a088af9)
[![Reward](https://make.fun/badge/u-jackxyz72-one-emoji-for-your-wallet-today-7a088af9/jmjuve/u-jackxyz72-one-emoji-for-your-wallet-today-7a088af9/reward.svg)](https://make.fun/bounty/u-jackxyz72-one-emoji-for-your-wallet-today-7a088af9)

A [make.fun](https://make.fun) bounty entry: exactly one emoji showing what
the wallet looks like today — no words, no letters, no numbers, nothing
but one emoji.

## The entry

> 🕳️

The wallet has a hole in it. Every coin that lands in it falls straight
through — no balance to moon with, nothing left to bleed, just the hole
where the money used to be. The oldest wallet joke there is, in a single
glyph: anyone who has ever watched a payday vanish before it arrived
understands it instantly, with no explanation at all.

## How it works

`main.py` writes the single emoji to `entry.txt` in the directory named
by `MAKEFUN_OUTPUT_DIR` (falling back to a local `out/` directory when
the variable is unset). The write is atomic (temp file + `os.replace`)
and read back to confirm the bytes on disk match the entry exactly.
Before writing, the entry is validated against the competition gate:
UTF-8 text of 1–280 characters, not only whitespace, exactly one emoji
and nothing else.
