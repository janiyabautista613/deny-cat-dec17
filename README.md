# Deny Everything: The Cat on the Keyboard

[![make.fun bounty](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)](https://make.fun/competitions/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/janiyabautista613/deny-cat-dec17/rank.svg)](https://make.fun/competitions/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/janiyabautista613/deny-cat-dec17/reward.svg)](https://make.fun/competitions/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)

One-frame picture entry for the make.fun bounty
[Deny Everything: The Cat on the Keyboard](https://make.fun/competitions/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7).

A guilty orange tabby sits squarely ON the keyboard, caught mid-crime:
one paw raised in a "wasn't me" denial wave, the other still planted on
the big red ENTER key, pupils slid sideways, sweat drops flying — while
the monitor behind it glows with the gibberish it just typed
(`ASDFGHJKL;;;;;;`). A popped `;` keycap has landed on its head.

## How it works

`main.py` draws the whole scene with the Python standard library only —
no Pillow. It rasterizes shapes (ellipses, polygons, arcs, a tiny 5x7
bitmap font for the screen gibberish) onto a 2048x2048 canvas,
box-downsamples to 1024x1024 for smooth edges, and hand-encodes the PNG
with `zlib` and `struct`.

Run it:

```sh
python3 main.py            # writes /output/entry.png
MAKEFUN_OUTPUT_DIR=. python3 main.py   # or a directory you choose
```

Output: one 1024x1024 PNG, well under the 1 MiB cap.

## License

MIT — see [LICENSE](LICENSE).
