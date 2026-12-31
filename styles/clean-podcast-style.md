# Clean Podcast Style

**Status:** Default style (`style: "clean-podcast"`, `caption_style: "er_clean"`, `words_per_caption: 3`). Read the global image-generation workflow in [SKILL.md](../SKILL.md) first.

This specification documents the exact settings produced by `clipkit.py` in our verified Clean Podcast Style renders (such as `clip21_admitted`, `clip22_surgeon`, and `clip23_recovery`).

---

## Visual & Pacing Rules

- **Aspect Ratio & Length:** `1080 × 1920` (9:16), `30 fps`, `61–65 seconds` final duration (TikTok 1-minute+ format).
- **Framing:** Face-tracked `solo` crops (`x` dead-center on the speaking host in `3840 × 2160` source units) and verified `split` shots (`split.top` / `split.bottom` `[x, y, w, h]` tuned when hosts sit far apart). Never leave a face off-center or allow original-video inset B-roll to peek in at the edges.
- **Hook (`0.0–4.2 s`):** Keep the speaker on screen in solo or split view for the first 3.00 seconds. No B-roll or cutaways before 3.00 s. After that, use them only when the story calls for one. Direct, concrete confession or shocking action hook in speech paired with a 2-line **red** hook banner at `y: 1520` (`y: 1680` on `split`).
- **Captions (`er_clean`):** Clean 2–4 word (`words_per_caption: 3`) **sentence-case** bold sans captions (`#FFFFFF` white with `#FFD600` yellow active-word highlight and `#FF4141` red keyword highlight), thin black stroke, soft drop shadow, NO opaque box.
- **B-Roll (`broll`):** 6–8 unique photorealistic AI images per clip (~50% `full` 9:16 scenes, ~50% `card` 1:1 rounded detail cards), `"enter": "cut"`, `"hits": []` (clean cuts only — zero whip, slide, or camera shake). Never reuse an image within a clip or across clips.
- **Motion Graphics (`mg`):** `mg: []` (always empty — viewers drop off on infographic slides).
- **Outro Banner (final ~4–4.5 s):** Comment-bait question banner (`bg: "yellow"`, `fg: "black"`) at `y: 1520` (`y: 1680` on `split`).
- **Audio:** Clean auto-ducked voice (`-14 LUFS`, `-1.5 dB` true peak) + explicit `sfx/` WAV cues. Music is optional: `"music": {"sections": [], "volume": 0}` for SFX-only edits, or `dark` / `suspense` / `stop` only (never `groove`).

---

## 1. Exact Typography, Font Families & Sizes

All dimensions are pixels on a `1080 × 1920` canvas.

| Element | Windows System Font (Primary) | Portable Bundled Fallback (SIL OFL 1.1) | Weight | Size | Case & Punctuation |
|---|---|---|---|---:|---|
| Captions (`er_clean`) | `segoeuib.ttf` (Segoe UI Bold) | `Montserrat-Bold.ttf` | Bold (700) | `76 px` (auto-scaled down proportionally if line width > `920 px`) | Sentence-case, trailing `.,?!` stripped |
| Hook & Outro Banners (`label`) | `seguibl.ttf` (Segoe UI Black) | `Montserrat-Black.ttf` | Black (900) | Hook: `58–60 px`, Outro: `54–56 px` (default `70 px`) | Uppercase 2-line (`\n`) |

- **Word Grouping (`words_per_caption: 3`):** Groups up to `3` words, breaking early on sentence punctuation (`.,?!`), pauses `> 1.0 s`, or total character count `> 18`.
- **Word Spacing & Tracking:** `sp = 26 px` fixed horizontal gap between words; native font kerning (no extra letter tracking).
- **Banner Line Spacing & Padding (`label()`):** Line height `int(size * 1.18)`, inner padding `pad = 34 px`, outer margin `+16 px`, corner radius `22 px`, vertical text anchor offset `-size * 0.06`.
- **Font Resolution & Licensing:**
  - On Windows, `clipkit.py` uses `C:\Windows\Fonts\seguibl.ttf` and `C:\Windows\Fonts\segoeuib.ttf`. Microsoft's license does not permit redistributing Windows system fonts inside a repository.
  - On macOS/Linux or portable setups, `clipkit.py` automatically falls back to the **SIL Open Font License 1.1** fonts bundled in [`clean-podcast-style/fonts/`](clean-podcast-style/fonts/): `Montserrat-Black.ttf` and `Montserrat-Bold.ttf` (see [LICENSE.txt](clean-podcast-style/fonts/LICENSE.txt)).
  - To force a specific local font directory on any OS, set `"clean_font_dir"` in `clip.json` to an absolute folder containing either (`seguibl.ttf`, `segoeuib.ttf`) or (`Montserrat-Black.ttf`, `Montserrat-Bold.ttf`).

---

## 2. Exact HEX Color Codes & Strokes

All values are RGB hex (converted to BGR internally for OpenCV compositing).

| Role | Name / Key | HEX | RGBA / Notes |
|---|---|---|---|
| Inactive caption word | `white` | `#FFFFFF` | `(255, 255, 255)` |
| Active spoken word | `yellow` | `#FFD600` | `(255, 214, 0)` |
| Active keyword (`keywords` list) | — | `#FF4141` | `(255, 65, 65)` |
| Caption main outline | `black` | `#000000` | `stroke_width = 5` |
| Caption drop shadow | — | `#000000` | `stroke_width = 8`, offset `(+3, +3)` px, `55%` alpha (`140/255`) |
| Hook banner background | `red` | `#D61420` | `(214, 20, 32)`, `100%` alpha |
| Hook banner text | `white` | `#FFFFFF` | `(255, 255, 255)` |
| Outro banner background | `yellow` | `#FFD600` | `(255, 214, 0)`, `100%` alpha |
| Outro banner text | `black` | `#000000` | `(0, 0, 0)` |
| Split-screen divider bar (10 px) | — | `#FFD600` | `y = 955..965`, BGR `(0, 214, 255)` |

No gradients are used in Clean Podcast Style (`er_clean` uses solid fills for crisp readability).

---

## 3. Caption Positioning, Highlights & Animations

- **Caption Anchor Positions (`caption_y` defaults):**
  - `solo`: `x = 540`, `y = 1290`
  - `full` B-roll: `x = 540`, `y = 1290`
  - `split`: `x = 540`, `y = 960` (`split_hook = 1180` while `t < hook_end`)
  - `card` B-roll: `x = 540`, `y = 1530`
- **Active Word Pop Animation:**
  - Every time the active spoken word advances (`t >= g[act][0]`), the caption image scales from `1.13` down to `1.00` over `0.12 s` (`120 ms`) using cubic ease-out:
    $$\text{scale}(t) = 1.0 + 0.13 \cdot \bigl(1 - \text{ease}((t - t_{\text{word}}) / 0.12)\bigr)$$
- **Banner Entry & Exit Animations (`overlays`):**
  - **Hook (`t0 <= 0.05`):** Appears immediately at `scale = 1.0` (no pop-in delay on frame 0).
  - **Mid / Outro (`t0 > 0.05`):** Elastic overshoot pop-in over `0.30 s` (`300 ms`) using `eob(d / 0.30)`.
  - **Exit fade-out:** Linear opacity ramp down over the final `0.12 s` (`120 ms`): `op = min(1, (t1 - t) / 0.12)`.

---

## 4. Easing Curves & Keyframes

`clipkit.py` uses two exact analytic easing functions (no motion blur on captions or cuts):

- **Cubic Ease-Out (`ease(x)`):**
  `1 - (1 - x) ** 3` (equivalent to CSS cubic-bezier `[0.33, 1, 0.68, 1]`), clamped to `[0, 1]`.
  Used for caption active-word settle (`0.12 s`), card zoom progress, and overlay fade-out.
- **Ease-Out-Back Overshoot (`eob(x)`):**
  `1 + (k + 1) * (x - 1) ** 3 + k * (x - 1) ** 2` with `k = 1.9` (peaks around `~1.12` before settling at `1.0`), clamped to `[0, 1]`.
  Used for `t0 > 0.05` banner pop-in (`0.30 s`).

---

## 5. Camera Movement, Grading, Vignette & Transitions

- **Color Grade (FFmpeg `vf`):**
  `eq=contrast=1.10:saturation=1.14:brightness=-0.03:gamma=0.95,unsharp=5:5:0.5`
- **Radial Vignette:**
  Elliptical radial falloff centered at `(540, 960)` with radii `(0.75 * W, 0.68 * H)` (`clip(1.06 - 0.42 * clip(r - 0.35, 0, 1)^1.4 * 1.6, 0.45, 1.0)`).
- **Solo Camera Push:**
  Alternating segments start at `z0 = 1.04` (even segments) or `1.00` (odd segments) and push smoothly by `+0.016 / sec`, centered at `(cx = 0.52, cy = 0.36)`.
- **Split Camera Push:**
  Default top/bottom crops `[0, 330, 1260, 1120]` and `[2580, 330, 1260, 1120]` (customizable via `split.top` / `split.bottom`), zooming `1.00 -> 1.07` across the shot with a `10 px` `#FFD600` divider at `y = 955..965`.
- **Transitions & Camera Shake:**
  `"hits": []` (no camera shake or punch-zoom hits) and `"enter": "cut"` on every B-roll image (no `whip`, `slide`, or motion blur).

---

## 6. B-Roll Positioning, Sizing & Animations

- **Full-Screen 9:16 (`"mode": "full"`, `"enter": "cut"`):**
  - Source image scaled with `INTER_LANCZOS4` to cover `1080 × 1920`, subtly sharpened (`addWeighted(im, 1.4, blur(2), -0.4, 0)`).
  - Slow linear zoom `"zoom": [1.0, 1.08]` centered at `focus: [0.5, 0.5]`.
- **Rounded 1:1 Card (`"mode": "card"`, `"enter": "cut"`):**
  - Square center-cropped to `1000 × 1000` (`INTER_LANCZOS4`, sharpened `1.35 / -0.35` with `blur(1.5)`).
  - Foreground card size `900 × 900 px` with `46 px` rounded corners (`rmask(900, r=46)`), centered at `(540, 860)`.
  - Background: same image scaled to `1920 × 1920`, center-cropped to `1080 × 1920`, `GaussianBlur(28)` at `55%` brightness.
  - Slow linear zoom `"zoom": [1.0, 1.10]` inside the card frame (`focus: [0.5, 0.5]`).

---

## 7. Sound Effects & Audio Mix

- **Voice Processing:** `highpass=f=80, afftdn=nr=8, equalizer=f=3200:t=q:w=1:g=2.5, acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=2`
- **Loudness & Mix:** Sidechain-ducked music (`threshold=0.03:ratio=6:attack=15:release=280`), `fx` at `0.9` gain, `0.12 s` end fade-out, normalized to **`loudnorm=I=-14:TP=-1.5:LRA=9`** (`48 kHz`, stereo AAC `256 kbps`).
- **SFX (`sfx/`):** Explicit `"sfx"` cues matched to story beats (`heartbeat` at `0.50`, `hits` at `0.30`, `punches` at `0.20`, `pops` at `0.20`, `dings` at `0.14`, `buzzes` at `0.10`, `descend` at `0.20`, `wahwah` at `0.07`), plus automatic `0.20` `pop` on `label` overlays and `0.06` `11_bleep` on censored words.
- **Music:** `"music": {"sections": [], "volume": 0}` for SFX-only clips, or `dark` / `suspense` / `stop` only (`volume` default `0.42`, never `groove`).

---

## 8. Step-by-Step Clean Podcast Workflow

1. **Setup:** Run `python setup.py` from the skill root until it prints `READY`.
2. **Transcribe & Pick Story:** Run `python clipkit.py transcribe "<video>"` -> read `work/_<video>/transcript.txt`. Pick a self-contained `61–65 s` storytime/mistake/shocking-action clip with a concrete `0–3 s` hook and TikTok-safe framing.
3. **Exact Cuts:** Run `python clipkit.py words "<video>" START LEN`, build `segments` inside silences, run `python clipkit.py cut clip.json`, verify every word & segment start (use `hear` on doubtful edges), and add `"words": {"fix": {...}}` for transcription typos.
4. **Camera Shots:** Run `python clipkit.py shots "<video>" START LEN`, inspect `work/_tmp/shots.png`, map `solo` `x` centers and verified `split` windows (never leave faces off-center or original inset B-roll visible).
5. **B-Roll Images (Global Rule):** Check available image tools; generate (or request from user with exact filenames, output windows, `9:16`/`1:1` ratios, and photorealistic prompts) 6–8 unique images (~half `full`, ~half `card`). Save RGB `.jpg`s into `work/<name>/images/`.
6. **Assemble `clip.json`:** Start from [`clean-podcast-style/example.json`](clean-podcast-style/example.json), keep `"style": "clean-podcast"`, `"caption_style": "er_clean"`, `"words_per_caption": 3`, `"mg": []`, `"hits": []`, `"enter": "cut"`, add hook/outro `overlays` and `sfx` cues.
7. **Multi-Frame Preview:** Run `python clipkit.py preview clip.json t1 t2 ...` covering every shot, B-roll, and banner, and inspect `preview.png`. Fix any framing or caption issues before rendering.
8. **Render & Verify:** Run `python clipkit.py render clip.json`, verify `1080 × 1920` and `61–65 s` via `ffprobe`, and deliver the MP4 path + 5-hashtag TikTok caption + reminders (listen to audio + enable AI-generated label).
