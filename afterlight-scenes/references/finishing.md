# Color, compositing and delivery

## Define the path before lighting

Identify input encodings → working space → creative grade → display transform → file encoding. Record the actual OCIO configuration/version, display, view, look, exposure and any LUT domain so a frame reopened elsewhere matches. Use a neutral ramp, a saturated material and a bright reflection as witnesses. Keep the selected viewing transform active while lighting.

- **Scene data.** Decode color textures from their declared spaces. Treat normals, roughness, masks, depth and vectors as data. Keep lighting, optical accumulation and compositing in a common scene-linear space with float headroom. Use half-float OpenEXR for ordinary beauty intermediates and full float where precision or pass semantics require it. Confirm the stored space and layers by reimporting. EXR alone does not specify a particular set of primaries.
- **Blender.** Check [working space](https://docs.blender.org/manual/en/5.0/render/color_management/color_spaces.html) separately from [display and view](https://docs.blender.org/manual/en/5.0/render/color_management/displays_views.html). With no prescribed look, compare AgX’s highlight desaturation against the project’s preferred view on the same frame. Check saturated emitters, whites and brand colors. Use the configured transform chain, including any log allocation before a LUT. Changing the view to ACES does not convert the working data to ACEScg.
- **ACES.** For an ACES project use its specified version and input transforms. [ACEScg](https://docs.acescentral.com/encodings/acescg/) supports linear CGI work, [ACEScct](https://docs.acescentral.com/encodings/acescct/) supports log grading controls. Return to the expected input domain before the chosen [output transform](https://docs.acescentral.com/system-components/output-transforms/). Match gamut, white, peak luminance and [display encoding](https://docs.acescentral.com/system-components/output-transforms/parameters/). Keep AgX and a second rendering transform out of that path.
- **Three.js.** For a [linear-sRGB workflow](https://threejs.org/manual/pages/color-management.html), check the node-based [RenderPipeline output transform](https://threejs.org/docs/pages/RenderPipeline.html) before adding manual tone mapping. For WebGLRenderer with EffectComposer, use [OutputPass](https://threejs.org/docs/pages/OutputPass.html). Put effects requiring encoded input after conversion. For intercut CGI, consider [exporting a float render target](https://threejs.org/docs/pages/EXRExporter.html) before output mapping and sharing the offline transform. Similar [shader names](https://raw.githubusercontent.com/mrdoob/three.js/r180/src/renderers/shaders/ShaderChunk/tonemapping_pars_fragment.glsl.js) need not match an OCIO implementation. For browser HDR use the [display checks](lighting.md#present-hdr-in-a-browser).

## Composite and grade

Choose [passes](https://docs.blender.org/manual/en/5.2/render/layers/passes.html) for actual corrections. Keep Combined as a reference. If rebuilding the beauty, verify the ungraded sum against it before creative changes. Include color factors where passes omit them. Use Cryptomatte for selective adjustments and inspect moving masks at soft edges. Z is unreliable at mixed-depth boundaries. Mist can provide a softer distance mask. Verify Vector availability with render blur enabled.

Respect [associated alpha](https://openexr.com/en/latest/TechnicalIntroduction.html). For a nonlinear correction to straight color, [unpremultiply](https://openimageio.readthedocs.io/en/latest/oiiotool.html) where alpha is positive, correct RGB and reassociate. Preserve any additive emission at zero alpha separately. Test over dark, gray and bright backgrounds. A refractive object may need the actual backdrop to bend it correctly. For transparent delivery verify the recipient’s alpha convention and codec.

Balance exposure and neutrals first, then match black level, midtone contrast and saturation across cuts. Compare a waveform and RGB parade with the reference under the same display path. Watch individual channel clipping and hue changes through the highlight shoulder. If a hot reflection is flat, inspect the float source before modifying the grade. Compare the whole cut with the creative look toggled.

- Prefer in-camera depth of field and motion blur where occlusion matters. For [depth-based defocus](https://developer.nvidia.com/gpugems/gpugems/part-iv-image-processing/chapter-23-depth-field-survey-techniques), separate near and far layers and check foreground halos. Avoid a second blur on already integrated edges.
- For [bloom](https://docs.blender.org/manual/en/4.5/compositing/types/filter/glare.html), isolate bright energy before display mapping. Feather the threshold and judge radius at final resolution. Inspect edge clipping, pulsing and loss of legibility with the effect toggled.
- If requested by the look, apply [grain](https://www.arri.com/en/learn/image-science/arri-textures) after denoising and final resizing in the intended grading domain. Use repeatable frame-varying seeds. Inspect shadows, gradients and bitrate after encoding. Dither at precision reduction where needed.

## Example SDR handoff

For **already graded, flattened, full-range Rec.709 display RGB** frames targeting conventional BT.709-tagged limited-range SDR, this silent example converts matrix and range, dithers to 8-bit and labels the result. Use the actual input cadence, numbering and frame count. Requires FFmpeg with zscale and libx264, and even dimensions.

```sh
ffmpeg -n -framerate 24 -start_number 1 -i 'shot_%04d.png' -frames:v 24 \
  -vf 'format=gbrp16le,zscale=matrixin=gbr:rangein=full:matrix=709:range=limited:dither=error_diffusion,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709' \
  -c:v libx264 -crf 16 -color_primaries bt709 -color_trc bt709 \
  -colorspace bt709 -color_range tv -movflags +faststart+write_colr review.mp4
```

This assumes the target display rendering has already happened, for example through Blender’s Rec.1886 display with the chosen view for a corresponding master. Convert sRGB or scene-linear sources through the appropriate color pipeline first. [Metadata flags](https://ffmpeg.org/ffmpeg-filters.html#setparams) only describe samples. [zscale](https://ffmpeg.org/ffmpeg-filters.html#zscale) performs the specified conversion. Keep a higher precision master when needed. [Review](review.md) both decoded levels and tags against the actual delivery spec.
