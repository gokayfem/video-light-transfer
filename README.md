# Video Light Transfer

Use one video to light another. The source supplies a changing light signal. The target supplies the subject, motion, texture and sound. The renderer estimates how the target’s surfaces face the light, then shades the existing pixels.

[**Watch Two Videos, One Shot** · 82 seconds](https://v3b.fal.media/files/b/0ab82298/P_bo-o976kBZLbUInhVpn_Two-Videos-One-Shot.mp4) &nbsp; · &nbsp; [Download the film](https://github.com/gokayfem/video-light-transfer/releases/download/v2.0.0/Two-Videos-One-Shot.mp4) &nbsp; · &nbsp; [All examples](https://github.com/gokayfem/video-light-transfer/releases/tag/v2.0.0)

The full film contains flashing lights. This excerpt transfers the colors of a jellyfish to an opening peony.

[![An underwater jellyfish and an opening white flower play side by side. A wipe reveals the flower lit by the jellyfish’s changing colors.](docs/assets/peony.webp)](https://v3b.fal.media/files/b/0ab82298/P_bo-o976kBZLbUInhVpn_Two-Videos-One-Shot.mp4)

## Run the flower example

Use Python 3.12, FFmpeg, curl and a C++17 compiler named `c++` on macOS or Linux. On macOS, install the Xcode command-line tools and FFmpeg. On Debian or Ubuntu, install `ffmpeg g++ curl python3-venv libgl1`. The shader compiles locally on first import in each process. The depth model runs on CPU.

```sh
git clone https://github.com/gokayfem/video-light-transfer.git
cd video-light-transfer
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r system/requirements.txt
python tools/fetch.py --demo
python system/transfer.py data/jellyfish.mp4 data/peony.mp4 bloom.mp4 \
  --rig examples/peony.json --track aquarium.npz
```

Open `bloom.mp4`. The download script checks SHA-256 for the model and both inputs. After setup, rendering stays local and needs no API key. Use a fresh output path on each run.

## Try your own clips

Run `python system/studio.py`. Load two short shots, mark the light source, preview a frame and render an MP4. The saved setup also works with the CLI. To download the model alone, omit `--demo` when running `tools/fetch.py`.

| What you can see in the source | Mode | What you supply |
|---|---|---|
| A wall, garment, face or other lit surface | Illuminated surface | A sampling region, light direction and softness |
| A visible lamp or isolated moving patch | Visible light or bright patch | A sampling region, subject position and signed depth offset |
| A matte sphere | Matte sphere | Center and radius, optionally tracked per frame |

[Editor controls and file formats](docs/usage.md) · [Pipeline and assumptions](docs/pipeline.md) · [Tests and measured results](docs/evaluation.md)

## Inside a transfer

![Two samples on the blacksmith, their RGB signals, the relit knight, the original knight, estimated depth and surface normals at frame 29](docs/assets/pipeline.jpg)

1. **Measure the light.** Decode the source and estimate RGB weights for 201 light directions plus ambient fill at each frame. Save the light track as a reusable NPZ file.
2. **Estimate the target surface.** Depth Anything V2 Small estimates relative depth. Optical flow aligns neighboring depth and normal estimates while the subject moves.
3. **Render at the target’s frame times.** A C++ shader combines diffuse light, rough highlights and short shadows from nearby visible surfaces. A separate thin-petal model reduces false ridges where petals overlap.
4. **Preserve the shot.** Apply the lighting field to the full-resolution target and encode H.264 with the target’s audio if present. Source imagery never enters the compositor.

## What the examples establish

The [release](https://github.com/gokayfem/video-light-transfer/releases/tag/v2.0.0) contains 30 original Muse Video 2 clips, 20 clean relights, synchronized comparisons, the gallery, light tracks and two separate controlled experiments. Muse generated the original footage through fal. The local renderer made the relit videos.

- All 20 decoded examples matched best at zero frame offset in the aggregate timing check.
- On a separate surface with a known light, the revised solver reduced shadow-region error by 38%.
- In the jellyfish example, similarity to the original flower’s fine detail rose from 0.62 to 0.96.

**Physical accuracy depends on the inputs.** An ordinary RGB shot does not uniquely determine light direction, intensity, softness or material. Original lighting can remain visible. Shadow estimates are local to the visible depth surface. The [evaluation](docs/evaluation.md) describes exactly what each test covers.

## License and credits

The project code is licensed under [MIT](LICENSE). The example media and depth model are excluded. Depth estimation uses [Depth Anything V2 Small](https://github.com/DepthAnything/Depth-Anything-V2) and the [ONNX Community conversion](https://huggingface.co/onnx-community/depth-anything-v2-small). See [third-party notices](THIRD_PARTY.md).
