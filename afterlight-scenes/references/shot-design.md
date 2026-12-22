# Direct the shot

## Develop a visual direction for new work

For an open brief, decide what the viewer should **discover or feel by the end**. Describe the change in observable terms. Choose an initial image that leaves room for it. For a reveal, identify what conceals the information, what releases it and what lets it register. For a continuous loop, find a change that remains rewarding on repetition. For an explorable space, plan a landmark, an approach and how the view opens up.

Use supplied references first. If the visual target is underspecified and research will help, find strong references for specific questions. Real construction and motion inform scale and contact. Cinematography informs staging, rhythm and light. Illustration can guide shape and palette. Extract principles and design an original solution. Avoid averaging unrelated styles or inheriting incidental choices from other projects.

For a build where the look is open and consequential, render inexpensive alternatives **before** detailed modeling. Vary decisions that change the image, such as viewpoint, foreground occlusion, subject movement, apparent source size or the distribution of light and dark. Compare at the same story beat and intended crop. Choose the version with the strongest intended read and enough room for the next action. Keep this exploration internal unless the user wants options.

Carry the chosen direction through the sequence with a few consistent rules for shapes, materials, camera behavior and light. Give a change in those rules a reason. For example, a restrained camera can give way to an accelerating track as a space opens up. Block the edit at playback speed with simplified geometry. If two shots communicate the same thing, give the second a new point of view or simplify the edit within the brief.

See Disney Animation’s [visual development](https://www.disneyanimation.com/process/visual-development/) and [layout](https://www.disneyanimation.com/process/layout/), and Pixar’s [collaboration between camera and lighting](https://renderman.pixar.com/stories/incredible-cinematography) and [shot lighting breakdown](https://renderman.pixar.com/only-a-dream).

## Translate references into decisions

For a sequence, line up small reference frames or color keys at the important beats. Match the delivery crop and viewing transform before judging differences. A finished reference guides appearance. It cannot uniquely recover physical lights, camera settings or scene-linear colors.

- **Shape and attention.** Mark horizon, vanishing directions, subject bounds as fractions of frame, negative space, leading lines and the first place the eye lands. Compare thumbnails in grayscale and color. If the background wins, first change overlap, value separation or local contrast. Preserve space for any titles and verify each requested crop.
- **Light and palette.** Read direction from contact and cast shadows, apparent source size from penumbra and reflection shape, fill from the shadow side. Pick a dominant color family, a supporting range and where a contrasting accent earns attention. Use the same neutral or recurring object across cuts to distinguish intentional palette shifts from drift.
- **Movement.** Mark when a contour clears, a reflection crosses, focus arrives and the viewer has time to recognize the subject. Match these events before polishing curves. At cuts, check the viewer’s last and next point of attention, motion direction and continuity of motivated light.

Block with simple values, then render a material test under the shot lights. Use a diffuse neutral surface to judge form and a glossy stand-in to reveal what the camera sees reflected. A clay render alone can mislead on a nearly black metal product.

## Choose perspective, then frame

For a rectilinear camera, move the viewpoint until foreground-to-background size relationships and parallax match. Choose focal length for the crop from there. A dolly changes perspective. A zoom from a fixed viewpoint changes coverage. To compare a close wide view with a distant long view, hold subject size constant by changing distance as well.

For a centered camera, field of view along one axis is `2 × atan(active gate dimension / (2 × focal length))`. Use matching units, sensor fit, pixel aspect and the **same axis**. For example, 50 mm across a 36 mm horizontal gate gives about 39.6° horizontally, or 22.9° vertically at 16:9 square pixels. Passing the horizontal angle to a vertical-FOV camera changes the shot. Check overscan, stabilization and final crop. For level architectural verticals, try lens shift before pitching the camera.

## Move the camera and pull focus

- Choose a reference point on the subject. Plot its screen position and apparent size at even times. Smooth the camera path and its aim separately. An aim constraint can whip past a close target even on a smooth path. Keep a stable up direction and inspect banking and flips.
- For a move with weight, ramp acceleration into travel, carry velocity through intermediate keys and allow the rig to settle after deceleration. Use distance along the path for even travel. Adjust spacing by the projected result. For handheld work, motivate delayed corrections with the action and limit high-frequency rotation.
- Set focus on a meaningful surface such as the front engraving. The object origin may be well behind it. Parent a focus marker to that surface or key focus distance along the optical axis. For a rack, set near and far marks and time the transfer to a change of attention. Check a middle frame for an unintended interval where neither subject reads. Avoid automatic tracking that chases occluders.
- **Use depth of field sparingly.** Start with everything readable and add blur only where a shot needs it. Keep the whole subject sharp and the setting recognizable. Compare each blurred shot with a sharp version at delivery size, and use the least blur that separates the subject.
- Judge aperture at delivery size with the actual gate, distance and scene scale. Increase the f-number for more depth when a face, label or critical motion falls out of focus. Verify exposure separately in renderers that decouple aperture and brightness. Keep deliberate focus breathing consistent with the camera model.

## Shape light for the material

Choose a plausible source, then control where it reaches. Use broad sources for smooth gradients, flags to cut spill and dark cards to carve edges into reflections. For metal, move a strip source while watching the reflected contour through the **whole** move. If a rim disappears, check the reflected environment before increasing intensity.

For repeatable contrast, measure key and fill separately on the same diffuse patch with identical orientation, exposure and linear processing. A one-stop difference means 2:1 in isolated contributions. If fill reaches both sides equally and only one side receives the key, the lit side to fill-only side is then 3:1. Record the convention. Bounce, material and viewing transforms change the final image contrast. Choose by the reference, without imposing a universal ratio.

## Place a reflection for a close-up

Choose the point P where a highlight should arrive at the reveal. At that time, compute the unit surface normal N and unit direction V from P to the camera in world space. A small mirror would show a source along [the reflected ray](https://www.pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission) `L = 2 dot(N,V) N − V`. Start the source at `P + d L` facing P. Check blockers. With the center on that ray, a flat mark may wash out. Move the source edge or a dark flag across the ray to show a change of slope. Vary angular size and roughness separately. A [lit diffusion panel](https://broncolor.swiss/news/attention-its-sharp) or graded emitter can paint a smooth gradient across polished metal.

In [macro work](https://theasc.com/post/the-film-book/ultra-high-speed-cinematography-with-didier-daubeach-part-1-of-2/), verify near clipping and depth of field at both ends of the move. Render one sharp control with aperture blur and motion blur disabled. If the identifying detail is already lost there, fix its projected size, orientation or local contrast. Restore the two effects separately. Hold the clearest view long enough to recognize the detail at speed.

Further reading includes [Disney Animation on color keys and lighting](https://www.disneyanimation.com/process/lighting/), [ARRI’s Lighting Handbook](https://www.arri.com/resource/blob/127830/409091c612f371b0c68b41d9dcb636db/arri-lighting-handbook-english-data.pdf), [Sekonic on lighting ratios](https://global.sekonic.com/classroom/lighting-ratios-for-small-flash-photography/), [Blender cameras](https://docs.blender.org/manual/en/latest/render/cameras.html), [PBRT on projective and thin-lens cameras](https://pbr-book.org/4ed/Cameras_and_Film/Projective_Camera_Models) and [lens perspective examples](https://www.cambridgeincolour.com/tutorials/camera-lenses.htm).
