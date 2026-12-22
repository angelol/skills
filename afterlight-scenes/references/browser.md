# Render a film in the browser

For a directed film use one `renderAt(seconds)` path for playback, seeking and export. Drive animation uniforms and time-dependent effects from scene time. Keep the animation callback outside this function so capture can render as slowly as needed. Follow [animation timing](animation.md) for simulation and shutter samples.

## Choose and verify the renderer

Prefer WebGPU for new browser 3D. [Major browser engines ship it](https://web.dev/blog/webgpu-supported-major-browsers). Confirm that the actual delivery context can initialize the required features. Choose a lower-cost path or WebGL 2 fallback when device coverage calls for it. Avoid maintaining two implementations by default.

- **Three.js.** Import `three/webgpu` and use [WebGPURenderer](https://threejs.org/manual/pages/webgpurenderer). For manual rendering `await renderer.init()` before the first frame. Use node materials, Three.js Shading Language (TSL) and the node postprocessing pipeline exposed by the installed release. The renderer can fall back to WebGL 2. Inspect the initialized backend, since the renderer class alone cannot prove WebGPU ran. For a supported fallback test `forceWebGL: true` on a fresh renderer. Compare the hardest shot on each path, including shader effects, exposure and color. Verify any compute-dependent feature separately.
- **Direct WebGPU.** Use WGSL and explicit passes for specialized pipelines. Test [secure context](https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Secure_Contexts), [API presence](https://developer.mozilla.org/en-US/docs/Web/API/Navigator/gpu), adapter availability and device creation in the actual host. Request the required supported features and limits. Check [validation errors](https://developer.mozilla.org/en-US/docs/Web/API/GPUDevice/pushErrorScope) and handle [device loss](https://developer.mozilla.org/en-US/docs/Web/API/GPUDevice/lost) by rebuilding resources and restoring scene time. Test the chosen fallback or give a clear error if a mandatory capability is absent.
- **Existing WebGL.** Three.js GLSL ShaderMaterial, onBeforeCompile customizations and EffectComposer passes require porting for WebGPURenderer. Preserve the existing renderer for a targeted fix unless the task calls for a migration.

Use WebGPU’s extra control where it improves the picture or timing. For dense simulations, keep state in GPU buffers, use [compute passes](https://developer.chrome.com/docs/web-platform/webgpu/from-webgl-to-webgpu) and draw directly from [storage buffers](https://threejs.org/docs/pages/StorageBufferNode.html). For large scenes consider [GPU culling or reusable render bundles](https://developer.chrome.com/docs/modern-web-guidance/guides/performance/large-scene-rendering). Compare at matched resolution, sampling and color. Spend measured headroom on the visible constraint, such as shadow detail or more stable reflections. For bloom, light accumulation and grading preserve linear highlights in a suitable float target before the [output transform](finishing.md).

## Initialize and seek

Decode critical assets before playback. For a requested single offline HTML file, bundle dependencies and test with the network disabled. Configure lighting and environment before compiling shaders. Warm the first use of costly shaders, textures and targets ahead of the visible cue. Reset any accumulated history.

Behind a loading screen, wait for every texture as well as the models, then render each camera look once before revealing the scene. In Three.js `TextureLoader.load()` returns before the image arrives. Use `loadAsync()` or collect the callbacks. A cached reload hides this fault, so capture the first visible frame with an empty cache.

Open the page that ships after every build, press Play and fail on any console or page error. A test page that calls the renderer directly skips the cover, controls and player code, where a name clash or a missing state can break the film while every test frame still looks right.

After seeking, recover simulation and history from a known reset or a checkpoint covering all dependent state. Replay at fixed steps to the requested time before presenting it. If replay is expensive, cache recent checkpoints or reconstruct a short, verified warm-up window. Compare the same frame after uninterrupted playback, pause/resume and seeks from either side. Run this check at a transition and near the end.

### When the film follows audio

Start or resume Web Audio [when the viewer presses Play](https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API/Best_practices). For a decoded track at normal speed, schedule [`source.start(when, offset)`](https://developer.mozilla.org/en-US/docs/Web/API/AudioBufferSourceNode/start) with `when` slightly ahead of `audioContext.currentTime`. Hold the pose at `offset` until the scheduled start. Then evaluate `offset + audioContext.currentTime - when` on each animation callback. On a seek, stop the old source and create a fresh one at the new offset. If the picture leads the sound, use [output timestamps](https://developer.mozilla.org/en-US/docs/Web/API/AudioContext/getOutputTimestamp) to estimate which sample reaches the listener at presentation time.

Mark cuts and reveals against specific phrases. A camera move can build through a pickup and land on the downbeat. For continuous reactions, precompute bass or transient envelopes from the decoded track at a fixed interval. Interpolate by song time so a missed callback, a seek and an offline render all produce the same movement.

## Stabilize silhouettes

For mesh edges, enable multisampling on the [render target](https://threejs.org/docs/pages/RenderTarget.html#samples) that receives geometry. Canvas antialiasing leaves separate targets unchanged. Multisampling the fullscreen triangle misses silhouettes generated by ray marching inside its shader. On a slow pan, compare a single ray per pixel with several rays at subpixel offsets. For export, [supersample](https://threejs.org/docs/pages/SSAAPassNode.html) at a fixed instant before advancing time.

If multisampled edges stay jagged only where they are very bright, check whether the samples are averaged in linear HDR. One hot sample then outweighs the rest and the edge clips after tone mapping. Compress each sample with a [reversible curve](https://gpuopen.com/learn/optimized-reversible-tonemapper-for-resolve/) such as `c / (1 + max(c.r, c.g, c.b))` before the resolve and expand the result before bloom and grading. Have every material that writes to the target use the same curve, and check additive and transparent layers separately.

Bright dots that sparkle on distant or thin meshes can come from attributes evaluated at a pixel center outside a tiny triangle. Use [centroid interpolation](https://www.w3.org/TR/WGSL/#interpolation) for the affected inputs, in WGSL `@interpolate(perspective, centroid)`.

For [sphere tracing](https://graphics.stanford.edu/courses/cs348b-20-spring-content/uploads/hart.pdf), intersect a bounding volume first. March a normalized ray by a conservative distance to the nearest surface. Warps and displacement can invalidate that bound. For a field `f` with a known positive Lipschitz bound `L`, use `abs(f) / L` as the safe step.

Tune hit tolerance to a fraction of the [projected pixel footprint](https://diglib.eg.org/items/8ea5fa60-fe2f-4fef-8fd0-3783cb3200f0). At forward depth `z` in a perspective camera, one pixel spans `2 × z × tan(verticalFOV / 2) / bufferHeight` in the plane parallel to the sensor. In a debug view, color pixels that exhaust the step budget separately from true misses. Check grazing edges before increasing the limit.

For [temporal antialiasing in motion](https://research.nvidia.com/labs/rtr/publication/yang2020survey/), reproject previous samples using camera and object motion. For example, Three.js [TRAANode](https://threejs.org/docs/pages/TRAANode.html) needs color, depth, velocity and the camera. Verify that custom vertex animation contributes to velocity. Reject history on newly visible surfaces and clear it on cuts, seeks and resizes. Check for trails behind bright moving objects.

## Profile the most expensive passage

At 60 fps each frame has 16.7 ms. Record median and 95th percentile frame times on the target device. Separate JavaScript time from GPU work with optional [WebGPU timestamp queries](https://developer.chrome.com/docs/web-platform/webgpu/developer-features) or [WebGL 2 timer queries](https://registry.khronos.org/webgl/extensions/EXT_disjoint_timer_query_webgl2/). Read back asynchronously. Discard disjoint WebGL measurements. In Three.js r188 and later use [GPUTimer](https://threejs.org/docs/pages/GPUTimer.html), which replaces the removed `trackTimestamp` option and `resolveTimestampsAsync()`. It returns `null` where the device lacks timestamp support.

```js
const timer = new THREE.GPUTimer(renderer) // after await renderer.init()
timer.begin()
pipeline.render()
const result = await timer.end() // result?.delta in milliseconds
```

Check that the number is real before acting on it.

- Count animation callbacks per second first. Browsers slow them in hidden or covered tabs, and in an automation pane `document.visibilityState` can still say `visible`. Frame rate is meaningless there and GPU times can read several times too high.
- Measure one render per animation frame. Node postprocessing passes update once per frame, so a second render in the same callback skips them and gives erratic readings, some far too low.
- Pin the pixel ratio. Automatic resolution reacts to a throttled tab and changes what you measure.
- Hide one expensive object, such as the hair. If the time does not change, the measurement is wrong.

Halve both drawing buffer dimensions at the same camera pose. Resize dependent targets and update shader resolution uniforms to match each pass. A large speedup suggests pixel cost. Time individual passes and try reducing resolution only for broad effects such as bloom. If CPU submission dominates, [batch repeated draws](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices#batch_draw_calls). Keep synchronous pixel reads out of playback.

For very large crowds, add a much simpler mesh for instances a few pixels tall, drop parts hidden from the current view and skip mirror and shadow passes that cannot be seen. In one film with 65,536 instances this cut the slowest overhead shots from about 37 ms to 17 ms.

## Stop at the first stall

A shader that hangs the GPU can freeze the whole desktop, because the display uses the same hardware. Run one GPU job at a time across all agents, since parallel renders also spoil timings. Give every render step a time limit. Submit a few frames, wait for the queue to finish, then submit more. If a step exceeds its limit, close that browser and find the cause with a smaller scene or resolution before rendering again. Never answer a stall with a heavier test.

## Reduce the download

Record the transferred bytes and the time to the first complete frame. Then reduce the largest files.

- Simplify each mesh by its own error limit. Cloth, chains and shoes usually tolerate more than a face. Leave meshes with morph targets alone unless every target is checked afterwards. Compare silhouettes at the closest camera.
- Quantize and compress geometry with [Meshopt](https://gltf-transform.dev/modules/functions/functions/meshopt) and register the decoder in the loader. Check shaders that read raw positions, since position quantization changes their units.
- Encode normal maps without chroma subsampling and compare decoded normals against the source. Lossy defaults meant for photographs lose normal precision.
- Keep full-resolution sources and the uncompressed model outside the served folder.

## Capture every frame

Lock the drawing buffer to the requested pixel dimensions. Disable adaptive quality and fix sampling seeds. To resume a capture with temporal filtering, replay from the last history reset. When a development server reloads on file changes, wait for the reload to finish before capturing. Save numbered frames or construct a [VideoFrame](https://developer.mozilla.org/en-US/docs/Web/API/VideoFrame/VideoFrame) from the canvas immediately after rendering. At `p/q` fps use microsecond timestamps `T(i) = round(i × 1000000 × q / p)` and duration `T(i+1) - T(i)`.

With [WebCodecs](https://developer.mozilla.org/en-US/docs/Web/API/WebCodecs_API/Using_the_WebCodecs_API), set a limit on `encodeQueueSize` and wait for `dequeue` at that limit. Close each frame after submission. Flush the encoder and mux the encoded video with the soundtrack at the same timeline origin. For a score lasting S decoded samples per channel at sample rate R, `ceil(S × p / (R × q))` whole frames cover it at p/q fps. Use a short final hold if appropriate. For an exact loop, reconcile the audio loop point and the integer video period first. Avoid truncating a musical tail or stretching the soundtrack silently.

### Export a long film quickly

For a high-precision master, render to an `rgb10a2unorm` target, copy it to a small ring of readback buffers and stream the raw frames to FFmpeg over localhost. FFmpeg reads this layout as `x2bgr10le`. Rows must be [aligned to 256 bytes](https://www.w3.org/TR/webgpu/#gputexelcopybufferlayout), so pick a width divisible by 64 and crop to the delivery size. Encode to an intermediate such as ProRes and compress the delivery file from it.

- Time drawing, readback, transfer and encoding separately on a few frames before starting. In one export at 2624 × 1208, posting a frame took about 290 ms from a browser started by Playwright and about 12 ms from the same Chrome started directly. The whole export rose from 3 to 58 frames per second.
- Render in order and split the output into pieces that start on cuts, where temporal history resets anyway. A failed piece can then be rendered again on its own. Check that the pieces add up to the expected frame count.
- Use the full internal resolution and the exact pixel dimensions of the target screen. Reduce film grain if bitrate matters.

Then [encode for the way the film will be watched](finishing.md#encode-for-sharing).
