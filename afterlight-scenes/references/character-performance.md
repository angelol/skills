# Directing and delivering a digital actor

Use this alongside [the character guide](characters.md) for close-ups, dialogue, new animation takes or delivery in more than one renderer. Keep the reusable scripts beside this reference in the skill. Keep actor-specific numbers, maps, controls, character files and review evidence in the project.

## Establish a baseline

1. Agree on the closest camera, movement, clothing, props and target device. Make a pose and shot list from the brief. Keep at least one hard turn, a quiet hold, a rapid change of expression and a weight transfer. Test a deliberate failure to find out what each check actually catches.
2. Record references and provenance, units, axes, camera gate, frame rate, world scale, shape order and software versions. Keep each accepted asset intact and work in a new revision. Identify a render by scene, frame, lens, display transform, seed, sampling settings and renderer. Distinguish study images, original references and renders from the actual rig.
3. Render a neutral portrait, a clay profile, a backlit silhouette and the same performance under the hardest intended light. Fit physical proportions and areas of contact before adjusting shaders. Judge shortened lenses and wide lenses separately. Bring a known mark to the centre of each eye. Check the opposite ear, far cheek and the line of the buttons.

**Fit the pose.** Mark homologous points on the sheet and mesh. Compute projections through a perspective camera. Fit the camera, neck rotation and skull rotation together with weighted reprojection errors and limits on gaze and joint travel. Use separate weights for hard marks, uncertain landmarks and silhouettes. State the gate axis, comparison size and residuals by region. If the face fits but the suit misses, preserve the head transform and solve back through the neck, spine, clavicles and elbows around anatomical pivots. Inspect cuff, chain, chin and shirt contacts even outside the crop. A pose fitted for a portrait may need new foot and prop placement before a wider shot.

## Solve the lights, then assess the render

- Leave reference pixels out of the renderer. Keep diffuse colour, roughness, normals, transmission, fine relief and physical dimensions separately adjustable. For a generated skin plate, retain the original, generation prompt and bake. Inspect the profile, lip returns and moving eyelids under opposing lights.
- Put enough variation in light direction to reveal the volume of the face. Mark boxes within material regions, including the shadow side. Inspect them at full size in both images. A mixed patch at a white collar and dark tie can outweigh the actual lighting error. Offset a box to an equivalent part of the other image if the poses differ. Record both coordinates.
- After the camera and light positions are fixed, render a baseline. Perturb one source at a time. Keep settings and noise seed unchanged. Use the predicted powers as a new physical setup. Re-render and compare, including additional regions excluded from the solve. A low colour residual says nothing about the shape of a highlight, identity, or the quality of an expression.

[fit_lights.py](../scripts/fit_lights.py) fits a bounded, regularised linear approximation to observed changes under the actual display transform. Use Python with NumPy, SciPy and Pillow. Prepare a job like this. File paths are relative to the job. `box` and optional `sample` use centre X, centre Y, half width and half height in the declared comparison size, measured from the top left. Each trial uses its own `base + step` in the same units as the corresponding control. Use a negative step to reduce a light.

```json
{
  "size": [640,960],
  "reference": "reference.png",
  "baseline": "start.png",
  "controls": [
    {"name":"key","base":1,"step":-0.25,"min":0.5,"max":2,"render":"key075.png"},
    {"name":"fill","base":1,"step":0.5,"min":0.2,"max":2,"render":"fill150.png"}
  ],
  "regions": [
    {"name":"forehead","box":[350,125,18,12]},
    {"name":"cheek","box":[325,225,16,10],"sample":[319,225,16,10]},
    {"name":"far cheek","box":[410,220,7,12],"weight":0.8},
    {"name":"ear","box":[247,222,8,8],"check":true}
  ]
}
```

```sh
tools="${CODEX_HOME:-$HOME/.codex}/skills/afterlight-scenes/scripts"
python3 "$tools/fit_lights.py" trials.json --out suggestion.json
# Render using the suggested settings, then measure the result.
python3 "$tools/fit_lights.py" trials.json --verify new.png --out measurement.json
```

A dependent response matrix can mean two lamps do the same job. A bound reached during fitting warrants checking missed geometry, clipping or the material response. Keep physical constraints on the controls. If iterating, save the new baseline and all perturbations together. Explicit `prior` and `penalty` values can regularise around the original rig. Evaluate the result visually under a second light direction.

## Animate the details that hold attention

**Eyes.** Drive a common 3D aim and small per-eye offsets. Check rays from actual globe poles after deformation. Test focus changes from a near page to a listener. Measure the gap, direction and depth of the rays. Review at playback size for perceived eye contact. Let gaze lead and the head catch up. Test one eye, both, a partial blink, a quick second blink and a long hold. Interpolate signed aim before splitting into opposing controls. Apply lid priority once, after all sources have contributed. Evaluate the lid edges on the deformed surface. Shade the cornea, darken at the lid margins and move a reflected light over the iris. Remove eyewear for this check.

**Speech.** Mark closures, releases and vowels against the recorded take. Make a mouth reset pose, tongue and jaw controls, a few asymmetric expressions and a small keyed phonetic library. [JALI](https://www.dgp.toronto.edu/~elf/jali.html) is useful background on separating articulation and jaw motion. Measure the fraction of jaw travel already present in each speech pose. Limit added opening to the remaining travel. Test the combined result in the authoring rig and viewer. Check full opening with the head down and turned, both diagonals of adjacent quads and the seam below the chin. Evaluate interior exposure, tooth and tongue contacts, lip seal, cheek tension, nasal folds and the eye reaction while speaking.

**Skin in motion.** Drive signed slope changes and asymmetric compression masks from evaluated shapes. Work in rest coordinates and preserve tangent conventions. In WebGPU, separate skin diffuse light from pigment, wet surfaces and concentrated highlights. Spread only the intended contribution over a distance measured on the actor. Reject samples from outside the skin or from a different depth layer. Compare material on and off at fixed exposure. Check thresholds at the ears, lips, sleeves, lashes and glass. See [screen-space skin scattering](https://www.iryoku.com/sssss/).

**Hair.** Keep the inertial motion on a small set of damped head-relative guides. Match guide trajectories to the actual moving head, including treadmill travel. Bake after a take changes. Pin roots and tuck returning ends. Check the nape against collars and both ears. Store pre-cut rest positions separately so trimming cannot change the binding. For a high-resolution Cycles groom, interpolate children across locks. Vary taper, pigment and clumping with a repeatable seed. Use [Principled Hair](https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/hair_principled.html) and inspect grazing highlights.

When every point across one guide station has the same translation in skull coordinates, store that station's mesh index and a rest offset at each native hair point. In Geometry Nodes use relative Object Info, [Sample Index](https://docs.blender.org/manual/en/5.0/modeling/geometry_nodes/geometry/sample/sample_index.html) on the point domain, add the offset and feed Set Position. Parent the curves to the skull with the rest offset cancelled. Check each layer against the source positions after reopening. Rotating guides require a transported tangent frame. A change in vertex order requires rebinding. A centreline segment test excludes spline overshoot and radius. State those limits.

## Give an animator a usable rig

- Keep a lightweight deform rig and a separate authoring file. Preserve the original clips and rest geometry. Add a clean action, explicit reset keys, selectable controllers, grouped keying sets, IK and FK, poles, blink and face controls, hand shapes and pose assets. Open the saved UI and actually key a new take. Check that it works with automatic scripts disabled when that is a delivery requirement.
- Derive IK poles from the limb plane. Replay existing FK takes through the new controls. Track elbow and knee position as well as endpoint error, joint limits and changes in twist. If a knee enters the coat on a high step, measure pole distance to the hip-to-ankle line. Test coordinated movement, independent sweeps and intermediate samples in both directions.
- Check heel, sole and toe contacts in world space. Fit roll around the actual boot. Test planted and released hands, fingers, nails, palm, wrist, cuff, and a supported object through the transfer of weight. Check deliberate contact and unwanted overlap separately. Use [check_contacts.py](../scripts/check_contacts.py) on named pairs. Test opposing finger controls with a covering array when exhaustive combinations are too numerous. State the combinations omitted.
- Preserve contact edges, morph order, seams, clothing anchors and whole locks when reducing a model. Check all poses again at each level. Measure projected head height, switch with hysteresis, keep the existing skeleton and mixer, and discard stale load completions. Compare the switched pose to a fresh load of the destination mesh. Review the visual transition in motion and record the cost of cached tiers.

## Transfer a take without exporting the control rig

Use these helpers for a Blender 5.2 animation with a matching, metre-scale, Y-up GLB template, a single skin, identity armature object at rest, unique joint and skinned object names, named relative morph targets and one embedded binary chunk. Export a clean template first. The helpers assume identical bind geometry, shape bases and weights. They do not retarget a different skeleton, solve shear, or transfer absolute shape keys, lights, physics, sound, camera, hair curves or shader graphs.

```sh
B="${BLENDER:-blender}"
tools="${CODEX_HOME:-$HOME/.codex}/skills/afterlight-scenes/scripts"
"$B" -b --factory-startup --disable-autoexec Animator.blend --python-exit-code 1 \
  -P "$tools/bake_take.py" -- --template Actor.glb --action "Reach" \
  --rig Rig --start 1 --end 120 --substeps 8 --out reach.json
python3 "$tools/pack_takes.py" Actor.glb reach.json --out With-reach.glb
```

[bake_take.py](../scripts/bake_take.py) samples the evaluated pose, applies the joint displacement to the template's rest world matrix, then recovers local transforms with the inverse posed parent. It aligns quaternion signs, rejects local shear and preserves explicit zero and constant channels. Select a multi-slot action in Blender and omit `--action` to use the active slot. Isolate the intended NLA stack. Use unused output paths. The first animation key is at time zero and the last is at `(frames − 1) / fps`. Hold the last key for one display frame when playing an inclusive sequence.

For a close-up, compare poses halfway between exported keys. Blinks and IK transitions can fail there even when every stored key matches. Increase sampling only where useful. For a short difficult clip try `--substeps 64` or `--substeps 128`, then use [thin_take.py](../scripts/thin_take.py) with NumPy. It recursively tests the actual dense values against linear and spherical interpolation for each channel. Tolerances are local. Verify cumulative displacement on the deformed skin, including times off the dense grid. Watch for solver discontinuities at the elbow or knee and for long levers such as a cane. A small joint error near the shoulder becomes a much larger translation at the tip. Test the exact presentation times of the target display as well as random seeks. If greater sample density only relocates an error, compare the source joint rotations on either side of that instant. Record the actual peak and where it occurs.

```sh
python3 "$tools/thin_take.py" dense.json --out sparse.json
python3 "$tools/pack_takes.py" Actor.glb sparse.json --out Refined.glb
```

[pack_takes.py](../scripts/pack_takes.py) appends one or more uniquely named clips to a new GLB. For a browser-only take, copy [three_take.js](../scripts/three_take.js) beside the viewer and import it with the same Three.js module as GLTFLoader. Use the original GLB node names in `userData.name` and matching morph dictionaries. Keep validation of joint parents, target order, channel counts and key times. An imported JSON file is data. Read local files with the browser File API.

```js
import { takeClip } from './three_take.js'
const data = JSON.parse(await file.text())
const clip = takeClip(model, data)
const action = mixer.clipAction(clip)
action.play()
```

Check both routes against the saved rig. Match exported corners to native vertices, preserve split UV seams, compare neutral positions and all target deltas, then compare evaluated positions on whole, fractional and out-of-order samples. Test the actual GPU canvas separately. A format validator and a CPU pose check answer different questions.

## Review the film as delivered

Use one timeline for sound, gesture, cuts, camera, moving light and captions. For short dialogue use the decoded audio clock, including while muted. Serve byte ranges and test pause, seek, keyboard stepping and replay. Verify actual device, canvas size and warmed frame intervals without another render running. When capturing WebGPU, wait for a submitted draw, render on a fresh frame and read the canvas inside that callback. Seek away and back. Ensure reference overlays do not change the canvas.

Encode paired frames together and compare both decoded halves against their respective sources and adjacent frames. Check colour tags, levels and edges after encoding. For a short movie containing the same complete mix, use [check_mix.py](../scripts/check_mix.py) with FFmpeg, ffprobe and NumPy. It checks track starts and durations, then measures correlation and lag across active windows in each channel. Quiet or repeated passages can give ambiguous matches. Listen and inspect lip contact independently.

```sh
python3 "$tools/check_mix.py" final-mix.wav shot.mp4 --windows 8 > sound-review.json
```

Deliver the scene, runtime asset, pose guide, verified shots and a short account of remaining defects. Report movement coverage and measured limits. Reserve aesthetic approval for a review of the finished character under its intended conditions.
