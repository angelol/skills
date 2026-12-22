# Implement an interactive walkthrough

## Build and replay a representative route

Choose a route through the requested environment that covers the opening view, a close approach, a turn and a return view. Derive player height, scale and field of view from scene landmarks. Build beyond the initial framing so approaching openings and turning around reveal coherent geometry.

Get the route running locally with the intended navigation, collision where appropriate, the main light and a representative material. Share an early playable preview and controls when useful. Save camera poses or input traces. Run the route in both directions, including views near the ground and through openings. Fix scale, clipping and missing geometry before an expensive bake.

## Control a visible character

Use this when the player sees the character, in addition to [the character guide](characters.md). Share an early playable build with idle, walk and camera control, then refine the model inside it.

- **Retarget motion.** Align rest poses by bone direction and scale root travel by leg length. Look at the average posture before the details. A captured walk brings the performer’s build and slouch with it. Correct the average and keep the variation around it. Choose a loop window where pose and velocity both repeat.
- **Match speed to the ground.** Measure the travel speed of each clip. Advance one shared gait phase by distance travelled over stride length and blend walk and faster gaits at that phase. Crossfading clips at unrelated phases makes the feet skate.
- **Plant the feet.** Lock the ball of the foot in world space while it is down and solve the leg with two-bone IK. Release with a short decay and drop the lock if the offset grows too large. Report slip speed during contact for starting, steady walking, turning and stopping. Do the same for a cane or other support.
- **Direct the attention.** Share a turn toward the viewer or target between neck and head within limits and let the eyes cover the rest. Reduce it while walking. Keep blinks and small gaze shifts running in idle.
- **Cover the camera range.** Test portrait, full figure and follow distance in every lighting state. Scale hair detail, thin wire and fine normals by projected pixel size. Fade or move the camera when it enters the character or a wall. The background needs the same focus treatment as the ground it meets.
- **Handle interruption.** Clear held keys when the window loses focus. Limit the time step after a pause so the character does not jump.

Record one route with idle, start, walk, turn, stop and an approach to portrait distance. Replay it after each change to rig, motion or renderer.

## Couple movement and sound

For walking, accumulate grounded distance after collision resolution. Trigger any footstep sound and camera impulse from the same stride event. Test sustained forward input against a wall. Once the player stops moving, no new strides should fire. Drive recovery after running separately.

For spatial audio, route distant sources through openings and blend reverberation across room boundaries. Capture audio during the replay. Check for abrupt transitions and sounds masked by footsteps.

## Isolate discontinuities

Recover travel direction, gaze, speed and triggering action from the report or recording. Reproduce the issue using the project's harness or browser automation where available. Compare captures with [controlled motion tests](motion-tests.md).

For a doorway blink, lock exposure and freeze unrelated motion, grain and jitter. Capture poses on opposite sides of the boundary with identical orientation and negligible parallax. Verify the room selection changes. Compare with an equal step inside one room. Repeat in reverse and facing back.

Toggle room culling, planar reflections and fog separately. Check the doorway from the reflected camera below the floor. If its rays pass below the sill, adjust the visibility opening for that pass only. For haze, integrate the distance traversed in each room. Restore normal rendering, rerun the route and test a second boundary if present. Keep the failing route as a regression test.
