# Rapid-6 Reel Builder — six stories in, one voiced vertical news reel out

A Python + ffmpeg pipeline that turns six short news stories into a single
vertical (1080×1920) video: branded headline cards, word-timed captions, a
voiceover per story, a quiet music bed, loudness normalisation, a cover
frame and per-segment QA stills — in one command.

Built for a live production workflow: this pipeline produces the daily
rapid-fire video roundup for a daily AI/tech news outlet, where six stories
are swept, written and voiced through the day and the finished reel is
assembled in minutes rather than edited by hand. Publishing stays
human-in-the-loop — the builder only renders; a person reviews and posts.

## What it does

- **Card rendering** (`make_cards.py`, Pillow): per-story headline cards
  with auto-fitting headline/support type, a masthead (logo strip or text),
  story counter and source line, plus a bottom gradient scrim. Brand kit is
  a handful of colour constants — re-skin by editing them.
- **Caption timing**: each story's voiceover script is split into short
  chunks; caption windows are distributed across the segment in proportion
  to word count, so captions land in sync with the narration without manual
  keyframing.
- **Segment assembly** (ffmpeg): story image fills the frame with a slow
  Ken Burns zoom, gradient + card + timed caption overlays, and the story's
  voiceover padded and trimmed to the segment length.
- **Final mix**: segments are concatenated, a music bed is ducked under the
  narration, and the master is loudness-normalised to −14 LUFS (social
  platform target) with faststart moov for instant playback.
- **Built-in QA outputs**: a cover frame (grabbed mid-first-segment) and a
  mid-segment still per story, so a human can eyeball every segment before
  anything is posted.

## Tech stack

- Python 3 + Pillow
- ffmpeg / ffprobe (H.264 + AAC, `loudnorm`)
- Any TTS engine for the voiceover (generated ahead of the build)

## How to run it

Prerequisites: Python 3, Pillow, ffmpeg on PATH, a bold sans font
(DejaVu Sans Bold by default — change `BOLD`/`REG` in `make_cards.py`).

1. Copy `config.example.json` to `config.json` and fill in your six
   stories: headline, support line, source line, image path, and the
   voiceover script split into caption `chunks`.
2. Generate one voiceover WAV per story with your TTS tool of choice and
   place them at `<base>/audio/seg1.wav` … `seg6.wav`. Put a quiet music
   bed at the `bed` path in the config.
3. Build:

```sh
python3 build_rapid6.py config.json
```

Outputs land in `<base>/`: per-segment MP4s, the concatenated master, the
final mixed video (`outfile`), `cover.jpg` and `frame-segN.jpg` QA stills.

Optional: set `RAPID6_LOGO` to a light-on-dark logo PNG to use a logo
masthead on the cards instead of the text brand name, and
`RAPID6_ASSETS_DIR` if `make_cards.py` lives somewhere other than next to
the builder.

## Notes

- Output spec: 1080×1920, 30 fps, H.264 CRF 20, AAC 160 kbps, −14 LUFS.
- All imagery is supplied by the operator (story images, brand assets);
  the pipeline itself only renders code-generated graphics and composites
  what it's given.

---

*Designed and built by Andrew Irhia — AI automation, content pipelines and
workflow systems.*
