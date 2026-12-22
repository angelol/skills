# Tileable textures

## Choose the repeat

A field of plaster usually repeats in U and V. A trim strip can repeat along U while its top and bottom edges stay distinct. Keep labels, decals, lightmaps and unique UV bakes in their own layout. A continuous procedural field sampled directly across the surface needs no artificial repeat.

Set the [physical size](https://experienceleague.adobe.com/en/docs/substance-3d-sampler/using/interface/panels/physical-size-panel) of one tile. For a 6 m × 2 m wall and a 1.5 m × 1 m sample, use 4 × 2 repeats on unit UVs. Align the scale and grain direction across meshes and continue the pattern through shared edges. Fit a whole number of repeats around a closed loop.

## Make one tile

**Generated image or photograph.** Request a single surface sample. This example leaves the grout layout to the shader.

> One seamless, edge-to-edge texture of ivory ceramic glaze, straight on, covering 1 m × 1 m. Fine irregular crazing continues across left/right and top/bottom boundaries. Uniform diffuse light. No grout, border, text, large stains, highlights or cast shadows.

Correct [perspective](https://experienceleague.adobe.com/en/docs/substance-3d-sampler/using/filters/tools/perspective-correction) and remove [baked lighting](https://experienceleague.adobe.com/en/docs/substance-3d-sampler/using/filters/tools/delight-ai-powered) from base color. Check the result even when the generator promises seamless output.

**Regular patterns.** Crop or construct a complete repeat. For running bond with a half-brick stagger, include whole brick pitches horizontally and an even number of courses vertically, counting mortar. Follow the pattern across the boundary and check the joint width. Rebuild broken courses instead of blurring the join.

**Procedural grain.** Use [periodic noise](https://jcgt.org/published/0011/01/02/paper.pdf) with compatible periods at every octave, including any coordinate warp. Alternatively, [map each repeating coordinate to a circle](https://github.com/KdotJPG/OpenSimplex2#4d-noise-torus-mapping). For unit UVs set `a = 2πu`, `b = 2πv`. Adjust `s` and `t` for grain density.

- Both axes — `noise4(s*cos(a), s*sin(a), t*cos(b), t*sin(b))`. In Blender feed the first three components to a 4D Noise Texture’s Vector and the fourth to W.
- U only — `noise3(s*cos(a), s*sin(a), t*v)`.

When baking a W × H image, sample [texel centers](https://docs.vulkan.org/spec/latest/chapters/textures.html) at `((x+0.5)/W, (y+0.5)/H)` starting at zero. The first and last texels are neighbors. Duplicating the endpoint can create a flat stripe.

## Inspect and repair the maps

Use a live [wrap-around view](https://docs.krita.org/en/tutorials/common_workflows.html#preparing-tiles-and-textures) or make these review copies of a single PNG with [ImageMagick 7](https://imagemagick.org/command-line-options/#roll). Choose fresh output paths.

```sh
magick tile.png -roll '+50%+50%' joins.png
magick tile.png -resize '512x512>' -duplicate 2 +append -duplicate 2 -append +repage grid.png
```

For one-axis trim, roll only that axis and repeat only along its length. For U use `+50%+0` and `-duplicate 2 +append`. For V use `+0+50%` and `-duplicate 2 -append`.

1. Inspect the half-tile [wrapped offset](https://docs.gimp.org/3.0/en/gimp-layer-offset.html) at 100%. For two axes, both joins cross in the center where the four corners meet. Compare changes across each join with neighboring pixel steps in the same direction. Matching edge pixels alone can miss a visible change in slope.
2. Repair discontinuities at full resolution. In the offset view, clone or inpaint across the join following the grain. Mask only the damaged region and preserve the new outer edges, or paint with wrapping enabled. Reverse the exact pixel shift to restore alignment. [Substance 3D Sampler’s Tiling filter](https://experienceleague.adobe.com/en/docs/substance-3d-sampler/using/filters/tools/tiling) can place a shared seam through overlapping material data.
3. Keep maps aligned. Repair shared masks and regenerate affected maps. Use wrapped neighbors for filters and height differences when deriving normals. Inspect each exported channel, including packed masks, opacity, roughness, height and normals where used. Check height **and slope** across smooth joins.
4. Scan the 3 × 3 grid for obvious repeating stains, tonal bands and mirrored shapes. Move distinctive marks into a separate layer, enlarge the repeat or add broad surface-anchored variation. Preserve intentional patterns. Recheck the joins after edits.

## Verify the material in the renderer

Share UV transforms across matching maps. Use [the source color space](https://threejs.org/manual/pages/color-management.html) for base color and read normals, roughness, height and masks as data. Apply the repeat count once, either in the UVs or in the material. Sampler repeat wraps the entire image. Isolate an atlas region in its own texture or array layer before using hardware repeat on it.

- **[Blender](https://docs.blender.org/manual/en/latest/render/shader_nodes/textures/image.html).** Set Image Texture → Extension to Repeat for both axes. For U-only trim, extend the top and bottom edge colors into padding and keep V inside the original strip. Check for bleeding at distance.
- **[Three.js](https://threejs.org/manual/pages/textures.html).** For four horizontal repeats on unit UVs, set `texture.wrapS = THREE.RepeatWrapping`, `texture.wrapT = THREE.ClampToEdgeWrapping` and `texture.repeat.set(4, 1)`. Set `texture.needsUpdate = true` after wrap changes.
- **[WebGPU](https://www.w3.org/TR/webgpu/#dictdef-gpusamplerdescriptor).** Set `addressModeU` and `addressModeV` to `"repeat"` on tiled axes and `"clamp-to-edge"` on bounded ones. Pass continuous scaled UVs to the sampler. Applying `fract` before implicit mip selection can introduce derivative jumps at joins.

Inspect the exported material on the actual mesh. Reverse a grazing light across the join. If a dark line turns bright, isolate bump, normal and displacement maps one at a time. If a line stays on a mesh edge when you shift the texture, check UV alignment and tangents.

Check close and wide views, then pan across several repeats. For distant lines or shimmer, check filtering, compression and mip levels. Use wrap-aware mip generation on repeating axes, such as [`ktx create`](https://github.khronos.org/KTX-Software/ktxtools/ktx_create.html) with `--generate-mipmap --mipmap-wrap wrap` for a two-axis tile. Correct defects and replay the same view.
