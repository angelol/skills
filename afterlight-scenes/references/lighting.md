# Hybrid lighting

Identify which changes invalidate cached lighting. Recompute view-dependent reflections for camera motion. Recompute affected diffuse light when emitters, occluders or major reflecting surfaces change.

For offline rendering, sample the poses with the largest lighting changes and render a short consecutive range. Measure render cost and inspect shadows, highlight flicker and detail lost to denoising. Trace light at each sampled time when feasible. Cache stable contributions for faster rendering or real-time playback.

| Scene condition | What to compute | When to refresh |
| --- | --- | --- |
| Fixed building and sun | Bake diffuse skylight and indirect light separately into lightmaps. Cache a sun shadow map for static blockers. | Revisit affected bakes when openings, major reflectors, their colors or the lighting change. Refresh shadows when the sun or blockers change. |
| Moving props in a fixed room | Interpolate diffuse light probes near each prop. Give moving casters a dynamic shadow pass. | Sample at the new position and combine static and moving visibility for the same light. Keep moving silhouettes out of the bake. If the prop fills the shot, check its effect on nearby bounce light too. |
| Moving sun or editable walls | Use dynamic direct shadows. Choose updated local probes, several precomputed states for predictable changes, or real-time indirect lighting within budget. | Test both extremes and intermediate states. A single midday bake can leave a bright patch at night. |

Use the [browser renderer guidance](browser.md) for GPU passes and feature checks. Keep lighting calculations independent of display encoding. An offline CPU baker can live outside the browser. Start with a coarse preview and raise sample counts where noise survives at delivery resolution.

## Present HDR in a browser

For requested HDR display output, preserve highlights above reference white through lighting and the final presentation pass. Keep a tone-mapped SDR path for unsupported devices. Use [`matchMedia("(dynamic-range: high)")`](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/dynamic-range) as a capability hint only. It cannot confirm that HDR is active.

On a supported [WebGPU canvas](https://developer.mozilla.org/en-US/docs/Web/API/GPUCanvasContext/configure), request `format: "rgba16float"` with `toneMapping: { mode: "extended" }`. Match the final render target to that format and avoid clamping highlights to 1. Check adapter and device availability, handle validation failures and inspect [`getConfiguration()`](https://developer.mozilla.org/en-US/docs/Web/API/GPUCanvasContext/getConfiguration) where available for ignored settings. If the HDR path is unavailable or fails, present the SDR rendering with highlight roll-off.

Match the final pass to the [canvas color encoding](https://www.w3.org/TR/webgpu/#color-spaces) exactly once. For an `srgb` canvas with `rgba16float`, apply the extended sRGB transfer function after tone mapping unless the renderer already does it. Check a midtone as well as white. A linear value of 0.18 entering the sRGB encoder should produce approximately 0.461.

Force the SDR fallback during testing. At fixed exposure, compare midtones, diffuse white and a brighter specular highlight in both paths on a compatible display when available. Report separately which paths ran and whether HDR was observed on the target display. Internal float values, a successful configuration and an SDR capture alone cannot establish visible HDR.

## Implement a diffuse bake

For a custom baker, the following [path tracing](https://www.pbr-book.org/4ed/Light_Transport_I_Surface_Reflection/A_Better_Path_Tracer) estimator assumes opaque Lambertian surfaces, a directional sun and sky radiance that excludes the sun disk.

Use a non-overlapping lightmap UV layout with padding between islands. For each covered texel reconstruct the receiver's world position and normal from the rendered geometry. Accumulate linear RGB irradiance, the light arriving per unit area. Trace the following path for each independent sample, with component-wise RGB multiplication.

```text
surface = receiver
weight = (1, 1, 1)
for depth from 0 through bounceLimit inclusive
    direction = cosineWeightedHemisphere(surface.normal)
    hit = traceFromOffsetSurface(surface, direction)
    if hit misses
        contribution = pi * weight * skyRadiance(direction)
        if depth == 0 then sky += contribution
        else indirect += contribution
        break
    if depth == bounceLimit then break
    surface = hit
    weight *= surface.diffuseReflectance
    if surface has a clear path to the sun
        indirect += weight * sunNormalIrradiance * max(0, dot(surface.normal, towardSun))
```

Average both sums over **all** samples, including misses and blocked paths. With cosine sampling the direction probability cancels the diffuse cosine and the Lambertian factor at each bounce. The final sky lookup still needs the factor of π. The receiver's own color enters once, at shading time.

```text
diffuse = receiver.diffuseReflectance / pi *
          (visibleDirectSun + sky + indirect + movingLightIrradiance)
```

Here direct sun includes its incidence cosine and shadow test at the receiver. Shade specular light separately. If an existing baker stores shaded color, check its convention before multiplying by reflectance again.

For thin patterned glass approximated as a filter, extend both the sampled paths and sun visibility rays. Multiply the contribution by the pane's linear RGB transmittance at the intersection, then continue in the same direction without consuming a diffuse bounce. Keep the frame opaque. Use the same pattern coordinates for the visible pane and transmitted light. Apply the filter only once per crossing, including when direct light uses a separate projection pass.

Validate color transfer on an existing shaded receiver near a lit colored surface. Compare renders with indirect light disabled and enabled at the same pose and exposure. The receiver should pick up the reflected tint while direct shadow boundaries stay fixed. For suspected stale lighting, neutralize the reflector in a temporary test render and recompute the affected bake. If the tint persists, inspect cached maps and base color. Restore the original material and bake before delivery.

## Moving spotlight or flashlight in real time

Render depth, normals and reflected diffuse flux from the lamp's point of view. Treat lit samples as small secondary emitters. Estimate one bounce on the GPU in a sparse local grid, weighting patches by orientation, distance and visibility. Test both lamp-to-patch and patch-to-receiver occlusion. Reject interpolation across walls, including in newly added rooms.

Replay the lamp path across materials of different colors. Check for changing indirect tint just outside the cone and light leaking through opaque partitions. Tune volumetric scattering separately to preserve surface detail through the beam.
