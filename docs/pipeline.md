# How two videos become one relit shot

Consider the blacksmith and the knight. The fire is outside most of the image. We read its orange pulses from the blacksmith’s face and beard, then place the main light low on the knight’s right. The face and beard never appear on the knight. Only the estimated directional light weights cross from the source to the target.

![Frame 29 of the blacksmith and knight transfer](assets/pipeline.jpg)

## Two independent inputs

```mermaid
flowchart TD
    S[Source RGB frames] --> L[Measure regions or fit a sphere]
    L --> W[Time series of RGB light weights]
    T[Target RGB frames] --> G[Relative depth and optical flow]
    G --> N[Surface directions and visible height]
    W --> R[Integrate incident light and visibility]
    N --> R
    R --> C[Composite on full-resolution target]
    T --> C
    C --> O[Relit video and target sound]
```

### 1. Convert source pixels to light

[scene.py](../system/scene.py) applies an approximate inverse sRGB transfer curve and samples the chosen regions at width 224. Each region supplies a smooth average of its brightest pixels. A fixed scale per region across the shot preserves changes in intensity. Optional RGB tint correction compensates for a known surface color. Unknown reflectance and camera exposure remain mixed into the estimate.

In **illuminated surface** mode, the operator supplies the nominal axis and softness. Travel coefficients can steer the axis as the brightest part of the region moves. In **visible patch** mode, each pixel defines a ray from a chosen subject anchor to a plane at a chosen signed depth. The brightness-weighted mean ray gives direction. Angular spread gives an approximate softness. A local quadratic fit smooths the path, including its endpoints. RGB is sampled independently on every frame.

[light.py](../system/light.py) provides a different estimator for a matte sphere. The projected circle gives a surface normal at each sample. A nonnegative least-squares fit approximates the measured colors with a sum of clamped cosines and an ambient term. Every fifth interior sample is withheld to assess the fit. Regularization keeps the weights bounded. Several light configurations can produce similar diffuse shading.

The common output is `weights[frame, 202, RGB]`. Index 201 is ambient. The first 201 indices correspond to `directions[201, 3]`. Vectors point **toward** the light. Positive X points right in the image, positive Y down and positive Z toward the viewer. A rotating camera changes the relationship to world space.

### 2. Recover a stable surface estimate

[depth.py](../system/depth.py) runs Depth Anything V2 Small every third target frame by default, plus the final frame. It rescales relative inverse depth using the 3rd and 99th percentiles. Two scales of depth gradients yield front-facing normals. Relief sets the implied height in image units.

Optical flow maps neighboring keyframe estimates into the current frame. We downweight inconsistent brightness and distant frames, blend the estimates and renormalize the normals. Only these geometric estimates are warped. The original target pixels stay in place. Fine hair and newly revealed surfaces remain difficult.

### 3. Illuminate the target

[render.py](../system/render.py) samples the source weights at the target timestamp. It interpolates between source frames and holds the last source sample if the target is longer.

[shade.cpp](../system/shade.cpp) evaluates diffuse response and a rough half-vector highlight. For each azimuth it samples the visible height field along a ray. Nearby ridges raise the local horizon, attenuating light from directions below it. Fourteen subpixel samples, a contact bias and a soft visibility transition reduce jagged shadow edges. Hidden geometry and very long shadows are outside this model.

The solid-surface compositor upsamples the light field, retains original pixel detail, moderates the background response and compresses bright highlights. Optional edge protection reduces fringes. Optional exposure matching uses a single bounded multiplier for each frame. It was used only on the coupe probe example to bring overall brightness closer to the reference. There is no frame shift.

### 4. Handle thin petals separately

![Enlarged previous and revised peony renders at the same frame](assets/Detail.jpg)

A depth jump can mark the edge of a petal. Treating it as a continuous slope creates steep, brightly outlined ridges. [petal.py](../system/petal.py) discounts neighbors across large jumps and estimates broad curvature from the bloom’s current silhouette. It combines nearby visibility with a diffuse scattering approximation. Small highlights and creases come from the original pixels. This mode assumes one pale bloom against a darker background and does not estimate tissue thickness.

### 5. Export

The clean render uses the target frame rate, resolution and motion. FFmpeg encodes H.264 video and re-encodes the target sound as AAC when present. [tools/visual_cut.py](../tools/visual_cut.py) edits the finished pairs into a [wordless film](film.md). The wipe, crops, tempo changes and score are presentation choices. They are absent from the clean renders.
