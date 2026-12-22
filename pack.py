"""Build the portable skill archive without changing any installed agent."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
FILES = ["SKILL.md", "setup.py", "clipkit.py", "kinetic.py", "panels.py", "soundtrack.py", "pack.py"]
FOLDERS = ("styles", "sfx", "examples", "music")


def build():
    files = [ROOT / name for name in FILES]
    for folder in FOLDERS:
        files.extend(sorted(p for p in (ROOT / folder).rglob("*")
                            if p.is_file() and not p.name.startswith(".")
                            and "__pycache__" not in p.parts and p.suffix != ".pyc"))
    target = ROOT / "podcast-clips-skill.zip"
    temp = target.with_suffix(".zip.part")
    with ZipFile(temp, "w", ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, "podcast-clips/" + path.relative_to(ROOT).as_posix())
    temp.replace(target)
    print(target, len(files), "files")


if __name__ == "__main__":
    build()
