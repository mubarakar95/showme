# Real handwriting test set

16 photos of handwritten algebra, cropped one problem per image from two phone photos.
`labels.json` holds what is actually written on each (ticks and ✗ marks ignored).

- `01`–`15`: the worksheet (14 is missing; 08 skips the factor line; 09 starts from x^2+5x+6=0).
- `b1`: y^2-9=0 worked with x (variable mismatch).
- `b2`: a struck-through copy of 03.

Run: `python tools/eval_real.py samples/real-handwriting --out reports/real/`
