"""check.py: checks your code the way a reviewer would.

    python check.py

Each line says PASS or FAIL, and a FAIL line says what came back instead. It loads your files fresh every
time, so run it after each TODO. Checks that write files work in a temporary copy of the practice data,
so your own files stay as they are. You do not need to change this file.
"""
from __future__ import annotations

import builtins
import contextlib
import getpass
import importlib
import io
import os
import re
import shutil
import sys
import tempfile
import threading
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True          # no __pycache__ folders from the checks
OUT = sys.stdout                         # the terminal: your code's own prints are hidden during a check
LIMIT = 30                               # seconds one check may take
CHECKS: list[tuple[str, object]] = []
results: list[bool] = []


def no_typing(*args, **kwargs):
    raise EOFError('check.py cannot type into input() or getpass(): call them only inside main()')


builtins.input = no_typing
getpass.getpass = no_typing


class Skip(Exception):
    pass


class TooSlow(Exception):
    """A check ran past LIMIT (not Python's TimeoutError, which your own code may raise)."""


def check(name: str):
    """Register a check. Checks run in the order they are written."""
    def register(fn):
        CHECKS.append((name, fn))
        return fn
    return register


def expect(condition, message: str):
    if not condition:
        raise AssertionError(message)


def needs(value, what: str):
    if value is None:
        raise Skip(f'skipped: {what} did not work, so this cannot be tested yet')
    return value


def load(name: str):
    """Import one of your files fresh, so every check sees your latest code."""
    for loaded in [m for m in sys.modules if m == name or m.startswith(name + '.')]:
        del sys.modules[loaded]
    importlib.invalidate_caches()
    return importlib.import_module(name)


def workdir() -> Path:
    """A fresh temporary folder with a copy of data/, for checks that write files."""
    folder = Path(tempfile.mkdtemp(prefix='check-'))
    if (HERE / 'data').is_dir():
        shutil.copytree(HERE / 'data', folder / 'data')
    return folder


def short(value, size: int = 70) -> str:
    text = repr(value)
    return text if len(text) <= size else text[:size - 3] + '...'


def not_installed(err: BaseException) -> bool:
    """True when err is a missing package that requirements.txt lists (so pip install is the fix)."""
    path = HERE / 'requirements.txt'
    if not isinstance(err, ModuleNotFoundError) or not err.name or not path.exists():
        return False
    listed = {re.split(r'[<>=!~;\[\s]', line.strip(), maxsplit=1)[0].lower().replace('-', '_')
              for line in path.read_text(encoding='utf-8').splitlines() if line.strip() and line[0] != '#'}
    return err.name.split('.')[0].lower() in listed


def explain(err: BaseException) -> str:
    if isinstance(err, NotImplementedError):
        return f'not written yet: {err}' if str(err) else 'not written yet'
    if isinstance(err, (AssertionError, Skip, TooSlow)):
        return str(err)
    if not_installed(err):
        return f'{err}: turn on .venv, then run pip install -r requirements.txt'
    if isinstance(err, SyntaxError) and err.filename:
        return f'SyntaxError: {err.msg} ({Path(err.filename).name}, line {err.lineno})'
    frames = [f for f in traceback.extract_tb(err.__traceback__)
              if Path(f.filename).resolve().parent == HERE and Path(f.filename).name != 'check.py']
    where = f' ({Path(frames[-1].filename).name}, line {frames[-1].lineno})' if frames else ''
    return f'{type(err).__name__}: {err}{where}'


def run_one(fn) -> BaseException | None:
    """Run one check with a time limit."""
    outcome: list[BaseException | None] = []

    def target():
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                fn()
            outcome.append(None)
        except BaseException as err:  # noqa: BLE001  (a check reports every kind of error)
            outcome.append(err)

    worker = threading.Thread(target=target, daemon=True)
    worker.start()
    worker.join(LIMIT)
    if worker.is_alive():
        return TooSlow(f'still running after {LIMIT} seconds: look for a loop that never ends')
    return outcome[0]


def say(text: str = ''):
    OUT.write(text + '\n')


# ---------------------------------------------------------------- the checks for this task
# The checks for Task 5: the file organiser. Every check unzips its own fresh copy of the practice folder
# into a temporary folder, so your practice copy and your own files are never touched.
import contextlib
import io
import zipfile
from pathlib import Path

LOOSE = 26              # files directly inside messy_folder, not counting the hidden .settings
ZIP = HERE / 'data' / 'messy_folder.zip'


def org():
    return load('organise')


def practice() -> Path:
    """A fresh copy of the practice folder, unzipped in a temporary folder."""
    work = workdir()
    with zipfile.ZipFile(ZIP) as archive:
        archive.extractall(work)
    return work / 'messy_folder'


def quietly(fn, *args):
    """Run fn and return (its result, what it printed)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        result = fn(*args)
    return result, out.getvalue()


def every_file(folder: Path) -> list[str]:
    return sorted(p.relative_to(folder).as_posix().lower() for p in folder.rglob('*') if p.is_file())


@check('check_safe() refuses your home folder and the project folder, and accepts a practice copy (done)')
def _():
    m = org()
    for risky in (Path.home(), HERE):
        try:
            m.check_safe(risky)
        except m.UnsafeFolder:
            continue
        raise AssertionError(f'check_safe() should refuse {risky}')
    folder = practice()
    expect(m.check_safe(folder) == folder.resolve(), 'check_safe() should accept a copy of the practice folder')


@check('The practice folder has its special cases, and make_practice_copy.py unzips it (done for you)')
def _():
    folder = practice()
    names = {p.name for p in folder.iterdir()}
    for name in ('LOGO.PNG', 'LICENSE', '.settings', 'diagram.xyz', 'VID_20261102_183001.mp4',
                 'report_final (1).pdf', 'Screenshot 2026-11-03 at 10.15.22.png'):
        expect(name in names, f'data/messy_folder.zip should have {name}')
    expect((folder / 'Images' / 'logo.png').is_file() and (folder / 'Documents' / 'notes.txt').is_file(),
           'data/messy_folder.zip should have Images/logo.png and Documents/notes.txt')
    copier = load('make_practice_copy')
    copier.PRACTICE = workdir() / 'practice'
    quietly(copier.main)
    copied = copier.PRACTICE / 'messy_folder'
    expect(every_file(copied) == every_file(folder), 'make_practice_copy.py should unzip every file')
    _, said = quietly(copier.main)
    expect('Unzipped' in said, 'running make_practice_copy.py again should replace its own copy')


@check('TODO 1: category_for() uses the extension in lowercase: LOGO.PNG is an image')
def _():
    m = org()
    for name, want in [('holiday_photo.jpg', 'Images'), ('LOGO.PNG', 'Images'), ('budget.CSV', 'Documents'),
                       ('meeting.notes.2026.txt', 'Documents'), ('voice_memo.wav', 'Audio'),
                       ('VID_20261102_183001.mp4', 'Videos'), ('script.py', 'Code'),
                       ('old_projects.zip', 'Archives')]:
        got = m.category_for(Path(name))
        expect(got == want, f'category_for({name!r}) should be {want!r}, got {short(got)}')


@check('TODO 1: no extension or an unknown one goes to Other, and the folders come from CATEGORIES')
def _():
    m = org()
    for name in ('LICENSE', 'diagram.xyz'):
        got = m.category_for(Path(name))
        expect(got == m.OTHER, f'category_for({name!r}) should be OTHER ({m.OTHER!r}), got {short(got)}')
    m.CATEGORIES['Drawings'] = ['.xyz']
    got = m.category_for(Path('diagram.xyz'))
    expect(got == 'Drawings', 'with .xyz added to CATEGORIES under Drawings, diagram.xyz should go to Drawings: '
           f'read the folders from CATEGORIES instead of writing them in your code. Got {short(got)}')


@check(f'TODO 2: files_to_sort() lists the {LOOSE} loose files, without sub-folders or hidden files')
def _():
    m = org()
    files = m.files_to_sort(practice())
    expect(isinstance(files, list) and all(isinstance(p, Path) for p in files),
           f'files_to_sort() should return a list of Path objects, got {short(files)}')
    names = [p.name for p in files]
    expect('.settings' not in names, 'leave out hidden files such as .settings')
    expect(not {'Images', 'Documents'} & set(names), 'leave out the sub-folders Images and Documents')
    expect(len(names) == LOOSE, f'expected {LOOSE} files, got {len(names)}')
    expect(names == sorted(names, key=str.lower), f'sort the files by name, ignoring capitals: {short(names)}')


@check('TODO 2: an empty folder gives an empty list')
def _():
    empty = workdir() / 'empty'
    empty.mkdir()
    got = org().files_to_sort(empty)
    expect(got == [], f'expected [], got {short(got)}')


@check('TODO 3: free_name() keeps a free name, and numbers a taken one: logo (2).png, logo (3).png')
def _():
    m = org()
    folder = workdir() / 'Images'
    folder.mkdir()
    got = m.free_name(folder, 'photo.jpg', set())
    expect(got == 'photo.jpg', f'a free name should stay as it is, got {short(got)}')
    (folder / 'logo.png').write_bytes(b'')
    got = m.free_name(folder, 'logo.png', set())
    expect(got == 'logo (2).png', f'with logo.png taken, expected logo (2).png, got {short(got)}')
    (folder / 'logo (2).png').write_bytes(b'')
    got = m.free_name(folder, 'logo.png', set())
    expect(got == 'logo (3).png', f'with logo.png and logo (2).png taken, expected logo (3).png, got {short(got)}')
    got = m.free_name(workdir() / 'Videos', 'clip.mp4', set())
    expect(got == 'clip.mp4', f'a folder that does not exist yet has every name free, got {short(got)}')


@check('TODO 3: names are compared in lowercase, and names given out in this run count as taken')
def _():
    m = org()
    folder = workdir() / 'Images'
    folder.mkdir()
    (folder / 'logo.png').write_bytes(b'')
    got = m.free_name(folder, 'LOGO.PNG', set())
    expect(got == 'LOGO (2).PNG', f'logo.png is there, so LOGO.PNG should become LOGO (2).PNG, got {short(got)}')
    taken = set()
    first = m.free_name(folder, 'chart.png', taken)
    second = m.free_name(folder, 'chart.png', taken)
    expect(first == 'chart.png' and second == 'chart (2).png', 'two files named chart.png in one run should '
           f'become chart.png and chart (2).png, got {first!r} and {second!r}')
    expect('chart.png' in taken, 'add the lowercase name you chose to taken')


@check('TODO 4: plan_moves() plans every loose file into its sub-folder, renaming LOGO.PNG and notes.txt')
def _():
    m = org()
    folder = practice()
    before = every_file(folder)
    moves = m.plan_moves(folder)
    expect(len(moves) == LOOSE, f'expected {LOOSE} moves, got {len(moves)}')
    plan = {source.name: target for source, target in moves}
    for name, want in [('app.js', 'Code/app.js'), ('LICENSE', f'{m.OTHER}/LICENSE'),
                       ('LOGO.PNG', 'Images/LOGO (2).PNG'), ('notes.txt', 'Documents/notes (2).txt'),
                       ('report_final (1).pdf', 'Documents/report_final (1).pdf')]:
        got = plan.get(name)
        expect(got == folder / want, f'{name} should go to {want}, got {short(got)}')
    expect(every_file(folder) == before, 'plan_moves() should only plan: it moved or changed files')


@check('TODO 4: two files that would get the same name in one run get different names')
def _():
    m = org()
    folder = workdir() / 'clash'
    (folder / 'Images').mkdir(parents=True)
    for name in ('Images/logo.png', 'logo.png', 'logo (2).png'):
        (folder / name).write_bytes(b'')
    targets = sorted(t.name for _, t in m.plan_moves(folder))
    expect(targets == ['logo (2).png', 'logo (3).png'], 'with Images/logo.png there, loose logo.png and '
           f'logo (2).png should go to logo (2).png and logo (3).png, got {targets}')


@check('TODO 5: a dry run prints every planned move and changes nothing')
def _():
    m = org()
    folder = practice()
    before = every_file(folder)
    result, said = quietly(m.apply_moves, m.plan_moves(folder), None)
    expect(every_file(folder) == before, 'a dry run should not move anything')
    expect(said.count('would move') == LOOSE, f'expected {LOOSE} lines with "would move", got '
           f'{said.count("would move")}')
    expect('LOGO.PNG -> Images/LOGO (2).PNG' in said, 'the dry run should show LOGO.PNG -> Images/LOGO (2).PNG')


@check('TODO 5: a real run moves every file, makes the folders, loses nothing and logs each move')
def _():
    m = org()
    folder = practice()
    before = len(every_file(folder))
    log = m.Log(folder.parent / 'test-log.txt')
    result, said = quietly(m.apply_moves, m.plan_moves(folder), log)
    expect(result == (LOOSE, 0), f'expected ({LOOSE}, 0) back: files moved and errors, got {short(result)}')
    loose = [p.name for p in folder.iterdir() if p.is_file()]
    expect(loose == ['.settings'], f'only .settings should be left loose, found {short(loose)}')
    expect(len(every_file(folder)) == before, 'the number of files changed: something was overwritten or lost')
    expect((folder / 'Images' / 'logo.png').is_file() and (folder / 'Images' / 'LOGO (2).PNG').is_file(),
           'Images should have both logo.png and LOGO (2).PNG')
    lines = log.path.read_text(encoding='utf-8').splitlines() if log.path.exists() else []
    moved = [line for line in lines if ' MOVED ' in line]
    expect(len(moved) == LOOSE, f'expected {LOOSE} MOVED lines in the log, got {len(moved)}')


@check('TODO 5: a file that cannot be moved is logged as an ERROR, and the others still move')
def _():
    m = org()
    folder = practice()
    moves = m.plan_moves(folder)
    gone = moves[0][0]
    gone.unlink()                    # the file disappears between the plan and the move
    log = m.Log(folder.parent / 'test-log.txt')
    result, said = quietly(m.apply_moves, moves, log)
    expect(result == (LOOSE - 1, 1), f'expected ({LOOSE - 1}, 1) back, got {short(result)}')
    text = log.path.read_text(encoding='utf-8') if log.path.exists() else ''
    expect(f'ERROR  {gone.name}' in text, f'the log should have an ERROR line for {gone.name}:\n{text}')


@check('The whole program: a dry run, a real run, then a second run that finds nothing to sort')
def _():
    m = org()
    folder = practice()
    log = folder.parent / 'run-log.txt'
    code, said = quietly(m.main, [str(folder), '--dry-run', '--log', str(log)])
    expect(code == 0 and not log.exists(), 'the dry run should end with 0 and write no log')
    code, said = quietly(m.main, [str(folder), '--log', str(log)])
    expect(code == 0 and f'Moved {LOOSE} of {LOOSE}' in said, f'the real run should move every file:\n{said}')
    text = log.read_text(encoding='utf-8')
    expect(' START ' in text and ' END ' in text, 'the log should have the START and END lines of the run')
    code, said = quietly(m.main, [str(folder), '--log', str(log)])
    expect('Nothing to sort' in said, f'a second run should find nothing to sort:\n{said}')

# ---------------------------------------------------------------- run them
if __name__ == '__main__':
    say('Checking your code\n')
    for name, fn in CHECKS:
        err = run_one(fn)
        results.append(err is None)
        say(f'  {"PASS" if err is None else "FAIL"}  {name}')
        if err is not None:
            say(f'        {explain(err)}')
    passed = sum(results)
    say(f'\n{passed} of {len(results)} checks passed.')
    if passed == len(results):
        say('Your code does everything the checker tests. Now work through the test plan in the guide.')
    OUT.flush()
    os._exit(0 if passed == len(results) else 1)
