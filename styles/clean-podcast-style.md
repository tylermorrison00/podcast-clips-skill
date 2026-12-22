# Clean Podcast Style

**Status:** Default style (`caption_style: "er_clean"`, `style: "clean-podcast"`)

## Visual & Pacing Rules
- **Aspect Ratio & Length:** `1080x1920` (9:16), `61–65s` target duration.
- **Framing:** Face-tracked `solo` crops (`x` dead-center on speaker) and verified `split` shots (`split.top` / `split.bottom` tuned if faces are off-center).
- **Hook (0–4.2s):** Direct, concrete confession or shocking action hook + 2-line **red** hook banner (`bg: "red"`, `y: 1520` on solo, `y: 1680` on split).
- **Captions (`er_clean`):** 2–4 word (`words_per_caption: 3`) sentence-case bold sans captions (`white` text, `yellow` active-word highlight, thin black stroke, no background box).
- **B-Roll (`broll`):** 6–8 unique photorealistic AI images per clip (~50% `full` 9:16, ~50% `card` 1:1), `"enter": "cut"`, `"hits": []` (clean cuts, no whip/slide/camera shake). Never reuse images within or across videos.
- **Motion Graphics (`mg`):** `mg: []` (disabled).
- **Outro Label:** Comment-bait question banner (`bg: "yellow"`, `fg: "black"`, `y: 1520` on solo, `y: 1680` on split) in the final ~4 seconds.
- **Audio:** Clean voice (-14 LUFS auto-ducked) + `sfx/` cues (`hits`, `dings`, `pops`, `punches`, `heartbeat`, `buzzes`, `descend`, `bleep` on censored words). Music optional (`music.sections: []` when user wants SFX-only, or `dark`/`suspense` only — never `groove`).
