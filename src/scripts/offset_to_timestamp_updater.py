"""Turn [offset:...] tags into real timestamp changes, then remove the tags.

Each tag applies to the lines after it, until the next offset tag replaces it.
"""
import os
import re
import sys

OFFSET = re.compile(r"\[offset:\s*([+-]?\d+)\s*\]", re.IGNORECASE)
# [mm:ss], [mm:ss.xx], [mm:ss:xx], [mm:ss,xxx] and <...> word timings
STAMP = re.compile(r"([\[<])(\d+):(\d+)(?:([.:,])(\d+))?([\]>])")


def format_time(ms, decimals, separator):
    step = 10 ** (3 - decimals)
    ms = (ms + step // 2) // step * step  # round first, so no 00:60.00
    minutes, ms = divmod(ms, 60000)
    secs, ms = divmod(ms, 1000)
    text = f"{minutes:02d}:{secs:02d}"
    if decimals:
        text += separator + f"{ms:03d}"[:decimals]
    return text


def convert(text, sign):
    """sign is +1 if a positive offset delays lyrics, -1 if it advances them."""
    current = 0
    result = []
    found = []
    changed = clamped = 0

    def move(match):
        nonlocal changed, clamped
        open_b, mins, secs, separator, fraction, close_b = match.groups()
        if current == 0:
            return match.group(0)
        fraction = (fraction or "")[:3]
        decimals = len(fraction)
        if decimals == 0 and current % 1000:
            decimals, separator = 2, "."
        old = int(mins) * 60000 + int(secs) * 1000 + int(fraction.ljust(3, "0"))
        new = old + sign * current
        if new < 0:
            new, clamped = 0, clamped + 1
        changed += 1
        return f"{open_b}{format_time(new, decimals, separator)}{close_b}"

    for line in text.splitlines(keepends=True):
        tags = OFFSET.findall(line)
        if tags:
            current = int(tags[-1])
            found.extend(int(t) for t in tags)
            line = OFFSET.sub("", line)
            if not line.strip():
                continue  # the line held only the tag, so drop it
        result.append(STAMP.sub(move, line))

    return "".join(result), found, changed, clamped


def main():
    print("=== Offset to Timestamp Updater ===")
    path = input("Lyrics file path: ").strip().strip('"').strip("'")
    if not os.path.isfile(path):
        print(f"File not found: {path}")
        sys.exit(1)

    with open(path, "rb") as f:
        data = f.read()
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    try:
        text = data.decode(encoding)
    except UnicodeDecodeError:
        print("The lyrics file must be saved as UTF-8 or UTF-16.")
        sys.exit(1)

    found = [int(value) for value in OFFSET.findall(text)]
    if not found:
        print("No offset tags found. Nothing to change.")
        sys.exit(0)
    print(f"\nFound {len(found)} offset tag(s): {', '.join(map(str, found))}")

    print("\nWhat does a positive offset do in your music player?")
    print("  1) Lyrics get ahead of the song (appear sooner)")
    print("  2) Lyrics get behind the song (appear later)")
    while True:
        choice = input("Choose 1 or 2: ").strip()
        if choice in ("1", "2"):
            break
        print("  Please type 1 or 2")

    result, _, changed, clamped = convert(text, -1 if choice == "1" else 1)

    base, ext = os.path.splitext(path)
    out, counter = f"{base}_updated{ext}", 1
    while os.path.exists(out):  # never overwrite an earlier result
        out, counter = f"{base}_updated ({counter}){ext}", counter + 1
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write(result)

    print(f"\nUpdated {changed} timestamps and removed the offset tags.")
    if clamped:
        print(f"{clamped} timestamps went below zero and were set to 00:00.")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
