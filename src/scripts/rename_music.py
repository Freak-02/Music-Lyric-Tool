import os
import mimetypes
from pathlib import Path

# Try importing mutagen, provide installation hint if missing
try:
    from mutagen import File
    from mutagen.easyid3 import EasyID3
    from mutagen.mp4 import MP4
    from mutagen.id3 import ID3NoHeaderError
except ImportError:
    print("Error: The 'mutagen' library is not installed.")
    print("Please run: pip install mutagen")
    exit(1)

def sanitize_filename(name):
    """Removes characters that are illegal in Windows/Linux/Android file systems."""
    illegal_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
    for char in illegal_chars:
        name = name.replace(char, '')
    return name.strip()

def get_audio_metadata(file_path, extension):
    """Extracts artist and title based on file type using Mutagen."""
    artist, title = None, None
    
    try:
        # Specialized handling for specific formats if needed, or fallback to generic File
        if extension == '.mp3':
            try:
                audio = EasyID3(file_path)
                artist = audio.get('artist', [None])[0]
                title = audio.get('title', [None])[0]
            except ID3NoHeaderError:
                # Fallback to generic file if no ID3 header exists
                audio = File(file_path)
                if audio:
                    artist = audio.get('artist', [None])[0]
                    title = audio.get('title', [None])[0]
        else:
            audio = File(file_path)
            if audio is not None:
                # Mutagen generic File maps tags differently depending on format
                # We try standard key lookups or tag dictionary attributes
                if hasattr(audio, 'tags') and audio.tags:
                    # Specific check for MP4/M4A/AAC structures
                    if isinstance(audio, MP4):
                        artist = audio.tags.get('©ART', [None])[0]
                        title = audio.tags.get('©nam', [None])[0]
                    else:
                        # General tag dictionary mapping (FLAC, OGG, OPUS usually use vorbis comments)
                        artist = audio.tags.get('artist', [None])[0] or audio.tags.get('ARTIST', [None])[0]
                        title = audio.tags.get('title', [None])[0] or audio.tags.get('TITLE', [None])[0]
                else:
                    # Fallback directly on the audio object dict items if keys exist
                    artist = audio.get('artist', [None])[0] or audio.get('ARTIST', [None])[0]
                    title = audio.get('title', [None])[0] or audio.get('TITLE', [None])[0]

    except Exception as e:
        print(f"  [Warning] Could not parse metadata for {os.path.basename(file_path)}: {e}")
        
    # Standardize string format if they are byte strings or Mutagen custom objects
    if artist: artist = str(artist).strip()
    if title: title = str(title).strip()
    
    return artist, title

def bulk_rename_audio_files():
    print("=== Universal Music File Renamer ===")
    folder_path = input("Enter the absolute folder path: ").strip()
    
    if not os.path.isdir(folder_path):
        print("Error: Invalid directory path.")
        return

    # Comprehensive list of audio extensions
    supported_extensions = {'.flac', '.mp3', '.m4a', '.opus', '.wav', '.aac', '.ogg', '.wma', '.m4p'}
    
    files = [f for f in os.listdir(folder_path) if os.path.splitext(f)[1].lower() in supported_extensions]
    
    if not files:
        print("No supported audio files found in this directory.")
        return
        
    print(f"Found {len(files)} audio file(s). Starting processing...\n")
    
    success_count = 0
    skipped_count = 0
    
    for filename in files:
        file_path = os.path.join(folder_path, filename)
        ext = os.path.splitext(filename)[1].lower()
        
        # Get metadata tags
        artist, title = get_audio_metadata(file_path, ext)
        
        # If metadata is entirely missing, we cannot construct the name safely
        if not artist and not title:
            print(f" Skipped: {filename} (No missing metadata tags found)")
            skipped_count += 1
            continue
            
        # Standard default fallbacks if only one tag is found
        final_artist = sanitize_filename(artist if artist else "Unknown Artist")
        final_title = sanitize_filename(title if title else "Unknown Title")
        
        # Build target name: Author - title.ext
        new_filename = f"{final_artist} - {final_title}{ext}"
        new_file_path = os.path.join(folder_path, new_filename)
        
        # Avoid overriding files or processing already renamed ones
        if filename == new_filename:
            print(f" Kept: {filename} (Already named correctly)")
            continue
            
        if os.path.exists(new_file_path):
            # Resolve collision by adding an index sequence
            counter = 1
            while os.path.exists(new_file_path):
                new_filename = f"{final_artist} - {final_title} ({counter}){ext}"
                new_file_path = os.path.join(folder_path, new_filename)
                counter += 1

        try:
            os.rename(file_path, new_file_path)
            print(f" Renamed: {filename} -> {new_filename}")
            success_count += 1
        except Exception as e:
            print(f" Error renaming {filename}: {e}")
            skipped_count += 1

    print(f"\n=== Summary ===")
    print(f"Successfully renamed: {success_count} file(s)")
    print(f"Skipped/Unchanged: {skipped_count} file(s)")

if __name__ == "__main__":
    bulk_rename_audio_files()
