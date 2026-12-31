"""Check the current Python environment first. Only repair missing components on request."""
import argparse
import hashlib
import importlib
import importlib.util
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parent
PACKAGES = {"numpy":"numpy","scipy":"scipy","PIL":"pillow",
            "cv2":"opencv-python-headless","soundfile":"soundfile"}
WHISPER = ("ggml-base.en.bin","sha1","137c40403d78fd54d454da0f9bd998f78703390c",
           "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.en.bin")


def valid(path, spec):
    if not path.is_file():
        return False
    digest = hashlib.new(spec[1])
    with path.open("rb") as src:
        for block in iter(lambda: src.read(1024*1024), b""):
            digest.update(block)
    return digest.hexdigest() == spec[2]


def model(spec, check, sources):
    dest = ROOT/"models"/spec[0]
    if valid(dest,spec):
        print("[ok]",dest)
        return True
    for folder in sources:
        source = Path(folder).expanduser()/spec[0]
        if valid(source,spec):
            print("[available locally]",source)
            if check:
                print("Run setup with the same --models-from paths without --check to copy it.")
                return False
            dest.parent.mkdir(exist_ok=True)
            shutil.copy2(source,dest)
            return True
    print("[missing or invalid]",dest)
    if check:
        return False
    dest.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        part = Path(tmp)/spec[0]
        with urllib.request.urlopen(spec[3],timeout=120) as src, part.open("wb") as out:
            shutil.copyfileobj(src,out)
        if not valid(part,spec):
            print("[error] Incomplete or incorrect model. Existing files preserved.")
            return False
        os.replace(part,dest)
    return True


def programs(check):
    missing = []
    for tool in ("ffmpeg","ffprobe"):
        path = shutil.which(tool)
        if not path:
            missing.append(tool)
            continue
        args = ["-hide_banner","-filters"] if tool=="ffmpeg" else ["-version"]
        result = subprocess.run([path,*args],capture_output=True)
        if result.returncode or (tool=="ffmpeg" and b" whisper " not in result.stdout):
            print("[incompatible]",path,"Check PATH and use a full FFmpeg build with whisper.")
            return False
        print("[ok]",path)
    if not missing:
        return True
    print("[missing]",", ".join(missing))
    if not check and len(missing)==2:
        if platform.system()=="Windows" and shutil.which("winget"):
            subprocess.run(["winget","install","-e","--id","Gyan.FFmpeg","--accept-source-agreements","--accept-package-agreements"])
        elif platform.system()=="Darwin" and shutil.which("brew"):
            subprocess.run(["brew","install","ffmpeg"])
    print("Locate the missing binary in your existing full build first. Refresh PATH and check again.")
    return False


def packages(check):
    deps = dict(PACKAGES)
    missing = []
    good = True
    for mod,dist in deps.items():
        if importlib.util.find_spec(mod) is None:
            missing.append(dist)
            continue
        try:
            importlib.import_module(mod)
            print("[ok]",mod)
        except Exception as exc:
            print("[broken]",mod,exc,"Check interpreter and native libraries before repair.")
            good = False
    if missing:
        print("[missing]", *missing)
        if check:
            return False
        subprocess.run([sys.executable,"-m","pip","install",*missing],check=True)
        # New packages may need a fresh interpreter to load native libraries.
        return subprocess.run([sys.executable,"-c","import "+",".join(deps)]).returncode==0 and good
    return good


def assets():
    paths = [ROOT / name for name in ("clipkit.py","soundtrack.py")]
    paths += [ROOT/"music"/(n+".mp3") for n in ("after-hours","paper-lantern","still-water","soft-focus")]
    paths += [ROOT/"styles"/"clean-podcast-style"/"fonts"/("Montserrat-"+w+".ttf") for w in ("Black","Bold")]
    missing = [str(p) for p in paths if not p.is_file() or not p.stat().st_size]
    if len(list((ROOT/"sfx").glob("*.wav"))) < 9:
        missing.append("sfx/*.wav")
    if missing:
        print("[incomplete skill] Restore from the full ZIP:",*missing)
        return False
    print("[ok] renderer, fonts, music and SFX")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",help="Read-only. Do not install or download.")
    parser.add_argument("--models-from",action="append",default=[],metavar="DIR",
                        help="Reuse verified models from an existing directory. Repeat for more folders.")
    args=parser.parse_args()
    if sys.version_info < (3,10):
        print("Select Python 3.10 or newer.")
        return 1
    print("Python",sys.executable,sys.version.split()[0])
    tests=[programs(args.check),packages(args.check),assets()]
    for spec in [WHISPER]:
        try:
            tests.append(model(spec,args.check,args.models_from))
        except OSError as exc:
            print("[error]",exc)
            tests.append(False)
    print("READY" if all(tests) else "NOT READY. Fix reported items and rerun --check.")
    return int(not all(tests))


if __name__=="__main__":
    sys.exit(main())
