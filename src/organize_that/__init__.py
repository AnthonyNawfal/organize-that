from pathlib import Path
from rich.console import Console
from rich.markup import escape
from rich.table import Table
import shutil
import argparse
import json 
import re
from PIL import Image
from mutagen import File as AudioFile


console = Console()

DEFAULT_CATEGORIES = {
    "Images": [".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".heic", ".tiff"],
    "Documents": [".docx", ".txt", ".pdf"],
    "Spreadsheets": [".xlsx", ".csv"],
    "Videos": [".mp4", ".mov", ".mkv"],
    "Audio": [".mp3", ".wav", ".aac", ".flac", ".m4a", ".ogg"],
    "Archives": [".zip", ".rar", ".7z"],
    "Installers": [".exe", ".msi", ".msix"],
    "Code": [".py", ".js", ".html"],
    "Book": [".epub", ".mobi"],
}

CONFIG_PATH = Path.home() / ".organize_that_config.json"

def load_categories() -> dict[str, str]:
    data = DEFAULT_CATEGORIES
    if CONFIG_PATH.exists():
        try:
            data = json.loads(CONFIG_PATH.read_text())
        except json.JSONDecodeError:
            console.print("[bold red]Config file is broken, using defaults.[/bold red]")

    lookup = {}
    for category, extensions in data.items():
        for ext in extensions:
            lookup[ext.lower()] = category
    return lookup

CATEGORIES = load_categories()

LOG_NAME = ".organize_that_log.json"
SKIP_SUFFIXES = {".crdownload", ".part", ".tmp"}
SKIP_NAMES = {"desktop.ini"}
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".tiff", ".webp"}
AUDIO_SUFFIXES = {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".aac"}

def get_category(item: Path) -> str:
    if item.name.lower().startswith("screenshot"):
        return "Screenshots"
    return CATEGORIES.get(item.suffix.lower(), "Other")

def should_skip(item: Path) -> bool:
    if not item.is_file():
        return True
    if item.name.startswith("."):
        return True
    if item.name.lower() in SKIP_NAMES:
        return True
    return item.suffix.lower() in SKIP_SUFFIXES
    

def unique_path(dest: Path) -> Path:
    if not dest.exists():
        return dest
    counter = 1
    while True:
        candidate = dest.with_name(f"{dest.stem} ({counter}){dest.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1

def plural(count: int) -> str:
    word = "file" if count == 1 else "files"
    return f"{count} {word}"

def collect_items(folder: Path, recheck: bool) -> list[Path]:
    items = list(folder.iterdir())
    other = folder / "Other"
    if recheck and other.is_dir():
        items += list(other.iterdir())
    return items

def count_movable(folder: Path, recheck: bool) -> int:
    count = 0
    for item in collect_items(folder, recheck):
        if should_skip(item):
            continue
        if item.parent == folder / "Other" and get_category(item) == "Other":
            continue
        count += 1
    return count

def safe_name(text: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*]', "", text).strip().strip(".")
    return cleaned[:50]

def get_subfolder(item: Path) -> str | None:
    suffix = item.suffix.lower()
    try:
        if suffix in IMAGE_SUFFIXES:
            with Image.open(item) as img:
                exif = img.getexif()
                taken = exif.get_ifd(0x8769).get(36867) or exif.get(306)
            if taken:
                return str(taken)[:7].replace(":", "-")
        elif suffix in AUDIO_SUFFIXES:
            audio = AudioFile(item, easy=True)
            if audio is not None and audio.get("artist"):
                return safe_name(audio["artist"][0]) or None
    except Exception:
        return None

def organize(folder: Path, dry_run: bool, verbose:bool, recheck: bool, deep: bool) -> None:
    moves = []
    skipped = 0
    would_move = 0
    counts = {}
    for item in collect_items(folder, recheck):
        if should_skip(item):
            if  verbose:
                console.print(f"[dim]Skipped {escape(item.name)}[/dim]")
            skipped += 1
            continue
        category = get_category(item)
        if item.parent == folder / "Other" and category == "Other": 
            continue
        dest_folder = folder / category
        if deep:
            sub = get_subfolder(item)
            if sub:
                dest_folder = dest_folder / sub
        final_path = unique_path(dest_folder / item.name)
        name = escape(item.name)
        new_name = escape(final_path.name)
        shown = escape(dest_folder.relative_to(folder).as_posix())

        if dry_run:
            console.print(f"[yellow]DRY RUN[/yellow] {name} [dim]->[/dim] [cyan]{shown}/[/cyan]{new_name}")
            would_move += 1
        else:
            try:
                dest_folder.mkdir(parents=True, exist_ok=True)
                shutil.move(item, final_path)
            except OSError as error:
                console.print(f"[red]Could not move[/red] {name}: {escape(str(error))}")
                continue
            moves.append({"from": str(item), "to": str(final_path)})
            (folder / LOG_NAME).write_text(json.dumps(moves, indent=2))
            counts[category] = counts.get(category, 0) + 1
            console.print(f"[green]Moved[/green] {name} [dim]->[/dim] [cyan]{shown}/[/cyan]{new_name}")

    if dry_run:
        console.print(f"[bold yellow]Dry run:[/bold yellow] {plural(would_move)} would move, {plural(skipped)} skipped.")
    elif moves:
        log_file = folder / LOG_NAME
        log_file.write_text(json.dumps(moves, indent=2))
        console.print(f"[bold green]Done.[/bold green] Moved {plural(len(moves))}, skipped {plural(skipped)}. Undo with --undo.")

        table = Table(title="Summary")
        table.add_column("Category")
        table.add_column("Files", justify="right")
        for cat, count in counts.items():
            table.add_row(cat, str(count))
        table.add_row("[bold]Total[/bold]", f"[bold]{len(moves)}[/bold]")
        console.print(table)
    else:
        console.print(f"[bold]Nothing to move.[/bold] Skipped {plural(skipped)}.")

def deepen(folder: Path, dry_run: bool) -> None:
    moves = []
    for category in ["Images", "Screenshots", "Audio"]:
        category_folder = folder / category
        if not category_folder.is_dir():
            continue
        for item in list(category_folder.iterdir()):
            if should_skip(item):
                continue
            sub = get_subfolder(item)
            if not sub:
                continue
            final_path = unique_path(category_folder / sub / item.name)
            shown = escape(final_path.relative_to(folder).as_posix())
            if dry_run:
                console.print(f"[yellow]DRY RUN[/yellow] {escape(item.name)} [dim]->[/dim] [cyan]{shown}[/cyan]")
                continue
            try:
                final_path.parent.mkdir(exist_ok=True)
                shutil.move(item, final_path)
            except OSError as error:
                console.print(f"[red]Could not move[/red] {escape(item.name)}: {escape(str(error))}")
                continue
            moves.append({"from": str(item), "to": str(final_path)})
            (folder / LOG_NAME).write_text(json.dumps(moves, indent=2))
            console.print(f"[green]Moved[/green] {escape(item.name)} [dim]->[/dim] [cyan]{shown}[/cyan]")
    if not dry_run:
        console.print(f"[bold green]Done.[/bold green] Moved {plural(len(moves))}")
def undo(folder: Path) -> None:
    log_file = folder / LOG_NAME
    if not log_file.exists():
        console.print("[bold]Nothing to undo.[/bold]")
        return

    moves = json.loads(log_file.read_text())
    for move in reversed(moves):
        current = Path(move["to"])
        original = Path(move["from"])
        if not current.exists():
            continue
        target = unique_path(original)
        shutil.move(current, target)
        console.print(f"[green]Restored[/green] {escape(target.name)}")
        parent = current.parent
        while parent != folder:
            try:
                parent.rmdir()
            except OSError:
                break
            parent = parent.parent

    log_file.unlink()

def init_config() -> None:
    if CONFIG_PATH.exists():
        console.print(f"Config already exists: {escape(str(CONFIG_PATH))}")
        return
    CONFIG_PATH.write_text(json.dumps(DEFAULT_CATEGORIES, indent=2))
    console.print(f"[green]Created[/green] {escape(str(CONFIG_PATH))}")

def list_categories() -> None: 
    grouped = {}
    for ext, category in CATEGORIES.items():
        grouped.setdefault(category, []).append(ext)

    table = Table(title="Categories")
    table.add_column("Category")
    table.add_column("Extensions")
    for category, extensions in grouped.items():
        table.add_row(category, " ".join(sorted(extensions)))
    console.print(table)

def main() -> None:
    parser = argparse.ArgumentParser(description="Organize a folder by file type.")
    parser.add_argument(
        "--folder",
        default=str(Path.home() / "Downloads"),
        help="folder to organize (default: your Downloads)",
    )
    parser.add_argument("--dry-run", action="store_true", help="preview without moving")
    parser.add_argument("--undo", action="store_true", help="undo the last run")
    parser.add_argument("--verbose", action="store_true", help="enable verbose output")
    parser.add_argument("--recheck", action="store_true", help="recheck the other for new files")
    parser.add_argument("--yes", action="store_true", help="skip the confirmation prompt")
    parser.add_argument("--init-config", action="store_true", help="create an editable config file")
    parser.add_argument("--list-categories", action="store_true", help="show the current rules")
    parser.add_argument("--deep", action="store_true", help="sort into subfolders using file meta data")
    parser.add_argument("--deepen", action="store_true", help="add subfolders to already sorted folders")
    args = parser.parse_args()

    if args.init_config:
        init_config()
        return

    if args.list_categories:
        list_categories()
        return

    folder = Path(args.folder).expanduser()
    if not folder.is_dir():
        console.print(f"[bold red]Error:[/bold red] {escape(str(folder))} is not a folder.")
        return

    if args.undo:
        undo(folder)
        return

    if args.deepen:
        deepen(folder, args.dry_run)
        return
    
    if not args.dry_run and not args.yes:
        count = count_movable(folder, args.recheck)
        if count == 0:
            console.print("[bold]Nothing to move.[/bold]")
            return
        answer = input(f"Organize {folder} ({plural(count)})? [y/N] ")
        if answer.strip().lower() != "y":
            console.print("Cancelled.")
            return
    organize(folder, args.dry_run, args.verbose, args.recheck, args.deep)
        

