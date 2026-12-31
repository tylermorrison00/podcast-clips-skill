"""Original, quiet podcast music. Selection is local to this skill installation."""
from pathlib import Path
import sqlite3
import subprocess
import numpy as np

TRACKS = ("after-hours", "paper-lantern", "still-water", "soft-focus")
ROOT = Path(__file__).resolve().parent


def select(name, requested="auto", root=ROOT):
    if requested != "auto" and requested not in TRACKS:
        raise ValueError(f"Unknown music.track {requested!r}. Choose auto or {TRACKS}")
    folder = Path(root) / "work"
    folder.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(folder / "music-history.sqlite3", timeout=15)
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS picks (id INTEGER PRIMARY KEY, clip TEXT UNIQUE, track TEXT)")
            old = db.execute("SELECT track FROM picks WHERE clip=?", (name,)).fetchone()
            if old and (requested == "auto" or requested == old[0]):
                return old[0]
            last = db.execute("SELECT track FROM picks ORDER BY id DESC LIMIT 1").fetchone()
            if requested == "auto":
                requested = TRACKS[(TRACKS.index(last[0])+1) % len(TRACKS)] if last else TRACKS[0]
            db.execute("INSERT OR REPLACE INTO picks(clip,track) VALUES(?,?)", (name, requested))
            return requested
    finally:
        db.close()


def bed(name, options, frames, rate, root=ROOT):
    track = select(name, options.get("track", "auto"), root)
    path = Path(root) / "music" / (track+".mp3")
    audio = subprocess.check_output([
        "ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", str(path),
        "-t", str((frames+1)/rate), "-ar", str(rate), "-ac", "1", "-f", "f32le", "-"
    ])
    x = np.frombuffer(audio, "<f4")[:frames].copy()
    if len(x) != frames:
        raise ValueError(f"Incomplete music decode for {path}")
    for tail, seconds in [(False, .55), (True, 2.2)]:
        n = min(int(seconds * rate), len(x)//2)
        if n:
            fade = np.linspace(0, 1, n)
            if tail:
                x[-n:] *= fade[::-1]
            else:
                x[:n] *= fade
    print("Music:", track, flush=True)
    return x
