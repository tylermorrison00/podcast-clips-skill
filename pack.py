"""Install the skill for Claude Code on this PC and rebuild the shareable zip (run after every change)."""
import os, shutil, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); HOME = os.path.expanduser("~")
FILES = ["SKILL.md", "setup.py", "clipkit.py", "pack.py"]
SKILL = os.path.join(HOME, ".claude", "skills", "podcast-clips")
OUT = os.path.join(HOME, "Downloads", "Claude Videos", "Skill files"); os.makedirs(OUT, exist_ok=True)
items = [(f, os.path.join(HERE, f)) for f in FILES]
for r, ds, fs in os.walk(os.path.join(HERE, "examples")):
    for f in fs: items.append((os.path.relpath(os.path.join(r, f), HERE).replace("\\", "/"), os.path.join(r, f)))
# installed copy (code + example, not the big model or work files)
for arc, src in items:
    dst = os.path.join(SKILL, arc); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)
zp = os.path.join(OUT, "podcast-clips-skill.zip")
with zipfile.ZipFile(zp + ".part", "w", zipfile.ZIP_DEFLATED) as z:
    for arc, src in items: z.write(src, "podcast-clips/" + arc)
os.replace(zp + ".part", zp)
print("installed:", SKILL); print("zip:", zp, os.path.getsize(zp) // 1024, "KB,", len(items), "files")
