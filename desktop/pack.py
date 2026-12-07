#!/usr/bin/env python3
"""把桌面版打成网页可下载的 zip。在仓库根目录或本目录都能跑。"""

import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEST = ROOT / "public" / "file-organizer.zip"
PREFIX = "file-organizer"
INCLUDE = [
    HERE / "file-organizer.py",
    HERE / "requirements.txt",
    HERE / "README.txt",
]


def main() -> None:
    DEST.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(DEST, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in INCLUDE:
            archive.write(path, f"{PREFIX}/{path.name}")
        for path in sorted((HERE / "file_organizer").rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            archive.write(path, f"{PREFIX}/file_organizer/{path.name}")
    print(DEST)


if __name__ == "__main__":
    main()
