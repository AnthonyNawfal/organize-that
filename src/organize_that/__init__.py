from pathlib import Path
import shutil
import argparse
import json

CATEGORIES = {
    ".png": "Images",
    ".jpg": "Images",
    ".txt": "Documents",
    ".pdf": "Documents",
    ".mp4": "Videos",
    ".zip": "Archives",
}

LOG_NAME = "organize_that_log.json"

def unique_path(dest: Path) -> Path:
    if not dest.exists():
        return dest
    counter = 1
    while True:
        candidate = dest.with_name(f"{dest.stem} ({counter}){dest.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1

def organize(folder: Path, dry_run: bool = False) -> None:
    moves = []
    for item in list(folder.iterdir()):
        if not item.is_file() or item.name == LOG_NAME:
            continue
        category = CATEGORIES.get(item.suffix.lower(), "Other")
        dest_folder = folder / category
        final_path = unique_path(dest_folder / item.name)

        if dry_run:
            print(f"[dry run] Would move {item.name} -> {category}/{final_path.name}")
        else:
            dest_folder.mkdir(exist_ok=True)
            shutil.move(item, final_path)
            moves.append({"from": str(item), "to": str(final_path)})
            print(f"Moved {item.name} -> {category}/{final_path.name}")

    if moves:
        log_file = folder / LOG_NAME
        log_file.write_text(json.dumps(moves, indent=2))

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
    args = parser.parse_args()

    folder = Path(args.folder)
    if not folder.is_dir():
        print(f"Error: {folder} is not a folder.")
        return

    if args.undo:
        undo(folder)
    else:
        organize(folder, args.dry_run)
        

