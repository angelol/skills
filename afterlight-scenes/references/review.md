# Review a finished shot

Select the checks that could change the delivery. For a reported defect, save its time, pose and settings and follow [motion tests](motion-tests.md). For live work, reproduce the route or playback on the target host.

## Check the intended change first

Lay out the first, turning and final moments without captions. Describe what is actually visible in each before comparing with the intended action. For a reveal, is the key information already obvious at the start, hidden throughout or readable only on pause? Compare the moving result with the camera or light held fixed to see which cue does the work. Adjust staging, timing or contrast before adding effects. For deliberately subtle or abstract motion, judge the intended rhythm or perceptual change instead.

## Compare the same moments

1. Review the opening, reveal, hardest transition and ending next to the brief or reference at matching crop and size. At thumbnail scale assess silhouette, hierarchy and color continuity. At 100% inspect contact, thin edges, reflections, texture scale, residual noise and readable type.
2. Play through at delivery speed, including adjacent shots and multiple wraps for a loop. Inspect consecutive frames across high acceleration, focus changes, moving highlights and occlusions. Watch for stepping, texture drift, flickering shadows, denoiser trails, exposure pumping and slipped audio cues.
3. Compare source, composite and decoded result at the same frames. If the defect first appears after encoding, inspect chroma subsampling on thin colored lines, gradient banding, range, scaling and cadence. If it starts in the render, isolate the relevant pass or material before spending more samples.
4. Change one cause and rerun the same interval. Retain the improvement only if it survives the grade and playback and leaves the rest of the shot intact. A frame difference measures change. Use the intended movement and reference to judge quality.

## Check the delivery

Confirm dimensions, display aspect, duration, expected frame count, presentation timestamps, color metadata, alpha and required audio streams. Compare decoded levels on a known patch or ramp with the intended output. A correct tag can accompany wrong pixels. In limited-range 8-bit Y′, nominal black and white are 16 and 235 before expansion. Check visible or audible sync events at both ends. A missing tag warrants investigation, especially when container conventions supply defaults.

Inspect the delivered file in the intended player when available. For a browser film test cold start, pause, seek, replay and fullscreen under the intended network conditions. For routes use [walkthrough checks](walkthroughs.md). Report the result, any meaningful compromises and what could not be verified. Keep intermediate diagnostics internal unless useful to the user.

## Audit a movie and inspect the seam

Run [review_video.py](../scripts/review_video.py) with Python 3 and [ffprobe](https://ffmpeg.org/ffprobe.html). Point to the script in the installed skill and use the project’s input and review paths. A sheet also needs FFmpeg and Pillow. For the one-second [SDR example](finishing.md#example-sdr-handoff), order the frames across the wrap. Replace the example count and rate with the brief’s values.

```sh
python3 "${CODEX_HOME:-$HOME/.codex}/skills/afterlight-scenes/scripts/review_video.py" review.mp4 --fps 24 --frames 24 \
  --sheet seam.png --pick -2 -1 0 1
```

The helper reads the first non-cover video stream. It reports decoded count, relative timing, available duration evidence and color tags as JSON. Use exact fractional rates such as `--fps 30000/1001`. For variable cadence omit `--fps` and use `--timestamps` to compare relative presentation times against the intended edit. Inspect the shortest and longest intervals and any duration disagreement before inferring a dropped frame. Constant-rate tests allow less than one stream clock tick of rounding drift relative to the first sample. Exit 0 means requested checks passed, 1 a timing or count discrepancy, 2 an invalid input or failed inspection. A missing final duration leaves the final hold unverified.

For a new PNG sheet, omit `--pick` for evenly spaced samples or select up to 36 zero-based indices in review order. Negative indices count from the end. Use `--crop X Y W H` in source pixels from the top left. A crop up to 480 × 360 preserves native size. Use unrotated, square-pixel opaque SDR previews for sheets. Inspect HDR, alpha, fine color and audio separately. Correct timestamps cannot detect a repeated image carried by a fresh timestamp. Check the picture and sound in motion.

For a suspected tool failure run [the regression tests](../scripts/test_review_video.py) with `python3 -B scripts/test_review_video.py`. The file test needs FFmpeg, ffprobe and Pillow.
