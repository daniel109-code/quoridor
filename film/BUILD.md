# The race to solve Quoridor

This is the editable production for the 9 minute 58 second English film. The rendered MP4 is delivered separately. The source includes the vector scenes, recorded voice clips, subtitle timing, chapter data, original procedural score and effects, and three small data files from the research. The PDF report, the interactive chapter guide, closed captions, thumbnail and suggested YouTube description sit alongside this folder.

## Recreate the cut

The recording is included. Rendering uses the supplied WAVs and does not require a speech model, a connection to a service, or new research runs. The reference build used Debian Linux, Python 3.12 and FFmpeg 7.1 with libx264, AAC and ffprobe. The renderer uses the DejaVu Sans font at the standard Linux path for math symbols. For Linux with Python, FFmpeg and that font installed, run these commands from the film folder.

```sh
python3 -m pip install -r requirements.txt
mkdir -p preview final
python3 cover.py
python3 companion.py
python3 captions.py
python3 mix.py
python3 render.py render 0:50
python3 assemble.py decode
```

The last command checks the 50 scenes, writes Quoridor.mp4 one level up, compares the embedded captions against the SRT file, checks frame timing, and decodes the final audio and video. With the provided inputs there are 17,940 frames in the 30 fps edit. To build the optional 720p copy as well, run `python3 mobile.py` after assembly. To compare the final audio alignment to the master and save a sheet of stills, run `python3 review.py`. The rendering and assembly scripts overwrite their respective output files.

## Edit one part

The source of the opening question lives in design/opening.py. For example, edit the scene titled puzzle and run the following from the film folder to build a single preview. The time in the preview command is local to that shot before pacing adjustments.

```sh
python3 render.py one puzzle 7.9 1280
```

preview/one.png holds the result. A specific shot can be rendered with `python3 render.py render puzzle`. To render several, separate the scene keys with commas. The assembly step requires all 50.

The design folder contains the board geometry and typography, opening, table analysis, shared proofs, races, strategy trials, final examples and four extra explanatory sequences. story.txt is the narration. voices holds the 138 clips and the scene-to-clip mapping. align.json provides timing estimates, and timeline.py assigns the spoken words to drawing cues. edit.py controls the final pacing. The master edit length is fixed. If changing the narration or duration, update the matching words, cue splits, alignments, pace settings and final assertions as well.

## Production and attributions

The work is based on the report and the sources credited in the viewing guide. Three data excerpts are included for the original table, the 42-turn demonstration and the checked opening coverage. Green is P1 and Orange is P2. The standard opening remains unresolved in this project.

The English narration was made locally with Kokoro-82M v1.0, using the af_heart and af_bella voice profiles mixed 64 to 36. The optional generator scripts are included as a record. The original model and its tokenizer, voice weights, ONNX Runtime and espeakng-loader are not bundled. Regeneration is unnecessary for the included edit. The model is available at https://huggingface.co/onnx-community/Kokoro-82M-ONNX and https://huggingface.co/hexgrad/Kokoro-82M.

The original score and effects are synthesized in mix.py. Type uses Space Grotesk, Manrope, Fraunces and DM Mono. Their SIL Open Font Licenses are included under assets. The render uses local Skia drawing routines and FFmpeg.
