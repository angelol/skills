# Shape atmosphere in depth

Use participating media when the air must reveal light direction, distance or moving occluders. For a stylized distant backdrop a depth gradient may suffice. Screen-space glow brightens contours regardless of the air between light and subject.

## Set a visibility target

Choose a near object that must retain contrast and a far landmark that should recede. Lock exposure, disable bloom and compare clear air with haze. In a homogeneous medium, direct transmittance is `T(d) = exp(−σₜ d)` where extinction σₜ is absorption plus scattering per unit distance. For half the direct light surviving 20 m, start near `ln(2) / 20 ≈ 0.035 m⁻¹`. At 40 m one quarter survives. Scattered light also enters the view, so the final pixel need not be a quarter as bright. Check scene units and how the shader maps its density control.

- Increase absorption to remove more light, or increase the scattering share at fixed extinction to return more light into other directions. For a sunlit exterior, let sky and sun influence haze color. Preserve a clear foreground layer when the subject depends on dark values.
- Start with isotropic scattering. In the Henyey–Greenstein convention positive asymmetry favors light continuing forward. Look back toward the source and then away to check the response. Verify the renderer’s direction convention before adjusting density.
- Confine dust, smoke or low mist to plausible regions. Feather boundaries. Bind density detail to a stable volume or advect it with the flow. Review a slow camera translation to catch noise fixed to the screen or a visible box edge.

## Form shafts and shadows

Set up a bright source, a real opening or blocker and a darker background. Check the beam from the side. Sample visibility **from the light to the scattering point** as well as attenuation toward the eye. Include off-camera blockers. Move one blocker to verify that the beam and its shadow respond together. If the room goes gray before the shaft appears, adjust spill, directionality or local density.

For a custom single-scattering march, stop at opaque scene depth in consistent distance units. Accumulate front to back. For a segment of length Δs with constant extinction, use `Tstep = exp(−σₜ Δs)`. Weight a constant source per unit length by `(1 − Tstep) / σₜ` (limit Δs at zero), multiply by transmittance to the segment, then update transmittance by Tstep. Add the attenuated background once. Halve step length and check that overall brightness converges. Test a thin blocker and a long diagonal view for leaks and truncation.

In Cycles check the active volume algorithm. In versions with null scattering, step rate and maximum steps apply to the biased marching mode. For a noisy volume compare samples and volume bounces at fixed exposure. For real-time froxel grids (volume cells aligned to the camera), test depth resolution and history rejection. Pan past a column and switch off a moving lamp. Trails after the light vanishes indicate stale history.

Sources include [PBRT on transmittance](https://www.pbr-book.org/4ed/Volume_Scattering/Transmittance) and [phase functions](https://pbr-book.org/4ed/Volume_Scattering/Phase_Functions), [Blender volume controls](https://docs.blender.org/manual/en/latest/render/cycles/render_settings/volumes.html) and [Epic on volumetric fog and reprojection](https://dev.epicgames.com/documentation/en-us/unreal-engine/volumetric-fog-in-unreal-engine).
