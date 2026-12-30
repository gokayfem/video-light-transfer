# Video Light Transfer

Use one video to light another. The source supplies a changing light signal. The target supplies the subject, motion, texture and sound. The renderer estimates how the target’s surfaces face the light, then shades the existing pixels.

[**Watch the wordless film with sound** · 82 seconds](https://v3b.fal.media/files/b/0ab822e7/nkFSBaPVkVYtSSzqevhtN_Light-Transfer.mp4) &nbsp; · &nbsp; [Download MP4](https://github.com/gokayfem/video-light-transfer/releases/download/v2.1.0/Light-Transfer.mp4) &nbsp; · &nbsp; [All examples](https://github.com/gokayfem/video-light-transfer/releases/tag/v2.0.0)

**Contains flashing lights.** Click the cover to watch ten transfers with an instrumental score from ElevenLabs Music v2.5 via fal.

[![A portrait split diagonally into magenta, natural and turquoise lighting. Play the film.](docs/assets/cover.jpg)](https://v3b.fal.media/files/b/0ab822e7/nkFSBaPVkVYtSSzqevhtN_Light-Transfer.mp4)

[How the cover and film were made](docs/film.md) · [Earlier captioned cut](https://github.com/gokayfem/video-light-transfer/releases/download/v2.0.0/Two-Videos-One-Shot.mp4)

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

## Citation

If you use this repository in your work, please cite it using the BibTeX below or the [citation metadata](CITATION.cff). Please also cite any third-party work you use.

Repository maintained by [Gökay Aydoğan](https://www.researchgate.net/profile/Goekay-Aydogan-2) at [fal.ai](https://fal.ai) ([ORCID](https://orcid.org/0000-0002-2343-9433) · [gokay@fal.ai](mailto:gokay@fal.ai)).

<details>
<summary>📚 <i>BibTeX</i></summary>

```bibtex
@misc{aydogan2026videolighttransfer,
  author       = {Gökay Aydoğan},
  title        = {{Video Light Transfer}},
  year         = {2026},
  howpublished = {\url{https://github.com/gokayfem/video-light-transfer}},
  note         = {GitHub repository, fal.ai},
  url          = {https://github.com/gokayfem/video-light-transfer}
}
```

</details>
