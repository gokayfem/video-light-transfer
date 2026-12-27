# Evaluation

[Per-clip checks](results/checks.json) · [Petal detail](results/peony.json) · [Known light](results/test.json) · [Held-out surface](results/holdout.json)

Run `python -m unittest discover -s tests -v` from the repository root for four small tests. They exercise the directional energy, path endpoints, occlusion and an encoded flash with unequal clip lengths. They need FFmpeg and a compiler but no depth model.

## Generated footage

The recordings and gallery in [the release](https://github.com/gokayfem/video-light-transfer/releases/tag/v2.0.0) are separate from the synthetic validation videos. Paths in the following discussion refer to the extracted media folder. Run each command from the repository root in a new shell with the environment activated.

**Peony.** We compared fine detail with the original target throughout the two encoded videos. The metric compares bands of log grayscale intensity at 1–5 pixel scales inside a common bright-petal mask. Cosine similarity improved from 0.650 to 0.962 in 09 and 0.618 to 0.959 in S09. This measures detail retention. It cannot determine whether a new lighting effect is physically correct. The frozen-light stability test below improved from 1.11 to 0.23 in 09 and 0.83 to 0.17 in S09. Reproduce the side-by-side film and measurements with `cd media && python ../system/flower_check.py control/previous`.

**Timing.** measurements/checks.json compares changes in sampled RGB against the decoded target’s pooled RGB gain relative to its original. It searches ±5 frames on a common interval. All 20 now favor zero lag. Probe 07 previously favored +2 frames. Its zero-lag change similarity increased from 0.8311 to 0.9735. The adjustment was exposure, with the same light track and no retiming. The statistic summarizes the whole clip and does not guarantee that every pixel or individual event peaks in the same frame.

**Stability.** The strongest integrated light is held fixed while moving target geometry shades uniform gray at 192 × 108. Optical flow aligns consecutive frames. Foreground pixels with consistent original brightness are sampled. Mean absolute drift spans 0.17–1.30 levels out of 255 across the 20 examples. Retained pixels cover 36–68% of each image. Uniform gray removes the color and texture cues used by edge protection and flower segmentation. This proxy includes genuine changes of orientation and cannot certify the absence of flicker. Held-out probe RGB errors are unchanged, at 0.026–0.060 linear RMSE. Previous results are saved for comparison.

### Known lights with known surfaces

The first experiment in control.py uses the same 24-frame, off-grid area light and curved ridge used to identify the original problems. Separate encoded sources show a sphere and a directly visible lamp with a calibrated position and intensity mapping. Geometry and material are supplied. Dense sampling of the analytic surface gives reference visibility. These tests bypass depth and material estimation, the display compositor, the flower shader and exposure compensation.

|Method|Mean axis error|Max axis error|Spread error|Linear RGB RMSE|RMSE in shadow|
|---|---:|---:|---:|---:|---:|
|Previous sphere fit|0.35°|0.64°|1.61°|0.0099|0.0384|
|Revised sphere fit|0.35°|0.64°|1.61°|0.0053|0.0153|
|Previous filtered emitter|2.42°|17.40°|3.10°|0.0131|0.0430|
|Revised filtered emitter|0.31°|0.99°|3.09°|0.0061|0.0169|

The direct source in this experiment has a constant-size image. It cannot reveal the varying angular size, so both solvers assume constant width. The least-squares global RGB multiplier scores 0.0504 overall. The controlled test.mp4 shows reference, sphere fit and direct emitter, in that order.

**Held-out check.** holdout.py uses a new diagonal ridge, a different path and a disk of changing radius on a plane of known depth. The encoded clip feeds the new visible-patch estimator. A reference integrates 72 off-grid samples. Both shadow solvers receive identical estimated directional weights. The new shadow solver lowers linear RMSE in the shadow region from 0.03469 to 0.02150 (38%) and overall RMSE from 0.01039 to 0.00723. The estimated light has 0.55° mean axis error and 1.33° spread error. Even the best single constant spread would have 4.84° error. The test assumes the chosen plane and reference scale are correct. These figures do not establish accuracy for arbitrary generated clips.

The second video, holdout.mp4, shows reference, previous shadows and revised shadows. Use `python system/control.py another-folder` and `python system/holdout.py another-folder` to reproduce the experiments. For the checks on Muse clips, save depth caches d0.npz through d9.npz in a directory via --cache with the ten targets in order. Run `cd media && python ../system/verify.py that-directory` to regenerate measurements/checks.json.
