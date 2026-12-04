"""One-time setup for the Podcast Clip Engine. Safe to run again (skips what is already there).

  python setup.py            -> check + install everything
  python setup.py --check    -> only report what is missing

Installs / checks:
  1. FFmpeg 8+ "full" build with the built-in whisper filter (Windows: winget Gyan.FFmpeg, ~200 MB)
  2. Python packages: numpy scipy pillow opencv-python-headless soundfile (~120 MB)
  3. Whisper speech model ggml-base.en.bin (142 MB) -> models/
  4. Fonts: Segoe UI Black + Impact (built into Windows); on other systems downloads
     Montserrat Black + Anton (free Google Fonts, ~1 MB) -> fonts/
"""
import os, sys, shutil, subprocess, hashlib, urllib.request, platform
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = "--check" in sys.argv
MODEL = os.path.join(HERE, "models", "ggml-base.en.bin")
MODEL_URL = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.en.bin"
MODEL_SIZE, MODEL_SHA1 = 147964211, "137c40403d78fd54d454da0f9bd998f78703390c"
PKGS = {"numpy": "numpy", "scipy": "scipy", "PIL": "pillow", "cv2": "opencv-python-headless", "soundfile": "soundfile"}
FONT_URLS = {"Montserrat-Black.ttf": "https://github.com/google/fonts/raw/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf",
             "Anton-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/anton/Anton-Regular.ttf"}
ok = True

def say(m): print(m, flush=True)

def ffmpeg_ok():
    exe = shutil.which("ffmpeg")
    if not exe: return False, "ffmpeg not found"
    f = subprocess.run([exe, "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    if " whisper " not in f: return False, "ffmpeg found but it has no whisper filter (need FFmpeg 8+ full build)"
    return True, exe

r, msg = ffmpeg_ok()
if r: say(f"[ok] ffmpeg with whisper: {msg}")
else:
    say(f"[missing] {msg}")
    if not CHECK:
        if platform.system() == "Windows":
            say("Installing FFmpeg full build with winget (about 200 MB)...")
            subprocess.run(["winget", "install", "-e", "--id", "Gyan.FFmpeg", "--accept-source-agreements", "--accept-package-agreements"])
            say("Close and reopen the terminal so the new ffmpeg is on PATH, then run setup.py again.")
        elif platform.system() == "Darwin":
            subprocess.run(["brew", "install", "ffmpeg"])
        else:
            say("Install FFmpeg 8+ built with whisper (e.g. a recent static 'full' build) and put it on PATH.")
    ok = False

miss = []
for mod, pip in PKGS.items():
    try: __import__(mod)
    except Exception: miss.append(pip)
if not miss: say("[ok] python packages")
else:
    say(f"[missing] python packages: {' '.join(miss)}")
    if not CHECK:
        subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", *miss], check=False)

def sha1(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

if os.path.exists(MODEL) and os.path.getsize(MODEL) == MODEL_SIZE:
    say("[ok] whisper model")
else:
    say("[missing] whisper model (142 MB)")
    if CHECK: ok = False
    else:
        os.makedirs(os.path.dirname(MODEL), exist_ok=True)
        N = 8; step = MODEL_SIZE // N + 1     # 8 parallel parts: much faster on slow internet
        def part(i):
            a, b = i * step, min(MODEL_SIZE, (i + 1) * step) - 1; p = f"{MODEL}.p{i}"
            for _ in range(80):
                have = os.path.getsize(p) if os.path.exists(p) else 0
                if have >= b - a + 1: return
                req = urllib.request.Request(MODEL_URL, headers={"Range": f"bytes={a+have}-{b}", "User-Agent": "clip-engine"})
                try:
                    with urllib.request.urlopen(req, timeout=60) as r, open(p, "ab") as f:
                        while True:
                            c = r.read(1 << 16)
                            if not c: break
                            f.write(c)
                except Exception: pass
        say("Downloading in 8 parts...")
        with ThreadPoolExecutor(N) as ex: list(ex.map(part, range(N)))
        with open(MODEL, "wb") as o:
            for i in range(N):
                with open(f"{MODEL}.p{i}", "rb") as f: o.write(f.read())
                os.remove(f"{MODEL}.p{i}")
        if sha1(MODEL) != MODEL_SHA1:
            os.remove(MODEL); say("[error] model download damaged, run setup.py again"); ok = False
        else: say("[ok] whisper model downloaded")

if platform.system() == "Windows" and os.path.exists(r"C:\Windows\Fonts\seguibl.ttf") and os.path.exists(r"C:\Windows\Fonts\impact.ttf"):
    say("[ok] fonts (Segoe UI Black + Impact)")
else:
    fd = os.path.join(HERE, "fonts"); os.makedirs(fd, exist_ok=True)
    for n, u in FONT_URLS.items():
        p = os.path.join(fd, n)
        if os.path.exists(p): continue
        say(f"[missing] font {n}")
        if not CHECK: urllib.request.urlretrieve(u, p)
    say("[ok] fonts folder")

say("READY" if ok else "NOT READY: fix the lines marked above, then run setup.py again")

