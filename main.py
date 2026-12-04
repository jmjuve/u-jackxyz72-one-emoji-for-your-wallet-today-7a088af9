#!/usr/bin/env python3
"""One Emoji for Your Wallet Today.

Writes exactly one emoji — a hole (U+1F573 HOLE + U+FE0F VS16) — to
entry.txt in the output directory, for the make.fun one-liner competition
"One Emoji for Your Wallet Today".

Gate: /output/entry.txt, UTF-8, 1-280 chars, not only whitespace,
exactly one emoji, nothing else.
"""

import os
import re
import sys
import tempfile

ENTRY = "\U0001F573\uFE0F"  # 🕳️  hole, emoji presentation

# Matches a single grapheme-ish emoji unit: an emoji base code point
# (with optional VS16 / ZWJ sequences). Anything else is rejected.
_EMOJI_UNIT = re.compile(
    r"^(?:"
    r"[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U00002B00-\U00002BFF]"
    r"(?:\uFE0F)?"
    r"(?:\u200D[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U00002B00-\U00002BFF](?:\uFE0F)?)*"
    r")$"
)


def count_emojis(text):
    """Return the number of emojis in text, or -1 for non-emoji content."""
    stripped = text.strip()
    if not stripped:
        return -1
    if _EMOJI_UNIT.match(stripped):
        return 1
    return -1


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    return 1


def main():
    # Fail fast on surrogate characters in the entry itself.
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in ENTRY):
        return fail("entry contains a surrogate character")

    # The entry must be exactly the intended hole emoji.
    if ENTRY != "\U0001F573\uFE0F":
        return fail("entry is not the intended hole emoji")

    if count_emojis(ENTRY) != 1:
        return fail("entry is not exactly one emoji")

    content = ENTRY + "\n"
    if not 1 <= len(content) <= 280:
        return fail(f"entry length {len(content)} outside 1-280 chars")

    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "out"
    )
    if os.path.isfile(output_dir):
        return fail(f"output dir {output_dir!r} is an existing file")

    try:
        os.makedirs(output_dir, mode=0o755, exist_ok=True)
        os.chmod(output_dir, 0o755)
    except OSError as exc:
        return fail(f"cannot create output dir {output_dir!r}: {exc}")

    entry_path = os.path.join(output_dir, "entry.txt")

    try:
        fd, tmp_path = tempfile.mkstemp(dir=output_dir, prefix=".entry-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(content)
                fh.flush()
                os.fsync(fh.fileno())
        except BaseException:
            os.unlink(tmp_path)
            raise
        os.replace(tmp_path, entry_path)
        # The grader reads /output as a different user: mkstemp creates the
        # temp file mode 0600, which os.replace preserves, so the entry would
        # be unreadable. Make it world-readable after the atomic replace.
        os.chmod(entry_path, 0o644)
    except OSError as exc:
        return fail(f"cannot write {entry_path!r}: {exc}")

    # Read-back verification: bytes must match exactly what we wrote.
    try:
        with open(entry_path, "rb") as fh:
            data = fh.read()
    except OSError as exc:
        return fail(f"cannot read back {entry_path!r}: {exc}")
    if data != content.encode("utf-8"):
        return fail("read-back verification failed: entry.txt content mismatch")

    # Verify the mode the grader will see: world-readable, not 0600.
    mode = os.stat(entry_path).st_mode & 0o777
    if mode != 0o644:
        return fail(f"entry.txt mode is {mode:03o}, expected 644")

    return 0


if __name__ == "__main__":
    sys.exit(main())
