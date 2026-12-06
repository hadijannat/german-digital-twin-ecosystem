#!/usr/bin/env python3
"""Export the animated v3 poster from viz/v3-live.html.

Steps the page's deterministic clock (window.setTime) frame by frame in headless Chromium:
  - assets/german-digital-twin-ecosystem-2026-v3-live.mp4  1920x1080, 30 fps, 12 s (4 s intro + 8 s loop)
  - assets/german-digital-twin-ecosystem-2026-v3-live.gif  the 8 s loop only, 15 fps

Usage: python3 scripts/render_v3_live.py [--frames-dir DIR]   (keep the PNG frames for checks)
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_v2_live as v2  # noqa: E402  ponytail: reuse its browser launcher and two-pass GIF encoder

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "viz" / "v3-live.html"
OUT_MP4 = ROOT / "assets" / "german-digital-twin-ecosystem-2026-v3-live.mp4"
OUT_GIF = ROOT / "assets" / "german-digital-twin-ecosystem-2026-v3-live.gif"

FPS = 30
INTRO, LOOP = 4, 8                      # must match viz/v3-live.js
N_FRAMES = (INTRO + LOOP) * FPS         # 360 frames, t = 0 .. 11.967 (endpoint omitted)
GIF_FPS = 15                            # every 2nd frame of the loop: 120 frames
GIF_MAX_BYTES = 5_000_000
assert FPS % GIF_FPS == 0, "GIF frames are every (FPS // GIF_FPS)-th capture frame"


def capture(frames: Path) -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = v2.launch_browser(p)
        page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("requestfailed", lambda r: errors.append(f"failed to load {r.url}"))
        page.on("console", lambda m: m.type in ("error", "assert") and errors.append(m.text))  # e.g. icon pieces
        page.goto(f"{HTML.as_uri()}?capture=1", wait_until="load")
        try:
            page.wait_for_function("window.__ready === true", timeout=10_000)
        except Exception as exc:
            raise RuntimeError(f"page never became ready: {errors}") from exc
        if not page.evaluate("[...document.images].every(i => i.complete && i.naturalWidth > 0)"):
            raise RuntimeError(f"plate image missing: {errors}")
        page.evaluate("document.fonts.ready")
        for i in range(N_FRAMES):
            page.evaluate("t => window.setTime(t)", i / FPS)
            page.screenshot(path=str(frames / f"f_{i:04d}.png"))
        browser.close()
    if errors:
        raise RuntimeError(f"page errors: {errors}")


def encode(frames: Path) -> None:
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-framerate", str(FPS), "-i", str(frames / "f_%04d.png"),
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-g", str(FPS * 2),
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-movflags", "+faststart",
        str(OUT_MP4),
    ], check=True)
    print(f"  [OK] {OUT_MP4.name}: {OUT_MP4.stat().st_size / 1e6:.2f} MB")

    gif_dir = frames / "gif"
    gif_dir.mkdir(exist_ok=True)
    loop_frames = range(INTRO * FPS, N_FRAMES, FPS // GIF_FPS)
    for j, i in enumerate(loop_frames):
        shutil.copy2(frames / f"f_{i:04d}.png", gif_dir / f"g_{j:04d}.png")
    v2.GIF_FPS = GIF_FPS  # the shared encoder reads its module-level frame rate
    pattern = str(gif_dir / "g_%04d.png")
    for w, h, colors in ((1280, 720, 255), (1024, 576, 255), (960, 540, 192)):
        size = v2.encode_gif_two_pass(pattern, w, h, OUT_GIF, bayer_scale=3, max_colors=colors)
        if size <= GIF_MAX_BYTES:
            break
        print(f"  [info] GIF {w}x{h} was {size / 1e6:.2f} MB, trying smaller")
    else:
        print(f"  [warn] GIF still over {GIF_MAX_BYTES / 1e6:.0f} MB at the smallest size")
    print(f"  [OK] {OUT_GIF.name}: {w}x{h}, {size / 1e6:.2f} MB")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--frames-dir", type=Path, help="keep the captured PNG frames here")
    args = ap.parse_args()
    frames = args.frames_dir or Path(tempfile.mkdtemp(prefix="v3live_"))
    frames.mkdir(parents=True, exist_ok=True)
    for stale in [*frames.glob("f_*.png"), *frames.glob("gif/g_*.png")]:  # ffmpeg reads %04d until a gap
        stale.unlink()
    try:
        print(f"  Capturing {N_FRAMES} frames at 1920x1080...")
        capture(frames)
        encode(frames)
    finally:
        if not args.frames_dir:
            shutil.rmtree(frames, ignore_errors=True)
        shutil.rmtree(ROOT / "scripts" / "__pycache__", ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
