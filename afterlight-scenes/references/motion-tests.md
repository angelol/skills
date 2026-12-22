# Reproduce a change in motion

Replay the affected interval at the intended speed and locate the first anomalous frame. Record time or camera pose, scene state, exposure and actual render dimensions. Compare adjacent frames to locate the symptom. Test a suspected cause on matched frames with one variable changed.

## Animation

Reproduce the shot from the same start state, including simulation warm-up and random seeds. Compare the source preview, rendered frames and decoded delivery at the same times. If only the delivery jumps, [audit the decoded timestamps and inspect a frame sheet](review.md#audit-a-movie-and-inspect-the-seam) before changing the scene. Distinguish missing images, repeated holds, wrong timing and compression artifacts. Rebuilding the time grid only helps if the intended source frames are present and the cadence is known.

- **Hitch at a loop.** Step through the last two and first two frames. Compare the direction and distance travelled across the seam with neighboring steps. For a continuous motion, compare a temporary render at one full period with time zero. The last exported frame should ordinarily be one time step earlier.
- **Unexpected flicker.** Render the same instant twice, then a short range. Hold the camera still and isolate moving geometry, illumination, temporal filtering and exposure one at a time. If a highlight jumps on an otherwise stationary surface, test sampling and denoising. If the mark swims with motion, inspect texture coordinates.
- **Unsteady movement.** Track a feature in screen space through the suspect frames. Look for unintended easing at an interior key, a slipping point of contact or uneven time steps. Review the revised sequence at speed with the intended motion blur and any synchronized sound.

For user-controlled motion, follow the [walkthrough replay checks](walkthroughs.md) to recover inputs and compare both directions across a boundary.

## Isolate the rendering symptom

| Symptom | Controlled comparison | How to interpret it |
| --- | --- | --- |
| Bounced light looks ineffective | Lock time, pose, exposure and tone mapping. Toggle only indirect diffuse light. | Look for a local change on a shaded surface and a stable direct shadow boundary. If the whole frame changes, check exposure or a shared intensity control. |
| Rectangles interrupt a reflection | Inspect depth, temporarily hide the underlying surface and repeat the motion. | If holes vanish, check for coplanar faces competing for depth. Correct the overlap and retest from several angles. |
| The output looks soft | Compare the original render dimensions with the delivered frame size. For web scenes, check the drawing buffer against CSS size times device pixel ratio. | Look for resolution caps, resampling, postprocessing or excess blur. Check frame time when increasing real-time resolution. |
| Bright highlights flatten | Inspect linear values before exposure, the final output pass and the target display. For browser HDR, run the [presentation and fallback checks](lighting.md#present-hdr-in-a-browser). | If the highlight survives lighting but clips at presentation, check the target format and tone mapping. An SDR screenshot cannot verify HDR display output. |
| A turn toward a window feels abrupt | Compare the same move with exposure fixed and automatic. Plot exposure over time. | For a directed shot, time the exposure change to the reveal. For automatic adaptation, try a faster response to the window and a slower recovery toward the dark room. |

## Measure a pair of captures

To quantify a change, run the [frame comparison script](../scripts/compare_frames.py) with Python 3 and Pillow. `$skill` is [the folder that holds SKILL.md](../SKILL.md#run-the-bundled-scripts). Use two equal-size, **single-frame, 8-bit RGB or fully opaque RGBA PNGs** without transparency keys. Extract the intended still from each animation or image stream into its own complete PNG file. Concatenated frames and trailing data are rejected. Use matching color encodings. The tool compares stored channel values. For higher bit depths, HDR or alpha differences, use a comparison that preserves the source data.

```sh
python3 "$skill/scripts/compare_frames.py" before.png after.png --region 90 110 160 80 --tolerance 2
```

Omit the region for the full frame. Coordinates are x, y, width and height in pixels from the top left. A pixel counts when its largest absolute RGB channel difference exceeds the tolerance on a 0–255 scale. Calibrate tolerance and any `--max-fraction` limit using repeated captures at rest. Inspect the changed region to distinguish artifacts from intended motion.

Completed comparisons emit JSON with the changed fraction inside the region and the bounding box in full-frame coordinates. Exit 0 means the comparison completed within the supplied limit or no limit was set. Exit 1 means a completed comparison exceeded the limit. Exit 2 means a setup or input error. Treat missing results as an unverified comparison.

If the tool itself is suspect, run its [regression tests](../scripts/test_compare_frames.py) with `python3 "$skill/scripts/test_compare_frames.py"`.
