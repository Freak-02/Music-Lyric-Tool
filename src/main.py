"""Android window for the music tools (Flet)."""
import asyncio
import os
import re
from pathlib import Path

import flet as ft
import flet_permission_handler as fph

from bridge import run_tool

LYRICS = (".lrc", ".lyc", ".txt")
AUDIO = (".mp3", ".flac", ".m4a", ".m4p", ".mp4", ".ogg", ".opus", ".wav", ".wma")
STAMP = re.compile(r"\[\d+:\d+(?:[.:,]\d+)?\]")
PHONE_STORAGE = "/storage/emulated/0"
MAX_ROWS = 300


def storage_roots():
    """Internal storage plus any SD card."""
    if not os.path.isdir(PHONE_STORAGE):
        return [("Home", str(Path.home()))]
    roots = [("Phone", PHONE_STORAGE)]
    try:
        for entry in os.scandir("/storage"):
            if entry.name not in ("emulated", "self") and entry.is_dir():
                roots.append(("SD card", entry.path))
    except OSError:
        pass
    return roots


def list_folder(folder, extensions):
    """Folders first, then matching files. extensions=None lists folders only."""
    folders, files = [], []
    with os.scandir(folder) as entries:
        for entry in entries:
            if entry.name.startswith("."):
                continue
            if entry.is_dir():
                folders.append(entry)
            elif extensions and entry.name.lower().endswith(extensions):
                files.append(entry)
    key = lambda e: e.name.casefold()
    return sorted(folders, key=key) + sorted(files, key=key)


def read_text(path):
    data = Path(path).read_bytes()
    utf16 = data.startswith((b"\xff\xfe", b"\xfe\xff"))
    return data.decode("utf-16" if utf16 else "utf-8-sig", errors="replace")


async def main(page: ft.Page):
    page.title = "Music Tools"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_PURPLE)
    page.theme_mode = ft.ThemeMode.SYSTEM

    android = page.platform == ft.PagePlatform.ANDROID
    permissions = fph.PermissionHandler() if android else None
    last_folder = [storage_roots()[0][1]]

    # ---------- storage permission ----------
    async def has_access():
        if not android:
            return True
        status = await permissions.get_status(fph.Permission.MANAGE_EXTERNAL_STORAGE)
        # RESTRICTED means Android 10 or older, which has no "All files access"
        if status == fph.PermissionStatus.RESTRICTED:
            status = await permissions.get_status(fph.Permission.STORAGE)
        return status == fph.PermissionStatus.GRANTED

    async def ask_access(_=None):
        if not await has_access():
            status = await permissions.request(fph.Permission.MANAGE_EXTERNAL_STORAGE)
            if status == fph.PermissionStatus.RESTRICTED:
                status = await permissions.request(fph.Permission.STORAGE)
                if status == fph.PermissionStatus.PERMANENTLY_DENIED:
                    await permissions.open_app_settings()
        banner.visible = not await has_access()
        page.update()
        return not banner.visible

    banner = ft.Card(visible=False, content=ft.Container(padding=12, content=ft.Column([
        ft.Text("Storage access is needed to open and save your files."),
        ft.FilledButton("Allow", on_click=ask_access)])))

    # ---------- file browser ----------
    async def browse(title, extensions, on_pick):
        if not await ask_access():
            return
        here = [last_folder[0] if os.path.isdir(last_folder[0])
                else storage_roots()[0][1]]
        path_text = ft.Text(size=12)
        search = ft.TextField(label="Filter by name", dense=True)
        rows = ft.ListView(expand=True)

        def choose(path):
            last_folder[0] = path if extensions is None else os.path.dirname(path)
            page.pop_dialog()
            on_pick(path)

        def go_to(folder):
            here[0] = folder
            search.value = ""
            fill()
            page.update()

        def fill():
            path_text.value = here[0]
            try:
                entries = list_folder(here[0], extensions)
            except OSError as e:
                rows.controls = [ft.Text(f"Cannot open this folder: {e.strerror}")]
                return
            wanted = (search.value or "").casefold()
            entries = [e for e in entries if wanted in e.name.casefold()]
            rows.controls = [ft.ListTile(
                leading=ft.Icon(ft.Icons.FOLDER if e.is_dir() else
                                ft.Icons.INSERT_DRIVE_FILE),
                title=ft.Text(e.name),
                on_click=lambda _, p=e.path, d=e.is_dir(): go_to(p) if d else choose(p))
                for e in entries[:MAX_ROWS]]
            if len(entries) > MAX_ROWS:
                rows.controls.append(ft.Text("More files here. Use the filter."))
            if not entries:
                rows.controls = [ft.Text("Nothing to show here.")]

        def filtered(_):
            fill()
            page.update()

        def up(_):
            if here[0] not in [r[1] for r in storage_roots()]:
                go_to(os.path.dirname(here[0]))

        search.on_change = filtered
        buttons = [ft.TextButton("Up", icon=ft.Icons.ARROW_UPWARD, on_click=up)]
        buttons += [ft.TextButton(name, on_click=lambda _, p=p: go_to(p))
                    for name, p in storage_roots()]
        actions = [ft.TextButton("Cancel", on_click=lambda _: page.pop_dialog())]
        if extensions is None:
            actions.append(ft.FilledButton("Use this folder",
                                           on_click=lambda _: choose(here[0])))
        fill()
        page.show_dialog(ft.AlertDialog(
            title=ft.Text(title), actions=actions,
            inset_padding=12, content_padding=12,
            content=ft.Container(width=500, height=450, content=ft.Column(
                [ft.Row(buttons, wrap=True), path_text, search, rows]))))

    # ---------- shared pieces ----------
    def message(title, text):
        page.show_dialog(ft.AlertDialog(
            title=ft.Text(title), scrollable=True,
            content=ft.Text(text, selectable=True),
            actions=[ft.TextButton("OK", on_click=lambda _: page.pop_dialog())]))

    def picker(label, extensions, on_change=None):
        field = ft.TextField(label=label, read_only=True, expand=True)

        def picked(path):
            field.value = path
            if on_change:
                on_change()
            page.update()

        async def open_browser(_):
            await browse(label, extensions, picked)

        return field, ft.Row([field, ft.IconButton(ft.Icons.FOLDER_OPEN,
                                                   on_click=open_browser)])

    def radios(options, value, on_change=None):
        return ft.RadioGroup(value=value, on_change=on_change, content=ft.Column(
            [ft.Radio(value=v, label=text) for v, text in options], spacing=0))

    busy = ft.ProgressBar(visible=False)
    running = [False]

    async def run(module, answers, entry="main"):
        if running[0] or not await ask_access():
            return
        running[0] = True
        busy.visible = True
        page.update()
        ok, text = await asyncio.to_thread(run_tool, module, answers, entry)
        running[0] = False
        busy.visible = False
        page.update()
        message("Done" if ok else "Not done", text)

    def missing(*fields):
        if all(f.value and os.path.exists(f.value) for f in fields):
            return False
        message("Missing", "Choose the file or folder first.")
        return True

    def tab(*controls):
        return ft.Container(padding=16, content=ft.Column(
            list(controls), scroll=ft.ScrollMode.AUTO, spacing=12))

    # ---------- 1. rename ----------
    def rename_tab():
        folder, row = picker("Music folder", None)

        async def confirmed(_):
            page.pop_dialog()
            await run("rename_music", [folder.value], "bulk_rename_audio_files")

        def go(_):
            if missing(folder):
                return
            page.show_dialog(ft.AlertDialog(
                title=ft.Text("Rename files?"),
                content=ft.Text(f"Every audio file in {folder.value} will be renamed "
                                "to Artist - Title. This cannot be undone."),
                actions=[ft.TextButton("Cancel", on_click=lambda _: page.pop_dialog()),
                         ft.FilledButton("Rename", on_click=confirmed)]))

        return tab(row, ft.FilledButton("Rename", on_click=go))

    # ---------- 2. speed resync ----------
    def speed_tab():
        lyrics, row = picker("Lyrics file", LYRICS)
        original = ft.TextField(label="Original length (4:10)")
        new = ft.TextField(label="New length (5:05)")
        speed = ft.TextField(label="Speed (0.85 slowed, 1.25 sped up)", visible=False)

        def switch(_):
            speed.visible = mode.value == "2"
            original.visible = new.visible = not speed.visible
            page.update()

        mode = radios([("1", "Use song lengths"), ("2", "Enter speed")], "1", switch)

        def valid(text):
            try:
                parts = [float(p) for p in text.split(":")]
            except ValueError:
                return False
            return len(parts) <= 3 and all(p >= 0 for p in parts) and any(parts)

        async def go(_):
            if missing(lyrics):
                return
            boxes = [original, new] if mode.value == "1" else [speed]
            values = [(b.value or "").strip() for b in boxes]
            if not all(map(valid, values)) or (mode.value == "2" and ":" in values[0]):
                message("Check the values", "Enter times or a speed above 0.")
                return
            await run("resync_lyrics_by_duration",
                      [mode.value, *values, lyrics.value])

        return tab(row, mode, original, new, speed,
                   ft.FilledButton("Resync", on_click=go))

    # ---------- 3. offset ----------
    def offset_tab():
        line = [0]
        chosen = ft.Text("No line chosen", italic=True)
        pick_button = ft.OutlinedButton("Choose lyric line", visible=False)

        def reset():
            line[0] = 0
            chosen.value = "No line chosen"

        lyrics, row = picker("Lyrics file", LYRICS, reset)
        direction = radios([("1", "Lyrics are behind the music"),
                            ("2", "Lyrics are ahead of the music")], "1")

        def switch(_):
            pick_button.visible = chosen.visible = where.value == "2"
            page.update()

        where = radios([("1", "Add at the start"), ("2", "Add after a line")],
                       "1", switch)
        chosen.visible = False
        amount = ft.TextField(label="Offset in ms (1000 = 1 second)", value="1000",
                              keyboard_type=ft.KeyboardType.NUMBER)

        def pick_line(_):
            if missing(lyrics):
                return
            timed = [(n, t.strip()) for n, t in
                     enumerate(read_text(lyrics.value).splitlines(keepends=True), 1)
                     if STAMP.search(t)]
            search = ft.TextField(label="Search lyrics", dense=True)
            rows = ft.ListView(expand=True)

            def choose(n, text):
                line[0] = n
                chosen.value = f"After line {n}: {text}"
                page.pop_dialog()
                page.update()

            def fill():
                wanted = (search.value or "").casefold()
                rows.controls = [ft.ListTile(
                    title=ft.Text(f"{n}: {t}"),
                    on_click=lambda _, n=n, t=t: choose(n, t))
                    for n, t in timed if wanted in t.casefold()][:MAX_ROWS]

            def filtered(_):
                fill()
                page.update()

            search.on_change = filtered
            fill()
            page.show_dialog(ft.AlertDialog(
                title=ft.Text("Choose a line"), inset_padding=12, content_padding=12,
                content=ft.Container(width=500, height=450,
                                     content=ft.Column([search, rows])),
                actions=[ft.TextButton("Cancel", on_click=lambda _: page.pop_dialog())]))

        pick_button.on_click = pick_line

        async def go(_):
            if missing(lyrics):
                return
            value = (amount.value or "").strip()
            if not value.isdecimal() or int(value) == 0:
                message("Check the offset", "Enter a whole number above 0.")
                return
            answers = [lyrics.value, direction.value, where.value]
            if where.value == "2":
                if not line[0]:
                    message("Line needed", "Choose a lyric line first.")
                    return
                answers.append(str(line[0]))
            await run("music_resync_by_offset", [*answers, value])

        return tab(row, direction, amount, where, pick_button, chosen,
                   ft.FilledButton("Add offset", on_click=go))

    # ---------- 4. embed ----------
    def embed_tab():
        lyrics, lyrics_row = picker("Lyrics file", LYRICS)
        audio, audio_row = picker("Audio file", AUDIO)

        async def go(_):
            if not missing(lyrics, audio):
                await run("embed_lyrics_new", [lyrics.value, audio.value])

        return tab(lyrics_row, audio_row, ft.FilledButton("Embed", on_click=go))

    # ---------- 5. apply offsets ----------
    def apply_tab():
        lyrics, row = picker("Lyrics file", LYRICS)
        effect = radios([("1", "Appear sooner"), ("2", "Appear later")], "2")

        async def go(_):
            if not missing(lyrics):
                await run("offset_to_timestamp_updater", [lyrics.value, effect.value])

        return tab(row, ft.Text("A positive offset makes lyrics:"), effect,
                   ft.FilledButton("Update timestamps", on_click=go))

    tools = [("Rename", rename_tab), ("Speed", speed_tab), ("Offset", offset_tab),
             ("Embed", embed_tab), ("Apply", apply_tab)]
    page.add(ft.SafeArea(expand=True, content=ft.Column(expand=True, controls=[
        banner, busy,
        ft.Tabs(length=len(tools), expand=True, content=ft.Column(expand=True, controls=[
            ft.TabBar(tabs=[ft.Tab(label=name) for name, _ in tools]),
            ft.TabBarView(expand=True, controls=[build() for _, build in tools])]))])))

    if android:
        await ask_access()


ft.run(main)
