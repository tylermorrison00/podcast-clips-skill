# Kinetic Podcast Style

**Status:** Optional Style 2, based on the approved Clip 12 mix (`caption_style: "kinetic"`, `style: "kinetic-podcast"`). Clean Podcast stays the default. Read the global image workflow in [SKILL.md](../SKILL.md) first.

## Visual & Pacing Rules

- **Aspect Ratio & Length:** 1080 × 1920, 30 fps, 61–65 seconds by default. Preserve the approved cut for revisions, including the entire 65 s when supplied.
- **Framing:** Center each speaker in solo and split shots. Use the chest for text. Use a side stack only with empty space to the speaker's right. Keep eyes, mouth and gestures visible.
- **Hook:** Open with the speaker's own words. Build the first key phrase in the opening 2–4 seconds. Use the spoken payoff for the outro. No fixed red or yellow banners.
- **Captions:** Alternate brief white phrases with two or three tightly stacked lines. Let the first line stay while the key word arrives. Reserve color for meaning. Use a quiet line after a dense stack.
- **B-roll:** Mix full scenes, square cutaways and smaller speaker panels where the words justify them. Keep pauses for the speaker. Preserve existing images for a text-only pass.
- **Motion graphics:** Keep `mg`, `overlays` and camera `hits` empty. Use timed typography, selected whips and warm flashes.
- **Audio:** Prioritize speech. Aim for −14 LUFS with a −1.5 dB true peak target. Match explicit SFX to the story. Use the global music pack with dialogue ducking.

## 1. Build the timeline

1. Run setup, transcribe, inspect shots, choose cuts and run `cut` as described in the main skill. Verify the edited speech against the audio. Mark the hook, reveals, examples, changes of speaker and closing line.
2. Start from the current project's clip.json. Merge the [example fields](kinetic-podcast-style/example.json) at the top level. The example illustrates the opening only. Keep your own name, source, base, segments, shots, images and output path. For a revision keep existing audio and image settings unless requested.
3. Write every phrase from the corrected speech in `titles`. Use elapsed **output seconds** from the cut. A string starts a new group. A pipe adds a line to the same group at its own time. Earlier lines remain until the next group. Start at 0 for immediate text. A later first timestamp leaves a clean lead-in. The last group holds to the end.
4. Use strictly increasing, nonnegative times below the final duration. Keep one to three lines per group, usually one to four words per line. Align the important word to its audible onset. After a recut retime titles, side/sweep lists, image windows, SFX, whips and light cues. Markup goes before the first character of a line. Internal asterisks in censored words stay in place. Check the audio beep separately.
5. Preview adjacent frames. Fix the phrase boundary first if the word arrives too early. Change the entry duration only when the movement itself is too quick or slow.

```json
{
  "style": "kinetic-podcast",
  "caption_style": "kinetic",
  "titles": [
    "0 When|0.42 /you",
    "1.91 come out of|2.43 *surgery",
    "2.96 and you're in the|3.32 /recovery room",
    "4.03 the surgeon|4.61 is very|4.98 *hands off."
  ],
  "motion": {"sweep": [4.03], "side": []},
  "whips": [], "light": [], "hits": [], "mg": [], "overlays": []
}
```

Here the sweep uses group start 4.03. Its colored line arrives at 4.98. For a single highlighted word put that word on its own timed line. Keep the whole phrase readable after it settles.

## 2. Lock typography and color

All dimensions are pixels at 1080 × 1920. Group index i starts at zero. Hex values are RGB design stops before transparency and video compression.

| Prefix or role | Preferred face and weight | Size | Fill from left to right |
|---|---|---:|---|
| Plain single line | Arial Regular 400, Italic 400 when i is divisible by 4 | 102 | #FFFFFF |
| Plain line in a stack | Arial Bold 700 | 122 | #FFFFFF |
| `*` main idea | Arial Bold 700 | 200 | #FF8F00 → #FFF800 |
| `*` when i is divisible by 3 | Arial Bold 700 | 200 | #FFDE00 → #FFFF18 |
| `!` contrast or surprise | Arial Bold Italic 700 | 200 | #FF25B6 → #FF74FA |
| `/` reflective or bridging phrase | Georgia Italic 400 | 200 | #FF25B6 → #FF74FA |

- Use sentence case, keep acronyms uppercase and preserve names. Use tracking −0.052 em, a 6 px gap between ink bounds and 52 px transparent padding per side. Fit ink proportionally to 910 px maximum. Split long clauses before shrinking them. No opaque box or thick outline.
- Build the shadow under the glyphs in this order. Use #000000 at 84% with 9 px Gaussian radius and 7 px downward offset, then the first accent color at 54% with 18 px radius for marked lines, then #000000 at 45% with 4 px radius. Composite the sharp horizontal gradient last. Keep the glow off ordinary lines. For pink, add a dark backing from a 7×7 dilated mask with Gaussian sigma 3 and 83% opacity. Keep accents strictly gold and pink.
- The renderer checks Windows Fonts for arial.ttf, ariali.ttf, arialbd.ttf, arialbi.ttf and georgiai.ttf. To lock an authorized local set on any platform, set `kinetic_font_dir` to an absolute folder containing all five filenames. Missing files in an explicit override stop the render. Check the printed font paths.
- Without an override, unavailable faces resolve to bundled Liberation Sans Regular, Italic, Bold, Bold Italic and Liberation Serif Italic respectively. They load directly from this collection without installation. Review line breaks and spacing with fallbacks. For scripts outside these fonts' coverage, verify glyphs and shaping before delivery. This renderer targets left-to-right Latin captions.
- The Preferred faces are local system fonts. Keep them out of distributed archives. See [Microsoft font redistribution guidance](https://learn.microsoft.com/en-us/typography/fonts/font-faq). The five unmodified portable faces come from [Debian Liberation 2.1.5-1](https://deb.debian.org/debian/pool/main/f/fonts-liberation2/fonts-liberation2_2.1.5-1_all.deb) under [SIL OFL 1.1](kinetic-podcast-style/fonts/LICENSE.txt).

## 3. Place the lines and animate them

- Center around x 540. Use y 1045 for quiet text, 1090 for ordinary stacks, 1120 for sweep groups, 960 at the split seam and 1530 below square cards and 960 on full-screen images. Alternate horizontal offsets up to 88 px within the available margin. Align layout changes with phrase boundaries.
- Add a group start to `motion.side` only for suitable solo framing. Supporting lines start at x 825, y 644, fit to 432 px and scale to at most 79%. The payoff starts at y 1110. If it covers the speaker, remove that timestamp. Clip 11 used 35.20 and 43.12.
- Set `motion.sweep` to selected group starts for a horizontal accent. Examples from Clip 11 include 4.03, 17.44 and 54.55. Group timestamps belong to the specific edit. Replace them on new footage.
- A quiet line rises 25 px from 96% scale in up to 135 ms. An ordinary line rises 98 px from 91.5% in up to 236 ms. Stagger supporting words by up to 33 ms. A marked line rises 146 px from 81.5% in up to 265 ms. On a sweep the marked line travels 212 px horizontally with 6 px vertical movement. Bring it in as a unit.
- Cap entry at 65% of the available span. Lift earlier lines by 26 px over 250 ms as the next line lands. Fade up early. Let the scale gently overshoot, then hold sharp and still. Exit in up to 75 ms for quiet text or 120 ms otherwise, capped at 23% of the remaining line time. Hold the last group.
- Use premultiplied alpha, subpixel positioning and directional blur from 0.76 frames of travel. Disable below 2 px and cap the kernel radius at 12 px. Never blur a stationary caption.

### Motion graphs

Each cubic Bézier array is [x1, y1, x2, y2] from (0,0) to (1,1). The x axis is elapsed time and y is progress. Solve x before evaluating y. The renderer merges partial `motion` overrides with these defaults.

| motion key | Value | Function |
|---|---|---|
| position | [0.16, 0.28, 0.22, 1] | Quick arrival and soft stop |
| scale | [0.18, 0.15, 0.29, 1.10] | Small overshoot |
| opacity | [0.14, 0.05, 0.36, 1] | Early readability |
| reflow | [0.33, 0, 0.21, 1] | Move existing lines and card anchors |
| exit | [0.48, 0, 0.89, 0.46] | Accelerate out |
| entry, accent, delay | 0.236, 0.265, 0.033 | Seconds |

## 4. Integrate footage, images and sound

### Plan from the spoken words

Read section 4 of the main skill. Listen to the sentence before choosing an image. A speaker saying “we checked the list” can motivate a cropped checklist at the word “list”. If the point is that a place looks empty, show that space in context. Drop the visual if it suggests a different meaning. Change subject matter with each podcast. Keep abstract passages on the speaker. Never carry the reference topic into a different episode.

The example is a settings fragment. Supply `name`, absolute `video` and `out` paths, `base` in source seconds, `segments` and `shots` relative to base, and `images` relative to the project JSON. For the demo provide checklist.jpg, meal.jpg, shelter.jpg and conversation.jpg. Replace them and all cue times for the actual speech. Use output seconds for `framing`, `panels` and `broll`. Keep one image active at a time. Give it a readable hold between entry and exit.

| What the viewer needs | Configuration | Composition |
|---|---|---|
| Scene or emotional context | `broll` with `"mode":"full"`, 9:16 | Fill the frame. Keep the key subject away from center lettering. Shade for contrast. Center the text block at (540,960) throughout. |
| One detail with the speaker off screen | `broll` with `"mode":"card"`, 1:1 | Use a 900 px rounded square at (540,860) over a dimmed, blurred copy of that image. Center the caption below at y 1530. |
| Detail while the reaction matters | `panels` on solo shots | Keep normal chest captions. Choose a clear destination after checking face, hands and subtitles at both ends. Leave the speaker visible. |

For both cutaways use `"enter":"cut"` and `"zoom":[1,1.09]` for a gentle push. Inspect the final crop. Retain the square detail in the center of the source. For full images leave a quiet region behind the words. Avoid side stacks on these shots.

### Fit small panels to the shot

1. On a close-up choose free space above and to one side of the head. Run `python setup.py --check --behind` and if missing follow section 0. With `"behind":true`, panels.py uses a local ONNX foreground mask so the card rises from [540,619] behind the silhouette. Inspect hair edges, glasses and moving hands. If masking flickers move the panel into empty space or cut away.
2. For a wide or full-body shot use the available side space. With `"behind":false` the unmasked panel starts 75 px below its target. Override the starting center with `"from":[x,y]` if needed. Keep its entire path clear. Use `x` and `y` for the settled center in output pixels. Try scale 0.79 and tilt −6 degrees on the left or +5 on the right. Reduce size or omit if crowded.
3. Use `shape` of `portrait` (420×546), `square` or `circle` (420×420) before scaling. Center-crop the asset for its shape. A 6 px rim, rounded corners and soft shadow separate it from the speaker. Add `"badge":"list"` or `"badge":"meal"` only on a matching photo corner. Check the badge independently for face overlap. Omit unrelated symbols and floating icons.
4. The panel enters over 390 ms with [0.19,0.04,0.2,1] and leaves over 250 ms with [0.54,0,0.86,0.58]. Scale from 52% to 100% of target with perspective turn and directional blur. Inspect midway as well as at rest.
5. Prefer a natural crop. On plain curtains or walls only, try `"framing":[{"t0":0,"t1":3.8,"headroom":160}]`. The top extension is capped at 280 px. Inspect the ease before and after the window for stretching and jumps. Use a separate framing window with `"caption_y":1290` when the normal anchor covers a tight close-up. Choose values per shot. Do not force every card above the head.

### Camera, transitions and audio

Solo zoom starts at 1.04 or 1.00 on alternating segments and grows by 0.006 per second. Split zoom rises by 7% across the shot. The divider is #161616. Keep the mild vignette. Check the crop at the end of each push.

Use `whips` sparingly at major changes. Each cue spans ±145 ms with alternating direction, up to 275 px travel, 3° rotation, 18% zoom and directional blur. The whoosh starts 160 ms early at gain 0.038. Keep image entries on cut to avoid doubling the effect. Use `light` at a reveal for a warm exposure lift from 40 ms before to 190 ms after the cue. Keep flashes isolated and away from rapid speech. These are output timestamps. Use explicit audio `sfx.hits` for selected impacts separately from camera `hits`. Start with `"music":{"track":"auto","volume":0.20}`. Follow section 5 of the main guide for track rotation. Listen through quiet speech and the last fade. Reduce music or remove an effect if a word is masked.

## 5. Preview, correct and deliver

Run from the skill root with your project path. After editing titles, preview the setup, impact, settled state and exit as well as every cut and B-roll change.

```sh
python clipkit.py preview clip.json 1.91 2.43 2.50 2.63 2.83 4.61 4.98 5.05 5.20 5.55
python clipkit.py render clip.json
```

Inspect preview.png at phone size. Play the render at normal speed and step through fast movements. Check speech sync, censored words, word spacing, glow, safe edges, eyes, split seams, image transitions, final hold and audio length. If a line is crowded, shorten the group or move the side stack. If the timing changed, update related cue lists before rendering again. Record approved adjustments with timestamps and settings in the project's edit notes. Keep media, user paths and private transcripts out of the shared skill.
