# Match a reference face

Use this when a character must be recognisable as a specific face from drawings, renders or photographs. Settle shape before skin and hair. Fine detail on a wrong skull still looks like a different person, and it hides the error from whoever is judging.

[Base](#choose-a-base) · [Cameras and shape](#solve-the-cameras-and-the-shape-together) · [Comparison sheet](#build-the-comparison-sheet-first) · [Skin plates](#project-the-skin) · [Lights](#solve-the-lights) · [Correction rounds](#correct-in-rounds)

## Choose a base

Start from a head with clean topology and usable expression shapes instead of sculpting from a sphere. A statistical face model also keeps an underdetermined fit plausible. Check that eyes, teeth, lids and lip linings are included.

| Need | Sources to consider | Check before use |
| --- | --- | --- |
| Head with expressions | [ICT-FaceKit](https://github.com/USC-ICT/ICT-FaceKit) (MIT) | Include its licence notice |
| Body and weights | [MakeHuman / MPFB](https://static.makehumancommunity.org/mpfb.html) | Assets and add-on code carry different licences |
| Locomotion | [CMU motion capture](http://mocap.cs.cmu.edu/) | Requested acknowledgement, no resale of the raw data |
| Light and ground | [Poly Haven](https://polyhaven.com/license) (CC0) | Modern objects in a period scene |

Read the current licence at the source. Record file, version, licence and use in a credits file as each asset arrives. Mark tools that shaped the asset but do not ship.

Blender is optional when only the browser build is delivered. A script that writes the GLB, textures and hair data works as well. Tune skin, eyes and hair in the renderer that ships.

## Solve the cameras and the shape together

1. Choose a scale anchor and estimate physical height. Give each reference panel its own camera. Project through a perspective camera and fit camera, head rotation and shape together with weighted reprojection errors. Use separate weights for hard marks, uncertain landmarks and outlines. State the gate axis, comparison size and residuals by region.
2. Mark eye centres, inner and outer corners, brow ridge, nasal bridge, tip and wings, lip seam, ears, chin, occiput and jaw angle. Trace the jaw, cheek, nose and profile as curves and snap them to the image edge.
3. **Check automatic landmarks before using them.** They can be tens of pixels off at the jaw and far cheek in a three-quarter view. Draw them over the image at full size. Keep the ones that sit on the feature and mark the rest by hand.
4. **Check the solved camera on its own.** Compare its yaw with what the image shows, such as the visible width of each cheek and ear or the nose tip against the midpoint of the eyes. A yaw error of a few degrees is absorbed by the shape as a wide, lopsided jaw with acceptable residuals.
5. Solve a left/right symmetric head first. Add asymmetry last, as small local corrections that show in more than one view. Keep a quadratic prior on the face model. A robust loss on the prior lets the fit distort the mesh to satisfy bad marks.
6. Fit the midline profile and transverse sections of the skull. Sculpt orbit, cheek and muzzle around those volumes. A change in focal length can mimic a different nose or jaw.

**When references disagree,** measure the same feature in each view first. Correct what two views support. Where they conflict, record the size of the conflict, choose the view that matters most to the brief and stop tuning that feature. A correction that helps one panel and hurts another is not progress.

**When the pose must match too,** solve neck and skull rotation with limits on gaze and joint travel. If the face fits and the suit misses, keep the head transform and solve back through neck, spine, clavicles and elbows around anatomical pivots. Inspect cuff, chain, chin and shirt contacts outside the crop. A pose fitted for a portrait may need new foot and prop placement in a wider shot.

## Build the comparison sheet first

Build this before texturing. Judging the face in the scene's own light and from a free camera hides shape errors.

- Render from every solved reference camera at the reference crop and size. Use a plain backdrop, the light direction of that panel, a neutral expression and the reference gaze. Turn off idle motion and head tracking.
- Render untextured clay from the same cameras, and from a withheld angle if one is available. Clay shows whether a cheek hollow is modelled or painted.
- Keep one numbered set per revision. Make the rebuild and capture one short command. The number of useful corrections depends on how quickly the next sheet appears.

[match_sheet.py](../scripts/match_sheet.py) needs Python with NumPy, SciPy and Pillow. It writes a sheet with rows for reference, render, blend and outlines, a full-size pair per view and a JSON report. `$skill` is [the folder that holds SKILL.md](../SKILL.md#run-the-bundled-scripts).

```sh
python3 "$skill/scripts/match_sheet.py" --out review/r01 \
  --view front refs/front.png shots/r01_front.png \
  --view profile refs/profile.png shots/r01_profile.png \
  --rows 0 850 --mm-per-px 0.32
```

`overlap` is the shared area divided by the combined area. In the report, `left`, `right` and `top` are render minus reference in pixels. Positive means the render sticks out further. Use `--rows` to leave out clothing below the head and `--mask` for a busy backdrop. The script never aligns the images. If it seems faulty, run `python3 "$skill/scripts/test_match_sheet.py"`. An outline says nothing about the planes inside it, so read the blend row for eyes, nose, mouth and jaw.

## Project the skin

If generating a diffuse plate, request even illumination, closed lids, no eyewear or hard shadows, and neutral closed lips. Treat it as a fitting plate. Keep the original and its prompt.

- Remove or mask lighting, glints and duplicated brow or lash detail. Fit landmarks in the rest pose and bake into a unique UV chart. Feather into separately authored side and rear regions before a projection stretches.
- **Let one view lead in each region.** Averaging several slightly misaligned photographs blurs the philtrum, the upper lip and the frown lines. Use the front view near the midline, the three-quarter views for the cheeks and the profile for the side.
- Dark pixels are not always deep. Relief derived from them turns stains and shadows into pits and makes skin look like leather. Restrict it to known folds and lower the strength until a moving light looks right.
- Look for shadows left in the plate under the jaw, beside the nose and at the outer eye corner. They stay dark when the light moves. Compare lightness and chroma per region with the reference. Shaded skin easily ends up too saturated.
- Inspect the profile, lip returns, nostrils, moving eyelids and the seam behind the ear under opposing lights. Compare a swatch before and after baking to catch double encoding.

## Solve the lights

Do this after camera and light positions are fixed. Leave reference pixels out of the renderer. Keep diffuse colour, roughness, normals, transmission, relief and physical dimensions separately adjustable.

- Put enough variation in light direction to reveal the volume of the face. Mark boxes inside material regions, including the shadow side, and inspect them at full size in both images. A mixed patch at a white collar and dark tie can outweigh the actual lighting error. Offset a box to an equivalent part of the other image if the poses differ and record both coordinates.
- Render a baseline, then perturb one source at a time with fixed settings and noise seed. Use the predicted powers as a new physical setup. Re-render and compare, including regions excluded from the solve. A low colour residual says nothing about the shape of a highlight, identity or the quality of an expression.

[fit_lights.py](../scripts/fit_lights.py) fits a bounded, regularised linear approximation to observed changes under the actual display transform. Use Python with NumPy, SciPy and Pillow. File paths are relative to the job. `box` and optional `sample` use centre X, centre Y, half width and half height in the declared comparison size, measured from the top left. Each trial uses its own `base + step` in the units of its control. Use a negative step to reduce a light.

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
python3 "$skill/scripts/fit_lights.py" trials.json --out suggestion.json
# Render using the suggested settings, then measure the result.
python3 "$skill/scripts/fit_lights.py" trials.json --verify new.png --out measurement.json
```

A dependent response matrix can mean two lamps do the same job. A bound reached during fitting warrants checking missed geometry, clipping or the material response. Keep physical constraints on the controls. If iterating, save the new baseline and all perturbations together. Explicit `prior` and `penalty` values can regularise around the original rig. Evaluate the result under a second light direction.

## Correct in rounds

Work down this order and return to it whenever a later step exposes an earlier error.

1. Skull, jaw, nose and ears in clay.
2. Eye position, lid shape and gaze. Compare the area of visible white with the reference. Too much reads as a stare. Keep the inner corner pink and shade only the outer one.
3. Hair volume and hairline with the [hair guide](hair.md). They change the apparent shape of the forehead and temples.
4. Skin colour, relief and shine.

Then switch to the light, camera distance and motion of the delivery. A head tuned only in the studio setup can still fail there. Use [an independent review](review.md#ask-for-an-independent-review) after each round and keep likeness and realism as separate scores.
