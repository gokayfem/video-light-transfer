# The wordless cut

The showcase uses the ten ordinary-source transfers from the [example pack](https://github.com/gokayfem/video-light-transfer/releases/tag/v2.0.0). At the start of each scene, the source is on the left and the original target on the right. A wipe reveals the target under the new light. The target then expands to fill the frame.

![Two moving inputs and the peony relit from a jellyfish](assets/peony.webp)

## Cover and edit

[visual_cut.py](../tools/visual_cut.py) renders the cover from frame 64 of the model portrait. The middle strip uses the original portrait. The sides use the same frame with two lighting treatments derived from samples of the drummer's track. Contrast, color and glow are adjusted for the cover. The first frames of the film hold this composition before the boundaries move away.

The ten shots share a 7.5-second edit. Source, original target and relit shot advance together. The center runs at the input rate. The ends run at half speed with blended intermediate frames. The horizontal crop follows each subject. An extra full-screen peony shot uses the greenhouse light at the end. The gallery contains the full, uncropped videos at their original playback speed.

## Music

The score was generated with **ElevenLabs Music v2.5** through fal, using the `elevenlabs/music/v2.5` endpoint. It is a 128 BPM instrumental with glassy synths, a garage beat and deep bass. Four bars take 7.5 seconds. The first wipe crosses the middle of the target at 5.625 seconds, and each following wipe occurs four bars later.

## Rebuild the film

Install the dependencies and model as in the README. Unzip examples.zip into the clone. Extract the edited soundtrack from the [finished film](https://github.com/gokayfem/video-light-transfer/releases/download/v2.1.0/Light-Transfer.mp4), or supply another 82-second audio track.

```sh
ffmpeg -i Light-Transfer.mp4 -vn -ar 48000 -t 82 score.wav
python tools/visual_cut.py media score.wav my-cut.mp4
```

This writes my-cut.mp4 and a PNG of its first frame. Re-encoding the audio can change its bytes. The earlier captioned edit and its synthesized score remain available in the [original release](https://github.com/gokayfem/video-light-transfer/releases/tag/v2.0.0). The MIT license covers the project code. It does not grant rights to the generated music or example footage.
