# Implement an interactive walkthrough

## Build and replay a representative route

Choose a route through the requested environment that covers the opening view, a close approach, a turn and a return view. Derive player height, scale and field of view from scene landmarks. Build beyond the initial framing so approaching openings and turning around reveal coherent geometry.

Get the route running locally with the intended navigation, collision where appropriate, the main light and a representative material. Share an early playable preview and controls when useful. Save camera poses or input traces. Run the route in both directions, including views near the ground and through openings. Fix scale, clipping and missing geometry before an expensive bake.

## Couple movement and sound

For walking, accumulate grounded distance after collision resolution. Trigger any footstep sound and camera impulse from the same stride event. Test sustained forward input against a wall. Once the player stops moving, no new strides should fire. Drive recovery after running separately.

For spatial audio, route distant sources through openings and blend reverberation across room boundaries. Capture audio during the replay. Check for abrupt transitions and sounds masked by footsteps.

## Isolate discontinuities

Recover travel direction, gaze, speed and triggering action from the report or recording. Reproduce the issue using the project's harness or browser automation where available. Compare captures with [controlled motion tests](motion-tests.md).

For a doorway blink, lock exposure and freeze unrelated motion, grain and jitter. Capture poses on opposite sides of the boundary with identical orientation and negligible parallax. Verify the room selection changes. Compare with an equal step inside one room. Repeat in reverse and facing back.

Toggle room culling, planar reflections and fog separately. Check the doorway from the reflected camera below the floor. If its rays pass below the sill, adjust the visibility opening for that pass only. For haze, integrate the distance traversed in each room. Restore normal rendering, rerun the route and test a second boundary if present. Keep the failing route as a regression test.
