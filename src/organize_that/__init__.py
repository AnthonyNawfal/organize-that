from pathlib import Path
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
    ".zip": "Archives",
    ".rar": "Archives",
    ".7z": "Archives",
    ".exe": "Installers",
    ".msi": "Installers",
    ".py": "Code",
    ".js": "Code",
    ".html": "Code"
}

LOG_NAME = ".organize_that_log.json"
SKIP_SUFFIXES = {".crdownload", ".part", ".tmp"}
SKIP_NAMES = {"desktop.ini"}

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

def organize(folder: Path, dry_run: bool, verbose:bool) -> None:
    moves = []
    skipped = 0
    would_move = 0
    for item in list(folder.iterdir()):
        if should_skip(item):
            if  verbose:
                print(f"Verbose:Skipped {item.name}")
            skipped += 1
            continue
        category = get_category(item)
        dest_folder = folder / category
        final_path = unique_path(dest_folder / item.name)

        if dry_run:
            print(f"[dry run] Would move {item.name} -> {category}/{final_path.name}")
            would_move += 1
        else:
            dest_folder.mkdir(exist_ok=True)
            shutil.move(item, final_path)
            moves.append({"from": str(item), "to": str(final_path)})
            print(f"Moved {item.name} -> {category}/{final_path.name}")

    if dry_run:
        print(f"Dry run: {would_move} files would move, {skipped} skipped.")
    elif moves:
        log_file = folder / LOG_NAME
        log_file.write_text(json.dumps(moves, indent=2))
        print(f"Done. Moved {len(moves)} files, skipped {skipped} files. Undo with --undo.")
    elif not dry_run:
        print(f"Nothing to move. Skipped {skipped} files.")

def undo(folder: Path) -> None:
    log_file = folder / LOG_NAME
    if not log_file.exists():
        print("Nothing to undo.")
        return

    moves = json.loads(log_file.read_text())
    for move in reversed(moves):
        current = Path(move["to"])
        original = Path(move["from"])
        if not current.exists():
            continue
        target = unique_path(original)
        shutil.move(current, target)
        print(f"Restored {target.name}")
        try:
            current.parent.rmdir()
        except OSError:
            pass

    log_file.unlink()

def main() -> None:
    parser = argparse.ArgumentParser(description="Organize a folder by file type.")
    parser.add_argument("--folder", default="test_downloads", help="folder to organize")
    parser.add_argument("--dry-run", action="store_true", help="preview without moving")
    parser.add_argument("--undo", action="store_true", help="undo the last run")
    parser.add_argument("--verbose", action="store_true", help="enable verbose output")
    args = parser.parse_args()

    folder = Path(args.folder)
    if not folder.is_dir():
        print(f"Error: {folder} is not a folder.")
        return

    if args.undo:
        undo(folder)
    else:
        organize(folder, args.dry_run, args.verbose)
        

