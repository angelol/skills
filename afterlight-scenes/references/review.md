# Review a finished shot

Select the checks that could change the delivery. For a reported defect, save its time, pose and settings and follow [motion tests](motion-tests.md). For live work, reproduce the route or playback on the target host.

## Check the intended change first

Lay out the first, turning and final moments without captions. Describe what is actually visible in each before comparing with the intended action. For a reveal, is the key information already obvious at the start, hidden throughout or readable only on pause? Compare the moving result with the camera or light held fixed to see which cue does the work. Adjust staging, timing or contrast before adding effects. For deliberately subtle or abstract motion, judge the intended rhythm or perceptual change instead.

## Compare the same moments

1. Review the opening, reveal, hardest transition and ending next to the brief or reference at matching crop and size. At thumbnail scale assess silhouette, hierarchy and color continuity. At 100% inspect contact, thin edges, reflections, texture scale, residual noise and readable type.
2. Play through at delivery speed, including adjacent shots and multiple wraps for a loop. Inspect consecutive frames across high acceleration, focus changes, moving highlights and occlusions. Watch for stepping, texture drift, flickering shadows, denoiser trails, exposure pumping and slipped audio cues.
3. Compare source, composite and decoded result at the same frames. If the defect first appears after encoding, inspect chroma subsampling on thin colored lines, gradient banding, range, scaling and cadence. If it starts in the render, isolate the relevant pass or material before spending more samples.
4. Change one cause and rerun the same interval. Retain the improvement only if it survives the grade and playback and leaves the rest of the shot intact. A frame difference measures change. Use the intended movement and reference to judge quality.

## Review a fast-cut film

- **See every shot at once.** Render one to three frames of each shot into labelled contact sheets that cover the whole film. Look for neighboring shots with the same angle, scale or composition, stretches where the image does not develop and frames that read as texture instead of a subject. Restage or cut the repeats. Then open the doubtful shots at full size, since a thumbnail hides rendering errors and a still cannot judge motion.
- **Measure sync with the music.** Render short passages at low resolution and record how much each frame differs from the previous one. Compare that curve with the attacks in the audio at several time offsets. The best match should be at zero. List the distance of every cut from its intended beat and explain each outlier. Repeat near the start, middle and end. The offset shows whether picture and sound line up. Whether the edit feels right still needs someone who can hear it.

## Ask for an independent review

Use this when likeness, realism or taste decides the result, and whenever the maker has looked at the same image for several revisions. A maker tends to see the improvement and miss the remaining error. Use a fresh agent or another person who has not seen the work. If neither is available, say that the assessment is your own.

1. **Prepare the evidence.** Supply the original references, matched pairs, the [comparison sheet](likeness.md#build-the-comparison-sheet-first) or matched frames, a view under delivery conditions, the previous revision and the scale in millimetres or pixels. Make the review read-only.
2. **Leave out your opinion.** Quote the user’s complaint. Withhold your own diagnosis, the list of changes and the score you expect. A reviewer given a hypothesis tends to confirm it.
3. **Ask for findings that can be acted on.** For each defect request the image, coordinates, reference value, current value, direction and size of the correction and confidence. Have geometry separated from shading. Also ask for regressions, what already matches and must stay unchanged, where the references disagree and what could not be verified.
4. **Compare scores within one review only.** Have the same reviewer score the old and the new version. Two reviewers can differ by more than a point on the same image, so a series of scores from different reviewers does not show progress.
5. **Check each finding before editing.** Look at the stated coordinates and confirm the defect. Fix the largest cause first and hold the “must stay unchanged” list fixed. Recapture the same views and look for damage elsewhere.
6. **Decide when to stop.** If the scores stay level for two rounds or the same items return, more tuning of the same parameters will not help. Change the method for that part, or stop and list the remaining differences.

While structure and surface are both unsettled, give them to two reviewers with separate briefs. One is enough afterwards. Report the scores as the reviewer’s opinion and name any change made after the last scoring.

## Check the delivery

Confirm dimensions, display aspect, duration, expected frame count, presentation timestamps, color metadata, alpha and required audio streams. Compare decoded levels on a known patch or ramp with the intended output. A correct tag can accompany wrong pixels. In limited-range 8-bit Y′, nominal black and white are 16 and 235 before expansion. Check visible or audible sync events at both ends. A missing tag warrants investigation, especially when container conventions supply defaults.

Inspect the delivered file in the intended player when available. For a browser film test cold start, pause, seek, replay and fullscreen under the intended network conditions. For routes use [walkthrough checks](walkthroughs.md). Report the result, any meaningful compromises and what could not be verified. Keep intermediate diagnostics internal unless useful to the user.

## Audit a movie and inspect the seam

Run [review_video.py](../scripts/review_video.py) with Python 3 and [ffprobe](https://ffmpeg.org/ffprobe.html). Set `$skill` to [the folder that holds SKILL.md](../SKILL.md#run-the-bundled-scripts) and use the project’s input and review paths. A sheet also needs FFmpeg and Pillow. For the one-second [SDR example](finishing.md#example-sdr-handoff), order the frames across the wrap. Replace the example count and rate with the brief’s values.

```sh
python3 "$skill/scripts/review_video.py" review.mp4 --fps 24 --frames 24 \
  --sheet seam.png --pick -2 -1 0 1
```

The helper reads the first non-cover video stream. It reports decoded count, relative timing, available duration evidence and color tags as JSON. Use exact fractional rates such as `--fps 30000/1001`. For variable cadence omit `--fps` and use `--timestamps` to compare relative presentation times against the intended edit. Inspect the shortest and longest intervals and any duration disagreement before inferring a dropped frame. Constant-rate tests allow less than one stream clock tick of rounding drift relative to the first sample. Exit 0 means requested checks passed, 1 a timing or count discrepancy, 2 an invalid input or failed inspection. A missing final duration leaves the final hold unverified.

For a new PNG sheet, omit `--pick` for evenly spaced samples or select up to 36 zero-based indices in review order. Negative indices count from the end. Use `--crop X Y W H` in source pixels from the top left. A crop up to 480 × 360 preserves native size. Use unrotated, square-pixel opaque SDR previews for sheets. Inspect HDR, alpha, fine color and audio separately. Correct timestamps cannot detect a repeated image carried by a fresh timestamp. Check the picture and sound in motion.

For a suspected tool failure run [the regression tests](../scripts/test_review_video.py) with `python3 -B "$skill/scripts/test_review_video.py"`. The file test needs FFmpeg, ffprobe and Pillow.
