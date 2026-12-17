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


def main() -> None:
    # Optional argv[1] overrides the path for local testing only;
    # the default is the harness path /output/entry.txt.
    output_path = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.txt"
    directory = os.path.dirname(output_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(output_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(PROGRAM)


if __name__ == "__main__":
    main()
