# Nyay Sahayak presentation video

`brag.mp4` is an 89 s, 1920×1080 narrated product film made with the `/brag` skill and
[HyperFrames](https://hyperframes.heygen.com) (HTML rendered to video).

| Path | What it is |
| --- | --- |
| `brag.mp4`, `brag.jpg` | Rendered video and its poster (the poster is also frame 0) |
| `brag-plan.md` | Storyboard, narration script, audio direction |
| `composition-brief.md` | Look, sources and the facts each scene was checked against |
| `share-copy.txt` | Caption for posting the video |
| `narration/s1..s7.txt` | Narration text per scene |
| `work/build.py` | **Generator for every scene**: copy, layout, animation timing, SFX cues |
| `work/rms.json` | Music loudness samples that drive the logo glow |
| `composition/` | Generated HyperFrames project (`index.html`, `compositions/s1..s7.html`, `assets/`) |

Edit `work/build.py`, not the generated HTML: the build overwrites `composition/index.html`
and `composition/compositions/*.html`.

## Prerequisites

- Node.js 22+, Python 3.12
- FFmpeg + ffprobe on `PATH`. One way: `pip install --user ffmpeg-binaries`, then prepend
  `...\Python312\site-packages\ffmpeg\binaries\bin` to `PATH`.
- The HyperFrames and brag skills (GitHub sources `heygen-com/hyperframes` and `latent-spaces/brag`).
  Below, `hf` means `node <skills>/hyperframes/scripts/plugin-cli.mjs --cli-version 0.9.88`.
- For new narration: `pip install --user kokoro-onnx soundfile`

## Binary files

The corporate proxy blocks `git push` of binary files, so binaries are added through GitHub's
web upload (**Add file → Upload files**) at the same paths they have here:

- `brag-output/brag.mp4`, `brag-output/brag.jpg`: the video and its poster (linked from the
  project README)
- `brag-output/composition/assets/` (`sfx/`, `fonts/`, `img/`, `vendor/`, `music/`, `voice/`):
  needed to re-render

If `assets/music/` or `assets/voice/` is missing, recreate them:

```bash
cd brag-output/composition
mkdir -p assets/music assets/voice
cp <brag-skill>/assets/music/happy-beats-business-moves-vol-12-by-ende-dot-app.mp3 assets/music/
for i in 1 2 3 4 5 6 7; do
  hf tts ../narration/s$i.txt --voice af_heart --speed 0.95 -o assets/voice/raw$i.wav
  ffmpeg -y -i assets/voice/raw$i.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 48000 -ac 1 assets/voice/scene$i.wav
  rm assets/voice/raw$i.wav
done
```

Compare each clip's length (`ffprobe assets/voice/sceneN.wav`) with the voice durations in `SCENES`
at the top of `work/build.py` (12.480, 8.768, 13.909, 14.336, 8.000, 12.544, 3.392 s); if one
differs, retime that scene as described under "Changing narration".

## Change and re-render

```bash
cd brag-output
python work/build.py                      # regenerate the composition
cd composition
hf check                                  # gate: must report 0 errors
hf snapshot --at 5,20,35                  # look at frames before rendering
hf preview                                # optional: scrub it in the browser
hf render --quality delivery -o ../brag.mp4
cd ..
ffmpeg -y -ss 87 -i brag.mp4 -frames:v 1 -q:v 2 brag.jpg      # poster (settled end card)
ffmpeg -y -i brag.mp4 -i brag.jpg -filter_complex "[0:v][1:v]overlay=0:0:enable='eq(n,0)'[v]" \
  -map "[v]" -map "0:a?" -c:v libx264 -crf 18 -preset slow -pix_fmt yuv420p -c:a copy \
  -movflags +faststart brag.poster.mp4 && mv brag.poster.mp4 brag.mp4
```

### Changing narration

1. Edit `narration/sN.txt`.
2. `hf tts ../narration/sN.txt --voice af_heart --speed 0.95 -o assets/voice/rawN.wav`, then
   loudness-normalise it to `assets/voice/sceneN.wav`
   (`ffmpeg -i rawN.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 48000 -ac 1 sceneN.wav`).
3. Update that scene's duration and voice length in `SCENES` at the top of `work/build.py`, and
   move its animation times to the new phrase timings (`ffmpeg -af silencedetect=noise=-38dB:d=0.12`
   shows the pauses).

The logo reveal (13.64 s) and the end card (80.75 s) are placed on strong beats of the music;
keep scene boundaries there, or pick new cues from the brag skill's
`assets/music/cues/happy-beats-business-moves-vol-12-by-ende-dot-app.music-cues.json`.

## Credits

Music: "Happy Beats / Business Moves Vol. 12", Sascha Ende, ende.app (CC BY 4.0).
Sound effects: Kenney (CC0) and Keyboard Soundpack #1 by unicae_games (CC0). Voice: Kokoro-82M.
