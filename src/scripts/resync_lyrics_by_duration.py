import os
import re
import sys

# Matches [mm:ss], [mm:ss.xx], [mm:ss:xx], [mm:ss,xxx] and <...> (word timing)
PATTERN = re.compile(r"([\[<])(\d+):(\d+)(?:([.:,])(\d+))?([\]>])")


def parse_duration(text):
    """Accepts HH:MM:SS, MM:SS, or plain seconds. Returns seconds as float."""
    parts = text.strip().split(":")
    if not 1 <= len(parts) <= 3:
        raise ValueError(f"Invalid time: {text}")
    seconds = 0.0
    for p in parts:
        seconds = seconds * 60 + float(p)
    if seconds <= 0:
        raise ValueError("Time must be greater than zero")
    return seconds


def format_time(seconds, decimals, separator):
    """Keeps the file's own style. Rounds first, so 00:60.00 cannot happen."""
    scale = 10 ** decimals
    total = round(seconds * scale)
    minutes, total = divmod(total, 60 * scale)
    secs, fraction = divmod(total, scale)
    text = f"{minutes:02d}:{secs:02d}"
    if decimals:
        text += f"{separator}{fraction:0{decimals}d}"
    return text


def make_scaler(speed):
    def scale(match):
        open_b, mins, secs, separator, fraction, close_b = match.groups()
        fraction = fraction or ""
        old = int(mins) * 60 + float(f"{secs}.{fraction or 0}")
        new = format_time(old / speed, len(fraction), separator)
        return f"{open_b}{new}{close_b}"
    return scale


def ask_time(prompt):
    while True:
        try:
            return parse_duration(input(prompt))
        except ValueError as e:
            print(f"  {e}. Try a format like 00:04:10, 4:10 or 250")


def ask_speed():
    while True:
        try:
            speed = float(input("Enter speed (e.g. 0.85 for slowed, 1.25 for sped up): ").strip())
            if speed <= 0:
                raise ValueError
            return speed
        except ValueError:
            print("  Speed must be a positive number like 0.85 or 1.25")


def main():
    print("Lyrics resync")
    print("  1) Use original and modified song lengths")
    print("  2) Enter speed directly")

    while True:
        choice = input("Choose 1 or 2: ").strip()
        if choice in ("1", "2"):
            break
        print("  Please type 1 or 2")

    if choice == "1":
        original = ask_time("Original song length (e.g. 00:04:10): ")
        modified = ask_time("Modified song length (e.g. 00:05:05): ")
        speed = original / modified
        kind = "slowed down" if speed < 1 else "sped up" if speed > 1 else "unchanged"
        print(f"\nCalculated speed: {speed:.4f} ({kind})")
    else:
        speed = ask_speed()

    # Strip quotes so drag-and-drop paths work
    path = input("Lyrics file path (.txt or .lrc): ").strip().strip('"').strip("'")
    if not os.path.isfile(path):
        print(f"File not found: {path}")
        sys.exit(1)

    with open(path, "r", encoding="utf-8-sig") as f:
        text = f.read()

    result, count = PATTERN.subn(make_scaler(speed), text)
    if count == 0:
        print("No timestamps like [mm:ss.xx] found in that file. Nothing to adjust.")
        sys.exit(1)

    base, ext = os.path.splitext(path)
    out_path = f"{base}_{speed:g}x{ext}"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(result)

    print(f"\nAdjusted {count} timestamps at speed {speed:g}")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
