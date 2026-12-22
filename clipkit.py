"""Podcast Clip Engine - turns a long podcast video into a finished 9:16 TikTok clip.

Commands (run from this folder; WORK = work/<clip name>):
  python clipkit.py transcribe VIDEO                 full transcript -> work/_<video>/transcript.txt (+ full.srt)
  python clipkit.py words VIDEO START LEN            word times + pauses for a window (to pick exact cut points)
  python clipkit.py shots VIDEO START LEN            camera cuts + a picture sheet with a grid (to find face x)
  python clipkit.py hear VIDEO START END             transcribe only that piece (check a cut edge)
  python clipkit.py cut CLIP.json                    builds the voice track, re-transcribes it, prints words + seg starts
  python clipkit.py preview CLIP.json T1 T2 ...      renders only those output seconds -> WORK/preview.png
  python clipkit.py render CLIP.json                 full render -> mp4 at clip["out"]
See SKILL.md for the clip.json format and the full workflow.
"""
import os, sys, re, json, math, subprocess, shutil, platform
import numpy as np, cv2, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.signal import butter, sosfilt

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "models", "ggml-base.en.bin").replace("\\", "/")
W, H, FPS, SR = 1080, 1920, 30, 48000

def font_paths():
    if os.path.exists(r"C:\Windows\Fonts\seguibl.ttf"):
        return (r"C:\Windows\Fonts\seguibl.ttf", r"C:\Windows\Fonts\impact.ttf",
                r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\georgiai.ttf")
    fd = os.path.join(HERE, "fonts"); f0 = os.path.join(fd, "Montserrat-Black.ttf")
    bundled = os.path.join(HERE,"styles","clean-podcast-style","fonts")
    if not os.path.isfile(f0):
        f0 = os.path.join(bundled,"Montserrat-Black.ttf")
    impact = os.path.join(fd,"Anton-Regular.ttf")
    return f0, impact if os.path.isfile(impact) else f0, f0, f0, f0
F, FI, FR, FB, FSI = font_paths()

def run(a, **k): return subprocess.run(a, check=True, **k)
def probe(v):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", v],
                       capture_output=True, text=True).stdout.strip().split(",")
    return int(o[0]), int(o[1])
def rel_model(cwd):  # ffmpeg filter args dislike drive letters -> pass a relative path
    return os.path.relpath(MODEL, cwd).replace("\\", "/")
def whisper(wav_or_video, out, cwd, fmt="srt", words=False, ss=None, t=None, pad=False):
    a = ["ffmpeg", "-v", "error", "-y"]
    if ss is not None: a += ["-ss", f"{ss:.3f}"]
    if t is not None: a += ["-t", f"{t:.3f}"]
    af = ("apad=pad_dur=2," if pad else "") + "aresample=16000,whisper=model=" + rel_model(cwd) + \
         ":language=en:use_gpu=false:queue=30" + (":max_len=1" if words else "") + f":destination={out}:format={fmt}"
    run(a + ["-i", wav_or_video, "-vn", "-af", af, "-f", "null", "-"], cwd=cwd)
def srt(path):
    t = open(path, encoding="utf-8", errors="replace").read()
    g = lambda s: int(s[:2]) * 3600 + int(s[3:5]) * 60 + float(s[6:].replace(",", "."))
    return [(g(m[1]), g(m[2]), m[3].strip()) for m in re.finditer(r"(\d+:\d+:[\d,]+) --> (\d+:\d+:[\d,]+)\s*\n(.*)", t)]
def silences(wav, ss=None, t=None, d=0.25):
    a = ["ffmpeg", "-hide_banner"] + (["-ss", str(ss)] if ss is not None else []) + (["-t", str(t)] if t else []) + \
        ["-i", wav, "-af", f"silencedetect=n=-32dB:d={d}", "-f", "null", "-"]
    e = subprocess.run(a, capture_output=True, text=True).stderr
    s = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", e)]; en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", e)]
    return list(zip(s, en))

# ------------------------------------------------------------------ analysis commands
def wdir(name):
    p = os.path.join(HERE, "work", name); os.makedirs(p, exist_ok=True); return p
def cmd_transcribe(v):
    d = wdir("_" + re.sub(r"\W+", "_", os.path.splitext(os.path.basename(v))[0]))
    run(["ffmpeg", "-v", "error", "-y", "-i", v, "-vn", "-ac", "1", "-ar", "16000", "pod.wav"], cwd=d)
    whisper("pod.wav", "full.srt", d)
    out, last = [], -99
    for a, b, x in srt(os.path.join(d, "full.srt")):
        if a - last >= 20: out.append(f"\n[{int(a//60)}:{int(a%60):02}] "); last = a
        out.append(x + " ")
    open(os.path.join(d, "transcript.txt"), "w", encoding="utf-8").write("".join(out))
    print("transcript:", os.path.join(d, "transcript.txt"))
def cmd_words(v, s, l):
    d = wdir("_tmp"); s, l = float(s), float(l)
    run(["ffmpeg", "-v", "error", "-y", "-ss", str(s), "-t", str(l), "-i", v, "-vn", "-ac", "1", "-ar", "16000", "w.wav"], cwd=d)
    whisper("w.wav", "w.srt", d, words=True)
    print("WORDS (seconds from START; whisper can be ~0.5-1 s late, trust the pauses more):")
    print(" ".join(f"{a:.2f}|{x}" for a, b, x in srt(os.path.join(d, "w.srt"))))
    print("PAUSES (start-end):", " ; ".join(f"{a:.2f}-{b:.2f}" for a, b in silences(os.path.join(d, "w.wav"))))
def cmd_hear(v, a, b):
    d = wdir("_tmp"); a, b = float(a), float(b)
    run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", v, "-vn", "-ac", "1", "-ar", "16000", "h.wav"], cwd=d)
    whisper("h.wav", "h.txt", d, fmt="text", pad=True); print(open(os.path.join(d, "h.txt"), encoding="utf-8").read())
def cmd_shots(v, s, l):
    d = wdir("_tmp"); s, l = float(s), float(l)
    e = subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(s), "-t", str(l), "-i", v, "-an", "-vf",
                        "scale=320:180:flags=fast_bilinear,select='gt(scene,0.12)',metadata=print", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    cuts = [0.0] + [float(x) for x in re.findall(r"pts_time:([\d.]+)", e)] + [l]
    cuts = [c for i, c in enumerate(cuts) if i == 0 or c - cuts[i - 1] > 0.4]
    sw, sh = probe(v); tiles = []
    for i in range(len(cuts) - 1):
        m = s + (cuts[i] + cuts[i + 1]) / 2
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{m:.2f}", "-i", v, "-frames:v", "1", "-vf", "scale=480:270",
                              "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
        im = np.frombuffer(raw, np.uint8).reshape(270, 480, 3).copy()
        for k in range(1, 10): cv2.line(im, (k * 48, 0), (k * 48, 270), (0, 0, 255), 1)
        for k in range(1, 10): cv2.putText(im, str(int(k * sw / 10)), (k * 48 + 2, 262), cv2.FONT_HERSHEY_SIMPLEX, .3, (0, 255, 255), 1)
        cv2.putText(im, f"#{i} {cuts[i]:.2f}", (6, 20), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 255, 0), 2)
        tiles.append(im)
    while len(tiles) % 4: tiles.append(np.zeros_like(tiles[0]))
    cv2.imwrite(os.path.join(d, "shots.png"), np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)]))
    print("CUTS (seconds from START):", " ".join(f"{c:.3f}" for c in cuts[:-1]))
    print("sheet:", os.path.join(d, "shots.png"), "(red lines every 1/10 of width, yellow = source pixel x)")

# ------------------------------------------------------------------ clip config helpers
def load(cfgp):
    c = json.load(open(cfgp, encoding="utf-8-sig")); c["_dir"] = wdir(c["name"]); c["_cfg"] = os.path.abspath(cfgp)
    c["_imgdir"] = os.path.join(os.path.dirname(c["_cfg"]), c.get("images", "images"))
    q = lambda t: round(t * FPS) / FPS
    c["_seg"] = [(q(a), q(b)) for a, b in c["segments"]]
    st, a = [], 0
    for s, e in c["_seg"]: st.append(a); a += e - s
    c["_segt"], c["_dur"] = st, a
    return c
def pieces(c):
    q = lambda t: round(t * FPS) / FPS; sh = c["shots"]; out = []
    for a, b in c["_seg"]:
        for i, s in enumerate(sh):
            e = q(sh[i + 1]["t"]) if i + 1 < len(sh) else 1e9
            s2, e2 = max(a, q(s["t"])), min(b, e)
            if e2 - s2 > .01: out.append((s, s2, e2))
    return out
def cmd_cut(cfgp):
    c = load(cfgp); d = c["_dir"]
    run(["ffmpeg", "-v", "error", "-y", "-ss", str(c["base"]), "-t", str(max(b for a, b in c["_seg"]) + 2), "-i", c["video"],
         "-vn", "-ar", str(SR), "-ac", "1", "src.wav"], cwd=d)
    x, _ = sf.read(os.path.join(d, "src.wav")); f = int(.012 * SR); r = np.linspace(0, 1, f); out = []
    for a, b in c["_seg"]:
        p = x[round(a * SR):round(b * SR)].copy(); p[:f] *= r; p[-f:] *= r[::-1]; out.append(p)
    sf.write(os.path.join(d, "voice.wav"), np.concatenate(out), SR)
    whisper("voice.wav", "vw.srt", d, words=True)
    print("DURATION", round(c["_dur"], 2), "(target 61-65)")
    print(" ".join(f"{a:.2f}|{w}" for a, b, w in srt(os.path.join(d, "vw.srt"))))
    print("SEGMENT STARTS:", " ".join(f"{t:.2f}" for t in c["_segt"]))

DEFAULT_CENSOR = {
    "murder", "murdered", "murdering", "murderer", "kill", "killed", "killing", "killer",
    "suicide", "suicidal", "kidnapped", "kidnap", "overdose", "overdosed",
    "fentanyl", "heroin", "meth", "methamphetamine", "cocaine", "rape", "raped",
    "assault", "shoot", "shot", "shooting", "fuck", "fucking", "shit", "bitch",
}
def censor_set(c): return set() if c.get("censor_disabled") else (DEFAULT_CENSOR | {w.lower() for w in c.get("censor_words", [])})
def mask_word(w):
    i, j = 0, len(w)
    while i < j and not w[i].isalnum(): i += 1
    while j > i and not w[j - 1].isalnum(): j -= 1
    core = w[i:j]
    if len(core) <= 2: return w[:i] + "*" * len(core) + w[j:]
    chars = list(core); hit = False
    for k in range(1, len(chars) - 1):
        if chars[k].lower() in "aeiou": chars[k] = "*"; hit = True; break
    if not hit: chars[1] = "*"
    return w[:i] + "".join(chars) + w[j:]

def get_words(c):
    ws = [(a, w.strip('"')) for a, b, w in srt(os.path.join(c["_dir"], "vw.srt")) if w.strip('"')]
    cf = c.get("words", {}); fix = cf.get("fix", {}); rem = cf.get("remove", []); cs = censor_set(c); out = []
    for a, w in ws:
        if any(r.split("@")[0] == w and abs(float(r.split("@")[1]) - a) < .05 for r in rem): continue
        if a > cf.get("drop_after", 1e9): continue
        w2 = fix.get(w, w)
        if w2.strip('.,?!"\'').lower() in cs: w2 = mask_word(w2)
        out.append((a, w2))
    for a, w in cf.get("append", []): out.append((a, mask_word(w) if w.strip('.,?!"\'').lower() in cs else w))
    return sorted(out)

# ------------------------------------------------------------------ drawing helpers
COL = {"white": (255, 255, 255), "yellow": (255, 214, 0), "red": (214, 20, 32), "redtext": (255, 60, 60), "green": (20, 140, 70),
       "teal": (12, 90, 110), "tealtext": (40, 200, 210), "black": (0, 0, 0), "navy": (14, 20, 38)}
def col(n): return tuple(n) if isinstance(n, list) else COL[n]
def rgba(im):
    a = np.array(im); return a[..., 2::-1].astype(np.float32), a[..., 3:].astype(np.float32) / 255
def paste(fr, im, cx, cy, sc=1.0, op=1.0):
    if sc < .04 or op <= 0: return
    c_, a = im
    if abs(sc - 1) > .01:
        c_ = cv2.resize(c_, None, fx=sc, fy=sc); a = cv2.resize(a, (c_.shape[1], c_.shape[0]))
        if a.ndim == 2: a = a[..., None]
    h, w = c_.shape[:2]; x = int(cx - w / 2); y = int(cy - h / 2)
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0: return
    r = fr[y0:y1, x0:x1]; aa = a[y0 - y:y1 - y, x0 - x:x1 - x] * op
    r[:] = (r * (1 - aa) + c_[y0 - y:y1 - y, x0 - x:x1 - x] * aa).astype(np.uint8)
def label(t, size=70, fg="white", bg="red", pad=34, fnt=None):
    f = ImageFont.truetype(fnt or F, size); ls = t.split("\n"); w = max(f.getlength(l) for l in ls); lh = int(size * 1.18)
    im = Image.new("RGBA", (int(w + pad * 2) + 16, lh * len(ls) + pad + 16)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, im.width - 8, im.height - 8), 22, fill=col(bg) + (255,))
    for i, l in enumerate(ls): d.text((im.width / 2, 8 + pad / 2 + lh * (i + .5) - size * .06), l, font=f, fill=col(fg), anchor="mm")
    return rgba(im)
def stamp(t, size=130, c="redtext", rot=-7):
    f = ImageFont.truetype(FI, size); w = f.getlength(t)
    im = Image.new("RGBA", (int(w) + 110, size + 110)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((12, 12, im.width - 12, im.height - 12), 16, fill=(10, 10, 14, 215), outline=col(c), width=12)
    d.text((im.width / 2, im.height / 2), t, font=f, fill=col(c), anchor="mm")
    return rgba(im.rotate(rot, expand=True, resample=Image.BICUBIC))
def big(t, size, c, fnt=None, sw=6):
    fnt = fnt or F; f = ImageFont.truetype(fnt, size); w = f.getlength(t)
    if w > 980: f = ImageFont.truetype(fnt, int(size * 980 / w)); w = f.getlength(t)
    im = Image.new("RGBA", (int(w) + 60, int(size * 1.45))); d = ImageDraw.Draw(im)
    d.text((im.width / 2, im.height / 2), t, font=f, fill=col(c), anchor="mm", stroke_width=sw, stroke_fill=(0, 0, 0)); return rgba(im)
def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def eob(x): x = min(max(x, 0), 1); k = 1.9; return 1 + (k + 1) * (x - 1) ** 3 + k * (x - 1) ** 2
def zoomed(im, z, cx, cy, dx=0, dy=0, out=(W, H)):
    h, w = im.shape[:2]; vw, vh = out[0] / z, out[1] / z
    x = min(max(cx * w - vw / 2, 0), w - vw); y = min(max(cy * h - vh / 2, 0), h - vh)
    return cv2.warpAffine(im, np.float32([[z, 0, -x * z + dx], [0, z, -y * z + dy]]), out, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def rmask(n, r=46):
    m = np.zeros((n, n), np.float32); cv2.rectangle(m, (r, 0), (n - r, n), 1, -1); cv2.rectangle(m, (0, r), (n, n - r), 1, -1)
    for x, y in ((r, r), (n - r, r), (r, n - r), (n - r, n - r)): cv2.circle(m, (x, y), r, 1, -1, cv2.LINE_AA)
    return m[..., None]
THEMES = {"navy": ((60, 24, 12), (130, 50, 20)), "teal": ((36, 30, 8), (70, 70, 10)), "red": ((20, 14, 40), (30, 20, 90)),
          "purple": ((40, 12, 30), (90, 20, 70)), "dark": ((12, 12, 12), (40, 40, 40)),
          "light": ((248, 246, 244), (242, 244, 248)), "obsidian": ((18, 12, 10), (28, 18, 14))}   # BGR top, bottom

def is_kinetic(c):
    return c.get("caption_style") in ("kinetic", "style2") or (
        "caption_style" not in c and c.get("style") == "kinetic-podcast"
    )

def is_clean_podcast(c):
    return not is_kinetic(c) and (
        c.get("caption_style") == "er_clean"
        or ("caption_style" not in c and c.get("style", "clean-podcast") in ("clean-podcast", "clean"))
    )

def resolve_clean_fonts(c):
    override = c.get("clean_font_dir")
    if override:
        pairs = [("seguibl.ttf", "segoeuib.ttf"), ("Montserrat-Black.ttf", "Montserrat-Bold.ttf")]
        for b_name, bd_name in pairs:
            bp, bdp = os.path.join(override, b_name), os.path.join(override, bd_name)
            if os.path.exists(bp) and os.path.exists(bdp):
                return {"black": bp, "bold": bdp}
        raise FileNotFoundError(f"Missing Clean Podcast fonts in clean_font_dir: {override}")
    wb, wbd = r"C:\Windows\Fonts\seguibl.ttf", r"C:\Windows\Fonts\segoeuib.ttf"
    if os.path.exists(wb) and os.path.exists(wbd):
        return {"black": wb, "bold": wbd}
    cf = os.path.join(HERE, "styles", "clean-podcast-style", "fonts")
    mb, mbd = os.path.join(cf, "Montserrat-Black.ttf"), os.path.join(cf, "Montserrat-Bold.ttf")
    if os.path.exists(mb) and os.path.exists(mbd):
        return {"black": mb, "bold": mbd}
    return {"black": F, "bold": FB}

class Clip:
    def __init__(s, c):
        s.c = c; s.d = c["_dir"]
        s.kinetic = is_kinetic(c)
        s.clean_podcast = is_clean_podcast(c)
        s.clean_fonts = resolve_clean_fonts(c) if s.clean_podcast else {"black": F, "bold": FB}
        if s.kinetic:
            import kinetic, panels
            s.layers = panels.prepare(c)
            s.net = panels.session() if any(p.get("behind") for p in s.layers) else None
            s.titles, s.kinetic_fonts = kinetic.prepare(c, censor_set(c), mask_word)
            print("Kinetic fonts:", s.kinetic_fonts)
        yy, xx = np.mgrid[0:H, 0:W]; r = np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .68)) ** 2)
        v = np.clip(1.06 - (.16 if s.kinetic else .42) * np.clip(r - .35, 0, 1) ** 1.4 * 1.6, .45, 1); s.vig = cv2.merge([(v * 255).astype(np.uint8)] * 3)
        s.words = get_words(c); s.KEY = set(k.lower() for k in c.get("keywords", []))
        s.groups = []; g = []; max_w = c.get("words_per_caption", 3 if (s.clean_podcast or c.get("caption_style") == "er_clean") else 1)
        for i, (t, w) in enumerate(s.words):
            g.append((t, w)); nt = s.words[i + 1][0] if i + 1 < len(s.words) else 99
            if len(g) == max_w or w[-1] in ".,?!" or nt - t > 1.0 or sum(len(x[1]) for x in g) > (18 if max_w > 1 else 15):
                s.groups.append((g[0][0], min(nt, t + 1.1), g)); g = []
        s.font = ImageFont.truetype(F, 92); s.cache = {}
        s.br = c.get("broll", []); s.img = {}
        for b in s.br:
            if b["img"] in s.img: continue
            path = os.path.join(c["_imgdir"], b["img"])
            im = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
            if im is None: raise ValueError(f"Unreadable B-roll image {path}")
            s.img[b["img"]] = s.prep(im, b.get("mode", "full"))
        s.ov = []
        for o in c.get("overlays", []):
            t = o["type"]; im = None
            if t == "label": im = label(o["text"], o.get("size", 70), o.get("fg", "white"), o.get("bg", "red"), fnt=s.clean_fonts["black"])
            elif t == "stamp": im = stamp(o["text"], o.get("size", 130), o.get("color", "redtext"), o.get("rot", -7))
            elif t == "x": im = big(o.get("text", "NO"), 140, "white", FI)
            s.ov.append((o, im))
        q = c.get("quote")
        s.quote = None if not q else (q["t0"], q["t1"], big("\u201c", 420, "redtext"),
                                       [(t, big(txt, sz, cl), y) for t, txt, cl, sz, y in q["lines"]])
        s.mgs = c.get("mg", []); s.mgc = {}
        for m in s.mgs:
            is_l = m.get("theme") == "light"; sw = 0 if is_l else 6
            for k in ("title", "sub", "done_text", "word", "line1", "line2"):
                if m.get(k):
                    tc = {"title": [24, 26, 32] if is_l else "white", "sub": [22, 163, 74] if is_l else "tealtext",
                          "done_text": "red" if is_l else "yellow", "word": "white" if m["type"] in ("pill_verdict", "verdict_stamp") else ("red" if is_l else "tealtext"),
                          "line1": [24, 26, 32] if is_l else "white", "line2": [22, 163, 74] if is_l else "yellow"}[k]
                    fnt_k = FSI if (is_l and k in ("sub", "line2")) else (FB if is_l and k in ("title", "line1") else (FI if (k == "word" and m["type"] != "pill_verdict") else None))
                    s.mgc[(id(m), k)] = big(m[k], {"title": 78, "sub": 60, "done_text": 72, "word": 60 if m["type"] == "pill_verdict" else 150, "line1": 62, "line2": 64}[k],
                                            tc, fnt_k, sw=sw)
            for bi, (lbl, _) in enumerate(m.get("bars", [])):
                s.mgc[(id(m), f"bar_{bi}")] = big(lbl, 36, "white")
            for ni, item in enumerate(m.get("nodes", []) + m.get("badges", []) + m.get("cards", []) + m.get("items", [])):
                s.mgc[(id(m), f"n0_{ni}")] = big(item[0], 42, [24, 26, 32] if is_l else "white", FB if is_l else None, sw=sw)
                s.mgc[(id(m), f"n1_{ni}")] = big(item[1], 36, [22, 163, 74] if is_l else "tealtext", FSI if is_l else None, sw=sw)
        s.hits = c.get("hits", []); s.capy = {"solo": 1290, "split": 960, "card": 1530, "full": 1290, **c.get("caption_y", {})}; s.bgc = {}
    def prep(s, im, mode):
        if mode == "card":
            h, w = im.shape[:2]; m = min(h, w); sq = im[(h - m) // 2:(h - m) // 2 + m, (w - m) // 2:(w - m) // 2 + m]
            bg = cv2.resize(sq, (1920, 1920))[:, 420:1500]; bg = cv2.convertScaleAbs(cv2.resize(cv2.GaussianBlur(cv2.resize(bg,(270,480)),(0,0),7),(1080,1920)),alpha=.55) if s.kinetic else (cv2.GaussianBlur(bg, (0, 0), 28) * .55).astype(np.uint8)
            cd = cv2.resize(sq, (1000, 1000), interpolation=cv2.INTER_LANCZOS4); bl = cv2.GaussianBlur(cd, (0, 0), 1.5)
            return bg, cv2.addWeighted(cd, 1.35, bl, -.35, 0)
        sc = max(W / im.shape[1], H / im.shape[0]); im = cv2.resize(im, None, fx=sc, fy=sc, interpolation=cv2.INTER_LANCZOS4)
        bl = cv2.GaussianBlur(im, (0, 0), 2); return cv2.addWeighted(im, 1.4, bl, -.4, 0)
    # ---- b-roll
    def broll(s, t, b, sx, sy):
        d = t - b["t0"]; p = d / (b["t1"] - b["t0"]); z0, z1 = b.get("zoom", [1.0, 1.14]); fx, fy = b.get("focus", [.5, .5])
        enter = b.get("enter", "slide" if b.get("mode") == "card" else "whip"); dr = b.get("dir", 1)
        if s.kinetic:
            p=p*p*(3-2*p)
        if b.get("mode") == "card":
            bg, cd = s.img[b["img"]]; fr = bg.copy(); cs = int(1000 * (z0 + (z1 - z0) * p) * .95); n = 900
            ci = cv2.resize(cd, (cs, cs)); o = max(0, (cs - n) // 2)
            ox = int(min(max(fx * cs - n / 2, 0), cs - n)) if cs > n else 0; oy = int(min(max(fy * cs - n / 2, 0), cs - n)) if cs > n else 0
            ci = ci[oy:oy + n, ox:ox + n] if cs > n else cv2.resize(ci, (n, n))
            off = dr * (1 - ease(d / .32)) * 1100 if enter == "slide" else 0
            sc = eob(d / .3) if enter == "pop" else 1
            paste(fr, (ci.astype(np.float32), rmask(n)), 540 + off + sx, 860 + sy, sc)
            return fr
        im = s.img[b["img"]]; z = z0 + (z1 - z0) * p
        if enter == "punch": z *= 1 + .22 * (1 - ease(d / .2))
        fr = zoomed(im, max(z, 1.0), fx, fy, sx, sy)
        if enter == "whip" and d < .28:
            k = 1 - ease(d / .28); off = int(dr * k * W)
            fr = np.roll(fr, off, axis=1)
            if k > .05: fr = cv2.blur(fr, (int(10 + 90 * k), 1))
        return fr
    # ---- motion graphics on plain background
    def mg_bg(s, t, theme):
        c1, c2 = THEMES[theme]; yy = np.linspace(0, 1, H)[:, None, None]
        fr = np.repeat((np.array(c1) * (1 - yy) + np.array(c2) * yy).astype(np.uint8), W, axis=1)
        if theme in ("light", "obsidian"):
            if theme not in s.bgc:
                ov = np.zeros((H // 4, W // 4, 3), np.uint8)
                gc = (110, 220, 140) if theme == "light" else (255, 200, 40)
                cv2.circle(ov, (245, 40), 65, gc, -1); cv2.circle(ov, (25, 440), 70, (80, 120, 240) if theme == "light" else (80, 60, 220), -1)
                ov = cv2.resize(cv2.GaussianBlur(ov, (0, 0), 33), (W, H), interpolation=cv2.INTER_LINEAR)
                s.bgc[theme] = cv2.addWeighted(fr, 1.0, ov, .22 if theme == "light" else .32, 0)
            return s.bgc[theme].copy()
        for k in range(14):
            x = int((k * 137 + t * 40 * (1 + k % 3)) % W); y = int((k * 311 - t * 60 * (1 + k % 2)) % H)
            cv2.circle(fr, (x, y), 3 + k % 4, (200, 160, 90), -1, cv2.LINE_AA)
        return fr
    def meter(s, fr, v, colr, y=980):
        x0, x1 = 140, 940; cv2.rectangle(fr, (x0 - 8, y - 62), (x1 + 8, y + 62), (255, 255, 255), 6, cv2.LINE_AA)
        cv2.rectangle(fr, (x0, y - 52), (x0 + int((x1 - x0) * max(0, min(1, v))), y + 52), colr, -1)
        for k in range(1, 10): cv2.line(fr, (x0 + k * 80, y - 52), (x0 + k * 80, y + 52), (0, 0, 0), 2)
        paste(fr, big(f"{int(round(v * 100))}%", 120, "white"), 540, y + 190)
    def mg(s, t, m):
        d = t - m["t0"]; fr = s.mg_bg(t, m.get("theme", "navy")); g = lambda k: s.mgc.get((id(m), k))
        if m["type"] == "meter":
            a, b = m.get("from", 0), m.get("to", 1); dur = m["t1"] - m["t0"]
            paste(fr, g("title"), 540, 600, eob(d / .35) if a < b else 1)
            if g("sub"): paste(fr, g("sub"), 540, 720, 1, min(1, d / .4))
            ft = min(3.2, dur * .65); v = a + (b - a) * ease((d - .4) / ft)
            s.meter(fr, v, (0, 214, 255) if (v > .5 or a < b) else (60, 60, 255))
            if a < b and d > .4 + ft:
                for k in range(5):
                    r = int(46 * eob((d - .4 - ft - k * .06) / .3)); cx, cy = 180 + k * 180, 1340
                    if r > 1: cv2.fillPoly(fr, [np.int32([(cx + r * (1 if i % 2 == 0 else .45) * math.cos(-math.pi / 2 + i * math.pi / 5),
                                                             cy + r * (1 if i % 2 == 0 else .45) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(10)])], (0, 214, 255), cv2.LINE_AA)
                if g("done_text"): paste(fr, g("done_text"), 540, 1480, eob((d - .5 - ft) / .3))
            if a > b:
                if g("done_text"): paste(fr, g("done_text"), 540, 1400, eob(d / .3))
                if v < .1: fr = np.roll(fr, int(14 * (1 if int(d * 40) % 2 else -1)), axis=1)
        elif m["type"] == "check":
            r = int(250 * eob(d / .4)); cv2.circle(fr, (540, 800), max(r, 1), (210, 200, 40), 10, cv2.LINE_AA)
            cv2.ellipse(fr, (540, 800), (285, 285), -90, 0, ease((d - .2) / .5) * 360, (255, 255, 255), 6, cv2.LINE_AA)
            if d > .35:
                p = ease((d - .35) / .45); P = [(420, 800), (510, 890), (680, 700)]
                if p < .4: cv2.line(fr, P[0], (int(P[0][0] + 90 * p / .4), int(P[0][1] + 90 * p / .4)), (255, 255, 255), 34, cv2.LINE_AA)
                else:
                    cv2.line(fr, P[0], P[1], (255, 255, 255), 34, cv2.LINE_AA); q = (p - .4) / .6
                    cv2.line(fr, P[1], (int(510 + 170 * q), int(890 - 190 * q)), (255, 255, 255), 34, cv2.LINE_AA)
            paste(fr, g("word"), 540, 1160, eob((d - .5) / .3))
            if g("line1") and d > m.get("line1_at", 2.2) - 0: paste(fr, g("line1"), 540, 1330, 1, min(1, (d - m.get("line1_at", 2.2)) / .25))
            if g("line2") and d > m.get("line2_at", 2.6): paste(fr, g("line2"), 540, 1440, eob((d - m.get("line2_at", 2.6)) / .3))
        elif m["type"] == "radar":
            cx, cy = 540, 820; ang = d * 3.2
            for rr in (100, 200, 300): cv2.circle(fr, (cx, cy), rr, (90, 160, 180), 3, cv2.LINE_AA)
            cv2.line(fr, (cx - 310, cy), (cx + 310, cy), (60, 100, 120), 2); cv2.line(fr, (cx, cy - 310), (cx, cy + 310), (60, 100, 120), 2)
            pr = int((d * 240) % 300); cv2.circle(fr, (cx, cy), max(pr, 1), (0, 214, 255), 5, cv2.LINE_AA)
            cv2.line(fr, (cx, cy), (int(cx + 300 * math.cos(ang)), int(cy + 300 * math.sin(ang))), (0, 230, 255), 8, cv2.LINE_AA)
            if g("title"): paste(fr, g("title"), 540, 400, eob(d / .3))
            if g("word"): paste(fr, g("word"), 540, 1240, eob((d - .25) / .3))
            if g("sub"): paste(fr, g("sub"), 540, 1400, 1, min(1, max(0, (d - .4) / .3)))
        elif m["type"] == "pulse":
            cx, cy = 540, 740; sc = 1 + .08 * math.sin(d * 8)
            pts = np.int32([[cx, cy - int(190 * sc)], [cx - int(200 * sc), cy + int(150 * sc)], [cx + int(200 * sc), cy + int(150 * sc)]])
            cv2.polylines(fr, [pts], True, (60, 80, 255), 16, cv2.LINE_AA)
            cv2.line(fr, (cx, cy - 80), (cx, cy + 40), (255, 255, 255), 18, cv2.LINE_AA); cv2.circle(fr, (cx, cy + 95), 13, (255, 255, 255), -1, cv2.LINE_AA)
            ep = [(x, int(1040 + (-110 if .42 < ((x / 260 - d * 1.4) % 1) < .46 else (45 if .46 <= ((x / 260 - d * 1.4) % 1) < .50 else 0)))) for x in range(80, 1001, 8)]
            cv2.polylines(fr, [np.int32(ep)], False, (0, 214, 255), 8, cv2.LINE_AA)
            if g("title"): paste(fr, g("title"), 540, 420, eob(d / .3))
            if g("line1"): paste(fr, g("line1"), 540, 1240, eob((d - .2) / .3))
            if g("line2"): paste(fr, g("line2"), 540, 1360, 1, min(1, max(0, (d - .4) / .3)))
        elif m["type"] == "bars":
            if g("title"): paste(fr, g("title"), 540, 440, eob(d / .3))
            if g("sub"): paste(fr, g("sub"), 540, 560, 1, min(1, d / .35))
            bs = m.get("bars", [["LEVEL 1", .8], ["LEVEL 2", .9], ["LEVEL 3", .95]]); nb = len(bs)
            bw = 140; gap = 110; x0 = 540 - (nb * bw + (nb - 1) * gap) // 2; yb = 1280; mh = 520
            cols = [(0, 214, 255), (80, 220, 120), (60, 120, 255), (200, 120, 255)]
            for bi, (lbl, val) in enumerate(bs):
                bx = x0 + bi * (bw + gap); p = ease((d - .2 - bi * .15) / .6); bh = int(mh * val * p)
                cv2.rectangle(fr, (bx, yb - mh), (bx + bw, yb), (255, 255, 255), 4, cv2.LINE_AA)
                if bh > 2: cv2.rectangle(fr, (bx + 4, yb - bh), (bx + bw - 4, yb - 4), cols[bi % len(cols)], -1)
                if g(f"bar_{bi}"): paste(fr, g(f"bar_{bi}"), bx + bw // 2, yb + 70, 1, min(1, max(0, (d - .15 * bi) / .3)))
        elif m["type"] == "timeline":
            is_l = m.get("theme") == "light"; fg = (25, 28, 35) if is_l else (240, 244, 250); ac = (50, 60, 230)
            if g("title"): paste(fr, g("title"), 540, 440, eob(d / .3))
            if g("sub"): paste(fr, g("sub"), 540, 540, 1, min(1, d / .35))
            ns = m.get("nodes", []); y0 = 760; step = 280
            if len(ns) > 1:
                p_line = ease(d / .7); y_end = int(y0 + step * (len(ns) - 1) * p_line)
                cv2.line(fr, (240, y0), (240, y_end), ac, 6, cv2.LINE_AA)
            for ni, _ in enumerate(ns):
                ny = y0 + ni * step; p = ease((d - .15 - ni * .22) / .35)
                if p <= 0: continue
                cv2.circle(fr, (240, ny), int(28 * p), ac, -1, cv2.LINE_AA); cv2.circle(fr, (240, ny), int(12 * p), (255, 255, 255), -1, cv2.LINE_AA)
                cv2.line(fr, (275, ny), (int(275 + 95 * p), ny), fg, 4, cv2.LINE_AA)
                if g(f"n0_{ni}"): paste(fr, g(f"n0_{ni}"), 660, ny - 22, 1, min(1, p))
                if g(f"n1_{ni}"): paste(fr, g(f"n1_{ni}"), 660, ny + 28, 1, min(1, p))
        elif m["type"] == "call_split":
            if g("title"): paste(fr, g("title"), 540, 430, eob(d / .3))
            if g("sub"): paste(fr, g("sub"), 540, 530, 1, min(1, d / .35))
            for ci, (cx, col_b, active) in enumerate(((300, (90, 95, 110), False), (780, (50, 70, 240), True))):
                p = eob((d - .15 - ci * .2) / .35); w_, h_ = int(200 * p), int(230 * p)
                if w_ > 10:
                    cv2.rectangle(fr, (cx - w_, 920 - h_), (cx + w_, 920 + h_), (30, 34, 44) if not active else (24, 28, 56), -1)
                    cv2.rectangle(fr, (cx - w_, 920 - h_), (cx + w_, 920 + h_), col_b, 6 if active else 3, cv2.LINE_AA)
                    if not active and d > .55:
                        xp = ease((d - .55) / .25)
                        cv2.line(fr, (cx - 120, 820), (int(cx - 120 + 240 * xp), int(820 + 200 * xp)), (60, 60, 240), 14, cv2.LINE_AA)
                        cv2.line(fr, (cx + 120, 820), (int(cx + 120 - 240 * xp), int(820 + 200 * xp)), (60, 60, 240), 14, cv2.LINE_AA)
                    if g(f"n0_{ci}"): paste(fr, g(f"n0_{ci}"), cx, 880, 1, min(1, p))
                    if g(f"n1_{ci}"): paste(fr, g(f"n1_{ci}"), cx, 980, 1, min(1, p))
        elif m["type"] == "hex_badges":
            is_l = m.get("theme") == "light"; fg = (55, 65, 81) if is_l else (240, 244, 250)
            if g("title"): paste(fr, g("title"), 540, 390, eob(d / .3))
            bs = m.get("badges", []); pos = [(300, 780, 300, 560), (780, 780, 780, 560), (540, 1140, 540, 1360)]
            cols = [(74, 163, 22), (40, 60, 220), (190, 130, 30)]
            for bi, _ in enumerate(bs[:3]):
                hx, hy, lx, ly = pos[bi]; p = eob((d - .15 - bi * .25) / .35)
                if p <= .05: continue
                rr = int(125 * p)
                sh_pts = np.int32([[hx + rr * math.cos(math.pi / 6 + k * math.pi / 3), hy + 14 + rr * math.sin(math.pi / 6 + k * math.pi / 3)] for k in range(6)])
                cv2.fillPoly(fr, [sh_pts], (210, 214, 222) if is_l else (10, 12, 16), cv2.LINE_AA)
                pts = np.int32([[hx + rr * math.cos(math.pi / 6 + k * math.pi / 3), hy + rr * math.sin(math.pi / 6 + k * math.pi / 3)] for k in range(6)])
                cv2.fillPoly(fr, [pts], cols[bi % 3], cv2.LINE_AA)
                cv2.line(fr, (hx, hy - (125 if ly < hy else -125)), (lx, ly + (40 if ly < hy else -40)), fg, 2, cv2.LINE_AA)
                if g(f"n0_{bi}"): paste(fr, g(f"n0_{bi}"), lx, ly - 28, 1, min(1, p))
                if g(f"n1_{bi}"): paste(fr, g(f"n1_{bi}"), lx, ly + 24, 1, min(1, p))
        elif m["type"] == "pill_verdict":
            is_l = m.get("theme") == "light"; fg = (25, 28, 35) if is_l else (240, 244, 250); ac = (74, 163, 22)
            L = 70; k = eob(d / .35)
            for sx_, sy_ in ((120, 420), (960, 420), (120, 1400), (960, 1400)):
                dx = L if sx_ < 540 else -L; dy = L if sy_ < 960 else -L
                cv2.line(fr, (sx_, sy_), (sx_ + int(dx * k), sy_), ac, 4); cv2.line(fr, (sx_, sy_), (sx_, sy_ + int(dy * k)), ac, 4)
            if g("title"): paste(fr, g("title"), 540, 720, eob(d / .35))
            if g("sub"): paste(fr, g("sub"), 540, 840, 1, min(1, max(0, (d - .2) / .3)))
            if d > .35:
                pw = int(340 * eob((d - .35) / .3)); ph = 64
                if pw > 20:
                    cv2.rectangle(fr, (540 - pw, 1032 - ph), (540 + pw, 1032 + ph), (210, 214, 222) if is_l else (10, 12, 16), -1)
                    cv2.circle(fr, (540 - pw, 1032), ph, (210, 214, 222) if is_l else (10, 12, 16), -1); cv2.circle(fr, (540 + pw, 1032), ph, (210, 214, 222) if is_l else (10, 12, 16), -1)
                    cv2.rectangle(fr, (540 - pw, 1020 - ph), (540 + pw, 1020 + ph), ac, -1)
                    cv2.circle(fr, (540 - pw, 1020), ph, ac, -1); cv2.circle(fr, (540 + pw, 1020), ph, ac, -1)
                if g("word"): paste(fr, g("word"), 540, 1020, eob((d - .4) / .25))
        elif m["type"] == "conflict_nodes":
            is_l = m.get("theme") == "light"; fg = (55, 65, 81) if is_l else (240, 244, 250); ac = (40, 60, 220)
            if g("title"): paste(fr, g("title"), 540, 400, eob(d / .3))
            if g("sub"): paste(fr, g("sub"), 540, 500, 1, min(1, d / .35))
            pts_n = [(280, 820), (800, 820), (540, 1180)]
            p_l = ease((d - .2) / .5)
            for sx_, sy_ in pts_n[:2]: cv2.line(fr, (sx_, sy_), (int(sx_ + (540 - sx_) * p_l), int(sy_ + (1180 - sy_) * p_l)), ac, 5, cv2.LINE_AA)
            for ni, (nx, ny) in enumerate(pts_n):
                p = eob((d - .12 * ni) / .35)
                if p <= .05: continue
                cv2.circle(fr, (nx, ny + 10), int(92 * p), (210, 214, 222) if is_l else (10, 12, 16), -1, cv2.LINE_AA)
                cv2.circle(fr, (nx, ny), int(92 * p), ac if ni == 2 else (74, 163, 22), -1, cv2.LINE_AA)
                if g(f"n0_{ni}"): paste(fr, g(f"n0_{ni}"), nx, ny, 1, min(1, p))
                if g(f"n1_{ni}"): paste(fr, g(f"n1_{ni}"), nx, ny + 130, 1, min(1, p))
        elif m["type"] == "hour_arc":
            is_l = m.get("theme") == "light"; fg = (24, 26, 32) if is_l else (240, 244, 250); ac = (40, 60, 220)
            if g("title"): paste(fr, g("title"), 540, 420, eob(d / .3))
            if g("sub"): paste(fr, g("sub"), 540, 520, 1, min(1, d / .35))
            p = ease(d / max(0.8, (m["t1"] - m["t0"]) * .7)); hrs = int(round(36 * p))
            cv2.circle(fr, (540, 940), 260, (215, 220, 228) if is_l else (45, 50, 62), 18, cv2.LINE_AA)
            cv2.ellipse(fr, (540, 940), (260, 260), -90, 0, p * 360, ac, 20, cv2.LINE_AA)
            paste(fr, big(f"{hrs}h", 140, "black" if is_l else "white", FB if is_l else None, sw=0 if is_l else 6), 540, 940)
            if g("line1"): paste(fr, g("line1"), 540, 1340, 1, min(1, d / .35))
        elif m["type"] == "seal_card":
            if g("title"): paste(fr, g("title"), 540, 430, eob(d / .3))
            p = eob(d / .4); w_, h_ = int(320 * p), int(210 * p)
            if w_ > 20:
                cv2.rectangle(fr, (540 - w_, 900 - h_), (540 + w_, 900 + h_), (26, 30, 42), -1)
                cv2.rectangle(fr, (540 - w_, 900 - h_), (540 + w_, 900 + h_), (60, 70, 240), 5, cv2.LINE_AA)
                sh_a = ease((d - .3) / .4) * 35
                cv2.ellipse(fr, (540 - int(sh_a), 820 - int(sh_a)), (70, 70), 180, 0, 180, (220, 225, 235), 14, cv2.LINE_AA)
                cv2.rectangle(fr, (460, 840), (620, 970), (60, 70, 240), -1)
            if g("line1"): paste(fr, g("line1"), 540, 1220, eob((d - .2) / .3))
            if g("line2"): paste(fr, g("line2"), 540, 1320, 1, min(1, max(0, (d - .35) / .3)))
        elif m["type"] == "tiktok_solve":
            is_l = m.get("theme") == "light"; ac = (74, 163, 22)
            if g("title"): paste(fr, g("title"), 540, 500, eob(d / .3))
            if g("sub"): paste(fr, g("sub"), 540, 620, 1, min(1, d / .35))
            for ri in range(3):
                rr = int((120 + ri * 90) * eob((d - ri * .1) / .4))
                if rr > 5: cv2.circle(fr, (540, 980), rr, ac, 4, cv2.LINE_AA)
            if g("word"): paste(fr, g("word"), 540, 980, eob((d - .2) / .3))
            if g("line1"): paste(fr, g("line1"), 540, 1340, 1, min(1, max(0, (d - .3) / .3)))
        elif m["type"] == "prison_grid":
            is_l = m.get("theme") == "light"; fg = (200, 206, 214) if is_l else (55, 62, 74)
            if g("title"): paste(fr, g("title"), 540, 400, eob(d / .3))
            if g("sub"): paste(fr, g("sub"), 540, 500, 1, min(1, d / .35))
            for idx in range(20):
                r_, c_ = idx // 5, idx % 5; gx = 200 + c_ * 170; gy = 700 + r_ * 150
                p = eob((d - idx * .03) / .25)
                if p <= .05: continue
                col_c = (45, 50, 230) if idx == 19 else fg
                cv2.circle(fr, (gx, gy), int(46 * p), col_c, -1, cv2.LINE_AA)
            if g("line1"): paste(fr, g("line1"), 540, 1360, eob((d - .4) / .3))
        elif m["type"] == "scale_tilt":
            is_l = m.get("theme") == "light"; fg = (24, 26, 32) if is_l else (240, 244, 250); ac = (45, 50, 230)
            if g("title"): paste(fr, g("title"), 540, 420, eob(d / .3))
            if g("sub"): paste(fr, g("sub"), 540, 520, 1, min(1, d / .35))
            ang = math.radians(16 * ease(d / .6)); lx = int(260 * math.cos(ang)); ly = int(260 * math.sin(ang))
            cv2.line(fr, (540, 720), (540, 1080), fg, 10, cv2.LINE_AA); cv2.line(fr, (420, 1080), (660, 1080), fg, 12, cv2.LINE_AA)
            cv2.line(fr, (540 - lx, 740 - ly), (540 + lx, 740 + ly), ac, 10, cv2.LINE_AA)
            cv2.circle(fr, (540 - lx, 840 - ly), 55, (74, 163, 22), -1, cv2.LINE_AA); cv2.circle(fr, (540 + lx, 840 + ly), 55, ac, -1, cv2.LINE_AA)
            if g("line1"): paste(fr, g("line1"), 540, 1280, eob((d - .3) / .3))
        elif m["type"] == "causes_list":
            is_l = m.get("theme") == "light"; ac = (45, 50, 230)
            if g("title"): paste(fr, g("title"), 540, 400, eob(d / .3))
            its = m.get("items", []); y0 = 660
            for ii in range(min(3, len(its))):
                p = eob((d - ii * .22) / .35); yy = y0 + ii * 220
                if p <= .05: continue
                pw = int(380 * p); ph = 68
                cv2.rectangle(fr, (540 - pw, yy + 10 - ph), (540 + pw, yy + 10 + ph), (210, 214, 222) if is_l else (12, 14, 20), -1)
                cv2.rectangle(fr, (540 - pw, yy - ph), (540 + pw, yy + ph), ac if ii == 0 else (30, 34, 44), -1)
                if g(f"n0_{ii}"): paste(fr, g(f"n0_{ii}"), 540, yy - 16, 1, min(1, p))
                if g(f"n1_{ii}"): paste(fr, g(f"n1_{ii}"), 540, yy + 28, 1, min(1, p))
        elif m["type"] == "plea_carrot":
            if g("title"): paste(fr, g("title"), 540, 420, eob(d / .3))
            if g("sub"): paste(fr, g("sub"), 540, 520, 1, min(1, d / .35))
            for ci, (cx, col_b) in enumerate(((300, (55, 62, 74)), (780, (74, 163, 22)))):
                p = eob((d - .15 - ci * .2) / .35); w_, h_ = int(190 * p), int(210 * p)
                if w_ > 10:
                    cv2.rectangle(fr, (cx - w_, 920 - h_), (cx + w_, 920 + h_), (26, 30, 40), -1)
                    cv2.rectangle(fr, (cx - w_, 920 - h_), (cx + w_, 920 + h_), col_b, 6, cv2.LINE_AA)
                    if g(f"n0_{ci}"): paste(fr, g(f"n0_{ci}"), cx, 880, 1, min(1, p))
                    if g(f"n1_{ci}"): paste(fr, g(f"n1_{ci}"), cx, 980, 1, min(1, p))
        elif m["type"] == "stand_spot":
            if g("title"): paste(fr, g("title"), 540, 400, eob(d / .3))
            if g("sub"): paste(fr, g("sub"), 540, 500, 1, min(1, d / .35))
            p = ease(d / .5); cone = np.int32([[540, 620], [540 - int(290 * p), 1240], [540 + int(290 * p), 1240]])
            ov = fr.copy(); cv2.fillPoly(ov, [cone], (80, 210, 240)); fr = cv2.addWeighted(fr, .82, ov, .18, 0)
            cv2.rectangle(fr, (360, 1180), (720, 1240), (35, 40, 52), -1); cv2.rectangle(fr, (360, 1180), (720, 1240), (0, 214, 255), 4)
            if g("word"): paste(fr, g("word"), 540, 960, eob((d - .2) / .3))
            if g("line1"): paste(fr, g("line1"), 540, 1340, 1, min(1, max(0, (d - .3) / .3)))
        elif m["type"] == "trap_2x2":
            ac = (45, 50, 230)
            if g("title"): paste(fr, g("title"), 540, 400, eob(d / .3))
            its = m.get("items", []); cs = [(310, 780), (770, 780), (310, 1140), (770, 1140)]
            for ii in range(min(4, len(its))):
                cx, cy = cs[ii]; p = eob((d - ii * .16) / .3)
                if p <= .05: continue
                w_, h_ = int(195 * p), int(145 * p)
                cv2.rectangle(fr, (cx - w_, cy - h_), (cx + w_, cy + h_), (26, 30, 42), -1)
                cv2.rectangle(fr, (cx - w_, cy - h_), (cx + w_, cy + h_), ac if ii % 2 == 1 else (74, 163, 22), 5)
                if g(f"n0_{ii}"): paste(fr, g(f"n0_{ii}"), cx, cy - 28, 1, min(1, p))
                if g(f"n1_{ii}"): paste(fr, g(f"n1_{ii}"), cx, cy + 32, 1, min(1, p))
        elif m["type"] == "guilty_meter":
            is_l = m.get("theme") == "light"; fg = (24, 26, 32) if is_l else (240, 244, 250)
            if g("title"): paste(fr, g("title"), 540, 460, eob(d / .3))
            if g("sub"): paste(fr, g("sub"), 540, 560, 1, min(1, d / .35))
            p = ease(d / .65); x0, x1 = 160, 920; sp_x = int(x0 + (x1 - x0) * (.18 + .68 * p))
            cv2.rectangle(fr, (x0, 860), (sp_x, 960), (74, 163, 22), -1); cv2.rectangle(fr, (sp_x, 860), (x1, 960), (45, 50, 230), -1)
            cv2.line(fr, (sp_x, 820), (sp_x, 1000), fg, 8)
            if g("line1"): paste(fr, g("line1"), 540, 1140, eob((d - .25) / .3))
            if g("line2"): paste(fr, g("line2"), 540, 1250, 1, min(1, max(0, (d - .4) / .3)))
        elif m["type"] == "verdict_stamp":
            ac = (45, 50, 230)
            if g("title"): paste(fr, g("title"), 540, 560, eob(d / .3))
            p = eob((d - .2) / .35)
            if p > .05:
                w_, h_ = int(380 * p), int(150 * p)
                cv2.rectangle(fr, (540 - w_, 920 - h_), (540 + w_, 920 + h_), ac, -1)
                if g("word"): paste(fr, g("word"), 540, 920, min(1, p))
            if g("line1"): paste(fr, g("line1"), 540, 1220, 1, min(1, max(0, (d - .35) / .3)))
        if m.get("theme") in ("light", "obsidian"):
            dur_m = max(0.5, m["t1"] - m["t0"]); cam_p = ease(d / dur_m)
            fr = zoomed(fr, 1.0 + .06 * cam_p, .50 + .015 * math.sin(cam_p * math.pi), .50 - .01 * cam_p)
        return fr
    def capimg(s, words, act, gi=0):
        txt = [w.upper().strip(".,?!") for _, w in words]; f = s.font; sp = 26
        if s.clean_podcast or s.c.get("caption_style") == "er_clean":
            txt_c = [w.strip(".,?!") for _, w in words]
            fb = ImageFont.truetype(s.clean_fonts["bold"], 76); ws = [fb.getlength(x) for x in txt_c]; tot = sum(ws) + sp * (len(ws) - 1)
            if tot > 920: fb = ImageFont.truetype(s.clean_fonts["bold"], int(76 * 920 / tot)); ws = [fb.getlength(x) for x in txt_c]; tot = sum(ws) + sp * (len(ws) - 1)
            im = Image.new("RGBA", (1060, 190), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = (1060 - tot) / 2
            for j, w in enumerate(txt_c):
                c_ = (255, 65, 65) if (j == act and w.lower() in s.KEY) else ((255, 214, 0) if j == act else (255, 255, 255))
                d.text((x + 3, 98), w, font=fb, fill=(0, 0, 0, 140), anchor="lm", stroke_width=8, stroke_fill=(0, 0, 0, 140))
                d.text((x, 95), w, font=fb, fill=c_, anchor="lm", stroke_width=5, stroke_fill=(0, 0, 0)); x += ws[j] + sp
            return rgba(im)
        if s.c.get("caption_style") == "glow":
            txt_c = [w.strip(".,?!").capitalize() if w.strip(".,?!").islower() else w.strip(".,?!") for _, w in words]
            fg = ImageFont.truetype(FB, 90); ws = [fg.getlength(x) for x in txt_c]; tot = sum(ws) + sp * (len(ws) - 1)
            if tot > 930: fg = ImageFont.truetype(FB, int(90 * 930 / tot)); ws = [fg.getlength(x) for x in txt_c]; tot = sum(ws) + sp * (len(ws) - 1)
            im = Image.new("RGBA", (1060, 220), (0, 0, 0, 0)); glow = Image.new("RGBA", (1060, 220), (0, 0, 0, 0))
            dg = ImageDraw.Draw(glow); x = (1060 - tot) / 2
            for j, w in enumerate(txt_c):
                c_ = (255, 60, 60) if (j == act and w.lower() in s.KEY) else ((255, 214, 0) if j == act else (255, 255, 255))
                dg.text((x, 110), w, font=fg, fill=c_ + (170,), anchor="lm", stroke_width=6, stroke_fill=c_ + (120,)); x += ws[j] + sp
            im = Image.alpha_composite(im, glow.filter(ImageFilter.GaussianBlur(14)))
            d = ImageDraw.Draw(im); x = (1060 - tot) / 2
            for j, w in enumerate(txt_c):
                c_ = (255, 60, 60) if (j == act and w.lower() in s.KEY) else ((255, 214, 0) if j == act else (255, 255, 255))
                d.text((x, 110), w, font=fg, fill=c_, anchor="lm", stroke_width=4, stroke_fill=(0, 0, 0, 200)); x += ws[j] + sp
            return rgba(im)
        ws = [f.getlength(x) for x in txt]; tot = sum(ws) + sp * (len(ws) - 1)
        if tot > 930: f = ImageFont.truetype(F, int(92 * 930 / tot)); ws = [f.getlength(x) for x in txt]; tot = sum(ws) + sp * (len(ws) - 1)
        if s.c.get("caption_style") == "glow":
            im = Image.new("RGBA", (1060, 220), (0, 0, 0, 0)); glow = Image.new("RGBA", (1060, 220), (0, 0, 0, 0))
            dg = ImageDraw.Draw(glow); x = (1060 - tot) / 2; neons = [(0, 230, 255), (55, 255, 135), (255, 214, 0), (255, 65, 100)]
            for j, w in enumerate(txt):
                c_ = neons[hash(w) % len(neons)] if (j == act and w.lower() in s.KEY) else ((0, 230, 255) if j == act else (255, 255, 255))
                dg.text((x, 110), w, font=f, fill=c_ + (220,), anchor="lm", stroke_width=6, stroke_fill=c_ + (160,)); x += ws[j] + sp
            glow = glow.filter(ImageFilter.GaussianBlur(14)); im = Image.alpha_composite(im, glow)
            d = ImageDraw.Draw(im); x = (1060 - tot) / 2
            for j, w in enumerate(txt):
                c_ = neons[hash(w) % len(neons)] if (j == act and w.lower() in s.KEY) else ((0, 230, 255) if j == act else (255, 255, 255))
                d.text((x, 110), w, font=f, fill=c_, anchor="lm", stroke_width=3, stroke_fill=(0, 0, 0, 180)); x += ws[j] + sp
            return rgba(im)
        im = Image.new("RGBA", (1060, 190)); d = ImageDraw.Draw(im); x = (1060 - tot) / 2
        for j, w in enumerate(txt):
            c_ = (255, 255, 255)
            if j == act: c_ = (255, 60, 60) if w.lower() in s.KEY else (255, 214, 0)
            d.text((x + 4, 101), w, font=f, fill=(0, 0, 0, 150), anchor="lm", stroke_width=11, stroke_fill=(0, 0, 0, 150))
            d.text((x, 95), w, font=f, fill=c_, anchor="lm", stroke_width=8, stroke_fill=(0, 0, 0)); x += ws[j] + sp
        return rgba(im)
    def frame(s, i, src, kind, pinfo):
        t = i / FPS; sx = sy = 0; c = s.c
        for h in s.hits:
            if 0 <= t - h < .3: m = 20 * (1 - (t - h) / .3); sx += m * math.sin(i * 2.9 + h); sy += m * math.cos(i * 3.7 + h)
        mg = next((m for m in s.mgs if m["t0"] <= t < m["t1"]), None); br = next((b for b in s.br if b["t0"] <= t < b["t1"]), None)
        q = s.quote and s.quote[0] <= t < s.quote[1]
        if mg: fr = s.mg(t, mg); lay = "mg"
        elif br: fr = s.broll(t, br, sx, sy); lay = br.get("mode", "full")
        elif kind == "split":
            p0, n = pinfo; z = 1 + .07 * p0 / n; out = []
            for hh, cx in ((src[:960], .46), (src[960:], .56)):
                out.append(zoomed(hh, z, cx, .42, sx, sy, (W, 960)))
            fr = np.vstack(out); cv2.rectangle(fr, (0, 955), (W, 965), (22,22,22) if s.kinetic else (0,214,255), -1); lay = "split"
        else:
            si = max(j for j, x in enumerate(c["_segt"]) if x <= t + 1e-3); p = t - c["_segt"][si]
            z = (1.04 if si % 2 == 0 else 1.0) + (.006 if s.kinetic else .016) * p
            for h in s.hits:
                if 0 <= t - h < .8: z += .1 * (1 - (t - h) / .8)
            lay = "solo"
            cx, cy = .52, .36
            if s.kinetic:
                for shot in c.get("framing", []):
                    if shot["t0"] <= t < shot["t1"]:
                        z = shot.get("zoom", z)
                        cx, cy = shot.get("focus", [cx,cy])
                        break
            fr = zoomed(src, z, cx, cy, sx, sy)
            if s.kinetic and s.layers:
                import panels
                panels.room(fr,t,c.get("framing", []))
        if lay != "mg": fr = cv2.multiply(fr, s.vig, scale=1 / 255)
        if c.get("ecg") and c["ecg"][0] <= t < c["ecg"][1]: s.ecg(fr, t)
        if q: fr = (fr * .30).astype(np.uint8)
        for o, im in s.ov:
            if not (o["t0"] <= t < o["t1"]): continue
            d = t - o["t0"]; op = min(1, (o["t1"] - t) / .12); cx, cy = o.get("x", 540), o.get("y", 1060)
            if o["type"] == "x":
                p = ease(d / .35); L = 330; cyy = o.get("cy", 860)
                cv2.line(fr, (540 - L, cyy - L), (int(540 - L + 2 * L * min(1, p * 2)), int(cyy - L + 2 * L * min(1, p * 2))), (40, 40, 240), 40, cv2.LINE_AA)
                if p > .5: cv2.line(fr, (540 + L, cyy - L), (int(540 + L - 4 * L * (p - .5)), int(cyy - L + 4 * L * (p - .5))), (40, 40, 240), 40, cv2.LINE_AA)
                if d > .3: paste(fr, im, 540, o.get("y", 1360), eob((d - .3) / .25))
            elif o["type"] == "stamp": paste(fr, im, cx, cy, 1 + 1.1 * (1 - ease(d / .16)), op * min(1, d / .06 + .3))
            elif o.get("anim") == "slide": paste(fr, im, cx - (1 - ease(d / .25)) * 900, cy, 1, op)
            else: paste(fr, im, cx, cy, eob(d / .3) if o["t0"] > 0.05 else 1, op)
        if q:
            paste(fr, s.quote[2], 200, 520, 1, .9)
            for t0, im, y in s.quote[3]:
                if t >= t0: paste(fr, im, 540, y, 1 + .6 * (1 - ease((t - t0) / .14)))
        if s.kinetic and lay != "mg" and not q:
            import kinetic, panels
            if lay == "solo" and s.layers:
                panels.draw(s, fr, t)
            if lay == "full":
                if not hasattr(s,"shade"):
                    ramp = np.interp(np.arange(H),[0,500,865,1080,1510,1920],[1,1,.60,.6,.95,.9])
                    s.shade = cv2.merge([np.tile((255*ramp).astype(np.uint8)[:,None],(1,W))]*3)
                fr = cv2.multiply(fr,s.shade,scale=1/255)
            return kinetic.draw(s, fr, t, lay)
        if lay != "mg" and not q:
            for gi, (t0, t1, g) in enumerate(s.groups):
                if t0 <= t < t1:
                    act = max(j for j, (tw, _) in enumerate(g) if tw <= t + 1e-3)
                    if (gi, act) not in s.cache: s.cache[(gi, act)] = s.capimg(g, act, gi)
                    cy = s.capy[lay]
                    if lay == "split" and t < c.get("hook_end", 0): cy = s.capy.get("split_hook", 1180)
                    paste(fr, s.cache[(gi, act)], 540, cy, 1 + .13 * (1 - ease((t - g[act][0]) / .12)))
        for f0 in c.get("flash", []):
            if 0 <= t - f0 < .1: fr = cv2.addWeighted(fr, 1, np.full_like(fr, 255), .45 * (1 - (t - f0) / .1), 0)
        for f0 in c.get("red_flash", []):
            dd = t - f0
            if 0 <= dd < .28: fr = cv2.addWeighted(fr, 1 - .5 * (1 - dd / .28), np.full_like(fr, (20, 20, 230)), .5 * (1 - dd / .28), 0)
        return fr
    def ecg(s, fr, t):
        pts = []
        for x in range(0, W + 1, 6):
            p = ((x / 300) - (t * 1.3)) % 1.0; y = 0
            if .40 < p < .44: y = 25
            elif .44 <= p < .48: y = -190
            elif .48 <= p < .52: y = 85
            elif .62 < p < .72: y = -32 * math.sin((p - .62) / .1 * math.pi)
            pts.append((x, 1560 + int(y)))
        pts = np.array(pts, np.int32); cv2.polylines(fr, [pts], False, (170, 255, 190), 5, cv2.LINE_AA)

# ------------------------------------------------------------------ video pieces (cut + 9:16 reframe from the source)
def build_pieces(c):
    d = c["_dir"]; pd = os.path.join(d, "pc"); os.makedirs(pd, exist_ok=True)
    sw, sh = probe(c["video"]); cw = int(sh * 9 / 16) // 2 * 2; k = sw / 3840
    G = c.get("grade", "eq=contrast=1.10:saturation=1.14:brightness=-0.03:gamma=0.95,unsharp=5:5:0.5")
    sp = c.get("split", {"top": [0, 330, 1260, 1120], "bottom": [2580, 330, 1260, 1120]})
    info = []; lst = []
    sig = json.dumps([c["video"], c["base"], c["segments"], c["shots"], sp, G])
    for i, (shot, s, e) in enumerate(pieces(c)):
        n = round((e - s) * FPS); o = os.path.join(pd, f"{i:02}.mp4"); lst.append(f"file '{i:02}.mp4'\n")
        kind = shot["kind"]; info.append((kind, n))
        if kind == "split":
            T = [int(v * k) for v in sp["top"]]; B = [int(v * k) for v in sp["bottom"]]
            vf = (f"split[a][b];[a]crop={T[2]}:{T[3]}:{T[0]}:{T[1]},scale=1080:960[a2];[b]crop={B[2]}:{B[3]}:{B[0]}:{B[1]},scale=1080:960[b2];"
                  f"[a2][b2]vstack,{G}")
        else:
            x0 = int(min(max(shot["x"] * k - cw / 2, 0), sw - cw)); vf = f"crop={cw}:{sh}:{x0}:0,scale=1080:1920:flags=bicubic,{G}"
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{c['base'] + s:.4f}", "-i", c["video"], "-vf", f"fps={FPS}," + vf, "-frames:v", str(n),
             "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "13", "-pix_fmt", "yuv420p", o])
        print("piece", i, kind, n, flush=True)
    open(os.path.join(pd, "list.txt"), "w").write("".join(lst)); json.dump({"sig": sig, "info": info}, open(os.path.join(pd, "info.json"), "w"))
    return info
def get_pieces(c):
    p = os.path.join(c["_dir"], "pc", "info.json"); sp = c.get("split", {"top": [0, 330, 1260, 1120], "bottom": [2580, 330, 1260, 1120]})
    sig = json.dumps([c["video"], c["base"], c["segments"], c["shots"], sp, c.get("grade", "eq=contrast=1.10:saturation=1.14:brightness=-0.03:gamma=0.95,unsharp=5:5:0.5")])
    if os.path.exists(p):
        j = json.load(open(p))
        if j["sig"] == sig: return j["info"]
    return build_pieces(c)

def render(cfgp, test=None):
    c = load(cfgp); d = c["_dir"]
    if not os.path.exists(os.path.join(d, "vw.srt")): cmd_cut(cfgp)
    info = get_pieces(c); N = sum(n for _, n in info); clip = Clip(c)
    kinds, pinf = [], []
    for k_, n in info:
        for j in range(n): kinds.append(k_); pinf.append((j, n))
    want = {int(x * FPS) for x in (test or [])}
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-f", "concat", "-i", "list.txt", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                          stdout=subprocess.PIPE, cwd=os.path.join(d, "pc"), bufsize=W * H * 3)
    if not test:
        wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
                               "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "v.mp4"],
                              stdin=subprocess.PIPE, cwd=d)
    th = []
    for i in range(N):
        b = rd.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        if test and i not in want: continue
        fr = clip.frame(i, np.frombuffer(b, np.uint8).reshape(H, W, 3), kinds[i], pinf[i])
        if test: th.append(cv2.resize(fr, (270, 480), interpolation=cv2.INTER_AREA))
        else: wr.stdin.write(np.ascontiguousarray(fr).tobytes())
        if i % 300 == 0: print("frame", i, "/", N, flush=True)
    rd.stdout.close(); rd.wait()
    if test:
        while len(th) % 8: th.append(np.zeros((480, 270, 3), np.uint8))
        p = os.path.join(d, "preview.png"); cv2.imwrite(p, np.vstack([np.hstack(th[j:j + 8]) for j in range(0, len(th), 8)])); print("preview:", p); return
    wr.stdin.close(); wr.wait()
    mix(c)
    out = c["out"]; os.makedirs(os.path.dirname(out), exist_ok=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", "v.mp4", "-i", "mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
         "-movflags", "+faststart", "-t", f"{c['_dur']:.3f}", out], cwd=d)
    print("DONE", ascii(out))

# ------------------------------------------------------------------ music + sound effects (all made here = no copyright claims)
def mix(c):
    d = c["_dir"]; rng = np.random.default_rng(7); v, _ = sf.read(os.path.join(d, "voice.wav")); n = len(v); L = n + SR * 3
    mus = np.zeros(L); fx = np.zeros(L); dur = n / SR
    bp = lambda x, lo, hi: sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)
    lp = lambda x, f: sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)
    def add(b, t, x, g):
        i = max(0, int(t * SR)); x = x[:max(0, len(b) - i)]; b[i:i + len(x)] += x * g
    mtof = lambda m: 440 * 2 ** ((m - 69) / 12); T = lambda d_: np.arange(int(d_ * SR)) / SR
    def pluck(f, d_=.45): t = T(d_); return (np.sin(2*np.pi*f*t) + .35*np.sin(4*np.pi*f*t) + .12*np.sin(2*np.pi*3.01*f*t)) * np.exp(-t*9) * np.minimum(1, t*400)
    def marimba(f, d_=.6): t = T(d_); return (np.sin(2*np.pi*f*t) + .25*np.sin(8*np.pi*f*t)*np.exp(-t*30)) * np.exp(-t*6) * np.minimum(1, t*600)
    def bass(f, d_): t = T(d_); return lp(np.tanh(1.5*np.sin(2*np.pi*f*t)) * np.exp(-t*2.2) * np.minimum(1, t*300), 700)
    def pad(fs, d_):
        t = T(d_); e = np.minimum(t/.6, 1) * np.minimum((d_-t)/.6, 1)
        return lp(sum(np.sin(2*np.pi*f*t) + .5*np.sin(2*np.pi*f*1.004*t) for f in fs) * e, 1800) / len(fs)
    def kick(): t = T(.35); return np.sin(2*np.pi*(50*t + 90*(1-np.exp(-t*30))/30)) * np.exp(-t*9)
    def hat(): m = int(.05*SR); return bp(rng.normal(size=m), 7000, 14000) * np.exp(-np.arange(m)/SR*80)
    def snap(): m = int(.14*SR); return bp(rng.normal(size=m), 1200, 6000) * np.exp(-np.arange(m)/SR*35)
    th = T(.25); hb = np.sin(2*np.pi*52*th) * np.exp(-th*16)
    M = c.get("music", {}); BPM = M.get("bpm", 104); b = 60 / BPM
    CH = [(53, [65, 69, 72, 76]), (57, [64, 67, 69, 72]), (50, [62, 65, 69, 72]), (46, [62, 65, 70, 74])]     # playful F major
    DK = [(45, [57, 60, 64]), (41, [57, 60, 65]), (43, [55, 59, 62]), (40, [55, 59, 64])]                  # dark A minor
    MEL = [0, 2, 1, 3, 2, 0, 3, 1]
    def groove(t0, t1, e=1.0):
        k = 0; t = t0
        while t < t1 - .05:
            root, notes = CH[(k // 4) % 4]
            if k % 2 == 0: add(mus, t, kick(), .55 * e)
            add(mus, t + b / 2, hat(), .18 * e); add(mus, t, hat(), .08 * e)
            if k % 4 in (1, 3): add(mus, t, snap(), .22 * e)
            if k % 4 == 0: add(mus, t, bass(mtof(root), b * 1.8), .32); add(mus, t, pad([mtof(x - 12) for x in notes], min(b * 4, t1 - t + .3)), .10)
            if k % 4 == 2: add(mus, t, bass(mtof(root + 7), b * .9), .25)
            add(mus, t, marimba(mtof(notes[MEL[k % 8] % 4] + 12)), .13 * e)
            if k % 2 == 1: add(mus, t + b / 2, pluck(mtof(notes[(k + 1) % 4] + 12)), .07 * e)
            k += 1; t += b
    def dark(t0, t1, e=1.0):     # minor drone + heartbeat pulse (serious / tense stories)
        k = 0
        for a in np.arange(t0, t1, 8):
            root, notes = DK[k % 4]; dd = min(9.5, t1 - a + .5)
            add(mus, a, pad([mtof(x - 12) for x in notes] + [mtof(root)], dd), .45 * e); k += 1
        for x in np.arange(t0, t1, 60 / 84):
            add(mus, x, hb, .75 * e); add(mus, x + .18, hb, .45 * e)
    def stop(t0, t1, e=1.0):
        add(mus, t0, pad([mtof(38), mtof(45), mtof(51)], t1 - t0), .22 * e)
        for x in np.arange(t0 + .2, t1, .75): add(mus, x, hb, .55 * e); add(mus, x + .18, hb, .3 * e)
    def suspense(t0, t1, e=1.0):
        add(mus, t0, pad([mtof(41), mtof(48), mtof(56)], t1 - t0 + .3), .22 * e)
        for x in np.arange(t0, t1, b / 2): add(mus, x, hat(), .10 * e)
    FN = {"groove": groove, "dark": dark, "stop": stop, "suspense": suspense}
    enabled = M.get("enabled", True) and M.get("volume", 1) > 0
    use_pack = enabled and ("track" in M or not M.get("sections"))
    if use_pack:
        from soundtrack import bed
        mus[:n] = bed(c["name"], M, n, SR)
    for sec in (M.get("sections", []) if enabled and not use_pack else []):
        a, z, kind = sec[0], min(sec[1], dur + .2), sec[2]; e = sec[3] if len(sec) > 3 else 1.0
        FN[kind](a, z, e)
    if M.get("tapestop") is not None:
        t1 = M["tapestop"]; t0 = t1 - .7; sg = mus[int(t0 * SR):int(t1 * SR)].copy(); idx = np.cumsum(np.linspace(1, .15, len(sg)))
        idx = idx[idx < len(sg)].astype(int); ts = sg[idx] * np.linspace(1, 0, len(idx)); mus[int(t0 * SR):int(t1 * SR)] = 0; add(mus, t0, ts, 1)
    if M.get("descend") is not None:
        desc_t = M["descend"]
    else:
        desc_t = None
    # ---- SFX, loaded from sfx/ WAVs when present (fallback to synthesized SFX)
    sfx_dir = c.get("sfx_dir") or os.path.join(HERE, "sfx")
    def load_sfx(fname, fallback=None):
        p = os.path.join(sfx_dir, fname)
        if os.path.exists(p):
            w, sr = sf.read(p)
            if w.ndim > 1: w = w.mean(axis=1)
            if sr != SR:
                xi = np.linspace(0, len(w) - 1, int(len(w) * SR / sr))
                w = np.interp(xi, np.arange(len(w)), w)
            pk = np.max(np.abs(w))
            return w / pk if pk > 1e-6 else w
        return fallback
    t2 = T(.40); env = np.sin(np.pi * t2 / .40) ** 2; nz = rng.normal(size=len(t2))
    whoosh = bp(nz, 400, 2000) * env * (1 - t2 / .4) + bp(nz, 1500, 7000) * env * (t2 / .4)
    t3 = T(.07); pop = load_sfx("02_pop__text_label_appears.wav", np.sin(2 * np.pi * (450 + 2400 * t3) * t3) * np.exp(-t3 * 45))
    t4 = T(.9); hit = load_sfx("03_impact_hit__stamp_or_shock_moment.wav", np.sin(2*np.pi*(45*t4 + 50*(1-np.exp(-t4*18))/18)) * np.exp(-t4*5) + bp(rng.normal(size=len(t4)), 200, 3500) * np.exp(-t4*28) * .6)
    punch = load_sfx("04_short_punch__image_punch_in_or_quote_line.wav", hit[:int(.3 * SR)] * np.linspace(1, 0, int(.3 * SR)))
    def ding(f): t = T(1.2); return (np.sin(2*np.pi*f*t) + .4*np.sin(2*np.pi*2.76*f*t)*np.exp(-t*6)) * np.exp(-t*3)
    ding_wav = load_sfx("06_ding__checkmark_correct_answer.wav", ding(1319))
    tb = T(.45); buzz = load_sfx("05_wrong_buzz__red_X_mark.wav", lp(np.sign(np.sin(2 * np.pi * 110 * tb)) * np.exp(-tb * 3), 2500))
    wah_wav = load_sfx("08_wah_wah__fail_or_funny_letdown.wav")
    hb_wav = load_sfx("09_heartbeat__tense_serious_moment.wav")
    desc_wav = load_sfx("10_descend_notes__things_go_downhill.wav")
    bleep_wav = load_sfx("11_bleep__censor_bad_word.wav")
    if desc_t is not None:
        if desc_wav is not None: add(fx, desc_t, desc_wav, .20)
        else:
            for j, m in enumerate([77, 74, 70, 67, 62, 58]): add(mus, desc_t + j * .22, marimba(mtof(m)), .20)
    prev_end = [m["t1"] for m in c.get("mg", [])]
    if is_kinetic(c):
        for at in c.get("whips", []):
            add(fx, at - .16, whoosh, .038)
    for bb in c.get("broll", []):
        en = bb.get("enter", "slide" if bb.get("mode") == "card" else "whip")
        if en in ("slide", "whip"): add(fx, bb["t0"] - .12, whoosh, .05)
        elif en == "punch": add(fx, bb["t0"], punch, .20)
    for o in c.get("overlays", []):
        if o["type"] == "label": add(fx, o["t0"], pop, .20)
        elif o["type"] == "stamp": add(fx, o["t0"], hit, .30)
        elif o["type"] == "x": add(fx, o["t0"] + .1, buzz, .10)
    for h in c.get("hits", []): add(fx, h, hit, .30)
    if c.get("quote"):
        for t0, *_ in c["quote"]["lines"]: add(fx, t0, punch, .22)
    for m in c.get("mg", []):
        if m["type"] == "meter" and m.get("from", 0) < m.get("to", 1):
            ft = min(3.2, (m["t1"] - m["t0"]) * .65)
            for j in range(18): add(fx, m["t0"] + .45 + j * ft / 19, pluck(mtof(72 + j % 5 * 2), .12), .05)
            add(fx, m["t0"] + .4 + ft, ding(1568), .16); add(fx, m["t0"] + .55 + ft, ding(2093), .12)
        elif m["type"] in ("check", "radar", "pulse", "bars", "timeline", "call_split", "hex_badges", "pill_verdict", "conflict_nodes", "hour_arc", "seal_card", "tiktok_solve", "prison_grid", "scale_tilt", "causes_list", "plea_carrot", "stand_spot", "trap_2x2", "guilty_meter", "verdict_stamp"): add(fx, m["t0"] + .35, ding_wav, .14)
    if M.get("wahwah") is not None:
        if wah_wav is not None: add(fx, M["wahwah"], wah_wav, .07)
        else:
            for j, (f0, d_) in enumerate(((392, .35), (370, .35), (349, .35), (330, .9))):
                t = T(d_); f = f0 * (1 - .04 * t / d_ if j == 3 else 1); ph = 2 * np.pi * np.cumsum(f) / SR
                add(fx, M["wahwah"] + j * .36, lp(np.sign(np.sin(ph)) * .5 + np.sin(ph), 1500) * np.minimum(1, t * 30) * np.minimum(1, (d_ - t) * 8) * (1 + .15 * np.sin(2 * np.pi * 6 * t)), .07)
    SX = c.get("sfx", {})
    for t_ in SX.get("pops", []): add(fx, t_, pop, .20)
    for t_ in SX.get("hits", []): add(fx, t_, hit, .30)
    for t_ in SX.get("punches", []): add(fx, t_, punch, .20)
    for t_ in SX.get("buzzes", []): add(fx, t_, buzz, .10)
    for t_ in SX.get("dings", []): add(fx, t_, ding_wav, .14)
    for t_ in (SX["wahwah"] if isinstance(SX.get("wahwah"), list) else ([SX["wahwah"]] if SX.get("wahwah") is not None else [])):
        if wah_wav is not None: add(fx, t_, wah_wav, .07)
    for t_ in (SX["descend"] if isinstance(SX.get("descend"), list) else ([SX["descend"]] if SX.get("descend") is not None else [])):
        if desc_wav is not None: add(fx, t_, desc_wav, .20)
    if hb_wav is not None:
        hb_ranges = SX.get("heartbeat", [])
        if hb_ranges and isinstance(hb_ranges[0], (int, float)): hb_ranges = [hb_ranges]
        for a, b_ in hb_ranges:
            t_cur = float(a); seg_len = len(hb_wav) / SR
            while t_cur < float(b_) - .05:
                rem = int(min(len(hb_wav), (float(b_) - t_cur) * SR))
                add(fx, t_cur, hb_wav[:rem], .50); t_cur += seg_len
    cs = censor_set(c); vc = v.copy(); f_ = int(.015 * SR)
    if cs and os.path.exists(os.path.join(d, "vw.srt")):
        cf_fix = c.get("words", {}).get("fix", {})
        for a, b, w in srt(os.path.join(d, "vw.srt")):
            w2 = cf_fix.get(w.strip('"'), w.strip('"')).strip('.,?!"\'').lower()
            if w2 in cs:
                i0 = max(0, round((a - .02) * SR)); i1 = min(len(vc), round((b + .03) * SR))
                if i1 > i0:
                    if bleep_wav is not None:
                        rep = math.ceil((i1 - i0) / len(bleep_wav))
                        bleep = np.tile(bleep_wav, rep)[:i1 - i0].copy() * .06
                    else:
                        bt = np.arange(i1 - i0) / SR; bleep = np.sin(2 * np.pi * 880 * bt) * .06
                    bf = min(f_, len(bleep) // 3)
                    if bf > 0: bleep[:bf] *= np.linspace(0, 1, bf); bleep[-bf:] *= np.linspace(1, 0, bf)
                    if i0 >= f_: vc[i0 - f_:i0] *= np.linspace(1, 0, f_)
                    if i1 + f_ <= len(vc): vc[i1:i1 + f_] *= np.linspace(0, 1, f_)
                    vc[i0:i1] = bleep
    sf.write(os.path.join(d, "voice_clean.wav"), vc, SR)
    sf.write(os.path.join(d, "music.wav"), np.clip(mus[:n], -1, 1), SR); sf.write(os.path.join(d, "fx.wav"), np.clip(fx[:n], -1, 1), SR)
    volume = M.get("volume", .20 if use_pack else .42) if enabled else 0
    duck = ("threshold=0.045:ratio=2.1:attack=35:release=520" if use_pack
            else "threshold=0.03:ratio=6:attack=15:release=280")
    fc = ("[0]highpass=f=80,afftdn=nr=8,equalizer=f=3200:t=q:w=1:g=2.5,acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=2,asplit[v][k];"
          f"[1]volume={volume}[m];[m][k]sidechaincompress={duck}[md];[2]volume=0.9[f];"
          f"[v][md][f]amix=3:normalize=0,afade=t=out:st={dur - .12:.3f}:d=0.12,loudnorm=I=-14:TP=-1.5:LRA=9[o]")
    run(["ffmpeg", "-v", "error", "-y", "-i", "voice_clean.wav", "-i", "music.wav", "-i", "fx.wav", "-filter_complex", fc, "-map", "[o]",
         "-ar", "48000", "-ac", "2", "mix.wav"], cwd=d)

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit()
    {"transcribe": lambda: cmd_transcribe(a[1]), "words": lambda: cmd_words(*a[1:4]), "hear": lambda: cmd_hear(*a[1:4]),
     "shots": lambda: cmd_shots(*a[1:4]), "cut": lambda: cmd_cut(a[1]),
     "preview": lambda: render(a[1], [float(x) for x in a[2:]]), "render": lambda: render(a[1])}[a[0]]()
