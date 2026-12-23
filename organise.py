
"""organise.py: sort loose files into sub-folders by type."""

from __future__ import annotations

import argparse
import sys
import shutil
from collections import Counter
from datetime import datetime
from pathlib import Path

LOG_NAME = 'organiser-log.txt'
OTHER = 'Other'

CATEGORIES = {
    'Images': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp', '.heic'],
    'Documents': ['.pdf', '.doc', '.docx', '.txt', '.md', '.csv', '.xlsx', '.pptx', '.odt'],
    'Audio': ['.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac'],
    'Videos': ['.mp4', '.mov', '.mkv', '.avi', '.webm'],
    'Code': ['.py', '.html', '.css', '.js', '.json', '.ipynb'],
    'Archives': ['.zip', '.rar', '.7z', '.tar', '.gz'],
}


class UnsafeFolder(Exception):
    """A folder the organiser must not touch."""


def check_safe(folder: Path) -> Path:
    folder = folder.expanduser().resolve()

    if not folder.is_dir():
        raise UnsafeFolder(f'there is no folder called {folder.name!r} here.')

    home = Path.home().resolve()
    personal = {home} | {
        home / name for name in (
            'Desktop', 'Documents', 'Downloads',
            'Pictures', 'Music', 'Videos', 'OneDrive'
        )
    }

    if folder in personal or folder.parent == folder:
        raise UnsafeFolder(
            f'{folder.name or folder} holds your own files. Practise on a copy of the practice '
            'folder: python make_practice_copy.py'
        )

    if (folder / Path(__file__).name).exists():
        raise UnsafeFolder(
            'that is the project folder itself. Give the folder to tidy, such as '
            'practice/messy_folder'
        )

    return folder


def describe(source: Path, target: Path) -> str:
    where = (
        target.parent.name
        if target.name == source.name
        else f'{target.parent.name}/{target.name}'
    )
    return f'{source.name} -> {where}'


class Log:
    """Adds time-stamped lines to the log file."""

    def __init__(self, path: Path):
        self.path = path

    def write(self, kind: str, text: str):
        with self.path.open('a', encoding='utf-8') as log:
            log.write(
                f'{datetime.now():%Y-%m-%d %H:%M:%S}  {kind:<6} {text}\n'
            )


# TODO 1: Identify the category
def category_for(path: Path) -> str:
    extension = path.suffix.lower()

    for category, extensions in CATEGORIES.items():
        if extension in extensions:
            return category

    return OTHER


# TODO 2: Find files to sort
def files_to_sort(folder: Path) -> list[Path]:
    return sorted(
        [
            file for file in folder.iterdir()
            if file.is_file() and not file.name.startswith('.')
        ],
        key=lambda file: file.name.lower()
    )


# TODO 3: Find a free name
def free_name(folder: Path, name: str, taken: set[str]) -> str:
    existing = set()

    if folder.exists():
        existing = {file.name.lower() for file in folder.iterdir()}

    used = existing | taken
    candidate = name
    number = 2
    original = Path(name)

    while candidate.lower() in used:
        candidate = f'{original.stem} ({number}){original.suffix}'
        number += 1

    taken.add(candidate.lower())
    return candidate


# TODO 4: Plan the moves
def plan_moves(folder: Path) -> list[tuple[Path, Path]]:
    moves = []
    reserved = {}

    for file in files_to_sort(folder):
        destination = folder / category_for(file)
        taken = reserved.setdefault(destination, set())

        name = free_name(destination, file.name, taken)
        target = destination / name

        moves.append((file, target))

    return moves


# TODO 5: Move files and log results
def apply_moves(moves: list[tuple[Path, Path]], log: Log | None) -> tuple[int, int]:
    moved = 0
    errors = 0

    for source, target in moves:
        description = describe(source, target)

        if log is None:
            print(f'  would move  {description}')
            continue

        try:
            target.parent.mkdir(parents=True, exist_ok=True)

            # Protect against a file appearing after planning.
            if target.exists():
                raise FileExistsError(f'Destination already exists: {target}')

            shutil.move(str(source), str(target))

        except OSError as err:
            errors += 1
            message = f'{description}: {err}'
            print(f'  ERROR       {message}')
            log.write('ERROR', message)

        else:
            moved += 1
            print(f'  moved       {description}')
            log.write('MOVED', description)

    return moved, errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description='Sort the loose files in a folder into sub-folders by type.'
    )
    parser.add_argument(
        'folder',
        help='the folder to tidy; practise on a copy, such as practice/messy_folder'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='only show what would happen; move nothing'
    )
    parser.add_argument(
        '--log',
        default=LOG_NAME,
        help=f'the log file (default: {LOG_NAME})'
    )
    args = parser.parse_args(argv)

    try:
        folder = check_safe(Path(args.folder))
    except UnsafeFolder as err:
        print(f'Not organised: {err}')
        return 1

    hidden = sorted(
        p.name for p in folder.iterdir()
        if p.is_file() and p.name.startswith('.')
    )

    moves = plan_moves(folder)

    if not moves:
        print(f'Nothing to sort: {args.folder} has no loose files.')
        return 0

    counts = ', '.join(
        f'{name} {n}'
        for name, n in Counter(
            t.parent.name for _, t in moves
        ).most_common()
    )

    if args.dry_run:
        print(f'Dry run for {args.folder}: nothing is moved and nothing is logged.')
        apply_moves(moves, None)
        print(f'Would move {len(moves)} files: {counts}.')

    else:
        log = Log(Path(args.log))
        log.write('START', f'organising {args.folder}')
        print(f'Organising {args.folder}')

        moved, errors = apply_moves(moves, log)

        log.write('END', f'{moved} moved, {errors} errors')
        print(f'Moved {moved} of {len(moves)} files with {errors} errors: {counts}.')
        print(f'Every move is in {args.log}')

        if errors:
            return 1

    if hidden:
        print('Left alone: ' + ', '.join(hidden) + ' (hidden)')

    return 0


if __name__ == '__main__':
    sys.exit(main())
