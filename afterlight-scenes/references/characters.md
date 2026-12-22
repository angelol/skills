# Realistic characters in motion

Start with the closest shot and the most demanding transition in the brief. Separate likeness, believable movement, surface response, export integrity and performance in the review. A strong portrait establishes only one view. Use the checks relevant to what the user wants to animate.

## Fit one identity

- Record the source of the geometry, texture inputs and motion. For an original build, retain authoring files and reproducible seeds. When reference sheets disagree, choose a scale anchor and fit the other views with separate cameras. Estimate physical height first. Store unit conversions, axes, pivots, the floor plane and rest transforms.
- Mark eye centres, inner and outer corners, brow ridge, nasal bridge, tip and wings, lip seam, ears, chin, occiput and jaw angle. Fit the midline profile and transverse sections of the skull. Sculpt the orbit, cheek and muzzle around those volumes. Check untextured clay at the reference crop and at a withheld angle if available. A focal length change can mimic a different nose or jaw.
- Match the full silhouette from both sides and behind. Judge hair mass, shoulder slope, garment openings, leg length, hand scale and loaded stance before adding surface detail. Compare in a neutral studio and in the intended lighting.
- Preserve deformation topology and neutral coordinates. Provide separate upper and lower margins around the eyes and mouth, with enough loops to roll the edges. Weld the continuation beyond the corners. Maintain the same vertex order across corrective targets. Test both triangulations of tight ribbon quads.

## Build the parts that give away a digital face

**Eyes.** Set globe size, depth and spacing against the socket. Model corneal curvature, radial iris variation, limbus and a moist lower margin. Aim both eyes at a common target, then check the apparent sightline at screen size. Couple vertical gaze to the lids. Keep the lid surface outside the corneal envelope and meet the two margins at full closure. Projecting just the end poses can leave the intermediate blend inside the globe. Exercise unilateral blink, squint and wide eyes in combination. One useful arbitration per eye is `squint × (1 − blink)` and `wide × (1 − squint) × (1 − blink)`, using raw controls. Preserve the same rule in the interactive rig.

For a quiet reaction, choose a physical point of attention and a second target at a different depth. Animate the shift in world space. Let the eyes lead where appropriate and counter-rotate them while the head catches up. Key small reading movements and a return to the next line. Offset the two lids slightly. Adjust convergence independently of gaze angle. Review the result at speed, including the hold after the turn. See the [head and eye coordination research](https://graphics.cs.wisc.edu/Papers/2012/APMG12a/).

Check actual gaze after reopening the file. Estimate each optical axis from opposite poles of the evaluated globe, or use a calibrated local axis. Intersect both rays with the intended object and measure the separation of the two hits. For an unmodelled target, find the closest points on the two forward rays, rejecting parallel or backward results. Record the depth and the gap. A geometric axis is a proxy for perceived gaze. Judge the rendered view as well. Key fractional Blender properties as floats even at zero and one. An integer property can silently discard the smaller movements.

Place a small reflection source in the studio. Reverse the key, move the head and watch the glint move over the cornea. A real-time contact shadow can use the animated lid edge in head space. Check the whole face with and without glasses. Require wire and lens clearance, fit the arms to the ears and allow shallow, continuous pad contact. A binary intersection rule cannot distinguish these contacts.

**Speech and age.** Rotate the jaw about a hinge, carry lower teeth with it and give the tongue independent motion. Extend the lip rolls into a closed lining attached to both moving edges. Look through the side of the mouth during speech. Check closed lips, lower lip to upper teeth, rounded, wide and open shapes. Add asymmetric brow, smile and squint. Allow cheek compression, crow’s feet and forehead relief to respond on the active side. Attach lashes, brows and wet edges to the deforming surface using interpolated triangle or patch coordinates on every target.

**Skin.** If generating a diffuse reference, request even illumination, closed lids, no eyewear or hard shadows, and neutral closed lips. Treat it as a fitting plate. Remove or mask lighting, glints and duplicated brow or lash detail. Fit landmarks in the rest pose, bake into a unique UV chart and feather into separately authored side and rear regions before the frontal projection stretches. Check the eyelid and lip returns and the back seam. Compare a swatch before and after baking to catch double encoding.

Keep colour, roughness and relief independent. Bind pores to UVs or stored rest coordinates, vary shine by region and fade high frequencies with distance. Sample data maps as non-colour. Check the top row against a known landmark and preserve the loader’s tangent and normal-scale conventions. Reversing image rows and reversing the normal map’s green channel solve different errors. Test a moving highlight over a stationary patch of skin.

**Hair and cloth.** Build a scalp or undercoat, grouped locks and finer silhouette hairs. Preserve a stable frame along each guide, taper width at tight bends, bury roots and inspect the hairline, temple, ears and nape at extreme poses. For coverage cards test alpha cutoff, depth writes, mip transitions and motion at delivery resolution. Keep transmissive lenses on a separate path. Check fabric weave at the actual viewing distance and test [texture joins](tileable-textures.md). Model thickness and folded edges where silhouette, light or contact exposes them.

## Rig and test the movement envelope

1. Define the requested actions, limits, contact intervals and support surfaces. Include ordinary acting and a separate range exercise. Coordinate glances, blinks, head turns, breathing and load transfer. Preserve a clean neutral pose. Name left and right from the character’s perspective.
2. Give the animator one control for each intent. Link all affected meshes and group controls. Expose cloth adjustments for the animator. Match weight gradients across overlap zones such as a boot and trouser cuff. Check twist and preserve joint volume with auxiliary bones or corrective shapes. Test weights after reduction to the runtime influence limit.
3. Sweep advertised controls through rest, half, full and return. Combine jaw opening with neck tilt, gaze with blink and smile with squint. Exercise both sides during turns, reach, cross-body motion, grip, release, stride, pivot, crouch, stairs and sitting as relevant. Check **transitions** and difficult half-frames. Attach each failure to a frame, camera and revision.
4. Separate prohibited crossings, designed seams, seated contacts and supports. Test adjacent layers on both sides of a change. Lowering a collar to clear a jaw can expose a shirt through a tie. For clearance, sample an envelope along the compression axis, adjust the rest fit first, then taper local corrective motion toward the fixed seam. Recheck with the jaw fully open and under every action.
5. Track a point or small patch on the evaluated sole, grip or prop tip in the support frame. Compensate for root or treadmill travel. Reset the anchor at lift-off. Report drift, penetration and visible gaps separately in physical units and compare them with the projected pixel footprint. Include the thickness or radius of a rounded contact tip.
6. Inspect the actual exported motion at speed, in slow motion and frame by frame. A selected-pair sweep cannot certify arbitrary joint combinations, self-intersections or a convincing performance. Report uncovered ranges, any virtual supports, baked controls, missing secondary motion and the scope of the rig.

For a saved Blender scene, [check_contacts.py](../scripts/check_contacts.py) measures named mesh pairs in evaluated world space. Replace the example names and interval. Use `--require-clear` only for surfaces that must stay apart. For another action select it in the scene first. It reports triangle overlaps. It does not measure full containment, clearance distance, intended contact pressure or continuous collision.

```sh
skill="${CODEX_HOME:-$HOME/.codex}/skills/afterlight-scenes"
blender -b --disable-autoexec actor.blend --python-exit-code 1 \
  -P "$skill/scripts/check_contacts.py" -- --pair "Shirt" "Necktie" \
  --start 20 --end 38 --substeps 2 --out contacts.json --require-clear
```

## Match Blender and WebGPU

- In [Cycles](cycles.md), work at physical scale. Check subsurface radius and weight with matched on/off frames under the same broad key. Compare grazing light and a backlit ear. Keep reflections sharp where tears and glasses require them. Inspect neighbouring frames with the intended seed, sampling, denoising and blur. Record the initialized compute device, sample settings and display transform.
- For [WebGPU](browser.md), verify the initialized backend, adapter and actual canvas size. Restore features lost in transfer, such as skin backscatter, eyelid occlusion, roughness, anisotropy or lens reflections. Label approximations. Use warmed moving trials and report median and 95th-percentile intervals, sample count, resolution, render scale and antialiasing. Keep supersampled movie capture separate from interactive measurements.
- Export all needed actions and corrective channels. Key every intended zero explicitly. Align the first sample to time zero and distinguish the last key time from the movie’s final hold. Reload fresh, switch actions and seek forward and backward. Check neutral values and clip endpoints before tuning lighting. Verify drivers that were baked for delivery and any rig controls that remain editable.
- Compare evaluated positions and weights across the saved scene and runtime. Convert both to the same axes, units and space. Match by triangle corner or an explicit source index to handle split UV vertices. Verify correspondence on the bind pose. Record peak and RMS error and re-evaluate a repeated seek. CPU evaluation is useful for isolating transfer errors. Also verify the rendered pixels in the live backend, copying the canvas immediately after presenting a known pose.
- Lock pose time, light direction, field of view, crop, exposure and output transform. Compare forehead, cheek, shadow, eye, collar, dark fabric and background separately. Use [compare_patches.py](../scripts/compare_patches.py) with Pillow and two same-sized opaque sRGB captures. Supply boxes as name, left, top, width and height in pixels. Keep material patches entirely inside both silhouettes. Label a sample across a boundary as an edge test. Positive stops mean the second image is brighter. A black median has no finite stop ratio. This compares displayed luminance. It cannot establish equal radiance or skin scattering.

```sh
python3 "$skill/scripts/compare_patches.py" cycles.png webgpu.png \
  --box cheek 370 596 97 41 --box forehead 426 333 89 67
```

## Check the finished close-up

- Test focus with and without eyewear. A screen-space lens blur can spread the bright collar, nose or ear across distant surfaces. If the camera path permits it, render the distant set with the same camera in a separate pass, soften it and retain depth-aware sampling for the face. Handle any foreground crossing with its own depth and coverage. Inspect the silhouette over the entire move.
- Scan for isolated bright pixels before applying blur or temporal filters. Inspect adjacent frames and trace each peak back to a surface. A glint on metal may be correct. A single invalid tangent or extreme specular value on a hair card can spread through the lens filter. Correct the offending surface or bound its response using the expected light range, then retest under reversed lighting. Avoid clipping highlights across the whole image.
- Match the actual delivery medium. Test playback, pause, forward and backward seeks, replay and frame stepping in the intended viewer. A local server may play a complete video while exposing no seekable interval. Verify byte-range responses and the displayed frame after the jump.

Review [delivery timing and the decoded film](review.md) separately. For further technique detail see [Epic’s digital humans](https://dev.epicgames.com/documentation/en-us/unreal-engine/digital-humans?application_version=4.27), [USC’s work on expression-dependent detail](https://vgl.ict.usc.edu/Research/PDM/) and [the eye and face consistency experiments](https://pmc.ncbi.nlm.nih.gov/articles/PMC4264966/).
