# File Organiser Automation Script

A Python automation script that automatically organises messy folders into sub-folders based on file extensions. It supports dry runs, duplicate filename handling, safety checks and move logging.

## Features

- Automatically categorises files by extension.
- Supports Images, Documents, Audio, Videos, Code, Archives and Other.
- Provides a dry-run option without changing files.
- Prevents overwriting existing files.
- Generates unique filenames for duplicates.
- Ignores hidden files and existing sub-folders.
- Logs successful moves and errors.
- Protects important folders through safety checks.

## Technologies Used

- Python 3.10+
- pathlib
- shutil
- argparse
- datetime
- Python Standard Library

No external packages are required.

## Project Structure

```text
file-organiser/
├── organise.py
├── make_practice_copy.py
├── check.py
├── README.md
├── organiser-log.txt
└── data/
    └── messy_folder.zip
```

## How to Run

### 1. Create a practice copy

```bash
python make_practice_copy.py
```

### 2. Preview the organisation

```bash
python organise.py practice/messy_folder --dry-run
```

This displays planned moves without modifying files or creating a log.

### 3. Organise the files

```bash
python organise.py practice/messy_folder
```

### 4. View the log

Open `organiser-log.txt` to review the recorded moves and errors.

### 5. Run the checker

```bash
python check.py
```

## Sample Organisation

| File | Destination |
|---|---|
| photo.jpg | Images |
| notes.pdf | Documents |
| song.mp3 | Audio |
| video.mp4 | Videos |
| script.py | Code |
| archive.zip | Archives |
| unknown | Other |

## Duplicate Filename Handling

If a filename already exists, the script generates a numbered filename.

```text
logo.png
logo (2).png
logo (3).png
```

## Sample Log

```text
2026-12-23 17:00:00  START  organising practice/messy_folder
2026-12-23 17:00:00  MOVED  photo.jpg -> Images
2026-12-23 17:00:00  MOVED  notes.pdf -> Documents
2026-12-23 17:00:00  END    2 moved, 0 errors
```

The above is an illustrative example. See `organiser-log.txt` for the actual execution log.

## Testing Results

- Automated checks: 14/14 passed.
- Dry-run functionality verified.
- File organisation verified.
- Duplicate filename handling verified.
- Logging verified.

## Safety Instructions

Always perform a dry run before moving files. Test the script on the supplied practice copy and avoid using important personal folders. Keep a backup because file moves cannot be undone automatically.

## Author

Vanshdeep

B.Tech Computer Science Engineering Student

Python Development Internship Project