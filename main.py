#!/usr/bin/env python3
"""One Emoji for Your Wallet Today.

Writes exactly one emoji -- a hole -- to ``entry.txt``.

The hole is the whole joke: the money fell straight through it.

Output contract (the competition gate):
  * one file, ``entry.txt``, UTF-8, 1-280 characters;
  * exactly one emoji and nothing else (apart from a trailing newline);
  * written to the directory named by ``MAKEFUN_OUTPUT_DIR`` when set,
    otherwise to a local ``out/`` next to this script -- never a
    cwd-relative path, so the program behaves the same from any cwd.

The write is atomic (temp file + rename in the same directory, fsync
before the rename) and verified with a read-back check: the bytes on
disk must equal the bytes we intended to write, and the decoded text
must pass the same gate validation again.
"""

from __future__ import annotations

import os
import re
import sys
import tempfile
import unicodedata
from pathlib import Path

# The entry: HOLE (U+1F573) + VARIATION SELECTOR-16 (U+FE0F),
# which renders it as an emoji rather than a text glyph.
EMOJI = "\U0001F573\uFE0F"

OUTPUT_FILENAME = "entry.txt"
MIN_CHARS = 1
MAX_CHARS = 280

# Matches a single emoji presentation sequence: a base code point in one
# of the emoji ranges, optionally followed by VS16, optionally followed
# by a ZWJ-joined continuation. Kept deliberately narrow: this entry is
# one fixed emoji, so anything outside this shape is a defect, not art.
_EMOJI_RE = re.compile(
    r"^"
    r"[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]"
    r"\uFE0F?"
    r"(?:\u200D[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]\uFE0F?)*"
    r"$"
)


def resolve_output_dir() -> Path:
    """Return the directory ``entry.txt`` must be written to.

    ``MAKEFUN_OUTPUT_DIR`` wins when it is set to a non-empty value.
    Otherwise fall back to ``out/`` next to this script (resolved via
    ``__file__``, never via the current working directory).
    """
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "").strip()
    if env_dir:
        path = Path(env_dir).expanduser()
        if path.exists() and not path.is_dir():
            raise ValueError(
                f"MAKEFUN_OUTPUT_DIR={env_dir!r} exists and is not a directory"
            )
        return path
    return Path(__file__).resolve().parent / "out"


def build_entry() -> str:
    """Return the exact entry text: the emoji plus a trailing newline."""
    return EMOJI + "\n"


def count_emojis(text: str) -> int:
    """Count emoji grapheme clusters in *text* (ignoring whitespace).

    A cluster is one match of the emoji-presentation pattern above.
    Anything that is not whitespace and not part of such a cluster makes
    the text invalid, so this returns -1 for such input instead of a
    misleading count.
    """
    stripped = text.strip()
    if not stripped:
        return 0
    if _EMOJI_RE.match(stripped):
        return 1
    return -1


def validate_entry(text: str) -> None:
    """Enforce the competition gate; raise ValueError on any violation.

    Checks, in order:
      1. character-count gate: 1-280 characters (newlines included);
      2. not only whitespace;
      3. exactly one emoji and nothing else;
      4. the emoji is the intended one (a hole, not a lookalike);
      5. every character is a valid Unicode scalar (no surrogates) so
         the UTF-8 encode below cannot fail halfway through a write.
    """
    if not MIN_CHARS <= len(text) <= MAX_CHARS:
        raise ValueError(
            f"entry is {len(text)} chars, outside the {MIN_CHARS}-{MAX_CHARS} gate"
        )
    if not text.strip():
        raise ValueError("entry is only whitespace")
    emoji_count = count_emojis(text)
    if emoji_count != 1:
        raise ValueError(
            f"entry must contain exactly one emoji, found {emoji_count}"
        )
    if text.strip() != EMOJI:
        raise ValueError(
            f"entry emoji {text.strip()!r} is not the intended hole {EMOJI!r}"
        )
    for char in text:
        if unicodedata.category(char) == "Cs":
            raise ValueError(f"entry contains a surrogate character: {char!r}")


def write_entry_atomically(output_dir: Path, text: str) -> Path:
    """Write *text* to ``output_dir/entry.txt`` atomically, then verify.

    A temp file is created in the destination directory, flushed and
    fsynced, then renamed over the target with ``os.replace`` (atomic
    on the same filesystem). The file is then read back and the bytes
    must match exactly; a mismatch raises instead of silently passing.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / OUTPUT_FILENAME
    payload = text.encode("utf-8")

    fd, tmp_name = tempfile.mkstemp(
        dir=output_dir, prefix=f".{OUTPUT_FILENAME}.", suffix=".tmp"
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise

    # Read-back check: bytes on disk must be exactly what we wrote,
    # and the decoded text must pass the gate a second time.
    read_back = target.read_bytes()
    if read_back != payload:
        raise ValueError(
            f"read-back mismatch: wrote {len(payload)} bytes, "
            f"read {len(read_back)} bytes"
        )
    validate_entry(read_back.decode("utf-8"))
    return target


def main() -> int:
    entry = build_entry()
    validate_entry(entry)  # fail before touching the disk if invalid
    output_dir = resolve_output_dir()
    target = write_entry_atomically(output_dir, entry)
    print(
        f"wrote {target} "
        f"({len(entry)} chars, {len(entry.encode('utf-8'))} bytes, "
        f"1 emoji: {EMOJI})"
    )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as exc:
        # Fail loudly and cleanly: a bad gate or a failed write must
        # never look like a success to the grader.
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
