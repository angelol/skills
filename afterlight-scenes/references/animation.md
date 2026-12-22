# Implement a standalone animation

## Stage the shot

Set the frame shape, duration and playback method from the delivery requirements. Use the project's renderer or a format that plays in the target environment.

Block the opening pose, peak action and final composition. Render silhouettes at those times and inspect the transitions for occlusion, loss of focus or an unreadable reveal. Preserve a locked camera when requested. Use camera motion where it reveals depth, scale or a change in the action. Across cuts, maintain screen direction and the position of the subject unless the edit deliberately breaks continuity.

## Drive related motion from shared state

Place pivots at actual hinges, attachment points and joints. Pin contacts while they carry weight. Set keyframe spacing to reflect acceleration, impact and settling. Preserve constant angular velocity for steady rotation. Offset secondary motion according to inertia and constraints.

Drive visible geometry, projected light, shadows and any synchronized sound from the same animated parameters or events. Bind surface detail to local or rest coordinates on deforming objects. Verify that secondary motion settles or repeats consistently with the main action.

## Inspect spacing and weight

Scrub silhouettes at even time intervals. Trace an extremity, center of mass and point of support through the action. Check arcs, changes in spacing and where a force is applied. For a planted foot, compare its world position against the ground through the support phase. For a carried object, solve the hand and object from a common grip transform. Animate the release with the velocity inherited at separation.

Time anticipation, contact and follow-through to the material and force. A heavy lid can accelerate under gravity, stop sharply against a hinge limit and excite a lighter latch. Keep mechanical clearances through the arc. Avoid generic easing on a collision or a pause at every spline point. Check mechanical spins for apparent reversal. Repeated spokes can advance by nearly one spoke per frame and appear stationary. Test a change in speed, cadence if flexible, or shutter integration.

## Evaluate time consistently

- **Constant frame rate.** Evaluate zero-based frame `i` at `i / fps` seconds from the start.
- **Real-time playback.** Use elapsed time so a slow frame does not change the intended speed. For scrubbing, map progress directly to scene time and test seeking in both directions.
- **Simulation.** Seed procedural variation and advance with consistent steps from a known state. Cache state when random access would otherwise change the result.
- **Seamless loops.** For a cycle of `N` frames, sample phase `i / N` for `0 ≤ i < N`. For a uniform revolution use `angle = 2π × i / N`. Match pose and velocity at the wrap, including simulated motion, reflections and shadows. Reserve the endpoint at `N` for comparison with frame zero. Exporting it as an extra frame produces a pause.
- **One-shot playback.** Allow time for the final pose to register. Preserve the requested end state in the playback host.

For an authored score, use the edit timeline or actual audio playhead as the clock. Convert cue times to frame positions at the exact rate, including fractional rates. Round absolute positions only where needed. Repeatedly rounding the length of one beat accumulates drift. Check the first, middle and last sync events after muxing.

## Integrate motion over the shutter

Choose blur from the intended cadence and readability. With a uniform shutter of angle θ at rate f, exposure time is `(θ / 360°) / f` seconds. At 24 fps a 180° shutter spans half a frame, about 1/48 s. An edge travelling 32 pixels per frame at constant speed then sweeps about 16 pixels. Shorten the exposure to preserve a fast engraving, lengthen it for streaks, and inspect judder at playback speed.

Check shutter placement against impacts, cuts and the loop seam. A centered shutter samples both sides of the frame. Provide valid motion, simulation state and camera transforms outside the output range, wrapping subframe times periodically for loops. Prevent samples leaking across a cut. A matching endpoint pose alone is insufficient.

Prefer sampling the moving 3D scene for curved motion, occlusion, reflections and transparency. For custom accumulation, evaluate the full scene at stratified times across the exposure, weight by the shutter curve, normalize and combine in scene-linear light before tone mapping. Disable overlapping blur or temporal feedback during this integration. Screen-space vectors cannot reveal hidden surfaces. Test leading edges and disocclusions.

## Verify delivery

Preview the full action before the final render. Export the requested artifact or implement playback in the requested host. Decode the result or run it in the target page. Check dimensions, duration, cadence, framing and any required transparency or audio synchronization. For loops, inspect multiple wraps and compare displacement across the seam with adjacent steps.

For jumps, shimmer or timing errors, use [motion tests](motion-tests.md) to isolate the affected frames and verify the correction.

See [Lasseter’s SIGGRAPH paper on animation principles](https://doi.org/10.1145/37402.37407) and [Cycles shutter controls and limitations](https://docs.blender.org/manual/en/latest/render/cycles/render_settings/motion_blur.html).
