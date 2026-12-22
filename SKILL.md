---
name: podcast-clips
description: Turn a long podcast video (downloaded from YouTube, any resolution, best 4K/1080p) into a finished viral 61-65 second 9:16 TikTok/Reels/Shorts clip with premium editing - word-by-word captions, face-tracked reframing, agent-generated or user-supplied B-roll, Clean Podcast and Kinetic Podcast styles, mood music and sound effects (no copyright music). Use when the user gives a podcast video and asks for clips, a viral clip, "clip 2", or TikTok edits from it.
---

# Podcast clips (viral 9:16 edit)

Use the folder containing this SKILL.md as the engine root on Antigravity, Claude, Codex or another agent. Keep clipkit.py, kinetic.py, setup.py, styles/, sfx/ and examples/ together.
Run every command from this engine folder. Talk to the user in their own language, short and simple; no code dumps.
**Updates policy:** Whenever improving or updating this skill, push to GitHub (`tylermorrison00/podcast-clips-skill`).
Never touch or update any `Claude` folders (`C:\Users\talha\Claude\...` or `C:\Users\talha\.claude\...`), and never push any
user's personal TikTok/Instagram username to GitHub.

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
3. Choose the style in section 5 before planning images. Clean Podcast is the default (`style: "clean-podcast"`, `caption_style: "er_clean"`). Apply the global capability check in section 4 to every agent. Check Clean fonts with `python -c "import clipkit; print(clipkit.resolve_clean_fonts({}))"` and Kinetic fonts with `python -c "import kinetic; print(kinetic.resolve_fonts({}))"`. Both styles bundle portable SIL OFL fonts under `styles/<style>/fonts/`.
4. **Iterative Learning & Account Check**: Ask the user for their TikTok/Reels username (never hardcode or push any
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
5. Use the following shot plan for new clips with B-roll.
- Generate 6-8 images per clip, one for each concrete thing the speaker describes. Prompt style:
  "Photorealistic cinematic film still, <scene>, <light/mood>, shallow depth of field, no text" (+ "no blood").
  Never make look-alikes of the real hosts or real people; generic characters only.
- **Mix both image formats for a new B-roll plan**:
  - **Full screen 9:16** (`"mode":"full"`): generate at **9:16** aspect ratio, `"enter": "cut"`.
  - **1:1 card** (`"mode":"card"`): generate at **1:1** aspect ratio, `"enter": "cut"`. Shown as a rounded card over its own blurred background with slow zoom.
  About half and half; use full screen for big emotional moments, cards for objects/details.
- Save/copy all images into `<clip folder>/images/` with clean filenames (`foggy_road.jpg`, etc.).
- **NEVER reuse a B-roll image**: never use the same image twice in the same video, and never reuse an image from another video.

## 5. Editing Styles Collection (`styles/`) & Sound Effects
- **Styles Collection (`styles/`):** All editing styles live in `styles/`. Unless the user picks another style, always use the default:
  - **Clean Podcast Style** ([full collection guide](styles/clean-podcast-style.md), [example JSON](styles/clean-podcast-style/example.json)) — **Default style** (`style: "clean-podcast"`, `caption_style: "er_clean"`, `words_per_caption: 3`, `mg: []`, `"enter": "cut"`, `"hits": []`, red/yellow hook & outro banners, 6–8 unique 9:16 + 1:1 B-roll images, `sfx/` cues). Optional `"clean_font_dir"` overrides Windows/Montserrat fonts.
  - **Kinetic Podcast Style** ([full collection guide](styles/kinetic-podcast-style.md), [example JSON](styles/kinetic-podcast-style/example.json)) — Select for “Kinetic Podcast”, “Style 2” or the Clip 11 look. Set `style: "kinetic-podcast"` and `caption_style: "kinetic"`. The earlier `style2` caption key also works.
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

- Include a soft instrumental bed on new edits unless the user asks for no music, supplies their own soundtrack or requests that the existing audio stay unchanged. This global audio default takes precedence over silent example settings. Keep dialogue clear and avoid loud beats, vocals and abrupt drops.
- Use the [included music pack](music/README.md). Give each clip a unique name and set `"music": {"track": "auto", "volume": 0.20}`. Replace any example's silent music object when starting a new edit. The engine rotates four original 85–88 second tracks across new clip names and remembers each selection locally for revisions. Copy the printed track ID into the config for portable edits.
- For a specific mood choose `after-hours`, `paper-lantern`, `still-water` or `soft-focus`. Avoid repeating the preceding clip's track when choosing manually. The mixer trims the bed to the approved cut, fades both ends and ducks the music automatically. Never shorten speech to fit a track.
- Check the opening, pauses, dense dialogue and the final words at phone volume. Adjust music.volume if needed. Use `"music": {"enabled": false}` for requested SFX-only edits. Existing explicit zero gain is honored. Keep older manually scored sections when preserving an approved edit.


### Kinetic Podcast workflow from source to export

1. Follow sections 0–3. Work from the corrected edited speech. Keep the source shots and the output caption clock separate. Follow section 4 for missing images. For a motion-only request preserve existing media, cuts, grade and audio.
2. Read [the complete Kinetic specification](styles/kinetic-podcast-style.md). Merge the example's style fields into your own clip.json. Keep `mg`, `overlays` and camera `hits` empty. Replace the example titles and all cue times. Use the spoken hook and closing line without Clean's banners.
3. Write timed `titles` for the entire edit. Example: `"4.03 the surgeon|4.61 is very|4.98 *hands off."`. Each string replaces the previous group. Pipes add lines. Times must increase and stay inside the clip. A marked line animates together. Listen and check spelling, punctuation and censor masks. Automatic word grouping does not rewrite these manual captions.
4. Use Arial 102 px regular or italic for quiet lines and Arial Bold 122 px for white #FFFFFF supporting text. Use 200 px for the following accents. Prefix * with Arial Bold for #FF8F00 → #FFF800 or #FFDE00 → #FFFF18, ! with Arial Bold Italic for #FF25B6 → #FF74FA, and / with Georgia Italic for #FFFFFF or #89EAFF → #D8AEFF. Track at −0.052 em, fit to 910 px and keep 6 px between lines. Add a soft black shadow and 18 px accent glow at 54%. Check the renderer's printed font paths. It prefers installed faces and carries five licensed Liberation fallbacks. For an exact local set supply `kinetic_font_dir` as described in the collection.
5. Alternate quiet white text with a two- or three-line build. Use x 540, y 1045–1120 for solo, 960 for split and 1485 for cards. Put group start times in `motion.side` for clear space on the right or `motion.sweep` for strong horizontal reveals. Keep faces readable. Follow the guide's Bézier curves for position, scale, opacity, reflow and exit. Start with 135/236/265 ms quiet/normal/accent entries, up to 33 ms stagger and velocity-based blur. Let the text settle before exiting.
6. Match B-roll to the spoken detail using full scenes or rounded cards. Keep image entries on cut. Add selected `whips` for camera changes and `light` for isolated warm flashes. Use `sfx.hits` on reveals and check the voice against the mix. A whip already supplies a whoosh.
7. Follow section 6. In addition to each shot, inspect the first frame, peak motion, settled caption and exit. Verify the final line holds through the last word. Save the chosen settings and small improvements in project notes for later reuse.

## 6. Preview, render, deliver (User posts directly without checking!)
- **Mandatory Multi-Frame Preview**:
  `python clipkit.py preview clip.json t1 t2 ...` -> `work/<name>/preview.png`. You MUST pass timestamps covering **every single camera shot and every scene/B-roll change** (at least 1 frame per shot & scene change, including `split`, `solo`, wide-shot transitions, B-rolls, and final caption or end label). Read `preview.png` and verify EVERY frame yourself:
  - Every person's face is dead-center (never side-cropped or missing in `split`/`solo`).
  - Zero original-video inset B-roll peeking in at edges.
  - Cards visible, captions readable, no censored word covered.
  Fix any issue and re-preview until 100% clean before rendering!
- `python clipkit.py render clip.json` (~5-10 min; run in background). Pieces are cached, so re-renders after text/graphic changes are faster.
- Check the result: duration 61-65 s, 1080x1920. Verify everything yourself because the user posts directly without checking.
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
| mg | [] (keep empty) |
| overlays | {t0,t1,type label/stamp/x,text,size,fg,bg/color,anim pop/slide,y} |
| music, sfx | {track,volume,enabled} or legacy {bpm,sections,tapestop,descend,volume}, {heartbeat,pops,hits,punches,dings,buzzes,descend} |
All overlay/b-roll/music/sfx times are OUTPUT seconds (use the word times printed by `cut`).

## Share the skill

Run `python pack.py` from the repository root after approved changes. It builds podcast-clips-skill.zip with the engine, both styles, example, music pack, SFX, fonts and licenses. It leaves installed agent folders alone. Extract the full podcast-clips folder into the target agent's skills directory when installing. Keep private footage and working projects outside the package.
