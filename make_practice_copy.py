"""make_practice_copy.py: a fresh copy of the practice folder to organise. Done for you.

    python make_practice_copy.py        unzips data/messy_folder.zip into practice/messy_folder

The original stays safe inside the zip. Run this again whenever you want to start over: it replaces
practice/ only when it made that folder itself (it leaves a note file there), so it never deletes
anything of yours.
"""
from __future__ import annotations

import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE / 'data' / 'messy_folder.zip'
PRACTICE = HERE / 'practice'
NOTE = 'made-by-make_practice_copy.txt'


def main() -> int:
    if PRACTICE.exists():
        if not (PRACTICE / NOTE).exists():
            print(f'{PRACTICE.name}/ already exists and was not made by this script, so it is left alone. '
                  'Rename it, then run this again.')
            return 1
        shutil.rmtree(PRACTICE)
    PRACTICE.mkdir()
    with zipfile.ZipFile(ORIGINAL) as archive:
        archive.extractall(PRACTICE)
        count = sum(1 for info in archive.infolist() if not info.is_dir())
    (PRACTICE / NOTE).write_text('A copy made by make_practice_copy.py. It is replaced on the next run.\n',
                                 encoding='utf-8')
    print(f'Unzipped {count} files into practice/messy_folder. Organise that copy; the zip keeps the original.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
