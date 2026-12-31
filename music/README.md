# Soft instrumentals

These four original instrumental sketches were composed for podcast dialogue. They use synthesized keys, pads and bass. There are no third-party samples or vocals. The MP3s are included. No generation service is needed.

| Track ID | Length | BPM | Suggested use |
|---|---:|---:|---|
| after-hours | 85 s | 72 | Warm minor-key chords and a restrained piano figure for serious stories |
| paper-lantern | 87 s | 82 | Light broken chords with a gentle pulse for conversational clips |
| still-water | 88 s | 64 | Sparse, sustained tones for reflective or sensitive passages |
| soft-focus | 87 s | 88 | Soft syncopated keys for an explanatory story with steady pacing |

## Arrangement

Each sketch opens with a short motif, varies the voicing and rhythm through the middle, then resolves with a held chord and a fading tail. The mixer trims to the voice length, fades in over 0.55 s and fades out over the final 2.2 s. It ducks music under the voice. For clips longer than a track, the recording repeats.

## Use

Give each project a unique name. Set the music object to {"track":"auto","volume":0.20}. New clip names cycle through the four tracks. Rendering the same clip keeps its selection. Replace auto with a track ID when a particular mood is important. Choose a different ID to change an existing selection. The mapping lives in work/music-history.sqlite3 on that installation. Keep it out of the ZIP. To reproduce an edit on a different machine, save the chosen ID in clip.json.

For a requested silent background use {"enabled":false}. Zero volume also mutes music. A nonempty legacy sections list is used only when track is absent. A pack track takes priority over sections. Listen at low volume on the first sentence, a busy sentence, a pause and the last line. Lower the gain if speech competes with the keys or the music pumps.

## Rebuild

Run python music/compose.py from the skill directory only when regenerating the bundled recordings. This uses NumPy, SciPy and FFmpeg. The synthesis source includes the notes, tempo, arrangement and deterministic seed for each sketch.
