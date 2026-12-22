# Opus 56

A concert grand, modelled from the marble hall it stands in down to the last screw, rendered in real time with three.js. It opens with a 78-second film in the manner of a title sequence, then hands you the instrument.

```
npm install
npm run dev        # http://localhost:5656
npm run build      # static site in dist/
npm run preview    # serves dist/ on http://localhost:5657
```

Needs WebGL 2 and a reasonably modern GPU. The renderer steps down through four quality tiers if it cannot hold about 38 frames a second; force one with `?q=ultra`, `high`, `medium` or `low`.

## What you can do

| Mode | |
|---|---|
| **Film** | Eight shots cut to an original score. Every frame is live geometry. Esc skips. |
| **Look around** | Drag, scroll or pinch. Click a part to see it up close. The keys on the piano work. |
| **Take apart** | Drag along the keyboard strip to pull 6,242 parts into layers. Click any part or label. |
| **One note** | One key and everything it moves, at real speed, 20× or 200× slower, or by hand with the slider. |
| **Play** | Mouse, touch, computer keys (A to L and the row above), or a MIDI keyboard. Four self-playing pieces. |

Keys: `1`–`5` switch mode, `Shift` is the sustain pedal, `Space` strikes the note in *One note*, `Esc` steps back. Light (day, evening, dark), finish (ebony, ivory, walnut, unfinished), lid and sound are at the top right.

## How it is built

`docs/DESIGN.md` explains the scale design, the action, the renderer and the film. Source layout:

```
src/core     renderer: materials, shared GLSL, frame pipeline, lighting moods
src/piano    parts, action mechanism, explode choreography, strings
src/hall     rotunda, floor, dust
src/audio    sampler, hall reverb, film score, player
src/film     director, robot arm
src/ui       interface, camera rig, part descriptions
tools        everything that generates public/assets (Python + headless Blender)
```

The generated assets live in `public/assets`, so the tools are only needed to change the model. They write intermediates to `.cache/`:

```
python tools/fetch.py                                # scans, HDRIs, furniture, sculpture (public domain and CC0)
python tools/export_layout.py                        # string scale and key layout
python tools/plate/plate_sdf.py                      # cast-iron plate as a signed distance field
blender -b --factory-startup -P tools/blender/piano.py
blender -b --factory-startup -P tools/blender/uv_atlas.py
blender -b --factory-startup -P tools/blender/tiles.py
python tools/textures/painter.py                     # Substance 3D Painter 12, started with --enable-remote-scripting
blender -b --factory-startup -P tools/blender/plate_pass.py && python tools/textures/plate_mask.py
blender -b --factory-startup -P tools/blender/occlusion.py
# the hall: run ornament, statues, drapes, hall and dressing (tools/blender/*.py) the same way, then
blender -b .cache/geo/hall.blend -P tools/blender/hall_light.py -- bake golden 256     # samples; once more with evening
blender -b .cache/geo/hall.blend -P tools/blender/hall_export.py
python tools/textures/pack.py && python tools/prep_hall.py && python tools/midi.py      # MIDI files from Mutopia go in .cache/midi
node tools/build-assets.mjs                          # quantise + meshopt into two packs
python tools/check_coplanar.py                       # proves that no two parts share a surface (z-fighting)
```

## Credits

- Piano samples: [Salamander Grand Piano](https://sfzinstruments.github.io/pianos/salamander) by Alexander Holm, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Thirty notes, re-encoded.
- Scores: Satie *Gymnopédie No. 1*, Bach *Prelude in C* (WTC I), Debussy *Clair de lune*, public-domain engravings from the [Mutopia Project](https://www.mutopiaproject.org/) by Evin Robertson, Tobias Erbsland and Keith OHara.
- Film music, *Prelude for Opus 56*: written for this piece (`src/audio/score.ts`).
- Sculpture: plaster casts from the Royal Cast Collection, scanned by [SMK, the National Gallery of Denmark](https://open.smk.dk), public domain.
- Stone, wood and cloth scans: [ambientCG](https://ambientcg.com). HDRIs (*gothic_manor_01*, *sunset_fairway*, *studio_small_09*), chandelier and furniture: [Poly Haven](https://polyhaven.com). All CC0.
- Wear, dust and fingerprint maps: made in Substance 3D Painter.
- Typefaces: Italiana and Jost in the interface, Cinzel and Bodoni Moda on the instrument, all SIL Open Font License. Licence texts sit next to the font files.

The maker "Opus 56" is fictional. The film is a homage to the *Westworld* title sequence; it uses none of its footage, models or music.
