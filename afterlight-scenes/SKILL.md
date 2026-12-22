---
name: afterlight-scenes
description: Design, render and refine cinematic 3D films, animated shots, seamless loops and navigable scenes. Use for new animation, product reveals, browser graphics and render debugging, including realistic 3D characters, matching a face to reference images, playable game characters, hair, face and body rigging, WebGPU and Blender Cycles. Also use for character voice generation, sound design and lip sync.
---

# Afterlight scenes

Apply [Afterlight’s rendering techniques](https://developers.openai.com/blog/building-afterlight-with-astra) to the brief. Preserve the requested style, tools, format and interactivity. For a build, implement, run or render, inspect and correct the result. For a plan only, compare concepts without building and give timed shots or a route. For a reported defect, reproduce it with [controlled tests](references/motion-tests.md) before editing.

## Choose the workflow

- **[Standalone animation](references/animation.md)** for time, playback or scroll-driven work, including first-person films. Keep navigation and game mechanics out of directed shots.
- **[Interactive walkthrough](references/walkthroughs.md)** for player-controlled scenes. Verify movement, visibility and any spatial audio on repeatable routes. For a playable character seen on screen, add the character guides below.
- When both directed animation and free movement are requested, share the scene between controllers.
- For cinematic 3D work, also use [shot design](references/shot-design.md) to translate references into framing, light, palette, lens and focus choices. For graphic motion, prioritize shape, overlap and timing.

## Test the hardest shot early

For new work, derive the visual target from the brief and relevant references. Reuse an existing look only when the brief calls for continuity. For open creative briefs, compare distinct visual directions before committing to a detailed build. Choose by how well the idea reads in motion and how closely the image meets the visual target.

Identify what the viewer should see first, what changes and what stays anchored. Set aspect ratio, timing, scale and display path from the delivery target. Block the opening, peak action and ending, then preview the transitions. Verify that the intended change reads without explanation. Fix silhouette, contact, camera motion and occlusion before detail. Build outside the crop where shadows, reflections or parallax reveal it.

Choose the renderer by the shot and deliverable. For a finished film where light transport, glass or lens effects dominate, favor offline path tracing when feasible. **Prefer WebGPU for new browser 3D work.** Verify the actual backend and quality on the target. For an existing production, preserve required behavior and assess migration separately. Browser scenes can also be sampled at exact times for export.

Read only the guides relevant to the shot.

- [Likeness](references/likeness.md) when a face must match reference images. Start here for such a character. It covers base models, camera and shape fitting, comparison sheets, skin plates and light matching.
- [Realistic characters](references/characters.md) for eyes, skin, cloth, facial and body animation, rigging, contact tests and matching WebGPU with Cycles.
- [Hair](references/hair.md) for grooming, real-time strands, cards and offline hair.
- [Character performance](references/character-performance.md) for speech, skin in motion, IK, motion transfer, and playback checks.
- [Voice, sound design and lip sync](references/dialogue.md) for reusable voice profiles, recorded or generated dialogue, Foley, editable mouth cues, and playback in Blender and WebGPU.
- [Geometry and materials](references/surfaces.md) for construction, edge highlights, layered finishes, transmission and reflections.
- **Use [tileable textures](references/tileable-textures.md) wherever a material repeats across a continuous surface.** Every repeating map must join seamlessly on each axis it wraps. Check the exported maps together in the shot for visible seams and distracting repetition. Keep unique markings and local wear separate.
- [Lighting](references/lighting.md) for bakes, moving lights and browser HDR. [Atmosphere](references/atmosphere.md) for haze, scattering, shafts and volumetric shadows.
- [Cycles](references/cycles.md) for offline sampling, light paths, denoising and frame sequences. [Browser rendering](references/browser.md) for real-time budgets, GPU timing, stalls, download size, temporal stability, deterministic capture and fast export.
- [Color and compositing](references/finishing.md) for working spaces, AgX or ACES, grading, lens effects, mastering and encoding for phones or streaming.

Before a long render, inspect consecutive frames of the hardest passage at delivery settings. Compare alternatives at matched times and fix the largest visible problem first. [Review the actual export or running scene](references/review.md) at speed and at native size, replay any failing interval after correction and disclose material limits on verification. Where likeness, realism or taste decides the result, [ask for an independent review](references/review.md#ask-for-an-independent-review) before calling it finished.

## Run the bundled scripts

Commands in the guides use `$skill` for the folder that contains this file. Agents install skills in different places and a second copy may exist, so use the path this file was loaded from. Set it in every new shell before running a command.

```sh
skill="/path/to/afterlight-scenes"
```
