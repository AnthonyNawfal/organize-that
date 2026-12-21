from pathlib import Path
from rich.console import Console
from rich.markup import escape
from rich.table import Table
import shutil
import argparse
import json

CATEGORIES = {
    ".png": "Images",
    ".jpg": "Images",
    ".jpeg": "Images",
    ".gif": "Images",
    ".webp": "Images",
    ".svg": "Images",
    ".heic": "Images",
    ".docx": "Documents",
    ".txt": "Documents",
    ".pdf": "Documents",
    ".xlsx": "Spreadsheets",
    ".csv": "Spreadsheets",
    ".mp4": "Videos",
    ".mov": "Videos",
    ".mkv": "Videos",
    ".mp3": "Audio",
    ".wav": "Audio",
    ".aac": "Audio",
    ".zip": "Archives",
    ".rar": "Archives",
    ".7z": "Archives",
    ".exe": "Installers",
    ".msi": "Installers",
    ".py": "Code",
    ".js": "Code",
    ".html": "Code",
    ".msix": "Installers"
}

LOG_NAME = ".organize_that_log.json"
SKIP_SUFFIXES = {".crdownload", ".part", ".tmp"}
SKIP_NAMES = {"desktop.ini"}
console = Console()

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

def organize(folder: Path, dry_run: bool, verbose:bool, recheck: bool) -> None:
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
        final_path = unique_path(dest_folder / item.name)
        name = escape(item.name)
        new_name = escape(final_path.name)

        if dry_run:
            console.print(f"[yellow]DRY RUN[/yellow] {name} [dim]->[/dim] [cyan]{category}/[/cyan]{new_name}")
            would_move += 1
        else:
            dest_folder.mkdir(exist_ok=True)
            shutil.move(item, final_path)
            moves.append({"from": str(item), "to": str(final_path)})
            counts[category] = counts.get(category, 0) + 1
            console.print(f"[green]Moved[/green] {name} [dim]->[/dim] [cyan]{category}/[/cyan]{new_name}")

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
        try:
            current.parent.rmdir()
        except OSError:
            pass

    log_file.unlink()

def main() -> None:
    parser = argparse.ArgumentParser(description="Organize a folder by file type.")
    parser.add_argument("--folder", default=str(Path.home() / "Downloads"), help="folder to organize (default: your Downloads)",)
    parser.add_argument("--dry-run", action="store_true", help="preview without moving")
    parser.add_argument("--undo", action="store_true", help="undo the last run")
    parser.add_argument("--verbose", action="store_true", help="enable verbose output")
    parser.add_argument("--recheck", action="store_true", help="recheck the other for new files")
    parser.add_argument("--yes", action="store_true", help="skip the confirmation prompt")
    args = parser.parse_args()

    folder = Path(args.folder)
    if not folder.is_dir():
        console.print(f"[bold red]Error:[/bold red] {escape(str(folder))} is not a folder.")
        return

    if args.undo:
        undo(folder)
    else:
        if not args.dry_run and not args.yes:
            answer = input(f"Organnize {folder}? [y/N] ")
            if answer.lower() != "y":
                console.print("Cancelled.")
                return
        organize(folder, args.dry_run, args.verbose, args.recheck)
        

