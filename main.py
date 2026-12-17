#!/usr/bin/env python3
"""Write the JSON cleanup Node.js program to /output/entry.txt.

The entry text is the JavaScript source below: it reads a JSON array
from stdin, keeps the first record for each id (one pass, indexed by
a Map), sorts survivors by ascending numeric id with a direct
comparison that stays exact for large safe integers, and writes the
resulting JSON array to stdout with every field preserved.
"""

import os
import sys

PROGRAM = """// Read a JSON array from stdin, keep the first record for each id,
// sort survivors by ascending numeric id, and write JSON to stdout.
// Record objects are never rebuilt, so all fields stay as parsed.
const chunks = [];
process.stdin.setEncoding("utf8");
process.stdin.on("data", (chunk) => chunks.push(chunk));
process.stdin.on("end", () => {
  const records = JSON.parse(chunks.join(""));
  const firstById = new Map();
  for (const record of records) {
    // First record wins; later duplicates are ignored.
    if (!firstById.has(record.id)) firstById.set(record.id, record);
  }
  // Direct comparison stays exact for negative and large
  // safe-integer ids, where subtraction could lose precision.
  const sorted = [...firstById.values()].sort((a, b) =>
    a.id < b.id ? -1 : a.id > b.id ? 1 : 0
  );
  process.stdout.write(JSON.stringify(sorted));
});
"""

# The bounty gate caps the entry text at 1000 characters; fail loudly
# here rather than silently writing an over-length program.
MAX_PROGRAM_CHARS = 1000

# Fragments the embedded program must keep: stdin ingestion, the
# first-wins Map index, the exact (non-subtraction) id comparison,
# and JSON output. If a future edit drops one, refuse to write.
REQUIRED_FRAGMENTS = (
    "process.stdin.on(\"data\"",
    "process.stdin.on(\"end\"",
    "JSON.parse(chunks.join(\"\"))",
    "new Map()",
    "if (!firstById.has(record.id)) firstById.set(record.id, record);",
    "a.id < b.id ? -1 : a.id > b.id ? 1 : 0",
    "process.stdout.write(JSON.stringify(sorted));",
)


def validate_program(program: str) -> None:
    """Raise ValueError unless the entry text is safe to write."""
    if not program:
        raise ValueError("embedded program is empty")
    if len(program) > MAX_PROGRAM_CHARS:
        raise ValueError(
            f"embedded program is {len(program)} chars, "
            f"over the {MAX_PROGRAM_CHARS}-char gate"
        )
    if not program.endswith("\n"):
        raise ValueError("embedded program must end with a newline")
    if "\r" in program or "\t" in program:
        raise ValueError("embedded program must use LF endings, no tabs")
    missing = [frag for frag in REQUIRED_FRAGMENTS if frag not in program]
    if missing:
        raise ValueError(f"embedded program is missing fragments: {missing}")


def main() -> None:
    # Validate before touching the filesystem, so a broken edit can
    # never leave a bad entry text behind for the harness to read.
    validate_program(PROGRAM)
    # Optional argv[1] overrides the path for local testing only;
    # the default is the harness path /output/entry.txt.
    output_path = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.txt"
    directory = os.path.dirname(output_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    # Write to a sibling temp file, flush it to disk, then rename over
    # the target: the harness only ever sees the complete program,
    # never a half-written one.
    temp_path = output_path + ".tmp"
    with open(temp_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(PROGRAM)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp_path, output_path)
    # Read back and compare byte-for-byte; a mismatch means the entry
    # on disk is not the program that was validated above.
    with open(output_path, "r", encoding="utf-8", newline="") as handle:
        written = handle.read()
    if written != PROGRAM:
        raise ValueError(
            f"entry text mismatch: wrote {len(PROGRAM)} chars, "
            f"read back {len(written)} chars"
        )


if __name__ == "__main__":
    main()
