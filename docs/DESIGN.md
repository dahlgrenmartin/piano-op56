# Design notes

## Intent

A product film for a piano that turns out to be a real, working object. Four rules:

1. **Nothing is faked at the scale you can see it.** If the camera can reach a screw, the screw has a thread. If two parts belong together, they touch.
2. **The film and the interactive piece are the same scene.** The film is a camera and a clock; leaving it never swaps anything.
3. **The instrument is the subject.** The film looks at it the way a photographer would: one lens, one place to stand, one move. No story, no props.
4. **Colour is rationed.** Lacquer, ivory and stone carry the image, gold leaf warms it, crimson is the only accent, in the hall and in the interface.

## Instrument

Units are metres in piano space: x bass to treble, y from the key fronts to the tail, z up. `tools/scale.py` computes a string scale for all 88 notes (243 strings: length, gauge, copper winding, tension, strike point) and every other part is positioned from it.

- **Strings** are one shader-driven mesh: straight speaking length, three coils round the tuning pin, bridge pins, an eye loop on the hitch pin, and a helical copper winding in the bass. Vibration is a sum of modes excited at the strike point, at the true frequency when time is slowed.
- **Plate** is modelled as a signed distance field and polygonised, which gives a casting its soft fillets.
- **Action** is closed-form kinematics, not keyframes: key, capstan, wippen, jack, repetition lever, hammer, let-off, backcheck, damper. The captions in *One note* are read off that state.
- **Lid** hangs on butt hinges whose leaves are let into rim and lid and share one pin. It opens to 38 degrees. The front lid folds back over the main lid first, upwards, on a piano hinge along its edge. The prop turns on one tilted pin inside the rim; as the lid sinks its nose slides along the underside until the prop lies level. The music desk folds down just ahead of the lid. All axes are measured in `tools/blender/piano.py`, written to the `rig` of `piano.json`, and only read by the app.
- **Bench** (`tools/blender/bench.py`): buttoned leather laid out flat, pleated along the lines between the buttons and wrapped over its board; a lacquered frame, fluted legs in brass shoes, a threaded spindle that raises it.
- **Taking apart**: every group has a direction and a time window (`EX` in `src/piano/Piano.ts`); screws and pins turn as they travel.

### Surfaces

Wear is layered in Substance 3D Painter over baked maps: scratches and polishing swirls, fingerprints where hands go, dust where cloths do not reach, rubbed edges, grime in corners, tooling marks on metal. Wood, stone and cloth start from scans. A micro-detail array adds what only a macro lens sees.

A change of finish is a front that travels from the bench to the tail (`src/core/finish.ts`): the old finish before it, the new one behind it, so nothing swaps at either end. Up to three fronts can follow one another.

## Hall

A domed rotunda, 19.5 m across and some 18 m to the oculus, in the spirit of Unity's *Enemies*: paired fluted columns with gilt capitals, tall windows with linen curtains, an entablature that breaks forward over the piers, sculpture, gilt furniture, a crimson carpet and a chandelier. The floor pattern is analytic so that lacquer can trace it.

**The vault** is ivory plaster, and gold is kept to hairlines. Eight bays carry stepped coffers with rosettes, paired ribs on scrolled consoles, a fluted band, great arches with small windows of their own, and a wreath of tongues round the oculus, whose iron lattice holds the chandelier's chain. Coffers, ribs, flutes, mouldings and consoles are geometry. The garlands between the arches and the friezes are one carved height field (`tools/ornament.py`): bent ribs, lobes, leaflets with raised rims, tips rolled over towards the room.

**Light** is path traced and stored in the vertices, once for every bay, in three parts: the afternoon without its direct sun, the evening with its lamps, and lamps hidden on the great cornice that wash the vault from below. The third is baked in white by itself, so `tools/prep_hall.py` can tint it and mix it into the other two without another bake; by day it leans towards the side that faces the sun. Vertices buried inside ornament take the light of their neighbours instead of spreading black.

At run time the bake says how much light arrives and the captured room says from where, which is what lets carved detail react to it. The sun is live: one still shadow map of the hall, one moving map of the instrument.

**Image based light.** Real HDRIs stand behind the windows and light the bakes. The hall is then photographed from where the piano stands, by day and by evening, and prefiltered, so lacquer mirrors the windows and columns that surround it. A small probe above the strings does the same for the inside of the case. The dark stage uses a studio HDRI.

## Frame

Shadow map with penumbra, planar mirrors for the floor and for whichever side of the lid the camera sees (it follows the lid when that is taken off), a multi-target HDR pass, ambient occlusion, short-range reflections, ray-marched sunbeams and lamp glow (the evening beam fades out below the cornice, where its source would give it away), temporal anti-aliasing, depth of field, dust with its own circles of confusion, bloom, a light meter that drives the iris, and a filmic output curve.

**Anti-aliasing** gathers samples over many frames. Each frame looks at the scene through a camera nudged by part of a pixel, and that nudge is taken out again when the last picture is looked up; otherwise a still view would wander by half a pixel. A thin wire that one frame misses is vouched for by the frame before, but only while it cannot have slid past this pixel, or every string would drag a ghost behind it. The lid, the front lid and the prop are followed as rigid pieces of their own, so they stay as clean while they move as when they rest.

Whatever is sampled a little per frame needs a sequence that spreads evenly over any run of frames. The polished floor draws its blurred reflection from an R2 sequence, shifted per pixel; the usual interleaved noise nearly repeats every five frames there and left a fine comb.

**Depth of field** uses a real lens: focal length on a 24 mm tall gate, aperture and focus distance give the blur. Large discs are gathered at half size in two layers: the foreground with the share of the aperture it covers, and the background alone, which is also filled in behind the foreground. Kept in one layer, a bright string would shine out of the wood beside it. Small discs are gathered at full size, where the anti-aliased mix on a sharp outline is kept, so a black lid against a bright window stays smooth.

Sharpening works on the tone-mapped picture, where it cannot ring around lamps and windows.

Before the curtain rises everything is drawn once in every light, because drivers do their last work on first use and that would show as a hitch in the film.

## Film

Nineteen shots over twenty-four bars of 3.25 s, D minor to D major at bar 17. `src/film/Director.ts` holds the shots, `src/audio/score.ts` the music; both read one clock, and each key is set moving early enough that hammer and sound coincide. The picture is 2.39:1, and captions stand in the lower bar, clear of the instrument.

**Loudness.** A piano alone would sit far below the film, where strings carry it, so every score brings its own level and all four pieces come out about equally loud (-20 to -23 LUFS). The level belongs to the note, not to the master: what already rings does not swell when a piece ends. Many keys at once add up to 9 dB more than full scale. A look-ahead limiter (`src/audio/limiter.worklet.js`) sees each peak 6 ms before it arrives and turns the level down along a smooth curve, to -1.1 dBFS at most. A compressor cannot do this: it reacts after the strike, and the strike is the peak. `tools/check_audio.html` renders the hardest cases offline and measures them.

| Seconds | Lens | Shot |
|---|---|---|
| 0–5 | 85 mm | Black stage: a strip light walks along the bent side |
| 5–9 | 100 mm | Tilt from the caster up the leg |
| 9–13 | 100 mm | Focus pull from the inlaid name to the keys |
| 13–16 | 78 mm | Straight down on the keyboard, rolling level |
| 16–21 | 35 mm | The hall wakes round the piano; the front lid folds back |
| 21–26 | 50 mm | Crane up as the lid rises on its prop |
| 26–31 | 85 mm | Tracking past the keys as they play |
| 31–36 | 28 mm | Crane along the open case: the iron |
| 36–39 | 85 mm | Focus pull from agraffes to tuning pins |
| 39–42 | 70 mm | Hammers seen through the strings |
| 42–52 | 85 to 135 mm | Six details, half a bar each: pedals, the prop's nose in its cup, a hinge, the leather of the bench, its knob, a caster |
| 52–58 | 21 mm | Tilt from the vault down to the piano |
| 58–65 | 37 mm | Walk round it while ivory and then walnut travel over it |
| 65–78 | 35 mm, f/2 | Afternoon turns to evening; the piano makes room for its name |

Leaving the last shot leaves you in its evening light.

## Interface

The one decorative idea is the 88-key strip along the bottom edge. It is the take-apart slider, the note picker, a playable keyboard and a display of what is sounding. Everything else is plain text on the picture: Italiana for names (it matches the inlay on the fallboard), Jost for controls, crimson only for the active state.

Below 760 px the presets widen the lens before stepping back, and labels thin out. Reduced-motion settings stop the title-screen movement and shorten camera moves.

### Start page

The start page stands whole in `index.html`, so it shows before any script has arrived. A golden line crosses it with the progress: it turns a wireframe of the hall into the finished picture and lights the 88 keys below. Three steps say in plain words what is happening, with real numbers. The two pictures in `public/assets/load` are stills of the scene itself.

- **Nothing waits its turn without need.** Everything is fetched at once. The studio light comes first, because the materials can be prepared with it while the rest is on its way.
- **No long standstill.** Browsers on Windows finish a program only when it is first drawn, about half a second each. Related materials therefore share a program and bring their numbers as uniforms, and each program makes its first, invisible drawing by itself (`Pipeline.firstDraws`).
- **A broken connection is not the end.** Downloads go on from where they stopped. The page says when it is waiting for the network, and offers another try when it gives up.

## Proofs

The build fails quietly in ways the eye catches late, so three tools look first:

- `tools/check_coplanar.py`: no two parts share a surface (z-fighting).
- `tools/blender/contact.py`: every part is fastened to a neighbour and through its neighbours to the rim, in the assembled piano or in any pose exported from the app.
- `tools/check_uv.py`: no texture is stretched much more one way than the other.

## Known limits

- Self-playing pieces use one velocity layer of samples, shaped by filter and gain.
- Safari and Firefox have not been tested, nor has any GPU below desktop class.
