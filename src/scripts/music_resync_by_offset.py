"""Fix lyrics that run behind or ahead of the music.

Offset sign (as checked in my music player):
  [offset:+1000] = lyrics appear 1000 ms LATER
  [offset:-1000] = lyrics appear 1000 ms SOONER
The tag is placed where you choose and applies to the lines after it.
"""
import difflib
import os
import re
import sys
import unicodedata

LINE_STAMP = re.compile(r"\[\d+:\d+(?:[.:,]\d+)?\]")  # [mm:ss.xx], [mm:ss:xx], [mm:ss,xxx]
WORD_STAMP = re.compile(r"<\d+:\d+(?:[.:,]\d+)?>")    # word timings
OFFSET_TAG = re.compile(r"^\s*\[offset:\s*([+-]?\d+)\s*\]\s*$", re.IGNORECASE)


def choose(prompt, options):
    print(f"\n{prompt}")
    for number, option in enumerate(options, 1):
        print(f"  {number}) {option}")
    while True:
        answer = input("Choose: ").strip()
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return int(answer)
        print(f"  Type a number from 1 to {len(options)}")


def ask_offset():
    while True:
        answer = input("\nBy how many milliseconds? (1000 = 1 second): ").strip()
        if answer.isdigit() and int(answer) > 0:
            return int(answer)
        print("  Type a whole number above 0, without + or -")


def read_file(path):
    with open(path, "rb") as f:
        data = f.read()
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    try:
        return data.decode(encoding)
    except UnicodeDecodeError:
        print("The lyrics file must be saved as UTF-8 or UTF-16.")
        sys.exit(1)


def lyric_text(line):
    return WORD_STAMP.sub("", LINE_STAMP.sub("", line)).strip()


def by_line_number(lines):
    while True:
        answer = input(f"\nAdd offset after which line no.? (1 to {len(lines)}): ").strip()
        if answer.isdigit() and 1 <= int(answer) <= len(lines):
            number = int(answer)
            print(f"Line {number}: {lines[number - 1].strip()}")
            return number
        print("  Not a line in this file. Count lines as your text editor shows them.")


def normalise(text):
    """Keeps letters, numbers and vowel marks (works for Hindi and others)."""
    kept = "".join(c if unicodedata.category(c)[0] in "LMN" else " "
                   for c in text.casefold())
    return " ".join(kept.split())


def score(query, text):
    if not text:
        return 0.0
    if query == text:
        return 1.0
    if f" {query} " in f" {text} ":
        return 0.95
    return difflib.SequenceMatcher(None, query, text).ratio()


def by_lyric(lines):
    timed = [(n, lyric_text(line)) for n, line in enumerate(lines, 1)
             if LINE_STAMP.search(line)]
    while True:
        query = normalise(input("\nType some words from the lyric line: "))
        if not query:
            continue
        scored = [(score(query, normalise(text)), n, text) for n, text in timed]
        best = max((s for s, _, _ in scored), default=0)
        if best < 0.4:
            print("  No close match. Try again.")
            continue
        matches = [(n, text) for s, n, text in scored if s == best]
        pick = 1
        if len(matches) > 1:
            pick = choose("Several lines match. Which one?",
                          [f"line {n}: {text}" for n, text in matches])
        number, text = matches[pick - 1]
        print(f"\nMatched line {number}: {text}")
        if input("Is this right? (y/n): ").strip().lower() == "y":
            return number


def insert_offset(lines, after, offset):
    """Puts the tag after line number 'after' (0 = start of the file).

    If there is already an offset tag at that spot, the two are added.
    """
    lines = list(lines)
    newline = "\r\n" if lines[0].endswith("\r\n") else "\n"
    for i in range(after, len(lines)):
        if LINE_STAMP.search(lines[i]):
            break
        old = OFFSET_TAG.match(lines[i])
        if old:
            total = offset + int(old.group(1))
            ending = lines[i][len(lines[i].rstrip("\r\n")):]
            lines[i] = f"[offset:{total}]{ending}"
            return "".join(lines), total
    if after and not lines[after - 1].endswith(("\n", "\r")):
        lines[after - 1] += newline
    lines.insert(after, f"[offset:{offset}]{newline}")
    return "".join(lines), offset


def output_path(path):
    base, ext = os.path.splitext(path)
    out, counter = f"{base}_resynced{ext}", 1
    while os.path.exists(out):  # never overwrite an earlier result
        out, counter = f"{base}_resynced ({counter}){ext}", counter + 1
    return out


def main():
    print("=== Lyrics Resync by Offset ===")
    path = input("Lyrics file path: ").strip().strip('"').strip("'")
    if not os.path.isfile(path):
        print(f"File not found: {path}")
        sys.exit(1)

    lines = read_file(path).splitlines(keepends=True)
    if not any(LINE_STAMP.search(line) for line in lines):
        print("No timestamps like [mm:ss.xx] found in that file.")
        sys.exit(1)

    direction = choose("What is wrong?", ["Lyrics are behind the music",
                                          "Lyrics are ahead of the music"])
    where = choose("Where to add the offset?", ["At the start",
                                                "After a line number",
                                                "After a lyric line"])
    after = 0
    if where > 1:
        after = (by_line_number if where == 2 else by_lyric)(lines)

    amount = ask_offset()
    offset = -amount if direction == 1 else amount

    result, total = insert_offset(lines, after, offset)
    place = f"after line {after}" if after else "at the start"
    summary = f"Added [offset:{total}] {place}"

    out = output_path(path)
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write(result)
    print(f"\n{summary}\nSaved: {out}")


if __name__ == "__main__":
    main()
