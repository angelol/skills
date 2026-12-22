# Render animation with Blender Cycles

## Price the shot before the sequence

Check the installed Blender version, active engine, camera, view layer, render device and [color pipeline](finishing.md). Confirm the actual output resolution percentage, frame range, frame step, `fps / fps_base`, compositor and sequencer routing. A correct viewport can hide a disabled render collection, wrong camera or an old strip replacing the render.

Pick a difficult interval with fast motion, fine specular edges, indirect shadow or volume detail. Render cheap previews to settle composition, then full-size crops and consecutive whole frames with final blur, aperture and grading. Time warm and cold frames separately. Estimate frame time × remaining frames and output size × frame count, with margin for hard frames and retries. Compare devices or Persistent Data on representative frames if relevant. Watch peak memory and verify device use in the log.

## Spend samples where they help

Make a higher-sample reference of a difficult crop with the same shutter, lights and exposure. Inspect the noisy render, denoised result and reference in motion. Use a different seed at the same pose to separate stochastic noise from a stable geometry or lighting fault.

| Symptom | Controlled change | Decision |
| --- | --- | --- |
| Grain remains in indirect shadows | Inspect the Sample Count pass with adaptive sampling. | If the region hits the cap, raise maximum samples and check time limits. If it stops early, lower a positive Noise Threshold. Zero selects automatic thresholding. Raise minimum samples for missed small features. Check whether the region actually receives more samples. |
| Tiny bright spikes | Isolate direct, glossy, transmission and indirect passes. Test light sampling, emitter size if artistically acceptable, and Light Tree for many sources. | Compare equal render **time**. Light Tree can cost more per sample. For a reference explicitly zero both clamps and Filter Glossy. Restore each separately and inspect lost energy and detail. |
| Dark glass or missing interior | Check normals and interfaces, then vary total and transmission limits together. For stacked cutouts test Transparent separately. | Stop when another increase no longer changes the important paths. Transparent BSDF and refractive glass have different budgets. |
| Flat room, dim reflections or milky metal | Compare diffuse or glossy depth against a higher limit. Test Filter Glossy and indirect clamping independently. | Keep the bounce color and reflection definition that survive the grade. Filtering broadens some reflections and clamping can erase legitimate light. |
| Soft detail crawls or vanishes | Compare the same noisy input with and without denoising. | Increase source samples before stronger filtering. Judge fine seams, engraved text, thin silhouettes and moving highlights over consecutive frames. |

Use either render denoising or a compositor denoise on the **noisy** image. For the latter enable Denoising Data and feed Denoising Normal and Denoising Albedo as guides. Preserve HDR for scene-linear highlights. Try Accurate prefilter for noisy guides and compare detail. [Open Image Denoise’s RT filter](https://www.openimagedenoise.org/documentation.html#rt) processes individual frames without a temporal stability guarantee. Static noise can mask flicker in a still comparison.

In Blender 5.2 automation, inspect available properties before setting them. Final adaptive controls are under `scene.cycles` (`samples`, `use_adaptive_sampling`, `adaptive_threshold`, `adaptive_min_samples`). Enable Sample Count with `view_layer.cycles.pass_debug_sample_count`. It reports a fraction of the sample cap. With scene and layer denoising enabled, use Noisy Image for an independent compositor branch. With denoising off, Image is already noisy. Enable `view_layer.cycles.denoising_store_passes` separately for guides. Check actual values after loading the project. Preview controls affect a different path.

## Verify movement and transport

- For [motion blur](animation.md#integrate-motion-over-the-shutter), check `scene.render.use_motion_blur`, `motion_blur_shutter` in frame units and `motion_blur_position`. Bake simulation handles. Check deformation blur and motion steps on a curved or rotating part. For changing topology disable deformation blur and test explicit subframes. For crawling adaptive displacement during a camera move, try a fixed [dicing camera](https://docs.blender.org/manual/en/5.2/render/cycles/render_settings/subdivision.html) that covers the shot.
- Cycles can hold moving light objects stationary within a shutter. Compare a fast light sweep against a few scene-linear subframe renders with native blur disabled. Use explicit accumulation where necessary. Check animated material changes the same way.
- For [volumes](atmosphere.md), test multiple scattering if a dense cloud is unnaturally dark. Check an imported velocity grid and whether units are distance per frame or per second before diagnosing streaks.

## Check the EXR handoff

In Blender 5.2, set [ImageFormatSettings](https://docs.blender.org/api/5.2/bpy.types.ImageFormatSettings.html) media type **before** file format. For a multilayer render in the scene output settings, use the following in the project’s render script.

```python
fmt = scene.render.image_settings
fmt.media_type = 'MULTI_LAYER_IMAGE'
fmt.file_format = 'OPEN_EXR_MULTILAYER'
fmt.exr_codec = 'ZIP'
```

Use `'IMAGE'` and `'OPEN_EXR'` for a single beauty. On older builds inspect the available properties. Set precision to suit the passes. Inspect [pass](https://docs.blender.org/manual/en/5.2/render/layers/passes.html) pixels as well as names. With native motion blur, a Vector layer may be present yet entirely zero. Test a moving edge and a stationary region. If vectors are required, render a separate pass with native blur off and confirm frame alignment. Check that the receiving compositor supports the file’s multipart or interleaved layout and preserves Cryptomatte metadata.

## Render resumably

For costly shots use a fresh numbered sequence per revision. Preserve scene-linear OpenEXR with lossless ZIP or PIZ for grading, include only useful passes and confirm the receiving tool reads them. Reopen one frame through the intended transform before the batch. Check for missing, truncated, stale or mixed-size frames before encoding. Re-render damaged indices with the same caches, seed policy and subframe evaluation. Verify a resumed frame against continuous playback. Keep intermediates through [delivery checks](review.md).

See Blender’s [sampling](https://docs.blender.org/manual/en/5.2/render/cycles/render_settings/sampling.html), [light paths](https://docs.blender.org/manual/en/5.2/render/cycles/render_settings/light_paths.html), [denoise node](https://docs.blender.org/manual/en/5.2/compositing/types/filter/denoise.html), [motion blur](https://docs.blender.org/manual/en/latest/render/cycles/render_settings/motion_blur.html), [object motion settings](https://docs.blender.org/manual/en/5.0/render/cycles/object_settings/object_data.html), [volume velocity](https://docs.blender.org/manual/en/5.2/modeling/volumes/properties.html) and [animation output](https://docs.blender.org/manual/en/latest/render/output/animation.html).
