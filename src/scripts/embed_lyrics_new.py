import os
import shutil
import sys

try:
    from mutagen.asf import ASF
    from mutagen.flac import FLAC
    from mutagen.id3 import ID3, USLT, ID3NoHeaderError
    from mutagen.mp4 import MP4
    from mutagen.oggopus import OggOpus
    from mutagen.oggvorbis import OggVorbis
    from mutagen.wave import WAVE
except ImportError:
    print("Error: The 'mutagen' library is not installed.")
    print("Please run: pip install mutagen")
    sys.exit(1)


def add_uslt(tags, lyrics):
    """Replaces any old ID3 lyrics with the new ones."""
    tags.delall("USLT")
    tags.add(USLT(encoding=3, lang="eng", desc="", text=lyrics))


def embed_mp3(path, lyrics):
    try:
        tags = ID3(path)
    except ID3NoHeaderError:
        tags = ID3()
    add_uslt(tags, lyrics)
    tags.save(path, v2_version=3)


def embed_wav(path, lyrics):
    audio = WAVE(path)
    if audio.tags is None:
        audio.add_tags()
    add_uslt(audio.tags, lyrics)
    audio.save()


def embed_vorbis(audio_type):
    """FLAC, OGG Vorbis and Opus all use a LYRICS comment."""
    def embed(path, lyrics):
        audio = audio_type(path)
        if audio.tags is None:
            audio.add_tags()
        audio["LYRICS"] = lyrics
        audio.save()
    return embed


def embed_mp4(path, lyrics):
    audio = MP4(path)
    if audio.tags is None:
        audio.add_tags()
    audio.tags["\xa9lyr"] = [lyrics]
    audio.save()


def embed_wma(path, lyrics):
    audio = ASF(path)
    audio["WM/Lyrics"] = lyrics
    audio.save()


def embed_ogg(path, lyrics):
    """An .ogg file can hold Vorbis or Opus audio."""
    with open(path, "rb") as f:
        is_opus = b"OpusHead" in f.read(200)
    embed_vorbis(OggOpus if is_opus else OggVorbis)(path, lyrics)


EMBEDDERS = {
    ".mp3": embed_mp3,
    ".flac": embed_vorbis(FLAC),
    ".ogg": embed_ogg,
    ".opus": embed_ogg,
    ".m4a": embed_mp4,
    ".m4p": embed_mp4,
    ".mp4": embed_mp4,
    ".wav": embed_wav,
    ".wma": embed_wma,
}


def ask_file(prompt):
    while True:
        # Strip spaces and quotes so drag-and-drop paths work
        path = input(prompt).strip().strip('"').strip("'")
        if os.path.isfile(path):
            return path
        print("  File not found, try again.")


def read_lyrics(path):
    with open(path, "rb") as f:
        data = f.read()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        print("Lyrics file must be saved as UTF-8 or UTF-16 text.")
        sys.exit(1)


def output_path(audio_path):
    base, ext = os.path.splitext(audio_path)
    out = f"{base}_embedded_lyc{ext}"
    counter = 1
    while os.path.exists(out):  # never overwrite an earlier result
        out = f"{base}_embedded_lyc ({counter}){ext}"
        counter += 1
    return out


def main():
    print("=== Lyrics Embedder ===")
    lyrics_path = ask_file("Lyrics file path (.lrc, .txt, etc.): ")
    audio_path = ask_file("Audio file path: ")

    ext = os.path.splitext(audio_path)[1].lower()
    if ext not in EMBEDDERS:
        print(f"Unsupported audio type: {ext}")
        print("Supported:", ", ".join(EMBEDDERS))
        sys.exit(1)

    lyrics = read_lyrics(lyrics_path).strip()
    if not lyrics:
        print("The lyrics file is empty.")
        sys.exit(1)

    out = output_path(audio_path)
    shutil.copy2(audio_path, out)  # the original stays untouched
    try:
        EMBEDDERS[ext](out, lyrics)
    except Exception as e:
        os.remove(out)
        print(f"Could not embed lyrics: {e}")
        sys.exit(1)

    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
