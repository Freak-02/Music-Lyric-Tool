# Music Tools (Android app)
## MusicLyc Library Tool

Initial Android release of **MusicLyc**, a lightweight audio and lyric management utility built for managing local music libraries.

### Features
* **Batch Renaming:** Rename multiple audio files present at a folder at once using clean, consistent naming patterns by reading metadata, title_artist.ext , i.e Tum_hi_hoarijit_singh.mp3 .
* **Lyrics Embedding:** Embed `.lrc` or `.txt` lyrics directly into your audio file metadata.
* **Lyric Offset Tagging:** Add `[offset:]` tags at start or after a line to `.lrc` or `.txt` files to adjust lyric timing without altering original timestamps.
* **Timestamp Baking (Offset-to-Timestamps):** Permanently apply offset shifts directly to individual lyric timestamps for maximum compatibility across music players that ignore `[offset:]` tags (such as HiBy Music or Opus players). 
* Note : in oto music player (android) positive offset -> delays lyrics, means lyrics will appear later.
* **Lyric Speed Resync (Sped-Up / Slowed):** Recalculate and scale LRC timestamps to stay in sync with slowed or sped-up versions of official tracks.

## Build the APK without a PC (GitHub)
1. Create a new repository on github.com.
2. Upload everything in this folder, keeping the folder structure.
   Check that `.github/workflows/build-apk.yml` is there (hidden folders are easy to miss).
   If it is not, use "Add file > Create new file", type that path and paste the contents.
3. Open the Actions tab, pick "Build APK" and wait for it to finish.
4. Download `music-tools-apk` from the finished run, unzip it and install the APK.

## Build on a PC
    pip install flet==1.2.2 flet-cli==1.2.2
    flet build apk
The APK appears in `build/apk`.

## First launch
Tap "Allow" and switch on "All files access" for Music Tools.

## Updating
Without your own signing key, a new build may not install over the old one.
Uninstall the old app first (your music files are not affected).

## Changing a tool
The five tools are in `src/scripts`. The app answers their questions in order,
so if you change the questions a script asks, update `src/main.py` to match.
