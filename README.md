# Rain Starts the Second the Laundry Goes Out

[![make.fun bounty](https://make.fun/badge/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11/imusic-487/rain-laundry-second-20261221/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11/imusic-487/rain-laundry-second-20261221/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11)

One frame, one joke: the laundry has just gone out on the line, the sun is
still shining on the left half of the yard, and the first fat raindrops are
already spotting the red shirt — while the smirking cloud that waited for
exactly this moment watches the owner sprint in with the basket, fist shaken
at the sky.

`main.py` draws the whole scene with nothing but the Python standard library:
a tiny rasteriser (rectangles, ellipses, polygons, thick lines) renders at
twice final size and box-downsamples for anti-aliased edges, then encodes the
PNG by hand with `zlib` and `struct`. No randomness, no clock, no network —
two runs produce byte-identical output.

## Run

```sh
python3 -P -s main.py
```

Writes one 1024×1024 PNG to `$MAKEFUN_OUTPUT_DIR/entry.png` when that
environment variable is set, otherwise `/output/entry.png`, falling back to
`./entry.png` if neither is writable.

Entry for the make.fun bounty
[One Image: Rain Starts the Second the Laundry Goes Out](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11).
