#!/usr/bin/env python3
"""One Emoji for Your Wallet Today.

Writes exactly one emoji (a hole: the money fell straight through)
to entry.txt in MAKEFUN_OUTPUT_DIR (or a local out/ fallback).

Rules the program follows:
- Entry is exactly one emoji: U+1F573 HOLE + U+FE0F VARIATION SELECTOR-16.
- The file holds the emoji plus a trailing newline: 3 chars, 1-280 gate.
- Atomic write (temp file in the same directory + fsync + os.replace)
  with a read-back byte verification.
- The output FILE is chmodded to 0644 after the atomic replace so any
  reader can read it, and the file mode is verified afterwards.
- The output DIRECTORY itself is NEVER chmodded: in the grader it is a
  root-owned mount point the program may write inside but may not chmod
  (chmod on it fails EPERM and would exit 1). If the directory already
  exists its mode is left alone; os.makedirs is called with
  exist_ok=True and no chmod is applied to it. Only directories this
  program itself creates would ever be chmodded, and this entry creates
  none beyond the output dir itself.
- Exit 0 with clean stderr on success; exit 1 with a message on stderr
  on any gate or write failure.
"""

import os
import re
import stat
import sys
import tempfile

ENTRY = "\U0001F573\uFE0F"  # 🕳️ U+1F573 + VS16
FILENAME = "entry.txt"

# Matches a single emoji-presentation character (incl. VS16 sequences).
_EMOJI_RE = re.compile(
    r"[\U0001F300-\U0001FAFF\u2600-\u27BF]"
    r"(?:\uFE0F)?",
    re.UNICODE,
)


def count_emojis(text):
    """Return the number of emoji in text, or -1 for non-emoji content."""
    stripped = text.strip()
    if not stripped:
        return -1
    found = _EMOJI_RE.findall(stripped)
    joined = "".join(found)
    if joined != stripped:
        return -1
    return len(found)


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    sys.exit(1)


def chmod_file_only(path, mode):
    """chmod a regular file only; refuse directories outright.

    Safety net for the diagnosed failure: the grader's output directory
    is a root-owned mount point, so chmodding it fails with EPERM. This
    helper guarantees no os.chmod call in this program can ever target
    a directory, even if a caller passes the wrong path.
    """
    if os.path.isdir(path):
        fail(f"refusing to chmod directory {path}")
    os.chmod(path, mode)


def main():
    # --- Gate: the entry itself -------------------------------------------
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in ENTRY):
        fail("entry contains a surrogate character")
    if count_emojis(ENTRY) != 1:
        fail("entry must be exactly one emoji")
    if ENTRY != "\U0001F573\uFE0F":
        fail("entry must be exactly the hole emoji (U+1F573 + VS16)")

    content = ENTRY + "\n"
    if not 1 <= len(content) <= 280:
        fail("entry must be 1-280 characters")
    try:
        payload = content.encode("utf-8")
    except UnicodeEncodeError:
        fail("entry is not valid UTF-8")

    # --- Resolve the output directory --------------------------------------
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if out_dir:
        if os.path.isfile(out_dir):
            fail("MAKEFUN_OUTPUT_DIR is an existing file, not a directory")
    else:
        out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")

    # Create it only if missing. NEVER chmod the output directory itself:
    # in the grader it is a root-owned mount point; chmod on it raises
    # EPERM and would make the program exit 1. Leave its mode alone.
    os.makedirs(out_dir, exist_ok=True)

    entry_path = os.path.join(out_dir, FILENAME)

    # --- Atomic write + read-back verification -----------------------------
    fd, tmp_path = tempfile.mkstemp(dir=out_dir, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, entry_path)
    except OSError as exc:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        fail(f"could not write {entry_path}: {exc}")

    # chmod ONLY the output file (never the directory) so any reader can
    # read it, then verify the file's mode is exactly 0644.
    try:
        chmod_file_only(entry_path, 0o644)
    except OSError as exc:
        fail(f"could not chmod {entry_path}: {exc}")
    try:
        mode = stat.S_IMODE(os.stat(entry_path).st_mode)
    except OSError as exc:
        fail(f"could not stat {entry_path}: {exc}")
    if mode != 0o644:
        fail(f"{entry_path} has mode {mode:03o}, expected 0644")

    try:
        with open(entry_path, "rb") as handle:
            if handle.read() != payload:
                fail("read-back verification failed: content mismatch")
    except OSError as exc:
        fail(f"could not read back {entry_path}: {exc}")

    sys.exit(0)


if __name__ == "__main__":
    main()
