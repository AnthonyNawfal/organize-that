from pathlib import Path
import shutil
import argparse

CATEGORIES = {
    ".png": "Images",
    ".jpg": "Images",
    ".txt": "Documents",
    ".pdf": "Documents",
    ".mp4": "Videos",
    ".zip": "Archives",
}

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
    for item in list(folder.iterdir()):
        if not item.is_file():
            continue
        category = CATEGORIES.get(item.suffix.lower(), "Other")
        dest_folder = folder / category
        final_path = unique_path(dest_folder / item.name)

        if dry_run:
            print(f"[dry run] Would move {item.name} -> {category}/{final_path.name}")
        else:
            dest_folder.mkdir(exist_ok=True)
            shutil.move(item, final_path)
            print(f"Moved {item.name} -> {category}/{final_path.name}")

def main() -> None:
    parser = argparse.ArgumentParser(description="Organize a folder by file type.")
    parser.add_argument("--folder", default="test_downloads", help="folder to organize")
    parser.add_argument("--dry-run", action="store_true", help="preview without moving")
    args = parser.parse_args()

    folder = Path(args.folder)
    if not folder.is_dir():
        print(f"Error: {folder} is not a folder.")
        return

    organize(folder, args.dry_run)
        

