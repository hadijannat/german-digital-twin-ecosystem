#!/usr/bin/env python3
"""Turn IDTA's official animated logo (APNG) into a vertical sprite strip for viz/v3-live.html.

The APNG loops for 12.5 s at 20 fps, but only its opening frames move (the D splits, four dots
change colour, the halves rejoin); every later frame equals frame 0. The strip keeps those moving
frames at 2x the on-page size, so v3-live.js can show the exact frame for any time t, also from
file:// where a script cannot read the APNG's bytes.

Usage: python3 scripts/build_idta_sprite.py
"""
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "logos" / "idta-logo.png"
OUT = ROOT / "assets" / "logos" / "idta-logo-sprite.png"
W, H = 176, 52  # 2x the 88 x 26 px chip in v3-live.html (490:145 = 3.38, 176:52 = 3.385)


def moved(a: Image.Image, b: Image.Image) -> bool:
    """True when frame a differs visibly from frame b (ignores encoder noise)."""
    return any(v > 40 for v in ImageChops.difference(a, b).convert("L").getdata())


def main() -> None:
    im = Image.open(SRC)
    frames = []
    for i in range(im.n_frames):
        im.seek(i)
        frames.append(im.convert("RGBA").copy())
    last = max(i for i, f in enumerate(frames) if moved(f, frames[0]))
    keep = frames[: last + 1]
    strip = Image.new("RGBA", (W, H * len(keep)), (0, 0, 0, 0))
    for i, f in enumerate(keep):
        strip.paste(f.resize((W, H), Image.LANCZOS), (0, i * H))
    strip.save(OUT, optimize=True)
    print(f"{OUT.name}: {len(keep)} frames of {W}x{H} at {1000 // im.info.get('duration', 50)} fps "
          f"(source {im.n_frames} frames, still from frame {last + 1})")


if __name__ == "__main__":
    main()
