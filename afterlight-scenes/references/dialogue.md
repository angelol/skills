# Voice generation, sound design and lip sync

Use this for a spoken shot, a new character voice, Foley, retiming or transferring a performance to a different face. For natural speech, approve the sound first. Then inspect lip contact on the final face at picture speed. Keep the original recording and its timing data together.

[Run a shot](#run-a-short-shot) · [Voice profiles](#cast-a-reusable-voice) · [Sound](#spot-and-mix-sound) · [Mouth poses](#fit-speech-to-the-face) · [Blender](#blender) · [WebGPU](#browser--webgpu) · [Delivery](#deliver-and-check) · [Setup](#set-up-on-another-machine)

## Run a short shot

The [two-speaker example](../assets/dialogue.json) works without a rig. Copy it into a shot folder, change the cast and write the lines. Paths in the scene are relative to that JSON file. Pick a new output folder per cut.

```sh
# The folder that holds SKILL.md
skill="/path/to/afterlight-scenes"
models="${AFTERLIGHT_KOKORO:-${XDG_CACHE_HOME:-$HOME/.cache}/afterlight-scenes/kokoro-v1}"
py="$models/venv/bin/python"
tool="$skill/scripts/dialogue.py"
"$py" "$tool" --list-voices
cp "$skill/assets/dialogue.json" scene.json
"$py" "$tool" scene.json --out cut01
```

Open `cut01/review.html` in a browser beside its WAVs. Switch between the mix, speakers, ambience and Foley. Select a line and loop it. Expand **View mouth controls** to see the current baked values. Step by frame, select a mouth pose, change its strength or time, then apply and save the edited cues. Rebuild the animation against the same raw takes.

```sh
"$py" "$tool" scene.json --takes cut01 --cues edited-cues.json --out cut02
```

Use the downloaded file’s actual path. `--takes` checks the actor, voice settings, text, WAV and phone hashes. It reuses matching IDs and generates missing takes. Give a changed performance a fresh ID and remove the retired ID from edited cues. For a timing or mix revision, keep the ID and change the frame, gain, pan, room or effects. Without `--cues`, mouth poses are estimated again. Keep the edited cue file under version control with the shot.

## Cast a reusable voice

Listen to the same short line in several voices at matched loudness. Include a question, a soft word, and one phrase with M, B, P, F and V. Test the chosen voice on a second line with different pacing. Preserve its locale, blend, speed and tone in a standalone JSON file. A [British English storyteller](../assets/storyteller.json) demonstrates the blend used for a projected line. On a quieter discovery, try speed 0.81 and a gain change of −0.92 dB. Rehearse each delivery in context.

A cast entry can be an inline profile, a path, or a profile with shot-specific overrides. Copy the profile and optional [mouth map](../assets/mouth-poses.json) into the project. A map inside a profile resolves relative to the profile. An override resolves relative to the scene.

```json
{
  "fps": "24000/1001",
  "frames": 120,
  "cast": {
    "guide": { "profile": "voices/guide.json", "pan": -0.12 }
  },
  "lines": [
    { "id": "arrival", "actor": "guide", "frame": 21,
      "text": "Mind the velvet rope.", "speed": 0.94 }
  ],
  "sounds": [
    { "id": "hall", "kind": "air", "frame": 1, "peak_db": -38 },
    { "id": "step", "kind": "wood", "frame": 14, "peak_db": -26, "pan": -0.2 }
  ]
}
```

- Use positive `voices` weights, for example `{"bf_emma": 0.72, "bf_isabella": 0.28}`. The tool mixes normalized style vectors before local synthesis. Pick compatible presets and set `lang` explicitly, such as `en-gb` or `en-us`. Audition pronunciation. [Kokoro’s voice list](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md) gives the available families. Check the installed bank with `--list-voices`.
- `speed` runs from 0.5 to 2. `sentence_pause` and `clause_pause` use seconds. Override these or `voice_seed` per line. Split long speeches into beats to control pauses and intention. Use the raw WAV for exact continuity across hosts or software changes.
- For recorded speech, give the line `wav` and `phones` alongside its text. Use the actual final take and an ordered JSON array such as `[{"phone":"m","start":0.08,"end":0.17},{"phone":"æ","start":0.17,"end":0.32}]` in **local seconds**. A recorded-only actor can use an empty profile. Supply timestamps from a checked alignment or annotate by ear. Re-align after trimming or stretching the take.
- Set `fps` to an integer or a quoted ratio. Frame 1 is sample 0. Each event starts at `round((frame - 1) * 48000 / fps)`. Keep frame counts integral. Overlapping speakers work. A single actor’s takes must fit without overlap. Leave room for a preparatory mouth pose, the last consonant and the room tail. Use distinct short IDs with letters, digits, underscores or hyphens.

## Spot and mix sound

Build the effect around what moved, what it touched and the size of the room. Listen to the event alone and then against the quietest syllable. A lamp can have a cloth slide, a low wood impact at contact and a quieter high glass ring a frame later. Place the impact from the picture. Leave enough quiet for the listener to notice it.

| Layer | Available controls |
| --- | --- |
| Dialogue | `warmth_db`, `presence_db` and `dry` on a profile. Dry bypasses voice EQ, compression and saturation. Set the room’s `wet` to zero for no reflections. Stereo voice recordings fold to mono before placement. |
| Ambience | `air` and `rain` fill the remaining shot unless given `seconds`. Use a stable scene `seed` and event IDs for repeatable textures. |
| Foley | `cloth`, `paper`, `breath`, `wood`, `metal`, `glass`, `bell`. Set `seconds` to shape duration. For resonant props, `pitch` is a frequency multiplier from 0.2 to 3. |
| Recorded effects | `{"id":"click","frame":42,"kind":"file","wav":"audio/click.wav","peak_db":-24}`. Use a clean mono or stereo recording. Trim its leading silence first. |
| Placement | Set `pan` from −1 to 1. Voice `gain_db` adds across actor and line. Each sound needs a pre-room `peak_db`. Set `bus` to `foley` or `ambience` to override routing. |
| Space | `"room":{"wet":0.28,"decay":0.55}` adds early reflections and a stereo tail to dialogue and Foley. Decay is in seconds. Keep ambience outside the room return. |

A sound-only scene needs just `fps`, `frames` and `sounds`. The mixer writes aligned 48 kHz, 24-bit stereo WAVs. Sum `dialogue.wav`, `foley.wav` and `ambience.wav` once to reconstruct `mix.wav`. With multiple actors, `voice-*.wav` are alternatives to the dialogue stem. `ceiling_db` defaults to −2 dBFS. One common attenuation protects sample peaks. Listen for distortion and check true peak and loudness against the delivery spec separately.

## Fit speech to the face

1. Inspect the dry take in `takes/` and the adjacent phone timings. The English IPA mapping proposes a first pass. Duration predictions include stress, length marks and punctuation. Preserve their time. The tool estimates an onset correction from generated audio and records it in `report.json`. For other inventories, set a profile’s `phone_map`, for example `{"M":"M","AA1":"AA","sil":"REST"}`. A null value skips the gesture. Review unmapped phones and hard-to-hear releases.
2. Use `cues.json` for direction. Each key is `[seconds_from_take_start, pose, strength]` with strength from 0 to 1. Negative lead-ins and trailing gestures up to 0.6 seconds are allowed within the shot. Put M, B and P on visible frames with a full seal. Hold through the pressure, then release into the next vowel. Check lower lip to upper incisors on F/V, tongue to teeth for TH, and tongue to palate on T/D/L/N. Inspect long vowels and quiet endings. Add a REST key where needed. Watch fast consonants in motion.
3. Without `poses`, the output uses 25 generic viseme channels plus a zero rest state. A character can instead point `poses` at a JSON map with `clear` listing the actual speech controls and `presets` giving sparse weights for each used label. Include `"REST":{}`. For example, a rig with a single seal control could use `"B":{"MouthClose":1}`. Retarget the [four-control](../assets/simple-mouth.json) or [16-control](../assets/mouth-poses.json) map and verify each peak under neutral lighting. Keep gaze, brows and independent acting outside the clear list. Account for jaw rotation already built into the shapes before adding any extra jaw opening.
4. `mouth.json` stores absolute seconds and values in the order of each actor’s `channels` array. Linear segments include exact cue times and quarter-frame samples during transitions. Rounding can lead the jaw. Rebuild from the same cues after changing the face map. Review the **evaluated geometry**, especially lip gaps, teeth, the tongue, chin and silhouette. Repeat while smiling and turning. See [character performance](character-performance.md) for contact tests and mixing expressions.

If an acting control opens a gap, measure it on the posed mesh and mute one suspect at a time. For a verified conflict, add a top-level `"mask_on_seal":["Sneer.R","Sneer.L"]` to the pose map. Only name controls present on this face. Keep these outside `clear`. Their acting curves fade out on nonzero B/M/P gestures and return between closures. Blender samples the original expression on the shot’s quarter frames, preserving the original action in the source file. The browser does this at playback. Preserve authored subframes. Avoid keys within 0.012 frames of one another because Blender can merge them.

### Blender

Use a matching frame rate and a separate shot copy. In Blender 5.2, bind the actor to float custom properties on an object with `--rig` or to undriven relative shape keys with `--mesh`. The controls must match the face map. Repeat bindings for further actors. Specify Blender’s executable path if needed.

```sh
blender -b --factory-startup --disable-autoexec actor.blend --python-exit-code 1 \
  -P "$skill/scripts/speech_blender.py" -- cut02/mouth.json \
  --rig guide=Rig --mix cut02/mix.wav --out speaking.blend
```

This copies the active action, replaces only mapped channels and sets the scene to frames 1 through the shot end. Use a single active action layer and isolate NLA first. For driven faces animate the driver source. The optional mix strip starts on frame 1 and references the WAV. Keep that file with the scene or pack it for handoff. If other audio strips are active, omit `--mix` or explicitly add `--mute-existing` to silence them in the new copy. Reopen the file to check contacts, body curves, audio and playback speed.

### Browser / WebGPU

Copy [speech.mjs](../scripts/speech.mjs) into the web app. Serve the module, WAV and mouth data from the app. Bind each actor’s own Three.js subtree so identically named targets on other characters remain independent. The helper updates every matching mesh, including teeth and tongue. Missing targets are errors.

```js
import { bindSpeech } from "./speech.mjs";
const track = await (await fetch("./cut02/mouth.json")).json();
const speak = bindSpeech(guideRoot, track, "guide");
const audio = new Audio("./cut02/mix.wav");
playButton.onclick = () => audio.play();
function draw() {
  const t = audio.currentTime;
  speak(t, seconds => bodyMixer.setTime(seconds));
  renderer.render(scene, camera);
}
audio.addEventListener("seeked", draw);
renderer.setAnimationLoop(draw);
```

Use the audio clock during playback. The callback restores masked controls before sampling the body. For multiple characters on one mixer, call every sampler’s `restore()`, update the mixer once, then call each sampler with the time alone. For fixed capture, supply `(frame - 1) / fps` to both samplers. Test pause, backward seeks, replay, the gap between speakers and a return to rest. Check WebGPU performance separately from the curve test.

## Deliver and check

Play the actual export at normal speed. Compare the first, middle and last consonants and at least one sharp impact against picture. Use [check_mix.py](../scripts/check_mix.py) with FFmpeg and ffprobe for drift and offset in the decoded audio. This measures audio transport. It cannot verify lip contact.

```sh
ffmpeg -n -i picture.mp4 -i cut02/mix.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 256k final.mp4
"$py" "$skill/scripts/check_mix.py" cut02/mix.wav final.mp4 --windows 8
```

Retain the scene, profiles, external media and maps, `takes/`, `cues.json`, `mouth.json`, stems and `report.json`. The report records settings, model and take hashes, event offsets, sample peaks, RMS and review warnings. State which geometry, audio, browser and filmed checks actually ran.

## Set up on another machine

Use a Python 3.12 virtual environment with NumPy, SciPy and SoundFile. Local speech generation additionally needs [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) with timed synthesis, ONNX Runtime and the [v1.0 model files](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0). The example uses the full precision model with a duration output. Keep weights outside the skill. The builder never downloads them. Use the variables at the top of this guide and an empty model directory for initial setup.

```sh
mkdir -p "$models"
uv venv --python 3.12 "$models/venv"
uv pip install --python "$py" numpy==2.5.5 scipy==1.18.1 soundfile==0.14.0 \
  kokoro-onnx==0.6.1 onnxruntime==1.32.0
release="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
for file in kokoro-v1.0.onnx voices-v1.0.bin
do
  curl --fail --location "$release/$file" --output "$models/$file"
done
"$py" "$tool" --models "$models" --list-voices
```

Use `AFTERLIGHT_KOKORO` or `--models` for a different model folder. For recorded WAVs, previously saved takes and Foley-only work, the audio dependencies suffice. Use a fresh output folder for each rebuild.
