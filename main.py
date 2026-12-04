#!/usr/bin/env python3
"""One Emoji for Your Wallet Today — exactly one emoji showing what
the wallet looks like today.

The wallet has a hole in it: every coin that lands in it falls straight
through. No balance to moon with, nothing left to bleed — just the hole
where the money used to be. One glyph, instantly understood by anyone
who has ever watched a payday vanish before it arrived.

Writes the single emoji to entry.txt in the directory named by the
MAKEFUN_OUTPUT_DIR environment variable when set (the grader runs
`python3 -P -s /bot/main.py` with cwd `/` and MAKEFUN_OUTPUT_DIR=/output),
falling back to a local `out/` directory next to this script only when
the variable is unset.
"""

import os
import sys
import unicodedata
from pathlib import Path

# The entry: HOLE — U+1F573 U+FE0F. A hole in the wallet; the money
# fell straight through. Exactly one emoji, nothing else.
ENTRY = "\U0001F573\uFE0F"

MIN_CHARS = 1
MAX_CHARS = 280


def validate_entry(text: str) -> None:
    """Enforce the competition gate: UTF-8 text of 1-280 chars, not
    only whitespace, and exactly one emoji (one grapheme cluster,
    no letters, digits, punctuation or second emoji)."""
    if not (MIN_CHARS <= len(text) <= MAX_CHARS):
        raise ValueError(f"entry is {len(text)} chars, gate is 1-280")
    if not text.strip():
        raise ValueError("entry is only whitespace")
    # Exactly one grapheme cluster: one base emoji plus its variation
    # selector, nothing else. No letters, digits or punctuation allowed.
    if len(text) not in (1, 2):
        raise ValueError(f"entry must be a single emoji, got {len(text)} chars")
    for ch in text:
        cat = unicodedata.category(ch)
        if cat.startswith("L") or cat.startswith("N") or cat in ("Po", "Ps", "Pe"):
            raise ValueError(f"entry contains a non-emoji character {ch!r}")
    if unicodedata.category(text[0]) not in ("So", "Sk", "Sm", "Sc"):
        raise ValueError(f"first character {text[0]!r} is not an emoji symbol")


def write_entry() -> Path:
    """Write the emoji to entry.txt atomically and read it back."""
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if out_dir:
        target_dir = Path(out_dir)
    else:
        target_dir = Path(__file__).resolve().parent / "out"
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "entry.txt"
    validate_entry(ENTRY)
    tmp = target.with_suffix(".tmp")
    tmp.write_text(ENTRY + "\n", encoding="utf-8")
    os.replace(tmp, target)
    # Read-back check: what landed on disk must be the entry, byte for byte.
    back = target.read_text(encoding="utf-8")
    if back != ENTRY + "\n":
        raise ValueError(f"read-back mismatch: {back!r}")
    return target


def main() -> int:
    target = write_entry()
    print(f"Wrote {ENTRY!r} ({len(ENTRY)} chars) to {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
