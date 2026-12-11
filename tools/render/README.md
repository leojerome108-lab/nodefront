# Render pipeline for the scroll shows

The 3D objects on the demo sites and the homepage are pre-rendered in Blender
(Cycles, CPU) and played as image frames on a canvas by `demos/assets/show.js`.

## Setup

```bash
python3.11 -m venv venv && venv/bin/pip install bpy==5.0.1 pillow numpy scipy scikit-image
```

## One object, start to finish

1. Test one frame: `venv/bin/python coffee_steam.py -- $PWD/test 400 16 60 216`
   (args: output folder, width, samples, frames as `all` or `1,2,3`, total frames).
2. Queue the full render: add the command as one line of `jobs.txt`, run `./queue.sh &`.
   Each line runs once and is logged in `queue.log`. A killed job is marked done;
   re-add it with only the missing frame numbers.
3. Encode for the web: `venv/bin/python seq.py final/NAME ../../demos/assets/seq/NAME 800 POSTER [#bg]`
   writes `d/NNN.webp` (desktop), `m/NNN.webp` (phone, 800 px), `poster.webp`
   and `bounds.json` (the object's box per frame, so text never covers it).
   `#bg` fades the edges of opaque renders into the page colour.
4. Doubling frames later: render the in-between frames into `final/NAME_mid`
   and merge with `merge2x.py`.

## Page side (`show.js`)

`<section class="show" data-show="../assets/seq/NAME/" data-count="N">` plus:

- `data-intro=".22"`: plays the first 22% of frames on arrival.
- `data-stops="0,.3,1" data-speed=".16"`: scroll picks the chapter, playback runs at a set speed.
- `data-loop="10" data-blend="24"`: after the intro, loops the rest every 10 s;
  24 extra frames rendered past the end cross-fade over the wrap so steam never jumps.
- `data-intro-fps="24"`: plays the intro at a fixed frame rate instead of the eased 2.2 s.

Scenes: `logo_intro.py` (homepage zoom + turntable, played by `assets/intro3d.js`),
`espresso.py` (diner cup, crema painted per frame, uses `coffee.py` and `coffee_steam.py`),
`grill.py` (taqueria grill, uses `coffee_steam.py` for smoke), `car.py`, `shears.py`.
`bounds_espresso.py` writes object-only bounds when `seq.py`'s alpha bounds would include the table.

## Checks (`tools/qa`)

- `node errs.js URL...`: page errors and missing files at 1440 and 390 wide.
- `node sweep.js URL...`: sideways scroll, items past the screen edge, dead links and images at 1440 to 320 wide.
- `node entrance.js URL out.png 1440x900 900,1700`: screenshots at set times after load.
- `node timed.js URL out.png 1440x900 .5 0,1000,2000`: scroll to a point, then shots over time.
- `node shots.js URL prefix 1440x900 0,.5,1`: shots at scroll fractions; `elshot.js URL SELECTOR out.png WxH`: one element.
- `node reel2.js OUTDIR reelsegs2.json`: records the Instagram Reel frames from the pages.

Render times on 4 CPU cores: about 25 to 80 s a frame at 800 to 960 px, so a
200-frame show is 1.5 to 4 hours. Run long jobs overnight.
