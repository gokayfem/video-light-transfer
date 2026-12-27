# Use the editor or CLI

Start with two continuous, constant-frame-rate SDR clips. A target lit with steady, soft, neutral light is easiest to relight. Split scene cuts into separate jobs. Use even dimensions and H.264 MP4 for browser playback.

## Local editor

After [installation](../README.md#run-the-flower-example), run `python system/studio.py`. Keep the terminal open. If no browser opens, use the printed loopback URL. Quit with Control-C when finished. The editor is for one local user and trusted footage. Temporary files are removed on normal shutdown.

1. Pick source and target files. Scrub to a frame where the light is easy to see.
2. Draw one box per light. In Illuminated surface mode choose a pale object that stays in the box. In Visible light mode isolate a bright patch and move the cross to the subject’s location in the source. For a matte sphere drag from its center to its rim.
3. Preview a frame. The first preview estimates depth for the full shot. Check the brightest frame, a dim frame and a turn before rendering.
4. Render and download the MP4. Save the setup as JSON to reuse it in the editor or CLI.

The editor accepts up to 360 frames, less than 512 MiB per file, up to 3840 × 2160 pixels in total and aspect ratios from 0.5 to 3. The CLI also keeps frame data in memory. Use short shots. If loading an example setup, load its two matching videos as well.

## Light settings

See [peony.json](../examples/peony.json) and [knight.json](../examples/knight.json) for complete setups.

|Field|Meaning|
|---|---|
|`roi`|Normalized left, top, right and bottom of a fixed sampling box.|
|`fraction`|Bright fraction used for RGB measurement. Increase it to reduce sensitivity to isolated reflections.|
|`power`|Relative strength of this light.|
|`tint`|Optional linear RGB divisor for a surface with known color.|
|`reference`|Optional fixed intensity scale. Otherwise a high percentile across the shot is used.|
|`direction`, `sigma`|Surface-to-light direction and angular width in degrees. A light above and to camera right could use [1, -0.4, 0.35]. Width 180 selects ambient fill.|
|`travel`, `origin`|Direction changes per image width or height, and the point corresponding to zero displacement.|
|`visible`, `anchor`, `offset`|Enable visible-patch estimation, set subject position and specify signed light depth in image heights. Positive depth is toward the camera. Avoid zero.|
|`smoothing`|Path smoothing in frames. Zero disables it. It does not smooth the RGB measurement.|

At the top level, `settings` is [relief, gloss, exposure]. Use `guard` for bright fringes on hair and `meter` for exposure compensation. Both range from 0 to 1. Use `petals` for a single pale bloom. Petal mode bypasses the guard and meter.

## Command line

```sh
python system/transfer.py light.mp4 target.mp4 result.mp4 --rig setup.json --track light.npz
python system/transfer.py light.npz another.mp4 next.mp4 --spec 0.18 --exposure 1.4
python system/transfer.py probe.mp4 target.mp4 test.mp4 --circle 640 352 220
python system/transfer.py --help
```

For a moving probe, use `--circles path.csv` with one headerless X,Y,radius row in pixels per source frame. Use `--stride 1` to estimate depth every frame. Use `--cache depth.npz` to save or reuse a depth estimate for an identical target only. Both time axes start at zero.

## All examples

Extract [examples.zip](https://github.com/gokayfem/video-light-transfer/releases/download/v2.0.0/examples.zip) inside the clone. It creates a folder named `media`. Open `media/Gallery.html` for local playback, setup export and frame stepping. Clips S01–S10 use ordinary sources and 01–10 use matte spheres. Each set uses the same ten targets. In `originals`, 0–9 are sphere shots, 10–19 targets and 20–29 ordinary sources. The prompts are in `measurements/inputs.json`.

```sh
python system/transfer.py media/originals/23.mp4 media/originals/13.mp4 knight.mp4 --preset S04
python tools/showcase.py media my-showcase.mp4
```

The command above builds the original captioned edit. See [the wordless cut](film.md) for the current film, its cover and score.

Rebuilding the captioned showcase needs only the original clips, clean renders and light tracks. It uses Arial and Georgia on macOS and falls back to DejaVu Sans and DejaVu Serif on Linux. Use `fonts-dejavu-core` on Ubuntu.
