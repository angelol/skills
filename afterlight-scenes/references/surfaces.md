# Materials that hold up close

## Build details at the scale of the shot

Establish the defining contour and negative spaces before adding surface detail. Build primary volumes, then the secondary forms that explain construction, tension, compression or wear. Compare flat silhouettes from the most revealing angles. Replace temporary stand-ins that still read as generic primitives, unless the style calls for them.

Work from a known dimension. Check reference proportions for the parts that identify the object. Build a coherent cross-section at visible joints. Distinguish a shallow relief with a continuous floor from an actual opening. Check tight assemblies in a section view or with a temporary contrasting material on internal parts to expose penetration.

Infer wall thickness, clearances, seams, fasteners and the sequence of assembly. A stamped lip, machined chamfer and soft molded corner catch light differently. Check for floating parts, intersections, zero-thickness rims, coincident layers and reversed normals with a moving grazing light. Account for object scale before sizing modifiers. Check that overlap clamping has not collapsed a bevel near a tight corner.

At the nearest view estimate a feature’s projected width from a nearby known span. For example, a 0.25 mm bevel on a 100 mm face spanning 1200 pixels projects to roughly 3 pixels when front-on. Sweep a reflected strip across it. Add segments until the highlight stops stepping. Preserve planar faces with appropriate split or weighted normals. Smooth normals alone cannot round the silhouette.

| Cue the viewer can see | Representation | Failure to check in motion |
| --- | --- | --- |
| Outline, deep reveal, gap or contact shadow | Mesh or true displacement with enough subdivision | Facets, cracks or changing tessellation |
| Relief inside an intact silhouette | Height-derived bump or normal map with matching tangent basis | Inverted relief, seams or doubled displacement |
| Subpixel grain or fine scratches | Filtered normal and roughness variation, mipmaps where appropriate | Sparkling at distance or during a slow pan |

Assign each scale once. Use large-scale form, localized wear and fine finish with distinct causes. Evaluate fine detail both near and far. If it turns into flicker, reduce unresolved normal amplitude or integrate its variation into a broader specular lobe.

## Construct the material in layers

Compare neutral illumination and the shot lights with the same camera. Inspect a face-on, grazing and backlit view where relevant. Use [Principled BSDF](https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/principled.html) or the supported equivalent. Select only layers visible in the reference.

- **Metal and paint.** Separate bare conductor from dielectric paint with a coverage mask. A chipped finish can expose metal beneath primer. Tint the metal reflection through the conductor model. Let paint retain a dielectric surface response. For lacquer, layer clearcoat with its own roughness and normal above the base. Inspect the two highlight widths instead of adding two full-strength shaders.
- **Brushed metal.** Align anisotropy to manufacturing direction with a tangent field. For a turned disk use circumferential brushing, for an extrusion use its length. Rotate a long light, check the elongation and inspect UV seams and mirrored parts. Check the renderer’s tangent convention before rotating a map.
- **Wax, skin or stone.** Choose subsurface scattering distance in relation to thickness and scene units. Check thin edges against thicker regions under backlight. Tune distance and channel balance separately from weight. For random walk, inspect enclosed meshes for holes and overlapping internal faces. Retain fine surface reflection over the scattering layer.
- **Glass and liquid.** Give solid glass a believable inner wall, rim and index of refraction. Use absorption over distance for depth-dependent color. Check medium boundaries, normals and the renderer’s handling of nested interfaces at the meniscus. Use a thin-sheet model only when the lost refraction is acceptable. Test over a high-contrast background for doubled boundaries, black paths and screen-space gaps.
- **Fabric and thin coatings.** Compare a grazing sheen with the weave direction and silhouette fibers. Use thin-film interference for angle-dependent colors only where the reference warrants it. Verify that the hue moves with view and light.

See [Blender bevel controls](https://docs.blender.org/manual/en/latest/modeling/modifiers/generate/bevel.html), [displacement and bump](https://docs.blender.org/manual/en/latest/render/materials/components/displacement.html) and [Three.js physical materials](https://threejs.org/docs/pages/MeshPhysicalMaterial.html).

## Separate the surface from the light

Default to [tileable textures](tileable-textures.md) for broad, continuous finishes such as plaster, terrain, fabric and flooring. Choose the physical scale of each repeating layer. A floor can use a seamless glaze texture, a shader for the grout layout and a unique mask for traffic wear.

Keep pigment and intrinsic discoloration in base color. When generating a texture, specify an orthogonal view under uniform diffuse illumination and exclude cast shadows, highlights and seams that the shader or geometry will supply.

Derive height, normal, roughness and color changes from shared masks for seams, chips and wear. For a [Three.js physical material](https://threejs.org/docs/pages/MeshStandardMaterial.html), decode sRGB base color into linear space. Read normal and roughness maps as data.

| Effect | Implementation | Verification |
| --- | --- | --- |
| Dielectric reflections | Use Fresnel reflectance for glaze, water and similar surfaces | Compare normal and grazing views. Reflections should strengthen at grazing angles. |
| Scuffed finish | Modulate roughness independently of base color | Check that reflected edges blur on rough patches without a painted highlight. |
| Dents and chips | Perturb surface normals at the damage mask | Compare two viewpoints. Highlights should shift while the damage stays attached. |

## Keep materials attached during animation

Use stable local coordinates or UVs for moving objects. Anchor procedural detail on deforming geometry to its rest pose when appropriate. Track a surface feature across rendered poses to detect texture drift, aliasing or regenerated random marks. Use world coordinates for external effects such as projected light.

## Choose a reflection for the shot

For a close-up with a changing silhouette, use traced reflections when the renderer and time budget allow. Check objects outside the camera crop that appear in the reflection. In real time, decide how much parallax and detail the surface needs.

Use local reflection probes for broad, blurred highlights. Sample by the reflected view direction and filter by roughness. Blend near probe boundaries. A probe captures the scene from one position, so a nearby column can appear to slide out of place on a smooth floor.

For a clear, flat puddle, reflect the camera pose across the water plane, clip away geometry below the plane and exclude the water itself from that pass. Render to a texture and project it back onto the wet area. Share a pass across coplanar patches. Refresh when the reflected scene changes, even with a locked camera. Distort the lookup with ripple normals, then balance reflection and the visible bottom using Fresnel.

## Generate scene-specific detail

- For weathered surfaces, drive wear masks from water flow, attachment points and traffic patterns. Vary small marks with a stable seed. Inspect long surfaces for repeated landmarks.
- For patterned glass, derive visible pane color, filtered light in the bake and the projected pattern from one design with consistent coordinates. Assign direct projection to one lighting pass to avoid counting it twice.
- For debris, cluster fragments near the source. Give large pieces contact shadows and include significant static blockers in the bake. Instance fine debris by area, cull by visibility and projected size, and inspect both close and distant views for popping.
