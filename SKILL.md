---
name: podcast-clips
description: Turn a long podcast video (downloaded from YouTube, any resolution, best 4K/1080p) into a finished viral 61-65 second 9:16 TikTok/Reels/Shorts clip with premium editing - word-by-word captions, face-tracked reframing, AI b-roll (Google Flow images, full-screen 9:16 and 1:1 cards), plain-background motion-graphics scenes, kinetic quote, mood music and sound effects made in code (no copyright music). Use when the user gives a podcast video and asks for clips, a viral clip, "clip 2", or TikTok edits from it.
---

# Podcast clips (viral 9:16 edit)

Everything runs on the user's computer with free tools. The engine is the Antigravity skill folder that holds this file
(`C:\Users\talha\.gemini\config\skills\podcast-clips`: `clipkit.py`, `setup.py`, `examples/`).
Run every command from this engine folder. Talk to the user in their own language, short and simple; no code dumps.
**Updates policy:** Whenever improving or updating this skill, ONLY update this Antigravity skill folder and push to
GitHub (`tylermorrison00/podcast-clips-skill`, including `podcast-clips-skill.zip`). Never touch or update any `Claude`
folders (`C:\Users\talha\Claude\...` or `C:\Users\talha\.claude\...`).

## 0. Setup - ALWAYS first, install whatever is missing (do not ask the user to do it)
1. Python 3.10+ must exist. If `python --version` fails: Windows `winget install -e --id Python.Python.3.12`
   (then use the full path `%LOCALAPPDATA%\Programs\Python\Python312\python.exe`), macOS `brew install python`,
   Linux `sudo apt install python3 python3-pip`.
2. `python setup.py` - checks and installs the rest by itself:
   FFmpeg 8+ full build WITH the whisper filter (Windows: winget `Gyan.FFmpeg`, ~200 MB; reopen the terminal after),
   Python packages `numpy scipy pillow opencv-python-headless soundfile` (~120 MB),
   whisper speech model `models/ggml-base.en.bin` (142 MB, downloaded in 8 parallel parts, checksum verified),
   fonts (Windows has Segoe UI Black + Impact; elsewhere it downloads free Montserrat + Anton).
   Run it again until it prints `READY`. Tell the user sizes before big downloads if they asked to be told.
3. Images: always generate directly with the agent's built-in **image-generator (Nano Banana)** tool and save/copy into
   `<clip folder>/images/`. Never ask the user to log in to Google Flow or open a browser for images.
4. **Iterative Learning & Account Check**: Ask the user for their TikTok/Reels username (never hardcode or push any
   user's personal username to GitHub) so you can check real view/engagement results on their profile. Whenever real
   results show a rule or hook style isn't working, **remove/replace** the old rule in `SKILL.md` with what actually
   works, and push the updated skill + zip to GitHub.

## 1. Find the best clip
- `python clipkit.py transcribe "<video>"` (about 1x real time on a laptop CPU; run in background) then read
  `work/_<video>/transcript.txt` (timestamps every 20 s).
- Pick ONE self-contained **storytime, shocking mistake, or real red-flag incident** (never a casual opinion or
  general discussion with no event/twist). Must have:
  - A **direct, concrete confession or shocking action hook** in the first 1-3 s (e.g. *"I fed my patient."*,
    *"She called his job instead of 911."* — never a vague philosophical line without context).
  - Clear personal stakes, suspense, a payoff/twist, and a question people will argue about in comments. US audience, English.
- Must be **TikTok-guideline safe**: no profanity, no gore/blood/medical-procedure images, no sexual content, no hate,
  nothing that targets a private person. Violence only as a told story, never shown.
- **Filtered/sensitive words** (`murder`, `murdered`, `kill`, `killed`, `kidnapped`, `suicide`, `overdose`, etc., plus
  any extra `censor_words` in `clip.json`): `clipkit.py` automatically replaces ONLY that word's audio with a **soft
  censor beep** (880 Hz, gentle volume) and **masks the caption with `*`** (e.g. `M*RDERED`, `K*DNAPPED`, `K*LL`) so
  TikTok does not disqualify the video or flag the account. Never place an `mg` card over a censored word (`mg` hides
  captions); keep a `card`, `full`, or `solo` shot there so the `*`-masked caption stays visible.
- Final length **61-65 s** (TikTok pays for 1 min+). Tighten by cutting filler sentences, not mid-word.

## 2. Exact cuts
- `python clipkit.py words "<video>" START LEN` -> word times + PAUSES for that window. Whisper word times can be
  0.5-1 s LATE; the PAUSES list is exact -> always cut inside a pause.
- Build `segments` (seconds from `base`). Start with a cold-open hook: the strongest 2-4 s line of the story
  (often the punchline/quote), then tell the story in order, then end on the payoff/opinion line.
- `python clipkit.py cut clip.json` -> makes the voice track, re-transcribes it and prints every word with its
  output time + the start time of every segment. READ IT: no word cut in half, no repeated word, no leftover word
  from the next sentence. Check a doubtful edge with `python clipkit.py hear "<video>" A B` (absolute seconds) or
  a short energy check. Fix and run `cut` again until the text reads perfectly.

## 3. Camera shots and faces
- `python clipkit.py shots "<video>" START LEN` -> camera-cut times and `work/_tmp/shots.png` (one frame per shot,
  red grid with source-pixel x numbers). Look at the sheet and write `shots`: one entry per camera cut
  `{"t": cut_time_from_base, "kind": "solo", "x": face_center_x_in_source_pixels}`; a wide 2-person shot is
  `{"kind": "split"}` (stacked top/bottom 9:16; tune `split.top/bottom` crops [x,y,w,h] in 3840x2160 units if faces
  are cut). Solo crops are full-height 9:16 around x.

## 4. B-roll images (Nano Banana / built-in image-generator)
- Generate 6-8 images per clip using the built-in `image-generator` (Nano Banana) tool, one for each concrete thing
  the speaker describes. Prompt style:
  "Photorealistic cinematic film still, <scene>, <light/mood>, shallow depth of field, no text" (+ "no blood").
  Never make look-alikes of the real hosts or real people; generic characters only.
- **Mix both styles in every clip** (the user wants both):
  - **Full screen 9:16** (`"mode":"full"`): generate at **9:16** aspect ratio. Entry `"whip"`
    (fast horizontal slide + motion blur, gets a subtle whoosh) or `"punch"` (zoom-in hit) or `"cut"`.
  - **1:1 card** (`"mode":"card"`): generate at **1:1** aspect ratio. Shown as a rounded card over its own blurred
    background, slow zoom, enters with `"slide"` (gets a subtle whoosh), `"pop"`, or `"cut"` when it follows another scene directly.
  About half and half; use full screen for big emotional moments, cards for objects/details.
- Save/copy all images into `<clip folder>/images/` with clean filenames (`foggy_road.jpg`, etc.).
- **NEVER reuse a B-roll image**: never use the same image twice in the same video, and never reuse an image from
  another video. Every B-roll slot in every video must have its own unique image (if image quota runs out, wait or tell
  the user instead of reusing old images).

## 5. Design (what made the approved clips look premium)
- **Hook (0-3.8 s)**: cold-open line + a 2-line red title label (e.g. "THE MOST EMBARRASSING\nMOMENT OF HER CAREER").
  Place the hook label at `y: 1520` (below captions at `1290`), NEVER in the center (`y≈960`) or over faces.
- **Captions**: **1-word at a time** (`words_per_caption: 1`, default), uppercase, white with black stroke, active word
  yellow, keywords red (`keywords`). Positions: solo 1290, split 960, card 1530.
- **Something new on screen every 2-5 s**: b-roll, label (`anim` pop/slide), stamp (rotated Impact box for the
  key words: "BARE HANDED", "THEY DIDN'T."). Never place labels, stamps, or `X` overlays in the center over faces
  (especially never use `X` over a `split` 2-person shot). Use `y: 1520` (below captions) or place overlays only over
  B-roll/empty background where no face is covered. Never put text over eyes/mouth.
- **3-4 varied motion-graphics scenes on a plain animated background** (`mg`): use **different** types across the
  clip so it never feels repetitive: `meter` (fills 0->100% or drains 100->0%), `check` (ring + check mark + big word),
  `radar` (sweeping radar scanner + pulsing rings), `pulse` (alert triangle + live ECG waveform), `bars` (animated
  multi-bar chart with `bars: [["LABEL", 0.9], ...]`). Themes navy/teal/red/purple/dark. 2-4 s each, placed where
  the speaker explains an idea (never over a censored word).
- **Kinetic quote**: the most dramatic line full-screen, word groups slamming in on a darkened frame (`quote`).
- **Hits** (`hits`): small shake + zoom punch + impact sound on the big moments.
- **End**: a comment-bait question card at `y: 1520` (`"WOULD YOU HAVE STOPPED\nOR KEPT DRIVING?"`, or YES/NO).
- **Sound**: whoosh ONLY when something visibly slides/whips in, kept subtle (`0.05` amplitude in `clipkit.py` so it
  never overpowers the voice). Labels pop, stamps hit, meters tick + ding, X buzzes.
- **Music** (made in code, no copyright): `music.sections` = [[start, end, kind, energy]] with kinds
  `groove` (playful premium marimba/pluck beat), `dark` (minor drone + heartbeat for serious/violent stories),
  `suspense` (hook), `stop` (music drops out, only drone + heartbeat, for the big disappointing/shocking line).
  Extras: `tapestop` (time the beat tape-stops into a `stop`), `descend` (falling notes), `wahwah` (comic fail).
  Voice is auto-ducked; loudness -14 LUFS.
- Optional: `ecg` [t0,t1] heart-monitor line, `flash` / `red_flash` times.

## 6. Preview, render, deliver
- `python clipkit.py preview clip.json 0.5 2.5 ...` (8-40 output seconds) -> `work/<name>/preview.png`. Look at it:
  faces not covered, cards visible, captions readable, MG scenes animate. Fix, preview again.
- `python clipkit.py render clip.json` (~10-15 min on a 2-core laptop; run in background). Pieces are cached, so
  re-renders after text/graphic changes are faster.
- Check the result: duration 61-65, 1080x1920, transcribe it once more, frame sheet. You cannot hear: tell the user
  to listen once before posting.
- Deliver: the mp4 path, a TikTok caption with 5-6 hashtags, and remind them to switch on TikTok's "AI-generated"
  label (realistic AI images). Default save folder on the original PC: `Downloads\Claude Videos\Podcast Clips`.

## clip.json reference (see examples/bare_hand/clip.json - the approved "Clip 2")
| key | meaning |
|---|---|
| name, video, base, out, images | work folder name, source file, window start (s), output mp4, image folder (relative to clip.json) |
| segments | [[start,end],...] seconds from base, in play order |
| shots | camera cuts: {t, kind solo/split, x} |
| words | fix {"wrong":"right"}, remove ["word@time"], drop_after, append [[time,"word"]] (all output times) |
| keywords, hook_end, hits, caption_y | red caption words, hook end time, impact times, caption height overrides |
| broll | {t0,t1,img,mode full/card,enter whip/punch/cut/slide/pop,dir 1/-1,zoom [a,b],focus [x,y]} |
| mg | {t0,t1,type meter/check,theme,title,sub,from,to,done_text / word,line1,line2} |
| overlays | {t0,t1,type label/stamp/x,text,size,fg,bg/color,anim pop/slide,y} |
| quote | {t0,t1,lines [[time,text,color,size,y],...]} |
| music | {bpm,sections,tapestop,descend,wahwah,volume} |
All overlay/b-roll/music times are OUTPUT seconds (use the word times printed by `cut`).
