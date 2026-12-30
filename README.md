# Music Tools (Android app)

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
