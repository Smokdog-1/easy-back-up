# easy-back-up
easy back up
# Backup Copies

A small Windows desktop app written in Python with Tkinter for making backups of a folder.
It supports three backup types: **full**, **incremental** and **differential** (the differential
option stores only the most recently changed file).

The app has a simple GUI, a short splash screen and a message log.

## Features

- Graphical interface (Tkinter) with folder pickers
- Full backup: copies the whole source folder
- Incremental backup: copies files that are new or changed since the last backup state
- Differential backup: copies only the last changed/new file compared with the full backup
- Keeps file dates thanks to `shutil.copy2`
- Message log in the window and error dialogs (`messagebox`)
- Splash screen shown for about 2.5 seconds at startup

## Requirements

- Windows 10/11
- Python 3.x
- Standard library only: `os`, `shutil`, `tkinter` (Tkinter is included with the official
  Python installer on Windows, so nothing extra needs to be installed)

## Project structure

```
output/
├── back-up-auto.py   # main program (GUI + backup logic)
├── README.md         # this file
└── main/             # optional prebuilt Windows bundle (exe + backup.py + _internal/)
```

## How to run

```powershell
python back-up-auto.py
```

You can also run it from PyCharm or double-click the file if Python is associated with `.py`.

## How to use

1. Wait for the splash screen to close.
2. Click **Choose source folder...** and select the folder you want to back up.
3. Click **Choose backup folder...** and select where the backups will be stored.
   The folder is created if it does not exist.
4. Click one of the buttons:
   - **Full backup**
   - **Incremental backup**
   - **Differential backup**
5. Watch the **Messages:** log at the bottom of the window.
6. Click **Exit** to close the app.

Incremental and differential backups need an existing full backup (`FULL` folder).
If it is missing, the app shows a warning.

## Backup types

| Type | Button | What is copied | Stored in |
|---|---|---|---|
| Full | Full backup | Every file from the source folder | `<backup>\FULL` |
| Incremental | Incremental backup | Files that are new or changed compared with `INCREMENTAL` (for files already copied there), otherwise compared with `FULL` | `<backup>\INCREMENTAL` |
| Differential | Differential backup | Only **one** file: the last changed or new file compared with `FULL` (the one with the newest modification time) | `<backup>\DIFFERENTIAL` |

## Backup folder layout

After choosing a backup folder, the program uses this structure:

```
<backup folder>/
├── FULL/
├── INCREMENTAL/
└── DIFFERENTIAL/
```

- Running **Full backup** removes the old `FULL`, `INCREMENTAL` and `DIFFERENTIAL` folders
  and then copies the whole source folder into `FULL`.
- Running **Incremental backup** adds new/changed files to `INCREMENTAL`.
- Running **Differential backup** clears `DIFFERENTIAL` and copies only the newest changed/new file.

## How it works

- Files are compared by **size** and **modification time** (`st_size` and `st_mtime_ns`).
  A file is treated as new if no reference copy exists.
- `find_reference()` looks for a file with the same relative path in the folders passed as
  `locations` and returns the first match.
- `is_changed()` returns `True` when the reference is `None` (new file) or when size/mtime differ.
- `copy_file()` creates missing folders and copies the file with `shutil.copy2`, preserving dates.
- `copy_changes()` is used by the incremental backup.
- `copy_last_changed()` is used by the differential backup: it clears `DIFFERENTIAL`, collects
  all changed/new files with their `st_mtime_ns`, and copies only the one with the maximum value.
- The GUI functions `choose_source()` and `choose_backup()` set global paths; the backup buttons
  call `run_full_backup()`, `run_incremental_backup()` and `run_differential_backup()`.
- `log()` writes messages to the log widget (or prints to the console if the window is not created yet).

## Notes and limitations

- Files deleted from the source folder are not removed from existing backups (no delete tracking).
- Differential backup intentionally keeps only the single most recently changed file, as described above.
- Full backup deletes the previous `FULL`, `INCREMENTAL` and `DIFFERENTIAL` folders.
- Paths are built with Windows backslashes, so the app is intended for Windows.
- The selected backup folder must be writable by the current user.
- Long copy operations run in the GUI thread, so the window may freeze until copying finishes.
- Old backup folders with previous names (`PELNA`, `PRZYROSTOWA`, `ROZNICOWA`) are not used anymore.

## Credits

The GUI and splash screen were made with AI assistance ("GUI and splash screen made by AI").
