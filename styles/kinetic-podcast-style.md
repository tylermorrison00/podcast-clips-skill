# Kinetic Podcast Style

**Status:** Optional Style 2, based on the final Clip 11 edit (`caption_style: "kinetic"`, `style: "kinetic-podcast"`). Clean Podcast stays the default. Read the global image workflow in [SKILL.md](../SKILL.md) first.

## Visual & Pacing Rules

- **Aspect Ratio & Length:** 1080 × 1920, 30 fps, 61–65 seconds by default. Keep the user's cut for a text-only revision.
- **Framing:** Center each speaker in solo and split shots. Use the chest for text. Use a side stack only with empty space to the speaker's right. Keep eyes, mouth and gestures visible.
- **Hook:** Open with the speaker's own words. Build the first key phrase in the opening 2–4 seconds. Use the spoken payoff for the outro. No fixed red or yellow banners.
- **Captions:** Alternate brief white phrases with two or three tightly stacked lines. Let the first line stay while the key word arrives. Reserve color for meaning. Use a quiet line after a dense stack.
- **B-roll:** For a new edit plan 6–8 distinct realistic images, roughly half vertical scenes and half square objects. Clip 11 used three of each. Preserve existing images for a text-only pass.
- **Motion graphics:** Keep `mg`, `overlays` and camera `hits` empty. Use timed typography, selected whips and warm flashes.
- **Audio:** Prioritize speech. Aim for −14 LUFS with a −1.5 dB true peak target. Match explicit SFX to the story. Clip 11 used impacts and whip sounds with music off.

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

| Prefix or role | Clip 11 face and weight | Size | Fill from left to right |
|---|---|---:|---|
| Plain single line | Arial Regular 400, Italic 400 when i is divisible by 4 | 102 | #FFFFFF |
| Plain line in a stack | Arial Bold 700 | 122 | #FFFFFF |
| `*` main idea | Arial Bold 700 | 200 | #FF8F00 → #FFF800 |
| `*` when i is divisible by 3 | Arial Bold 700 | 200 | #FFDE00 → #FFFF18 |
| `!` contrast or surprise | Arial Bold Italic 700 | 200 | #FF25B6 → #FF74FA |
| `/` reflective or bridging phrase | Georgia Italic 400 | 200 | #89EAFF → #D8AEFF on odd groups, #FFFFFF on even groups |

- Use sentence case, keep acronyms uppercase and preserve names. Use tracking −0.052 em, a 6 px gap between ink bounds and 52 px transparent padding per side. Fit ink proportionally to 910 px maximum. Split long clauses before shrinking them. No opaque box or thick outline.
- Build the shadow under the glyphs in this order. Use #000000 at 84% with 9 px Gaussian radius and 7 px downward offset, then the first accent color at 54% with 18 px radius for marked lines, then #000000 at 45% with 4 px radius. Composite the sharp horizontal gradient last. Keep the glow off ordinary lines.
- The renderer checks Windows Fonts for arial.ttf, ariali.ttf, arialbd.ttf, arialbi.ttf and georgiai.ttf. To lock an authorized local set on any platform, set `kinetic_font_dir` to an absolute folder containing all five filenames. Missing files in an explicit override stop the render. Check the printed font paths.
- Without an override, unavailable faces resolve to bundled Liberation Sans Regular, Italic, Bold, Bold Italic and Liberation Serif Italic respectively. They load directly from this collection without installation. Review line breaks and spacing with fallbacks. For scripts outside these fonts' coverage, verify glyphs and shaping before delivery. This renderer targets left-to-right Latin captions.
- The Clip 11 faces are local system fonts. Keep them out of distributed archives. See [Microsoft font redistribution guidance](https://learn.microsoft.com/en-us/typography/fonts/font-faq). The five unmodified portable faces come from [Debian Liberation 2.1.5-1](https://deb.debian.org/debian/pool/main/f/fonts-liberation2/fonts-liberation2_2.1.5-1_all.deb) under [SIL OFL 1.1](kinetic-podcast-style/fonts/LICENSE.txt).

## 3. Place the lines and animate them

- Center around x 540. Use y 1045 for quiet text, 1090 for ordinary stacks, 1120 for sweep groups, 960 at the split seam and 1485 below image cards. Alternate horizontal offsets up to 88 px within the available margin. Ease the anchor near card changes over 280 ms.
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

Apply the global image rule. Use `mode: "full"` for a 9:16 setting and `mode: "card"` for a square detail. Use `enter: "cut"`, a gentle push from 1.00 to 1.14 and a blurred background behind the rounded card. Match the image to the spoken noun. Keep it visible long enough to recognize before returning to the speaker.

Solo zoom starts at 1.04 or 1.00 on alternating segments and grows by 0.006 per second. Split zoom rises by 7% across the shot. The divider is #161616. Keep the mild vignette. Check the crop at the end of each push.

Use `whips` sparingly at major changes. Each cue spans ±145 ms with alternating direction, up to 275 px travel, 3° rotation, 18% zoom and directional blur. The whoosh starts 160 ms early at gain 0.038. Keep image entries on cut to avoid doubling the effect. Use `light` at a reveal for a warm exposure lift from 40 ms before to 190 ms after the cue. Keep flashes isolated and away from rapid speech. These are output timestamps. Use explicit audio `sfx.hits` for selected impacts separately from camera `hits`. Use `music.sections: []` and volume 0 for the Clip 11 sound.

## 5. Preview, correct and deliver

Run from the skill root with your project path. After editing titles, preview the setup, impact, settled state and exit as well as every cut and B-roll change.

```sh
python clipkit.py preview clip.json 1.91 2.43 2.50 2.63 2.83 4.61 4.98 5.05 5.20 5.55
python clipkit.py render clip.json
```

Inspect preview.png at phone size. Play the render at normal speed and step through fast movements. Check speech sync, censored words, word spacing, glow, safe edges, eyes, split seams, image transitions, final hold and audio length. If a line is crowded, shorten the group or move the side stack. If the timing changed, update related cue lists before rendering again. Record approved adjustments with timestamps and settings in the project's edit notes. Keep media, user paths and private transcripts out of the shared skill.
