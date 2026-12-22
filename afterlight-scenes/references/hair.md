# Groom and render hair

Hair volume and hairline are part of the likeness. Judge them on the [comparison sheet](likeness.md#build-the-comparison-sheet-first) with the skull, before colour and shine.

## Shape the groom

1. **Fit the volume to every view.** Build a shell around the scalp and fit its outline to the front, side and three-quarter references together. A shell that fits the front can still be wrong at the crown, behind the ears and at the nape.
2. **Build separate locks.** Give each lock a guide, a width and a depth in the groom, then distribute strands around the guide. Put a scalp or undercoat beneath and finer loose hairs at the silhouette. The eye reads the dark gaps between locks. Adding strands fills those gaps and gives an even, wiry surface. Compare the share of dark pixels in one patch of the reference and the render.
3. **Vary within the lock.** Tighten strands toward the lock centre and loosen them toward the tip. End locks at different lengths. Tight clumping up to the tip looks like rope. Give each lock its own small tint and curl phase.
4. **Follow the photograph.** Read strand direction and grey areas from the reference per region. Fade grey in along individual strands. A grey tint painted across the scalp reads as a patch.
5. **Thin out the hairline.** Reduce density over a band as wide as in the reference, with short fine hairs in front. Bury roots. Tint the scalp under dense hair and stop the tint before the visible edge. A sharp scalp tint looks like a cap.
6. **Exclude ears, eyes and collar.** Test strands against them, then look behind the ear for the bare patch that trimming leaves.

Keep a stable frame along each guide and taper width at tight bends. Inspect hairline, temples, ears and nape at extreme poses.

## Render strands in real time

Draw each strand as a camera-facing ribbon, instanced from a buffer or data texture of curve points. Budget it as its own pass and measure the frame with the hair hidden.

- **Strands thinner than a pixel.** A ribbon clamped to one pixel makes hair too thick. An unclamped one breaks into dots. Clamp the width and reduce coverage by the same ratio. With temporal antialiasing, turn coverage into a per-strand random threshold so overlapping strands accumulate. Three.js offers [`alphaHash`](https://threejs.org/docs/pages/Material.html#alphaHash) as a starting point. Without a temporal filter, use fewer and wider strands.
- **Level of detail.** Reduce the strand count with distance and widen the rest to keep total coverage. Compare a capture at the full-figure distance. Coverage that looks right in a portrait can turn the head transparent there.
- **Shading.** Use a strand model with highlights shifted along the tangent. Occlude by depth within the groom. If strands carry their own occlusion, exclude them from the screen-space pass so they are not darkened twice. Shade with a normal from the lock, so that locks read as volumes.
- **Shadows.** Cast from a smaller set of wider strands. Taper them to nothing at the root, otherwise the hairline throws smudges onto the forehead. Turn shadow casting off for brows and lashes if they leave specks beside the nose.
- **Motion.** Write the previous position for the velocity buffer. Check a head turn against a bright background for trails.

For coverage cards test alpha cutoff, depth writes, mip transitions and motion at delivery resolution. Keep transmissive lenses on a separate path.

| What you see | Look first at |
| --- | --- |
| Thin wires, even noise | Missing locks, then strand contrast |
| Flat grey or brown area | No dark gaps, or scalp tint showing through |
| Comb of dark lines at the forehead | Regular root spacing, equal length, thick shadow strands |
| Bright dashes on the shadow side | Highlight ignoring occlusion |
| Dotted edges or see-through head at distance | Coverage threshold, level of detail, missing temporal history |

## Animate and render offline

Keep the inertial motion on a small set of damped head-relative guides. Match guide trajectories to the actual moving head, including treadmill travel. Bake after a take changes. Pin roots and tuck returning ends. Check the nape against collars and both ears. Store pre-cut rest positions separately so trimming cannot change the binding.

For a high-resolution Cycles groom, interpolate children across locks. Vary taper, pigment and clumping with a repeatable seed. Use [Principled Hair](https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/hair_principled.html) and inspect grazing highlights.

When every point across one guide station has the same translation in skull coordinates, store that station's mesh index and a rest offset at each native hair point. In Geometry Nodes use relative Object Info, [Sample Index](https://docs.blender.org/manual/en/5.0/modeling/geometry_nodes/geometry/sample/sample_index.html) on the point domain, add the offset and feed Set Position. Parent the curves to the skull with the rest offset cancelled. Check each layer against the source positions after reopening. Rotating guides require a transported tangent frame. A change in vertex order requires rebinding. A centreline segment test excludes spline overshoot and radius. State those limits.
