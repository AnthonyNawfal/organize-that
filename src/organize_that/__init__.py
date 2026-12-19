from pathlib import Path
import shutil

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

def main() -> None:
    folder = Path("test_downloads")
    for item in list(folder.iterdir()):
        if not item.is_file():
            continue
        category = CATEGORIES.get(item.suffix.lower(), "Other")
        dest_folder = folder / category
        dest_folder.mkdir(exist_ok=True)
        final_path = unique_path(dest_folder / item.name)
        shutil.move(item, final_path)
        print(f"Moved {item.name} -> {category}/")
        print(f"{item.name} would go to {category}/")
