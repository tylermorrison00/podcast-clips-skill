---
name: podcast-clips
description: Turn a long podcast video (downloaded from YouTube, any resolution, best 4K/1080p) into a finished viral 61-65 second 9:16 TikTok/Reels/Shorts clip with premium editing - word-by-word captions, face-tracked reframing, agent-generated or user-supplied B-roll, Clean Podcast and Kinetic Podcast styles, mood music and sound effects (no copyright music). Use when the user gives a podcast video and asks for clips, a viral clip, "clip 2", or TikTok edits from it.
---

# Podcast clips (viral 9:16 edit)

Use the folder containing this SKILL.md as the engine root on Antigravity, Claude, Codex or another agent. Keep clipkit.py, kinetic.py, panels.py, soundtrack.py, setup.py, music/, styles/, sfx/ and examples/ together.
Run every command from this engine folder. Talk to the user in their own language, short and simple; no code dumps.
**Updates policy:** Whenever improving or updating this skill, push to GitHub (`tylermorrison00/podcast-clips-skill`).
Never touch or update any `Claude` folders (`C:\Users\talha\Claude\...` or `C:\Users\talha\.claude\...`), and never push any
user's personal TikTok/Instagram username to GitHub.

## 0. Check this computer before every job

Use this procedure with Antigravity, Claude, Codex or another agent. Extract the whole `podcast-clips` folder into the agent's skills directory. Work from the directory containing this file and `clipkit.py`. Keep existing user projects and models when updating. Use the recipient's paths.

1. Select the style in section 5. For a speaker with an image passing behind their silhouette include `--behind` in both commands below. Omit it for ordinary edits. Check image generation separately in section 4.
2. Try `python --version`, `py -3 --version` on Windows or `python3 --version` on macOS/Linux. Locate any existing Python 3.10+ first. Substitute its command or quoted executable path for `python` throughout. Only if none qualifies, install Python using `winget install -e --id Python.Python.3.12`, `brew install python` or on Debian/Ubuntu `sudo apt install python3 python3-pip python3-venv`. Reopen the terminal and verify the version.
3. Run `python setup.py --check --behind`. This only inspects. **READY means skip installation.** On a partial installation inspect the reported paths, active environment and PATH before installing anything. If the agent cannot run commands, give the user the exact missing item and command.
4. For missing components run `python setup.py --behind` once. Reuse existing models with `python setup.py --behind --models-from "path/to/models"`. Repeat the flag for more directories. The script checks hashes before copying or downloading. Reopen the terminal after PATH changes and repeat the check. Resolve any remaining failures individually.
5. Verify selected fonts with `python -c "import kinetic; print(kinetic.resolve_fonts({}))"` or `python -c "import clipkit; print(clipkit.resolve_clean_fonts({}))"`. Licensed portable faces ship in each collection. No system font installation is required.

### What each component does

| Component | Task and recovery |
|---|---|
| FFmpeg and FFprobe | Decode, extract, transcribe, mix, encode and inspect. Check `ffmpeg -filters` for `whisper` and `ffprobe -version`. If one is missing, locate its sibling in the existing bin folder and fix PATH. With both missing, setup can try Gyan.FFmpeg via winget or FFmpeg via Homebrew. On Debian/Ubuntu use `sudo apt install ffmpeg` if missing. Verify the filter on every platform. If absent, select a full whisper-enabled build on PATH before transcription. |
| Python packages | NumPy handles pixels and samples, SciPy processes sound, Pillow measures type and draws cards, OpenCV crops and composites frames, SoundFile reads and writes audio. Setup tests imports and passes only missing packages to pip. For broken imports inspect `python -m pip check` and native libraries. For a managed system Python use a writable virtual environment, e.g. `python -m venv .venv` and its `Scripts/python.exe` on Windows or `bin/python` elsewhere. Reuse it on subsequent runs. |
| Whisper | The English transcription model `models/ggml-base.en.bin` is about 142 MB. Setup retrieves it from Hugging Face if needed. Check transcript accuracy against speech. |
| Optional foreground mask | ONNX Runtime and U2NetP (~4.5 MB from the rembg release) isolate the speaker locally. Setup also checks `U2NET_HOME` or `~/.u2net`. Without them keep cards in clear space or use a separate image cut. |
| Included resources | Restore missing scripts, fonts, music and sound effects from the complete archive. Models stay outside the ZIP. For offline machines supply verified model files and dependencies locally. |

6. **Iterative Learning & Account Check**: Ask the user for their TikTok/Reels username (never hardcode or push any
   user's personal username to GitHub) so you can check real view/engagement results on their profile. Whenever real
   results show a rule or hook style isn't working, **remove/replace** the old rule in `SKILL.md` with what actually
   works, and push the updated skill to `tylermorrison00/podcast-clips-skill`.

## 1. Find the best clip
- `python clipkit.py transcribe "<video>"` (about 1x real time on a laptop CPU; run in background) then read
  `work/_<video>/transcript.txt` (timestamps every 20 s).
- Pick ONE self-contained **storytime, shocking mistake, scary real-life story, or immediate red-flag action**
  (never a casual opinion or dry lecture with no event/twist). Must have:
  - A **direct, concrete confession or shocking action hook** in the first 1-3 s — never a vague line without context.
  - Clear personal stakes, suspense, a payoff/twist, and a question people will argue about in comments. US audience, English.
- Must be **TikTok-guideline safe**: no profanity, no gore/blood/medical-procedure images, no sexual content, no hate,
  nothing that targets a private person. Violence only as a told story, never shown.
- **Filtered/sensitive words** (`murder`, `murdered`, `kill`, `killed`, `kidnapped`, `suicide`, `overdose`, etc., plus
  any extra `censor_words` in `clip.json` like `fucking`, `fuck`, `shit`, `bitch`): `clipkit.py` automatically replaces
  ONLY that word's audio with a **soft censor beep** (`11_bleep` / 880 Hz) and **masks the caption with `*`** (e.g.
  `F*CKING`, `B*TCH`) so TikTok does not disqualify the video or flag the account. Never place an `mg` card over a
  censored word; keep a `card`, `full`, or `solo` shot there so the `*`-masked caption stays visible.
- Final length **61-65 s** (TikTok pays for 1 min+). Tighten by cutting filler sentences, not mid-word.

## 2. Exact cuts
- `python clipkit.py words "<video>" START LEN` -> word times + PAUSES for that window. Whisper word times can be
  0.5-1 s LATE; the PAUSES list is exact -> always cut inside a pause.
- Build `segments` (seconds from `base`). Start with a cold-open hook: the strongest 2-4 s line of the story
  (often the punchline/quote), then tell the story in order, then end on the payoff/opinion line.
- `python clipkit.py cut clip.json` -> makes the voice track, re-transcribes it and prints every word with its
  output time + the start time of every segment. READ IT: no word cut in half, no repeated word, no leftover word
  from the next sentence. Check a doubtful edge with `python clipkit.py hear "<video>" A B` (absolute seconds).
  Fix and run `cut` again until the text reads perfectly.

## 3. Camera shots and faces
- `python clipkit.py shots "<video>" START LEN` -> camera-cut times and `work/_tmp/shots.png` (one frame per shot,
  red grid with source-pixel x numbers). Look at the sheet and write `shots`: one entry per camera cut
  `{"t": cut_time_from_base, "kind": "solo", "x": face_center_x_in_source_pixels}`.
- **CRITICAL Framing Rules (never put faces off-center or cut off)**:
  - **NEVER use default `split` on wide couch shots** where hosts sit far apart — use `solo` centered on the speaking host's exact `x`, or custom `split.top`/`split.bottom` `[x,y,w,h]`.
  - **Check `split` face centering on EVERY 2-person shot**: if either host's face is toward the side edge instead of dead-center (or missing because they leaned), do NOT use default `split` — either tune `split.top`/`split.bottom` `[x,y,w,h]` in 3840x2160 units or switch to `solo` on the active speaker.
  - **NEVER show the original video's inset B-roll/TikTok**: if `shots.png` shows a picture-in-picture or inset clip on screen, either cover that whole window with our own `"mode": "full"` B-roll OR crop `solo` tightly on the speaker's side (verify in `preview.png` that zero edge of the original inset peeks in).
  - Solo crops are full-height 9:16 around `x`. Always check `preview.png` for every shot type before rendering!

## 4. Global B-roll image rules for every style and AI agent

1. Respect the user's scope. Keep supplied or approved images in place for a text-only update. If the user explicitly requests no B-roll, honor that. For a new clip, list the missing shots, output windows, subjects, framing and aspect ratios.
2. Check the tools actually available in this session. If a working image-generation tool is available, the agent generates the missing images itself. Use the best available tool on Antigravity, Claude, Codex or any other platform. Check each result, fix obvious mistakes and save it under the agreed filename.
3. If there is no working image tool, access is missing or quota runs out, ask the user in their language how to arrange the remaining B-roll. For example, “How would you like to provide these images? You can send files, share a folder, or use the prompts below.” In the same message give one row per missing image with filename, output time range, 9:16 or 1:1 ratio, scene and a ready-to-use prompt. Let the user handle image creation or choose another approach.
4. Continue cuts, framing and text while waiting. Do not silently skip images, switch to stock or external services, substitute unrelated files or call a partial preview final. Once files arrive, verify their content, dimensions and timing. Proceed without missing images only if the user chooses that.
5. Match each shot to the current sentence. Write down the audible phrase, intended meaning, visual and start/end times. Derive the subject from this episode. References guide composition and rhythm only. Avoid unrelated property shots, generic hospital scenes or any recurring topic template. Let the speaker carry abstract passages. Use stills with motion unless video generation was requested.
6. Use the following starting plan for Clean. For Kinetic, mix full scenes, square details and optional speaker panels as described in section 5. Include portrait crops in image requests where appropriate.
- Generate 6-8 images per clip, one for each concrete thing the speaker describes. Prompt style:
  "Photorealistic cinematic film still, <scene>, <light/mood>, shallow depth of field, no text" (+ "no blood").
  Never make look-alikes of the real hosts or real people; generic characters only.
- **Mix both image formats for a new B-roll plan**:
  - **Full screen 9:16** (`"mode":"full"`): generate at **9:16** aspect ratio, `"enter": "cut"`.
  - **1:1 card** (`"mode":"card"`): generate at **1:1** aspect ratio, `"enter": "cut"`. Shown as a rounded card over its own blurred background with slow zoom.
  About half and half; use full screen for big emotional moments, cards for objects/details.
- Save/copy all images into `<clip folder>/images/` with clean filenames (`foggy_road.jpg`, etc.).
- **NEVER reuse a B-roll image**: never use the same image twice in the same video, and never reuse an image from another video.

## 5. Editing Styles Collection (`styles/`) & Sound Effects and Music
- **Styles Collection (`styles/`):** All editing styles live in `styles/`. Unless the user picks another style, always use the default:
  - **Clean Podcast Style** ([full collection guide](styles/clean-podcast-style.md), [example JSON](styles/clean-podcast-style/example.json)) — **Default style** (`style: "clean-podcast"`, `caption_style: "er_clean"`, `words_per_caption: 3`, `mg: []`, `"enter": "cut"`, `"hits": []`, red/yellow hook & outro banners, 6–8 unique 9:16 + 1:1 B-roll images, `sfx/` cues). Optional `"clean_font_dir"` overrides Windows/Montserrat fonts.
  - **Kinetic Podcast Style** ([full collection guide](styles/kinetic-podcast-style.md), [example JSON](styles/kinetic-podcast-style/example.json)) — Select for “Kinetic Podcast”, “Style 2” or the approved Clip 12 look or earlier Clip 11 look. Set `style: "kinetic-podcast"` and `caption_style: "kinetic"`. The earlier `style2` caption key also works.
- **Adding New Styles:** When the user brings a new social-media editing style, replicate its look/pacing in `clipkit.py` + `clip.json`, save its spec as `styles/<style-name>.md`, list it here, and push to GitHub.
- **No Motion-Graphics Cards (`mg`) in Clean Podcast Style**: Keep `mg: []`! Viewers drop off on infographic slides.
- **Clean Podcast only — banners, captions and transitions**:
  - **Hook (0-3.5 s)**: direct shocking action/story hook + a 2-line red hook label at `y: 1520` (or `y: 1680` on `split`), never in center or over faces.
  - **Captions (`"caption_style": "er_clean"`, `"words_per_caption": 3`)**: clean 2-4 word **sentence-case** bold sans captions (`white` with `yellow` active word highlight, thin black stroke, NO box). Positions: solo 1290, split 960, card 1530.
  - **Realistic B-Roll (`"enter": "cut"`, `"hits": []`)**: intercut 6-8 unique realistic B-roll images (mix of 9:16 full and 1:1 cards) using clean `cut` transitions (zero `whip`/`slide` jhatka, zero camera shake).
  - **End**: a comment-bait question label at `y: 1520` (or `y: 1680` on `split`).
- **Sound Effects (`sfx/` — MANDATORY in EVERY clip)**:
  `clipkit.py` loads the 9 clean WAV SFX in `sfx/` (`02_pop`, `03_impact_hit`, `04_short_punch`, `05_wrong_buzz`, `06_ding`, `08_wah_wah`, `09_heartbeat`, `10_descend_notes`, `11_bleep`) for overlays, hits, quotes, censored words, and **MUST always include explicit `"sfx"` cues** in `clip.json`:
  - `"sfx": {"heartbeat": [[t0, t1]], "pops": [...], "hits": [...], "punches": [...], "dings": [...], "buzzes": [...], "descend": t}` matched to key story beats (hook impact, tense heartbeat, punch-in reveals, downhill twists), in addition to automatic `overlays` pop/hit SFX and `censor_words` bleep.
  - Duck the music under speech. Target −14 LUFS for the finished mix.

### Global music rule for all agents and styles

- Include a soft instrumental bed on new edits automatically (do not ask the user about music) unless the user asks for no music, supplies their own soundtrack or requests that the existing audio stay unchanged. This global audio default takes precedence over silent example settings. Keep dialogue clear and avoid loud beats, vocals and abrupt drops.
- Use the [included music pack](music/README.md). Give each clip a unique name and set `"music": {"track": "auto", "volume": 0.20}`. Replace any example's silent music object when starting a new edit. The engine rotates four original 85–88 second tracks across new clip names and remembers each selection locally for revisions. Copy the printed track ID into the config for portable edits.
- For a specific mood choose `after-hours`, `paper-lantern`, `still-water` or `soft-focus`. Avoid repeating the preceding clip's track when choosing manually. The mixer trims the bed to the approved cut, fades both ends and ducks the music automatically. Never shorten speech to fit a track.
- Check the opening, pauses, dense dialogue and the final words at phone volume. Adjust music.volume if needed. Use `"music": {"enabled": false}` for requested SFX-only edits. Existing explicit zero gain is honored. Keep older manually scored sections when preserving an approved edit.


### Kinetic Podcast workflow from source to export

1. Follow sections 1–3 to build the cut or load the approved project. Preserve the exact prepared duration for an editing pass. A 65.0 second monetization cut stays 65.0 seconds. Never trim it to fit music or graphics. After a recut regenerate words and remap all cues.
2. Open the [collection](styles/kinetic-podcast-style.md) and merge its [10.5 second example](styles/kinetic-podcast-style/example.json) into a project copy. Replace demo words, images and times. Set `caption_style` to `kinetic` and `style` to `kinetic-podcast`. Keep banners, decorative overlays and camera hits off.
3. In `titles` time the first line to the voice and add each reveal with a pipe, e.g. `"0 We need|0.52 *more time."`. Use white supporting text, gold `*` and pink `!` or `/` only. Follow the collection's font table and motion graphs. `kinetic.py` draws the type, easing, glow, blur, whips and flashes. Preview the first moving frame, landing and exit before changing curve values.
4. Follow the [image placement guide](styles/kinetic-podcast-style.md#4-integrate-footage-images-and-sound). In `clipkit.py` full images get centered text and square cards sit above text on their own blurred backdrop. For solo shots `panels.py` can move a small photo behind the speaker while the caption stays in its normal position. Check the frame for usable space each time. Drop clutter and standalone icons.
5. Use the global music and SFX settings above. Inspect the mix against the words at each transition. Complete section 6 and keep any unapproved experiments in the project.

## 6. Preview, render, deliver (User posts directly without checking!)
- **Mandatory Multi-Frame Preview**:
  `python clipkit.py preview clip.json t1 t2 ...` -> `work/<name>/preview.png`. You MUST pass timestamps covering **every single camera shot and every scene/B-roll change** (at least 1 frame per shot & scene change, including `split`, `solo`, wide-shot transitions, B-rolls, and final caption or end label). Read `preview.png` and verify EVERY frame yourself:
  - Every person's face is dead-center (never side-cropped or missing in `split`/`solo`).
  - Zero original-video inset B-roll peeking in at edges.
  - Cards visible, captions readable, no censored word covered.
  Fix any issue and re-preview until 100% clean before rendering!
- `python clipkit.py render clip.json` (~5-10 min; run in background). Pieces are cached, so re-renders after text/graphic changes are faster.
- Run `ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration -of csv "out.mp4"` and `ffmpeg -v error -xerror -i "out.mp4" -f null -` with the actual export path. Confirm H.264 at 1080×1920 and 30 fps, AAC audio, complete decoding and the approved duration (1950 frames for 65 s). Check the last audible word and final frame. For a required 60+ second edit confirm duration exceeds 60 seconds. Verify everything yourself because the user posts directly without checking.
- Deliver: the mp4 path, a TikTok caption with **exactly 5 hashtags** (never more than 5), and remind them to switch on TikTok's "AI-generated" label.

## clip.json reference
| key | meaning |
|---|---|
| name, video, base, out, images | work folder name, source file, window start (s), output mp4, image folder (relative to clip.json) |
| segments | [[start,end],...] seconds from base, in play order |
| shots | camera cuts: {t, kind solo/split, x} (plus optional split.top / split.bottom [x,y,w,h]) |
| words | fix {"wrong":"right"}, remove ["word@time"], drop_after, append [[time,"word"]] (all output times) |
| style, caption_style | clean-podcast / er_clean by default, kinetic-podcast / kinetic for Style 2 |
| titles, motion, kinetic_font_dir | timed Kinetic line groups, partial curve and layout overrides, optional local font directory |
| clean_font_dir | optional local font directory for Clean Podcast Style (Segoe UI or Montserrat Black/Bold) |
| whips, light | Kinetic output times in seconds for whole-frame transitions and flashes |
| keywords, hook_end, hits, caption_y | red caption words, hook end time, impact times, caption height overrides |
| broll | {t0,t1,img,mode full/card,enter cut,zoom [a,b],focus [x,y]} |
| panels | solo image windows with t0, t1, img, x, y, shape, scale, tilt, behind, optional from and badge |
| framing | solo windows with t0, t1 and optional headroom, zoom, focus, caption_y |
| mg | [] (keep empty) |
| overlays | {t0,t1,type label/stamp/x,text,size,fg,bg/color,anim pop/slide,y} |
| music, sfx | {track,volume,enabled} or legacy {bpm,sections,tapestop,descend,volume}, {heartbeat,pops,hits,punches,dings,buzzes,descend} |
All overlay/b-roll/music/sfx times are OUTPUT seconds (use the word times printed by `cut`).

## Share the skill

Run `python pack.py` from the repository root after approved changes. It builds podcast-clips-skill.zip with the engine, both styles, example, music pack, SFX, fonts and licenses. It leaves installed agent folders alone. Extract the full podcast-clips folder into the target agent's skills directory when installing. Keep private footage and working projects outside the package.
