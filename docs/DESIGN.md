# Design notes

## Intent

A product film for a piano that turns out to be a real, working object. Reference: the *Westworld* titles, i.e. near-monochrome macro photography, one hard softbox reflected in black lacquer, white machinery assembling something human. Three rules followed from that:

1. **Nothing is faked at the scale you can see it.** If the camera can reach a screw, the screw has a thread.
2. **The film and the interactive piece are the same scene.** The film is a camera and a clock; leaving it never swaps anything.
3. **Colour is rationed.** Black, white and steel carry the image. Felt crimson and gilded iron are the only accents, in the piano and in the interface.

## Instrument

Units are metres in piano space: x bass to treble, y from the key fronts to the tail, z up. `tools/scale.py` computes a string scale for all 88 notes (243 strings: length, gauge, copper winding, tension, strike point) and every other part is positioned from it.

- **Strings** are one shader-driven mesh: straight speaking length, three coils round the tuning pin, bridge pins, an eye loop on the hitch pin, and a helical copper winding in the bass. Vibration is a sum of modes excited at the strike point, at the true frequency when time is slowed.
- **Plate** is modelled as a signed distance field and polygonised, which gives a casting its soft fillets.
- **Action** is closed-form kinematics, not keyframes: key, capstan, wippen, jack, repetition lever, hammer, let-off, backcheck, damper. The captions in *One note* are read off that state.
- **Taking apart**: every group has a direction and a time window (`EX` in `src/piano/Piano.ts`); screws and pins turn as they travel.

## Hall

A domed rotunda 23 m across, with a ring of fluted columns, coffers, niches and an inlaid floor, modelled and light-baked in Blender for day, sun and night. The floor pattern is analytic so that lacquer can trace it.

## Frame

Shadow map with penumbra, planar mirrors for the floor and the underside of the lid, a multi-target HDR pass, ambient occlusion, short-range reflections, a ray-marched light shaft, temporal anti-aliasing, a spiral-gather depth of field with an oval aperture, dust with its own circles of confusion, bloom, and a filmic output curve. Surfaces read a parallax-corrected environment, a baked directional occlusion volume inside the case, and micro-detail maps (fingerprints, swirl marks, cast grain).

Depth of field keeps focused edges clean by dilating depth by one pixel at composite time and by leaving in-focus samples out of the blurred layer.

## Film

Twenty-four bars of 3.25 s, D minor to D major at bar 17. `src/film/Director.ts` holds the shots, `src/audio/score.ts` the music; both read one clock, and each key is set moving early enough that hammer and sound coincide.

| Bars | Shot |
|---|---|
| 1–2 | An arm lays a bass string |
| 3–4 | Tuning pins turn into their coils |
| 5–6 | Eighty-eight hammers, one wave |
| 7–8 | A bolt goes into the plate |
| 9–11 | The keyboard plays itself |
| 12–16 | The white instrument assembles, then takes its lacquer |
| 17–20 | The shaft opens and the hall appears |
| 21–24 | Title |

## Interface

The one decorative idea is the 88-key strip along the bottom edge. It is the take-apart slider, the note picker, a playable keyboard and a display of what is sounding. Everything else is plain text on the picture: Italiana for names (it matches the inlay on the fallboard), Jost for controls, crimson only for the active state.

Below 760 px the presets widen the lens before stepping back, and labels thin out. Reduced-motion settings stop the title-screen movement and shorten camera moves.

## Known limits

- Self-playing pieces use one velocity layer of samples, shaped by filter and gain.
- Safari and Firefox have not been tested, nor has any GPU below desktop class.
