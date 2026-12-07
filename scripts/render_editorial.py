#!/usr/bin/env python3
"""Render the bright, mobile-first 4:5 Portrait Editorial Animated Poster (v2.0).

Reads live canonical JSON data from `data/*.json`, validates every inline `[N]`
citation 1:1 against `citations/REFERENCES.md` (and verifies zero orphan/missing
entries between poster body and footer key), builds the standalone interactive
`assets/poster/editorial-4x5.html` (1080x1350, deterministic `window.setPhase(p)`
and `?t=p` clock), then drives headless Playwright + two-pass ffmpeg to emit:

  - assets/poster/editorial-4x5.html                            (1080x1350 live SVG/JS)
  - assets/german-digital-twin-ecosystem-2026-editorial.png     (2160x2700 2x retina still @ t=0.25)
  - assets/german-digital-twin-ecosystem-2026-editorial.gif     (1080x1350, 20 fps, 4.000s, 80f, loop=0)
  - assets/german-digital-twin-ecosystem-2026-editorial.mp4     (1080x1350, 30 fps, 12.000s, 3x 4.0s loop)

Usage:
  python3 scripts/render_editorial.py               # Build HTML + PNG + GIF + MP4
  python3 scripts/render_editorial.py --still-only  # Build HTML + 2x retina PNG only
  python3 scripts/render_editorial.py --html-only   # Build HTML only
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

# Avoid leaving scripts/__pycache__ around
sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
CITATIONS_MD = REPO_ROOT / "citations" / "REFERENCES.md"

OUT_HTML = REPO_ROOT / "assets" / "poster" / "editorial-4x5.html"
OUT_PNG = REPO_ROOT / "assets" / "german-digital-twin-ecosystem-2026-editorial.png"
OUT_GIF = REPO_ROOT / "assets" / "german-digital-twin-ecosystem-2026-editorial.gif"
OUT_MP4 = REPO_ROOT / "assets" / "german-digital-twin-ecosystem-2026-editorial.mp4"

# Canvas dimensions (4:5 portrait — LinkedIn mobile-first)
W = 1080
H = 1350

# Exact periodic animation loop parameters (4.000 s base cycle)
LOOP_SECONDS = 4.0
GIF_FPS = 20
GIF_FRAMES = int(LOOP_SECONDS * GIF_FPS)          # 80 exact frames
MP4_FPS = 30
MP4_UNIQUE_FRAMES = int(LOOP_SECONDS * MP4_FPS)   # 120 exact frames
MP4_LOOPS = 3                                     # 360 frames = 12.000 s
STILL_PHASE = 0.25

# Typography stacks (installed macOS studio fonts — 100% offline deterministic)
FONT_DISPLAY = "'Avenir Next', 'SF Pro Display', 'Helvetica Neue', sans-serif"
FONT_SANS = "'Avenir Next', 'SF Pro Text', 'Helvetica Neue', sans-serif"
FONT_NUM = "'DIN Alternate', 'Avenir Next Condensed', 'Avenir Next', sans-serif"
FONT_MONO = "'SF Mono', 'PT Mono', 'Menlo', monospace"


def esc(text: str) -> str:
    return html_lib.escape(str(text), quote=True)


# ---------------------------------------------------------------------------
# Canonical Dataset & Citation Registry (100% synced with REFERENCES.md)
# ---------------------------------------------------------------------------

class Registry:
    def __init__(self) -> None:
        self.ecosystem = json.loads((DATA_DIR / "ecosystem.json").read_text(encoding="utf-8"))
        self.standards = json.loads((DATA_DIR / "standards.json").read_text(encoding="utf-8"))
        self.submodels = json.loads((DATA_DIR / "submodels.json").read_text(encoding="utf-8"))
        self.toolkit = json.loads((DATA_DIR / "toolkit.json").read_text(encoding="utf-8"))
        cits_raw = json.loads((DATA_DIR / "citations.json").read_text(encoding="utf-8"))
        cits = cits_raw["citations"] if isinstance(cits_raw, dict) else cits_raw
        self.citations: list[dict[str, Any]] = sorted(cits, key=lambda c: (c.get("since") or "", c["key"].lower()))
        self.key_to_num = {c["key"]: idx for idx, c in enumerate(self.citations, start=1)}
        self.num_to_key = {v: k for k, v in self.key_to_num.items()}
        self.key_to_cit = {c["key"]: c for c in self.citations}
        self.used_keys: set[str] = set()

        self.by_district: dict[str, list[dict[str, Any]]] = {}
        for ent in self.ecosystem["entities"]:
            self.by_district.setdefault(ent["district"], []).append(ent)

    def count_district(self, *districts: str) -> int:
        return sum(len(self.by_district.get(d, [])) for d in districts)

    def cite(self, *keys: str) -> str:
        out = []
        for k in keys:
            if k not in self.key_to_num:
                raise KeyError(f"Unknown citation key: {k!r}")
            self.used_keys.add(k)
            out.append(f"[{self.key_to_num[k]}]")
        return "".join(out)

    def verify_against_references_md(self) -> dict[int, str]:
        md = CITATIONS_MD.read_text(encoding="utf-8")
        pattern = re.compile(r'<a id="ref-(\d+)"></a><a id="key-([^"]+)"></a>\[\1\]')
        md_map = {int(n): k for n, k in pattern.findall(md)}
        if len(md_map) != len(self.citations):
            raise ValueError(
                f"Citation count mismatch: REFERENCES.md={len(md_map)} vs citations.json={len(self.citations)}"
            )
        for num, key in md_map.items():
            if self.num_to_key.get(num) != key:
                raise ValueError(
                    f"Citation mismatch at [{num}]: REFERENCES.md={key!r} vs citations.json={self.num_to_key.get(num)!r}"
                )
        return md_map

    def short_label(self, key: str) -> str:
        overrides = {
            "bb-dcp-spec": "DCP v1.0",
            "bb-dsp-spec": "DSP / DIS 26450",
            "bb-gaia-x": "Gaia-X 3.0",
            "ds-aerospace-x": "Aerospace-X",
            "ds-catena-x": "Catena-X",
            "ds-energy-data-x": "energy data-X",
            "ds-factory-x": "Factory-X",
            "ds-furniture-x": "Furniture-X",
            "ds-hcdp": "HCDP Pool",
            "ds-mds": "MDS (LIVE)",
            "ds-rox": "RoX Robotics",
            "ds-transfer-x": "Transfer-X",
            "eu-battery-reg-2023": "Battery Reg.",
            "eu-espr-2024": "ESPR / DPP",
            "gov-idta-members": "IDTA Members",
            "gov-org-erlass-2025": "Cabinet Order '25",
            "gov-pi40": "Plattform I4.0",
            "gov-zvei-idta-founding": "IDTA Founding",
            "mx-bmwe-program": "Mfg-X Program",
            "sem-eclass-releases": "ECLASS 17.0",
            "spec-idta-01001": "AAS v3.2 Meta",
            "std-iec-61406-1": "IEC 61406-1",
            "std-iec-62541-1": "IEC 62541",
            "std-iec-62890": "IEC 62890",
            "std-iec-63278-1": "IEC 63278-1",
            "std-iec-63278-4": "IEC 63278-4",
            "std-iso-23247-1": "ISO 23247-1",
            "std-iso-23247-5": "ISO 23247-5",
            "std-iso-23247-6": "ISO 23247-6",
            "std-jtc24-dpp": "JTC 24 ENs",
            "std-opc-30270": "OPC 30270",
            "tool-aas-test-engines": "aas-test-engines",
            "tool-aascw": "AAS Core",
            "tool-aaspe-explorer": "AASPE",
            "tool-basyx-site": "BaSyx v2",
            "tool-eclipse-dt": "Eclipse DT",
            "tool-edc": "Eclipse EDC",
            "tool-faaast-gh": "FA³ST Service",
            "tool-mnestix-gh": "Mnestix",
            "tool-tractusx-dtr": "Tractus-X DTR",
        }
        if key in overrides:
            return overrides[key]
        t = self.key_to_cit[key].get("title", key)
        return t[:18] + ("…" if len(t) > 18 else "")


# ---------------------------------------------------------------------------
# SVG Geometry Helpers (Precision Gears, Stage Chevrons, Pill Badges)
# ---------------------------------------------------------------------------

def gear_path(
    teeth: int,
    r_outer: float,
    r_root: float,
    tooth_frac: float = 0.44,
    taper: float = 0.08,
) -> str:
    """Return a clean closed SVG path for a precision involute-style gear centered at (0,0)."""
    pts: list[str] = []
    step = 2.0 * math.pi / teeth
    for i in range(teeth):
        a0 = i * step
        a_r1 = a0
        a_t1 = a0 + step * taper
        a_t2 = a0 + step * (tooth_frac - taper)
        a_r2 = a0 + step * tooth_frac
        for ang, rad in ((a_r1, r_root), (a_t1, r_outer), (a_t2, r_outer), (a_r2, r_root)):
            x = rad * math.cos(ang)
            y = rad * math.sin(ang)
            cmd = "M" if not pts else "L"
            pts.append(f"{cmd}{x:.2f},{y:.2f}")
    pts.append("Z")
    return " ".join(pts)


def render_junction_hub(
    hub_id: str,
    cx: float,
    cy: float,
    ring_color: str,
    core_grad: str,
    direction: int = 1,
    radius: float = 16.0,
) -> str:
    """Crisp 8-tooth rotating mechanical junction hub (exact 45-deg symmetry!)."""
    teeth_d = gear_path(8, radius, radius * 0.77, tooth_frac=0.46, taper=0.09)
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f})" filter="url(#shadowHub)">
      <!-- Static crisp white seat ring -->
      <circle r="{radius + 3.4:.1f}" fill="#FFFFFF" stroke="{ring_color}" stroke-width="1.8" stroke-opacity="0.40"/>
      <!-- Rotating 8-tooth precision rotor (+-90 deg = 2 exact tooth pitches per loop) -->
      <g class="hub-gear" id="{hub_id}" data-dir="{direction}" data-deg="90">
        <path d="{teeth_d}" fill="#0F172A" stroke="#FFFFFF" stroke-width="0.9" stroke-linejoin="round"/>
        <circle r="{radius * 0.62:.1f}" fill="#FFFFFF" stroke="{ring_color}" stroke-width="1.6"/>
        <!-- 4-spoke reticle (exact 90-deg symmetry!) -->
        <line x1="0" y1="{-radius * 0.56:.1f}" x2="0" y2="{radius * 0.56:.1f}" stroke="{ring_color}" stroke-width="1.5" stroke-opacity="0.55"/>
        <line x1="{-radius * 0.56:.1f}" y1="0" x2="{radius * 0.56:.1f}" y2="0" stroke="{ring_color}" stroke-width="1.5" stroke-opacity="0.55"/>
      </g>
      <!-- Luminous fixed center jewel -->
      <circle r="{radius * 0.34:.1f}" fill="url(#{core_grad})" stroke="#FFFFFF" stroke-width="1.4"/>
      <circle cx="-1.6" cy="-1.6" r="1.5" fill="#FFFFFF" fill-opacity="0.85"/>
    </g>"""


def render_stage_chevron(
    idx: int,
    x: float,
    y: float,
    w: float,
    h: float,
    label: str,
    grad_id: str,
    rim_color: str,
    glow_color: str,
    step_num: str,
) -> str:
    """Bold ByteByteGo-inspired double-layered vertical stage chevron pointing downward."""
    cx = x + w / 2.0
    notch = 20.0
    tip = 26.0
    # Outer halo chevron frame (classic bright border)
    outer_pts = (
        f"{x:.1f},{y:.1f} "
        f"{cx:.1f},{y + notch:.1f} "
        f"{x + w:.1f},{y:.1f} "
        f"{x + w:.1f},{y + h - tip:.1f} "
        f"{cx:.1f},{y + h:.1f} "
        f"{x:.1f},{y + h - tip:.1f}"
    )
    pad = 5.5
    ix, iw = x + pad, w - 2 * pad
    iy_top = y + 7.5
    iy_bot = y + h - 7.0
    in_notch = 17.5
    in_tip = 22.0
    inner_pts = (
        f"{ix:.1f},{iy_top:.1f} "
        f"{cx:.1f},{iy_top + in_notch:.1f} "
        f"{ix + iw:.1f},{iy_top:.1f} "
        f"{ix + iw:.1f},{iy_bot - in_tip:.1f} "
        f"{cx:.1f},{iy_bot:.1f} "
        f"{ix:.1f},{iy_bot - in_tip:.1f}"
    )
    # Extra vertical breathing room for long labels like STANDARDIZE (11 chars)
    if len(label) >= 11:
        font_sz = 10.9
        letter_sp = 0.45
        step_r = 7.4
        step_cy = iy_top + in_notch + 9.5
        text_cy = y + (h + notch - tip) / 2.0 + 16.0
    elif len(label) >= 8:
        font_sz = 13.8
        letter_sp = 1.15
        step_r = 8.2
        step_cy = iy_top + in_notch + 12.5
        text_cy = y + (h + notch - tip) / 2.0 + 14.0
    elif len(label) >= 6:
        font_sz = 14.8
        letter_sp = 1.65
        step_r = 8.4
        step_cy = iy_top + in_notch + 12.5
        text_cy = y + (h + notch - tip) / 2.0 + 14.5
    else:
        font_sz = 15.8
        letter_sp = 1.85
        step_r = 8.6
        step_cy = iy_top + in_notch + 14.0
        text_cy = y + (h + notch - tip) / 2.0 + 12.0
    clip_id = f"clip-chev-{idx}"
    return f"""
    <g class="stage-chevron" data-idx="{idx}" filter="url(#shadowCard)">
      <defs>
        <clipPath id="{clip_id}">
          <polygon points="{inner_pts}"/>
        </clipPath>
      </defs>
      <!-- Outer crisp jewel-pastel frame -->
      <polygon points="{outer_pts}" fill="{rim_color}" stroke="#FFFFFF" stroke-width="2.0" stroke-linejoin="round"/>
      <!-- Animated subtle cascade glow rim -->
      <polygon class="chev-glow" data-idx="{idx}" points="{outer_pts}" fill="none" stroke="{glow_color}" stroke-width="3.2" stroke-opacity="0.0" stroke-linejoin="round"/>
      <!-- Rich vertical gradient body -->
      <polygon points="{inner_pts}" fill="url(#{grad_id})" stroke="rgba(255,255,255,0.42)" stroke-width="1.2" stroke-linejoin="round"/>
      <!-- Top glossy left-edge bevel highlight -->
      <line x1="{ix + 1.6:.1f}" y1="{iy_top + 3:.1f}" x2="{ix + 1.6:.1f}" y2="{iy_bot - in_tip - 2:.1f}" stroke="#FFFFFF" stroke-opacity="0.32" stroke-width="2.0" stroke-linecap="round"/>
      <!-- Animated cascading sheen highlight band -->
      <g clip-path="url(#{clip_id})">
        <rect class="chev-sheen" data-idx="{idx}" x="{x - 10:.1f}" y="{y - 50:.1f}" width="{w + 20:.1f}" height="46"
              fill="url(#gradChevSheen)" opacity="0.0" transform="rotate(-14 {cx:.1f} {y + h / 2:.1f})"/>
      </g>
      <!-- Tiny step circle near top notch -->
      <circle cx="{cx:.1f}" cy="{step_cy:.1f}" r="{step_r:.1f}" fill="rgba(255,255,255,0.22)" stroke="rgba(255,255,255,0.62)" stroke-width="1.1"/>
      <text x="{cx:.1f}" y="{step_cy + 3.6:.1f}" text-anchor="middle"
            font-family="{FONT_NUM}" font-size="{step_r * 1.25:.1f}" font-weight="700" fill="#FFFFFF">{step_num}</text>
      <!-- Crisp vertical bold white stage title -->
      <text x="{cx:.1f}" y="{text_cy:.1f}" text-anchor="middle" dominant-baseline="central"
            transform="rotate(-90 {cx:.1f} {text_cy:.1f})"
            font-family="{FONT_DISPLAY}" font-size="{font_sz:.1f}" font-weight="800"
            letter-spacing="{letter_sp:.1f}" fill="#FFFFFF">{label}</text>
    </g>"""


def render_cite_badge(
    text: str,
    x_right: float,
    y_top: float,
    bg: str,
    fg: str,
    border: str,
    font_size: float = 9.4,
) -> str:
    """Compact right-aligned tinted monospace citation pill."""
    # Precise character width estimate for SF Mono / PT Mono
    w = max(24.0, len(text) * (font_size * 0.625) + 10.0)
    h = 16.5
    x = x_right - w
    return f"""
      <g>
        <rect x="{x:.1f}" y="{y_top:.1f}" width="{w:.1f}" height="{h:.1f}" rx="5" fill="{bg}" stroke="{border}" stroke-width="0.9"/>
        <text x="{x + w / 2:.1f}" y="{y_top + 11.4:.1f}" text-anchor="middle"
              font-family="{FONT_MONO}" font-size="{font_size:.1f}" font-weight="700" fill="{fg}">{esc(text)}</text>
      </g>"""


def render_tag_pill(
    text: str,
    x: float,
    y: float,
    bg: str,
    fg: str,
    border: str,
    dot_color: str | None = None,
    dot_class: str = "",
    font_size: float = 8.4,
    pad_x: float = 7.0,
) -> str:
    """Compact left-aligned status/feature pill with optically balanced center padding."""
    dot_w = 9.5 if dot_color else 0.0
    w = len(text) * (font_size * 0.61) + pad_x * 2 + dot_w
    h = 16.5
    dot_svg = ""
    if dot_color:
        cls_attr = f' class="{dot_class}"' if dot_class else ""
        pulse_svg = (
            f'<circle class="live-ring" cx="{x + pad_x + 3.2:.1f}" cy="{y + h / 2:.1f}" r="3.2" fill="none" stroke="{dot_color}" stroke-width="1.4" opacity="0.6"/>'
            if "live" in dot_class
            else ""
        )
        dot_svg = (
            f"{pulse_svg}"
            f'<circle{cls_attr} cx="{x + pad_x + 3.2:.1f}" cy="{y + h / 2:.1f}" r="3.1" fill="{dot_color}"/>'
        )
        tx = x + pad_x + dot_w + (w - pad_x * 2 - dot_w) / 2.0
    else:
        tx = x + w / 2.0
    return f"""
      <g>
        <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h / 2:.1f}" fill="{bg}" stroke="{border}" stroke-width="1.0"/>
        {dot_svg}
        <text x="{tx:.1f}" y="{y + 11.1:.1f}" text-anchor="middle"
              font-family="{FONT_MONO}" font-size="{font_size:.1f}" font-weight="700" letter-spacing="0.2" fill="{fg}">{esc(text)}</text>
      </g>"""


# ---------------------------------------------------------------------------
# 18 Studio-Grade Bespoke Layered SVG Icons (local coords centered near 0,0)
# Nominal canvas: 76x76 (-38..+38), crisp #0F172A outlines + multi-stop depth
# ---------------------------------------------------------------------------

def icon_german_policy(cx: float, cy: float, s: float = 1.0) -> str:
    """Architectural Reichstag / Bundestag glass dome & neoclassical columns in cobalt & gold."""
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="27" rx="30" ry="6.5" fill="#93C5FD" fill-opacity="0.45"/>
      <!-- Soft sky circular backdrop badge -->
      <circle cx="0" cy="-1" r="30" fill="url(#icoHaloBlue)" stroke="#BFDBFE" stroke-width="1.2"/>
      <!-- Tiny German tricolor pennant flag on dome spire -->
      <line x1="0" y1="-29" x2="0" y2="-21" stroke="#0F172A" stroke-width="1.9" stroke-linecap="round"/>
      <rect x="0" y="-29" width="10.5" height="2.2" fill="#0F172A"/>
      <rect x="0" y="-26.8" width="10.5" height="2.2" fill="#DC2626"/>
      <rect x="0" y="-24.6" width="10.5" height="2.2" fill="#FACC15"/>
      <rect x="0" y="-29" width="10.5" height="6.6" fill="none" stroke="#0F172A" stroke-width="0.8"/>
      <!-- Glass dome (Norman Foster Reichstag cupola) -->
      <path d="M-16,-4 C-16,-16 -9,-22 0,-22 C9,-22 16,-16 16,-4 Z" fill="url(#icoDomeBlue)" stroke="#0F172A" stroke-width="1.9" stroke-linejoin="round"/>
      <!-- Spiral ribs & specular glare on dome -->
      <path d="M-9,-4 C-9,-14 -4.5,-21 0,-22 C4.5,-21 9,-14 9,-4" fill="none" stroke="#FFFFFF" stroke-width="1.2" stroke-opacity="0.72"/>
      <path d="M-14,-9 Q0,-13 14,-9" fill="none" stroke="#DBEAFE" stroke-width="1.0" stroke-opacity="0.8"/>
      <path d="M-12,-14 Q0,-17 12,-14" fill="none" stroke="#FFFFFF" stroke-width="1.0" stroke-opacity="0.7"/>
      <path d="M-10,-15 C-7,-18 -4,-19.5 -2,-19.8" fill="none" stroke="#FFFFFF" stroke-width="2.0" stroke-linecap="round" stroke-opacity="0.8"/>
      <!-- Pediment & frieze -->
      <polygon points="-24,-1 0,-9 24,-1" fill="url(#icoGold)" stroke="#0F172A" stroke-width="1.8" stroke-linejoin="round"/>
      <rect x="-25" y="-1" width="50" height="4.8" rx="1.2" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.8"/>
      <!-- 4 fluted columns + dark interior portico -->
      <rect x="-21" y="3.8" width="42" height="16.2" fill="#1E3A8A"/>
      <rect x="-18.5" y="3.8" width="5.2" height="16.2" rx="0.8" fill="url(#icoMarble)" stroke="#0F172A" stroke-width="1.5"/>
      <rect x="-7.2" y="3.8" width="5.2" height="16.2" rx="0.8" fill="url(#icoMarble)" stroke="#0F172A" stroke-width="1.5"/>
      <rect x="2.0" y="3.8" width="5.2" height="16.2" rx="0.8" fill="url(#icoMarble)" stroke="#0F172A" stroke-width="1.5"/>
      <rect x="13.3" y="3.8" width="5.2" height="16.2" rx="0.8" fill="url(#icoMarble)" stroke="#0F172A" stroke-width="1.5"/>
      <!-- Warm gold central doorway glow -->
      <path d="M-2.2,20 L-2.2,12.5 A2.2,2.2 0 0 1 2.2,12.5 L2.2,20 Z" fill="#FDE047"/>
      <!-- Stepped plinth -->
      <rect x="-25" y="19.5" width="50" height="3.8" rx="1" fill="#E2E8F0" stroke="#0F172A" stroke-width="1.7"/>
      <rect x="-28" y="23.0" width="56" height="4.2" rx="1.5" fill="#CBD5E1" stroke="#0F172A" stroke-width="1.8"/>
    </g>"""


def icon_eu_laws(cx: float, cy: float, s: float = 1.0) -> str:
    """Royal-blue EU shield passport with crisp 12-star golden ring & soft animated shimmer."""
    stars = []
    for i in range(12):
        ang = i * (2 * math.pi / 12) - math.pi / 2
        sx = 12.2 * math.cos(ang)
        sy = -2.5 + 12.2 * math.sin(ang)
        stars.append(f'<circle cx="{sx:.2f}" cy="{sy:.2f}" r="1.85" fill="#FDE047"/>')
    stars_svg = "".join(stars)
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="27.5" rx="26" ry="6" fill="#93C5FD" fill-opacity="0.45"/>
      <circle cx="0" cy="-1" r="30" fill="url(#icoHaloBlue)" stroke="#BFDBFE" stroke-width="1.2"/>
      <!-- Outer golden rim shield -->
      <path d="M0,-27 L23,-19 L23,-1 C23,13 13,22.5 0,27.5 C-13,22.5 -23,13 -23,-1 L-23,-19 Z"
            fill="url(#icoGold)" stroke="#0F172A" stroke-width="2.0" stroke-linejoin="round"/>
      <!-- Inner deep EU royal blue face -->
      <path d="M0,-22.5 L18.8,-15.8 L18.8,-1.5 C18.8,10.2 10.6,18.2 0,22.8 C-10.6,18.2 -18.8,10.2 -18.8,-1.5 L-18.8,-15.8 Z"
            fill="url(#icoEuBlue)" stroke="#0F172A" stroke-width="1.3" stroke-linejoin="round"/>
      <!-- Glossy upper-left specular reflection -->
      <path d="M-16.5,-14.5 L0,-20.2 L0,-2.5 L-16.5,-2.5 Z" fill="#FFFFFF" fill-opacity="0.14"/>
      <!-- Subtle shimmering 12 golden EU stars -->
      <g class="eu-stars">
        {stars_svg}
      </g>
      <!-- Center miniature passport / DPP emblem -->
      <rect x="-5.5" y="-7.5" width="11" height="10" rx="2" fill="#FFFFFF" fill-opacity="0.92" stroke="#0F172A" stroke-width="1.2"/>
      <line x1="-3.0" y1="-4.0" x2="3.0" y2="-4.0" stroke="#1D4ED8" stroke-width="1.5" stroke-linecap="round"/>
      <line x1="-3.0" y1="-1.0" x2="1.8" y2="-1.0" stroke="#2563EB" stroke-width="1.3" stroke-linecap="round"/>
      <!-- Bottom verified ribbon dot -->
      <circle cx="15.5" cy="14.5" r="7.2" fill="#10B981" stroke="#0F172A" stroke-width="1.6"/>
      <path d="M12.3,14.5 L14.6,16.8 L18.8,12.2" fill="none" stroke="#FFFFFF" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>
    </g>"""


def icon_core_standards(cx: float, cy: float, s: float = 1.0) -> str:
    """Precision isometric 3D layered RAMI 4.0 / IEC wireframe cube with jewel depth."""
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="27" rx="28" ry="6.2" fill="#93C5FD" fill-opacity="0.45"/>
      <circle cx="0" cy="-1" r="30" fill="url(#icoHaloBlue)" stroke="#BFDBFE" stroke-width="1.2"/>
      <!-- Bottom stacked slab (Asset layer) -->
      <polygon points="0,2 23,11.5 0,21 -23,11.5" fill="#1E40AF" stroke="#0F172A" stroke-width="1.8" stroke-linejoin="round"/>
      <polygon points="-23,11.5 0,21 0,26.5 -23,17" fill="#1E3A8A" stroke="#0F172A" stroke-width="1.7" stroke-linejoin="round"/>
      <polygon points="23,11.5 0,21 0,26.5 23,17" fill="#2563EB" stroke="#0F172A" stroke-width="1.7" stroke-linejoin="round"/>
      <!-- Middle stacked slab (Information / Semantic layer) -->
      <polygon points="0,-9 23,0.5 0,10 -23,0.5" fill="#06B6D4" stroke="#0F172A" stroke-width="1.8" stroke-linejoin="round"/>
      <polygon points="-23,0.5 0,10 0,14.8 -23,5.3" fill="#0E7490" stroke="#0F172A" stroke-width="1.6" stroke-linejoin="round"/>
      <polygon points="23,0.5 0,10 0,14.8 23,5.3" fill="#0891B2" stroke="#0F172A" stroke-width="1.6" stroke-linejoin="round"/>
      <!-- Top luminous stacked slab (Business / AAS layer) -->
      <polygon points="0,-21.5 23,-11.5 0,-1.5 -23,-11.5" fill="url(#icoCubeTop)" stroke="#0F172A" stroke-width="1.9" stroke-linejoin="round"/>
      <polygon points="-23,-11.5 0,-1.5 0,3.0 -23,-7.0" fill="#3B82F6" stroke="#0F172A" stroke-width="1.6" stroke-linejoin="round"/>
      <polygon points="23,-11.5 0,-1.5 0,3.0 23,-7.0" fill="#60A5FA" stroke="#0F172A" stroke-width="1.6" stroke-linejoin="round"/>
      <!-- Crisp RAMI 4.0 grid lines on top face -->
      <line x1="-11.5" y1="-16.5" x2="11.5" y2="-6.5" stroke="#1D4ED8" stroke-width="1.1" stroke-opacity="0.65"/>
      <line x1="11.5" y1="-16.5" x2="-11.5" y2="-6.5" stroke="#1D4ED8" stroke-width="1.1" stroke-opacity="0.65"/>
      <!-- Corner precision nodes -->
      <circle cx="0" cy="-21.5" r="2.7" fill="#FDE047" stroke="#0F172A" stroke-width="1.2"/>
      <circle cx="-23" cy="-11.5" r="2.3" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.2"/>
      <circle cx="23" cy="-11.5" r="2.3" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.2"/>
      <circle cx="0" cy="-1.5" r="2.7" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.2"/>
      <!-- Vertical dashed axis edges -->
      <line x1="0" y1="-26.5" x2="0" y2="-21.5" stroke="#2563EB" stroke-width="1.8" stroke-linecap="round"/>
    </g>"""


def icon_founding_bodies(cx: float, cy: float, s: float = 1.0) -> str:
    """Interlocking multi-colored precision gears (ZVEI, VDMA, Bitkom) — meshed rotation!"""
    g_big = gear_path(8, 17.5, 13.0, tooth_frac=0.45, taper=0.09)
    g_med = gear_path(6, 12.8, 9.2, tooth_frac=0.46, taper=0.10)
    g_sml = gear_path(6, 9.6, 6.8, tooth_frac=0.46, taper=0.10)
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="27.5" rx="28" ry="5.8" fill="#FDA4AF" fill-opacity="0.45"/>
      <circle cx="0" cy="0" r="30.5" fill="url(#icoHaloRose)" stroke="#FECDD3" stroke-width="1.3"/>
      <!-- Gear 1 (Large coral-rose, 8 teeth, rotates +45 deg per loop) -->
      <g transform="translate(-8.5, 6.5)">
        <g class="mesh-gear" data-deg="45">
          <path d="{g_big}" fill="url(#icoRose)" stroke="#0F172A" stroke-width="1.8" stroke-linejoin="round"/>
          <circle r="7.5" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.5"/>
          <circle r="3.4" fill="#E11D48"/>
        </g>
      </g>
      <!-- Gear 2 (Medium cobalt-indigo, 6 teeth, meshed -60 deg per loop) -->
      <g transform="translate(13.5, -5.5)">
        <g class="mesh-gear" data-deg="-60" data-base="15">
          <path d="{g_med}" fill="url(#icoDomeBlue)" stroke="#0F172A" stroke-width="1.7" stroke-linejoin="round"/>
          <circle r="5.1" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.4"/>
          <circle r="2.2" fill="#2563EB"/>
        </g>
      </g>
      <!-- Gear 3 (Small golden-amber, 6 teeth, meshed -60 deg per loop) -->
      <g transform="translate(-8.0, -16.5)">
        <g class="mesh-gear" data-deg="-60" data-base="30">
          <path d="{g_sml}" fill="url(#icoGold)" stroke="#0F172A" stroke-width="1.6" stroke-linejoin="round"/>
          <circle r="3.6" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.3"/>
        </g>
      </g>
    </g>"""


def icon_idta_aas(cx: float, cy: float, s: float = 1.0) -> str:
    """Luminous faceted 3D octahedral crystal shell (IDTA & AAS v3.2) with breathing halo."""
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="28" rx="24" ry="5.2" fill="#FB7185" fill-opacity="0.40"/>
      <!-- Breathing aura halo rings -->
      <circle class="aas-halo" cx="0" cy="-1" r="29" fill="url(#icoAasHalo)" opacity="0.85"/>
      <circle class="aas-ring" cx="0" cy="-1" r="27" fill="none" stroke="#E11D48" stroke-width="1.2" stroke-dasharray="4 4" stroke-opacity="0.45"/>
      <!-- Faceted 3D hexagonal/octahedral AAS diamond -->
      <g class="aas-crystal">
        <!-- Back shell ring -->
        <polygon points="0,-26 22,-10 22,9 0,25 -22,9 -22,-10" fill="#FFF1F2" stroke="#0F172A" stroke-width="2.0" stroke-linejoin="round"/>
        <!-- Upper-left facet (bright specular) -->
        <polygon points="0,-26 -22,-10 0,-2" fill="url(#icoAasLight)" stroke="#0F172A" stroke-width="1.4" stroke-linejoin="round"/>
        <!-- Upper-right facet (vibrant rose-coral) -->
        <polygon points="0,-26 22,-10 0,-2" fill="url(#icoRose)" stroke="#0F172A" stroke-width="1.4" stroke-linejoin="round"/>
        <!-- Lower-left facet (deep ruby) -->
        <polygon points="-22,-10 0,-2 0,25 -22,9" fill="url(#icoAasMid)" stroke="#0F172A" stroke-width="1.4" stroke-linejoin="round"/>
        <!-- Lower-right facet (rich crimson-violet) -->
        <polygon points="22,-10 0,-2 0,25 22,9" fill="url(#icoAasDark)" stroke="#0F172A" stroke-width="1.4" stroke-linejoin="round"/>
        <!-- Inner glowing core diamond -->
        <polygon points="0,-12 10,-2 0,9 -10,-2" fill="#FFFFFF" fill-opacity="0.88" stroke="#BE123C" stroke-width="1.3" stroke-linejoin="round"/>
        <polygon points="0,-7.5 6,-2 0,4 -6,-2" fill="#38BDF8"/>
        <!-- Animated specular glint spark -->
        <g class="aas-glint" transform="translate(-11,-15)">
          <path d="M0,-5 L1.3,-1.3 L5,0 L1.3,1.3 L0,5 L-1.3,1.3 L-5,0 L-1.3,-1.3 Z" fill="#FFFFFF"/>
        </g>
      </g>
    </g>"""


def icon_opc_bridge(cx: float, cy: float, s: float = 1.0) -> str:
    """Iconic twin-tower suspension bridge with tiny glowing data packet gliding across deck."""
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="26.5" rx="30" ry="5.5" fill="#FDA4AF" fill-opacity="0.40"/>
      <circle cx="0" cy="0" r="30.5" fill="url(#icoHaloRose)" stroke="#FECDD3" stroke-width="1.3"/>
      <!-- Soft blue-slate river reflection below deck -->
      <path d="M-24,18 Q-12,15 0,18 T24,18" fill="none" stroke="#60A5FA" stroke-width="2.0" stroke-linecap="round" stroke-opacity="0.7"/>
      <path d="M-18,22.5 Q-6,20.5 6,22.5 T19,22.5" fill="none" stroke="#93C5FD" stroke-width="1.6" stroke-linecap="round" stroke-opacity="0.75"/>
      <!-- Vertical suspension hanger wires -->
      <line x1="-22" y1="0" x2="-22" y2="10" stroke="#64748B" stroke-width="1.1"/>
      <line x1="-8" y1="-2" x2="-8" y2="10" stroke="#64748B" stroke-width="1.1"/>
      <line x1="0" y1="2.5" x2="0" y2="10" stroke="#64748B" stroke-width="1.1"/>
      <line x1="8" y1="-2" x2="8" y2="10" stroke="#64748B" stroke-width="1.1"/>
      <line x1="22" y1="0" x2="22" y2="10" stroke="#64748B" stroke-width="1.1"/>
      <!-- Sweeping parabolic main suspension cables -->
      <path d="M-28,7 Q-20,-2 -14.5,-15 Q0,11 14.5,-15 Q20,-2 28,7" fill="none" stroke="#BE123C" stroke-width="2.2" stroke-linecap="round"/>
      <!-- Twin steel bridge pylons -->
      <rect x="-17.5" y="-17.5" width="6" height="31.5" rx="1.4" fill="url(#icoRose)" stroke="#0F172A" stroke-width="1.7"/>
      <rect x="11.5" y="-17.5" width="6" height="31.5" rx="1.4" fill="url(#icoRose)" stroke="#0F172A" stroke-width="1.7"/>
      <!-- Cross-braces & golden beacon tops -->
      <line x1="-17.5" y1="-8" x2="-11.5" y2="-8" stroke="#FFFFFF" stroke-width="1.4"/>
      <line x1="11.5" y1="-8" x2="17.5" y2="-8" stroke="#FFFFFF" stroke-width="1.4"/>
      <circle cx="-14.5" cy="-19.5" r="2.6" fill="#FDE047" stroke="#0F172A" stroke-width="1.2"/>
      <circle cx="14.5" cy="-19.5" r="2.6" fill="#FDE047" stroke="#0F172A" stroke-width="1.2"/>
      <!-- Main bridge road/data deck -->
      <rect x="-29" y="8.5" width="58" height="5.5" rx="2.2" fill="#1E293B" stroke="#0F172A" stroke-width="1.7"/>
      <line x1="-25" y1="11.2" x2="25" y2="11.2" stroke="#38BDF8" stroke-width="1.5" stroke-dasharray="4 3" stroke-linecap="round"/>
      <!-- Tiny glowing data dot gliding across deck! -->
      <circle class="bridge-dot-halo" cx="0" cy="11.2" r="5.5" fill="#38BDF8" fill-opacity="0.45"/>
      <circle class="bridge-dot" cx="0" cy="11.2" r="2.9" fill="#FFFFFF" stroke="#0284C7" stroke-width="1.4"/>
    </g>"""


def icon_create_sdk(cx: float, cy: float, s: float = 1.0) -> str:
    """Isometric blueprint sheet with crisp emerald code brackets & angled stylus."""
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="27" rx="26" ry="5.5" fill="#6EE7B7" fill-opacity="0.45"/>
      <circle cx="0" cy="-1" r="29.5" fill="url(#icoHaloMint)" stroke="#A7F3D0" stroke-width="1.2"/>
      <!-- Back stacked blueprint card -->
      <rect x="-15" y="-21" width="32" height="39" rx="4.5" fill="#A7F3D0" stroke="#0F172A" stroke-width="1.6" transform="rotate(-6 0 0)"/>
      <!-- Foreground crisp studio document -->
      <rect x="-19" y="-22" width="34" height="41" rx="4.5" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.9"/>
      <!-- Header band on blueprint -->
      <rect x="-19" y="-22" width="34" height="10" rx="4.5" fill="url(#icoMint)" stroke="#0F172A" stroke-width="1.8"/>
      <rect x="-19" y="-15.5" width="34" height="3.5" fill="url(#icoMint)"/>
      <line x1="-19" y1="-12" x2="15" y2="-12" stroke="#0F172A" stroke-width="1.4"/>
      <circle cx="-13" cy="-17" r="1.5" fill="#FFFFFF"/>
      <circle cx="-8.5" cy="-17" r="1.5" fill="#FDE047"/>
      <!-- Bold code brackets < / > -->
      <path d="M-7,-3 L-12.5,2.5 L-7,8" fill="none" stroke="#059669" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M3,-3 L8.5,2.5 L3,8" fill="none" stroke="#059669" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
      <line x1="-0.5" y1="-4.5" x2="-3.5" y2="9.5" stroke="#0EA5E9" stroke-width="2.2" stroke-linecap="round"/>
      <!-- Blueprint spec line -->
      <line x1="-12" y1="13.5" x2="7" y2="13.5" stroke="#CBD5E1" stroke-width="2.2" stroke-linecap="round"/>
      <!-- Angled drafting stylus pen -->
      <g transform="translate(17, 6) rotate(32)">
        <rect x="-3.4" y="-16" width="6.8" height="23" rx="2" fill="url(#icoGold)" stroke="#0F172A" stroke-width="1.7"/>
        <rect x="-3.4" y="-16" width="6.8" height="5" rx="1.5" fill="#0F172A"/>
        <polygon points="-3.4,7 3.4,7 0,14" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.5" stroke-linejoin="round"/>
        <circle cx="0" cy="12.5" r="1.1" fill="#059669"/>
      </g>
    </g>"""


def icon_validate(cx: float, cy: float, s: float = 1.0) -> str:
    """Emerald hexagonal verification shield badge with crisp bold check & soft ripple."""
    hex_pts = "0,-24 21,-12 21,12 0,24 -21,12 -21,-12"
    hex_in = "0,-18.5 16.2,-9.3 16.2,9.3 0,18.5 -16.2,9.3 -16.2,-9.3"
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="27.5" rx="24" ry="5.5" fill="#6EE7B7" fill-opacity="0.45"/>
      <circle cx="0" cy="-1" r="29.5" fill="url(#icoHaloMint)" stroke="#A7F3D0" stroke-width="1.2"/>
      <!-- Animated hexagonal verification ripple -->
      <polygon class="val-ripple" points="{hex_pts}" fill="none" stroke="#10B981" stroke-width="2.2" stroke-linejoin="round" opacity="0.5"/>
      <!-- Main faceted emerald hexagon -->
      <polygon points="{hex_pts}" fill="url(#icoMint)" stroke="#0F172A" stroke-width="2.0" stroke-linejoin="round"/>
      <!-- Inner lighter chamfer ring -->
      <polygon points="{hex_in}" fill="url(#icoMintLight)" stroke="#FFFFFF" stroke-width="1.3" stroke-opacity="0.65" stroke-linejoin="round"/>
      <!-- Top glossy facet sheen -->
      <polygon points="0,-18.5 16.2,-9.3 0,0 -16.2,-9.3" fill="#FFFFFF" fill-opacity="0.18"/>
      <!-- Crisp thick white check mark -->
      <path d="M-9.2,0.5 L-2.6,7.2 L10.2,-6.5" fill="none" stroke="#0F172A" stroke-width="5.8" stroke-linecap="round" stroke-linejoin="round" stroke-opacity="0.22" transform="translate(0,1.5)"/>
      <path d="M-9.2,0.5 L-2.6,7.2 L10.2,-6.5" fill="none" stroke="#FFFFFF" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round"/>
      <!-- Tiny sparkle dots -->
      <circle cx="21.5" cy="-18.5" r="2.5" fill="#FDE047" stroke="#0F172A" stroke-width="1.0"/>
    </g>"""


def icon_host_server(cx: float, cy: float, s: float = 1.0) -> str:
    """Stacked rounded industrial server blades with live blinking emerald/cyan LEDs."""
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="27" rx="28" ry="5.5" fill="#6EE7B7" fill-opacity="0.45"/>
      <circle cx="0" cy="-1" r="29.5" fill="url(#icoHaloMint)" stroke="#A7F3D0" stroke-width="1.2"/>
      <!-- Blade 3 (bottom) -->
      <rect x="-24" y="8" width="48" height="14" rx="4" fill="url(#icoSlate)" stroke="#0F172A" stroke-width="1.9"/>
      <line x1="-1" y1="15" x2="17" y2="15" stroke="#94A3B8" stroke-width="2.4" stroke-linecap="round"/>
      <circle class="srv-led" data-phase="0.66" cx="-16" cy="15" r="2.7" fill="#34D399"/>
      <circle cx="-9" cy="15" r="2.1" fill="#38BDF8"/>
      <!-- Blade 2 (middle) -->
      <rect x="-24" y="-8" width="48" height="14" rx="4" fill="url(#icoSlateLight)" stroke="#0F172A" stroke-width="1.9"/>
      <line x1="-1" y1="-1" x2="17" y2="-1" stroke="#64748B" stroke-width="2.4" stroke-linecap="round"/>
      <circle class="srv-led" data-phase="0.33" cx="-16" cy="-1" r="2.7" fill="#38BDF8"/>
      <circle cx="-9" cy="-1" r="2.1" fill="#34D399"/>
      <!-- Blade 1 (top, highlighted emerald front strip) -->
      <rect x="-24" y="-24" width="48" height="14" rx="4" fill="url(#icoMint)" stroke="#0F172A" stroke-width="1.9"/>
      <line x1="-20" y1="-21" x2="19" y2="-21" stroke="#FFFFFF" stroke-opacity="0.42" stroke-width="1.6" stroke-linecap="round"/>
      <line x1="-1" y1="-17" x2="17" y2="-17" stroke="#D1FAE5" stroke-width="2.4" stroke-linecap="round"/>
      <circle class="srv-led" data-phase="0.0" cx="-16" cy="-17" r="2.8" fill="#FDE047"/>
      <circle cx="-9" cy="-17" r="2.1" fill="#FFFFFF"/>
      <!-- Vertical backplane connector ticks -->
      <rect x="-20" y="6" width="4.5" height="2.2" fill="#0F172A"/>
      <rect x="15.5" y="6" width="4.5" height="2.2" fill="#0F172A"/>
      <rect x="-20" y="-10" width="4.5" height="2.2" fill="#0F172A"/>
      <rect x="15.5" y="-10" width="4.5" height="2.2" fill="#0F172A"/>
    </g>"""


def icon_view_browse(cx: float, cy: float, s: float = 1.0) -> str:
    """Sleek glass dashboard monitor with miniature AAS tree bars & luminous browser lens."""
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="27.5" rx="27" ry="5.5" fill="#6EE7B7" fill-opacity="0.45"/>
      <circle cx="0" cy="-1" r="29.5" fill="url(#icoHaloMint)" stroke="#A7F3D0" stroke-width="1.2"/>
      <!-- Monitor stand -->
      <path d="M-6,15 L6,15 L9,23 L-9,23 Z" fill="#CBD5E1" stroke="#0F172A" stroke-width="1.7" stroke-linejoin="round"/>
      <rect x="-14" y="21.5" width="28" height="3.8" rx="1.9" fill="#475569" stroke="#0F172A" stroke-width="1.6"/>
      <!-- Sleek outer display bezel -->
      <rect x="-25" y="-21" width="50" height="36" rx="5.5" fill="#0F172A" stroke="#0F172A" stroke-width="1.8"/>
      <!-- Luminous glass screen -->
      <rect x="-21.5" y="-17.5" width="43" height="29" rx="3" fill="#FFFFFF"/>
      <!-- Top window chrome strip -->
      <rect x="-21.5" y="-17.5" width="43" height="7" rx="2.5" fill="#E2E8F0"/>
      <circle cx="-17" cy="-14" r="1.4" fill="#FB7185"/>
      <circle cx="-13" cy="-14" r="1.4" fill="#FBBF24"/>
      <circle cx="-9" cy="-14" r="1.4" fill="#10B981"/>
      <!-- Miniature AAS hierarchy sidebar & colorful cards -->
      <rect x="-18.5" y="-7.5" width="11" height="15.5" rx="1.5" fill="#ECFDF5" stroke="#A7F3D0" stroke-width="0.9"/>
      <line x1="-16" y1="-4" x2="-10" y2="-4" stroke="#059669" stroke-width="1.6" stroke-linecap="round"/>
      <line x1="-16" y1="-0.2" x2="-11" y2="-0.2" stroke="#10B981" stroke-width="1.4" stroke-linecap="round"/>
      <line x1="-16" y1="3.5" x2="-9.5" y2="3.5" stroke="#34D399" stroke-width="1.4" stroke-linecap="round"/>
      <!-- Bar chart on right -->
      <rect x="-4" y="1" width="4.5" height="7" rx="1" fill="#38BDF8"/>
      <rect x="2" y="-3.5" width="4.5" height="11.5" rx="1" fill="#10B981"/>
      <rect x="8" y="-6" width="4.5" height="14" rx="1" fill="#059669"/>
      <!-- Floating magnifying lens badge bottom-right -->
      <g transform="translate(15, 7)">
        <line x1="5.5" y1="5.5" x2="10.5" y2="10.5" stroke="#0F172A" stroke-width="3.6" stroke-linecap="round"/>
        <circle r="8.2" fill="url(#icoLens)" stroke="#0F172A" stroke-width="1.9"/>
        <path d="M-4,-2.5 A4.5,4.5 0 0 1 1.5,-4.5" fill="none" stroke="#FFFFFF" stroke-width="1.9" stroke-linecap="round"/>
      </g>
    </g>"""


def icon_catena_x(cx: float, cy: float, s: float = 1.0) -> str:
    """Sculpted modern electric vehicle profile with expanding emerald LIVE radar waves."""
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="24.5" rx="29" ry="5.2" fill="#6EE7B7" fill-opacity="0.48"/>
      <circle cx="0" cy="-1" r="29.5" fill="url(#icoHaloCatena)" stroke="#A7F3D0" stroke-width="1.3"/>
      <!-- Expanding LIVE telemetry radar arcs above roof -->
      <path class="ev-radar-1" d="M-9,-14 A12,12 0 0 1 9,-14" fill="none" stroke="#059669" stroke-width="2.1" stroke-linecap="round"/>
      <path class="ev-radar-2" d="M-15,-19 A20,20 0 0 1 15,-19" fill="none" stroke="#10B981" stroke-width="1.9" stroke-linecap="round"/>
      <circle cx="0" cy="-10.5" r="2.2" fill="#10B981"/>
      <!-- Sleek EV body silhouette -->
      <path d="M-26,12 L-26,7 C-26,3.5 -22,1.5 -16,0.5 L-8.5,-7 C-5,-9.5 4,-9.5 9,-7 L17,0.5 C23,1.5 27,4 27,8 L27,12 C27,14.2 25.5,15.5 23,15.5 L-23,15.5 C-25,15.5 -26,14 -26,12 Z"
            fill="url(#icoEvBody)" stroke="#0F172A" stroke-width="1.95" stroke-linejoin="round"/>
      <!-- Panoramic tinted windshield cabin -->
      <path d="M-12,0.5 L-6,-5.2 C-3.5,-6.8 3.5,-6.8 6.8,-5.2 L13,0.5 Z" fill="#E0F2FE" stroke="#0F172A" stroke-width="1.35" stroke-linejoin="round"/>
      <line x1="0" y1="-6.4" x2="0" y2="0.5" stroke="#0F172A" stroke-width="1.2"/>
      <!-- Body character line & golden headlight -->
      <line x1="-18" y1="6.2" x2="17" y2="6.2" stroke="#FFFFFF" stroke-opacity="0.5" stroke-width="1.5" stroke-linecap="round"/>
      <rect x="21.5" y="4.5" width="4.8" height="3.2" rx="1.2" fill="#FDE047" stroke="#0F172A" stroke-width="0.9"/>
      <rect x="-25.5" y="4.8" width="3.8" height="3.0" rx="1" fill="#FB7185"/>
      <!-- Crisp charging bolt on door -->
      <path d="M1.2,2.8 L-2.0,7.4 L0.6,7.4 L-0.8,11.6 L3.0,6.6 L0.4,6.6 Z" fill="#FDE047" stroke="#0F172A" stroke-width="0.65" stroke-linejoin="round"/>
      <!-- Wheels with metallic hubs -->
      <circle cx="-14.5" cy="15.5" r="6.5" fill="#1E293B" stroke="#0F172A" stroke-width="1.8"/>
      <circle cx="-14.5" cy="15.5" r="2.8" fill="#E2E8F0"/>
      <circle cx="14.5" cy="15.5" r="6.5" fill="#1E293B" stroke="#0F172A" stroke-width="1.8"/>
      <circle cx="14.5" cy="15.5" r="2.8" fill="#E2E8F0"/>
    </g>"""


def icon_factory_x(cx: float, cy: float, s: float = 1.0) -> str:
    """Precision articulated 6-axis industrial robotic arm holding a glowing data node."""
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="26.5" rx="28" ry="5.5" fill="#C4B5FD" fill-opacity="0.48"/>
      <circle cx="0" cy="-1" r="29.5" fill="url(#icoHaloViolet)" stroke="#DDD6FE" stroke-width="1.2"/>
      <!-- Heavy pedestal base -->
      <rect x="-22" y="17.5" width="26" height="6.5" rx="2.2" fill="#334155" stroke="#0F172A" stroke-width="1.8"/>
      <rect x="-17" y="10.5" width="16" height="7.5" rx="2" fill="url(#icoViolet)" stroke="#0F172A" stroke-width="1.8"/>
      <!-- Lower arm segment -->
      <path d="M-12,11 L-17,-6 L-8,-9 L-3,10 Z" fill="url(#icoVioletLight)" stroke="#0F172A" stroke-width="1.8" stroke-linejoin="round"/>
      <!-- Articulated upper arm + wrist (subtle rhythmic micro-nod) -->
      <g transform="translate(-12.5, -7.5)">
        <g class="robot-arm">
          <path d="M-2,-4 L19,-10 L21,-2 L1,4 Z" fill="url(#icoViolet)" stroke="#0F172A" stroke-width="1.8" stroke-linejoin="round"/>
          <!-- Wrist elbow joint -->
          <circle cx="20" cy="-6" r="4.6" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.6"/>
          <circle cx="20" cy="-6" r="1.9" fill="#7C3AED"/>
          <!-- Forearm drop to gripper -->
          <rect x="17.8" y="-2" width="4.4" height="8.5" rx="1.2" fill="#475569" stroke="#0F172A" stroke-width="1.4"/>
          <!-- Twin metallic gripper fingers -->
          <path d="M17.8,6.5 L12.5,11.5 L14.5,16.5" fill="none" stroke="#0F172A" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M22.2,6.5 L27.5,11.5 L25.5,16.5" fill="none" stroke="#0F172A" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
          <!-- Glowing digital-twin node held in gripper -->
          <circle class="robot-node-halo" cx="20" cy="14" r="7.5" fill="#38BDF8" fill-opacity="0.38"/>
          <circle cx="20" cy="14" r="4.4" fill="#38BDF8" stroke="#0F172A" stroke-width="1.4"/>
          <circle cx="18.7" cy="12.7" r="1.3" fill="#FFFFFF"/>
        </g>
      </g>
      <!-- Shoulder & base rotary joints -->
      <circle cx="-12.5" cy="-7.5" r="5.6" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.8"/>
      <circle cx="-12.5" cy="-7.5" r="2.4" fill="#F59E0B"/>
      <circle cx="-9" cy="11.5" r="4.8" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.6"/>
      <circle cx="-9" cy="11.5" r="2.1" fill="#7C3AED"/>
    </g>"""


def icon_aerospace_x(cx: float, cy: float, s: float = 1.0) -> str:
    """Front-3/4 jet turbofan intake cowling with smoothly spinning 8-blade turbine."""
    blades = []
    for i in range(8):
        ang = i * 45
        blades.append(
            f'<path d="M0,0 C4,-5 6,-12 2.5,-17.5 L-2.8,-17.5 C-1,-11 -2,-5 0,0 Z" '
            f'fill="url(#icoBlade)" stroke="#0F172A" stroke-width="0.95" transform="rotate({ang})"/>'
        )
    blades_svg = "".join(blades)
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="27" rx="25" ry="5.5" fill="#C4B5FD" fill-opacity="0.48"/>
      <circle cx="0" cy="-1" r="29.5" fill="url(#icoHaloViolet)" stroke="#DDD6FE" stroke-width="1.2"/>
      <!-- Sleek horizontal wing pylon silhouette behind nacelle -->
      <path d="M-29,-3 L-20,-6 L-20,2 L-29,2 Z" fill="#A78BFA" stroke="#0F172A" stroke-width="1.5" stroke-linejoin="round"/>
      <path d="M29,-3 L20,-6 L20,2 L29,2 Z" fill="#A78BFA" stroke="#0F172A" stroke-width="1.5" stroke-linejoin="round"/>
      <!-- Top engine mount strut -->
      <path d="M-4.5,-26 L4.5,-26 L6,-20 L-6,-20 Z" fill="#6D28D9" stroke="#0F172A" stroke-width="1.5"/>
      <!-- Outer glossy metallic nacelle cowling -->
      <circle cx="0" cy="-0.5" r="22.5" fill="url(#icoNacelle)" stroke="#0F172A" stroke-width="2.0"/>
      <!-- Deep intake interior throat -->
      <circle cx="0" cy="-0.5" r="17.8" fill="#0F172A"/>
      <!-- Smoothly spinning 8-blade titanium fan (+90 deg = exact 2-blade pitch!) -->
      <g transform="translate(0,-0.5)">
        <g class="turbo-fan" data-deg="90">
          {blades_svg}
        </g>
        <!-- Conical nose spinner with crisp white spiral dot -->
        <circle r="5.8" fill="url(#icoViolet)" stroke="#0F172A" stroke-width="1.5"/>
        <circle cx="-1.8" cy="-1.8" r="1.8" fill="#FFFFFF" fill-opacity="0.88"/>
      </g>
      <!-- Outer cowling rim specular arc -->
      <path d="M-16,-13 A20.5,20.5 0 0 1 13,-16" fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" stroke-opacity="0.72"/>
    </g>"""


def icon_energy_x(cx: float, cy: float, s: float = 1.0) -> str:
    """Steel high-voltage transmission lattice pylon with pulsing cyan energy spark waves."""
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="27" rx="26" ry="5.5" fill="#C4B5FD" fill-opacity="0.48"/>
      <circle cx="0" cy="-1" r="29.5" fill="url(#icoHaloViolet)" stroke="#DDD6FE" stroke-width="1.2"/>
      <!-- Pulsing cyan electric field waves -->
      <g class="energy-waves">
        <path d="M-24,-10 C-28,-5 -28,2 -24,7" fill="none" stroke="#06B6D4" stroke-width="2.1" stroke-linecap="round"/>
        <path d="M24,-10 C28,-5 28,2 24,7" fill="none" stroke="#06B6D4" stroke-width="2.1" stroke-linecap="round"/>
        <path d="M-20,-6 C-22.5,-3 -22.5,1 -20,4" fill="none" stroke="#7C3AED" stroke-width="1.7" stroke-linecap="round"/>
        <path d="M20,-6 C22.5,-3 22.5,1 20,4" fill="none" stroke="#7C3AED" stroke-width="1.7" stroke-linecap="round"/>
      </g>
      <!-- Upper & lower cross-arms -->
      <polygon points="-16,-11 0,-15.5 16,-11 13,-8 -13,-8" fill="#6D28D9" stroke="#0F172A" stroke-width="1.6" stroke-linejoin="round"/>
      <polygon points="-20,-1 0,-5.5 20,-1 16,2.2 -16,2.2" fill="#7C3AED" stroke="#0F172A" stroke-width="1.6" stroke-linejoin="round"/>
      <!-- Cyan glowing ceramic insulators -->
      <circle cx="-15.5" cy="-7" r="2.4" fill="#38BDF8" stroke="#0F172A" stroke-width="1.1"/>
      <circle cx="15.5" cy="-7" r="2.4" fill="#38BDF8" stroke="#0F172A" stroke-width="1.1"/>
      <circle cx="-19" cy="3.5" r="2.4" fill="#38BDF8" stroke="#0F172A" stroke-width="1.1"/>
      <circle cx="19" cy="3.5" r="2.4" fill="#38BDF8" stroke="#0F172A" stroke-width="1.1"/>
      <!-- Tapered steel pylon body + X lattice braces -->
      <path d="M-13.5,24 L-3.8,-22 L3.8,-22 L13.5,24" fill="none" stroke="#0F172A" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
      <line x1="-11" y1="14" x2="11" y2="14" stroke="#4C1D95" stroke-width="1.8"/>
      <line x1="-8" y1="4" x2="8" y2="4" stroke="#4C1D95" stroke-width="1.8"/>
      <line x1="-11" y1="14" x2="8" y2="4" stroke="#6D28D9" stroke-width="1.5"/>
      <line x1="11" y1="14" x2="-8" y2="4" stroke="#6D28D9" stroke-width="1.5"/>
      <line x1="-13" y1="23" x2="10.5" y2="14" stroke="#6D28D9" stroke-width="1.5"/>
      <line x1="13" y1="23" x2="-10.5" y2="14" stroke="#6D28D9" stroke-width="1.5"/>
      <!-- Spire tip -->
      <polygon points="0,-27 -4,-21 4,-21" fill="#FDE047" stroke="#0F172A" stroke-width="1.4" stroke-linejoin="round"/>
      <!-- Base pad -->
      <line x1="-18" y1="24" x2="18" y2="24" stroke="#0F172A" stroke-width="2.2" stroke-linecap="round"/>
      <!-- Crisp yellow lightning badge in center -->
      <path d="M1.5,-7 L-4.5,1.8 L0.2,1.8 L-2.2,10 L5.2,0.5 L0.4,0.5 Z" fill="#FDE047" stroke="#0F172A" stroke-width="1.2" stroke-linejoin="round"/>
    </g>"""


def icon_research(cx: float, cy: float, s: float = 1.0) -> str:
    """Modern glass university/lab dome pavilion with orbiting atomic electron above."""
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="27" rx="28" ry="5.5" fill="#FCD34D" fill-opacity="0.45"/>
      <circle cx="0" cy="-1" r="29.5" fill="url(#icoHaloAmber)" stroke="#FDE68A" stroke-width="1.2"/>
      <!-- Floating miniature atomic orbit above dome -->
      <g transform="translate(15, -16)">
        <ellipse rx="10.5" ry="4.4" fill="none" stroke="#0284C7" stroke-width="1.25" transform="rotate(30)"/>
        <ellipse rx="10.5" ry="4.4" fill="none" stroke="#D97706" stroke-width="1.25" transform="rotate(-30)"/>
        <circle r="2.6" fill="#0EA5E9" stroke="#0F172A" stroke-width="0.9"/>
        <circle class="atom-electron" cx="9" cy="0" r="2.0" fill="#F59E0B" stroke="#0F172A" stroke-width="0.7"/>
      </g>
      <!-- Glass lab observatory dome -->
      <path d="M-15,0 C-15,-12 -8.5,-19 0,-19 C8.5,-19 15,-12 15,0 Z" fill="url(#icoLens)" stroke="#0F172A" stroke-width="1.9"/>
      <path d="M-8,-13 C-5,-15.5 -2,-16.5 1,-16.5" fill="none" stroke="#FFFFFF" stroke-width="2.0" stroke-linecap="round"/>
      <!-- Modern concrete + glass laboratory wings -->
      <rect x="-24" y="0" width="48" height="22" rx="2.5" fill="url(#icoMarble)" stroke="#0F172A" stroke-width="1.9"/>
      <rect x="-24" y="0" width="48" height="5.5" rx="1.5" fill="url(#icoGold)" stroke="#0F172A" stroke-width="1.7"/>
      <!-- Luminous lab windows -->
      <rect x="-19.5" y="9" width="8.5" height="9" rx="1.2" fill="#38BDF8" stroke="#0F172A" stroke-width="1.3"/>
      <rect x="11" y="9" width="8.5" height="9" rx="1.2" fill="#38BDF8" stroke="#0F172A" stroke-width="1.3"/>
      <!-- Central arched atrium door -->
      <path d="M-5.5,22 L-5.5,12 A5.5,5.5 0 0 1 5.5,12 L5.5,22 Z" fill="#B45309" stroke="#0F172A" stroke-width="1.5"/>
      <!-- Ground plinth -->
      <rect x="-27" y="21.5" width="54" height="3.8" rx="1.5" fill="#94A3B8" stroke="#0F172A" stroke-width="1.6"/>
    </g>"""


def icon_ot_hardware(cx: float, cy: float, s: float = 1.0) -> str:
    """Sawtooth-roof smart factory building + crisp mini IEC 61406 QR tag badge."""
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="27" rx="28" ry="5.5" fill="#FCD34D" fill-opacity="0.45"/>
      <circle cx="0" cy="-1" r="29.5" fill="url(#icoHaloAmber)" stroke="#FDE68A" stroke-width="1.2"/>
      <!-- Twin smokestack / clean-vent chimney on left -->
      <rect x="-21" y="-22" width="7.5" height="22" rx="1.5" fill="#475569" stroke="#0F172A" stroke-width="1.7"/>
      <rect x="-21" y="-17.5" width="7.5" height="3.4" fill="#F59E0B"/>
      <circle cx="-16" cy="-26" r="2.6" fill="#E2E8F0" stroke="#94A3B8" stroke-width="0.9"/>
      <!-- Classic German sawtooth factory hall -->
      <path d="M-24,22 L-24,-3 L-11,-11 L-11,-3 L3,-11 L3,-3 L18,-11 L18,22 Z"
            fill="url(#icoAmberCard)" stroke="#0F172A" stroke-width="1.95" stroke-linejoin="round"/>
      <!-- Skylight ribbons along sawtooth peaks -->
      <line x1="-21.5" y1="-2.2" x2="-12.5" y2="-8" stroke="#FFFFFF" stroke-width="2.0" stroke-linecap="round" stroke-opacity="0.75"/>
      <line x1="-8.5" y1="-2.2" x2="1.2" y2="-8" stroke="#FFFFFF" stroke-width="2.0" stroke-linecap="round" stroke-opacity="0.75"/>
      <line x1="5.5" y1="-2.2" x2="15.2" y2="-8" stroke="#FFFFFF" stroke-width="2.0" stroke-linecap="round" stroke-opacity="0.75"/>
      <!-- Factory windows & loading bay -->
      <rect x="-19" y="2.5" width="7" height="6" rx="1" fill="#38BDF8" stroke="#0F172A" stroke-width="1.2"/>
      <rect x="-8.5" y="2.5" width="7" height="6" rx="1" fill="#38BDF8" stroke="#0F172A" stroke-width="1.2"/>
      <rect x="2" y="2.5" width="7" height="6" rx="1" fill="#38BDF8" stroke="#0F172A" stroke-width="1.2"/>
      <rect x="-17.5" y="12.5" width="14" height="9.5" rx="1.2" fill="#334155" stroke="#0F172A" stroke-width="1.4"/>
      <line x1="-17" y1="16" x2="-4" y2="16" stroke="#94A3B8" stroke-width="1.0"/>
      <!-- Crisp mini IEC 61406 QR tag floating badge bottom-right -->
      <g transform="translate(15.5, 13.5)">
        <rect x="-10" y="-10" width="20" height="20" rx="3.5" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.75"/>
        <!-- 3 QR finder squares -->
        <rect x="-7" y="-7" width="5.2" height="5.2" fill="none" stroke="#0F172A" stroke-width="1.4"/>
        <rect x="-5.3" y="-5.3" width="1.8" height="1.8" fill="#0F172A"/>
        <rect x="1.8" y="-7" width="5.2" height="5.2" fill="none" stroke="#0F172A" stroke-width="1.4"/>
        <rect x="3.5" y="-5.3" width="1.8" height="1.8" fill="#0F172A"/>
        <rect x="-7" y="1.8" width="5.2" height="5.2" fill="none" stroke="#0F172A" stroke-width="1.4"/>
        <rect x="-5.3" y="3.5" width="1.8" height="1.8" fill="#0F172A"/>
        <!-- QR data dots -->
        <rect x="1.5" y="1.5" width="2.4" height="2.4" fill="#D97706"/>
        <rect x="4.8" y="4.8" width="2.4" height="2.4" fill="#0F172A"/>
        <rect x="4.8" y="1.5" width="2.2" height="2.2" fill="#0F172A"/>
        <rect x="1.5" y="4.8" width="2.2" height="2.2" fill="#0F172A"/>
      </g>
    </g>"""


def icon_it_enablers(cx: float, cy: float, s: float = 1.0) -> str:
    """Gleaming twin cloud-server skyscrapers with luminous floating cloud canopy."""
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="27" rx="28" ry="5.5" fill="#FCD34D" fill-opacity="0.45"/>
      <circle cx="0" cy="-1" r="29.5" fill="url(#icoHaloAmber)" stroke="#FDE68A" stroke-width="1.2"/>
      <!-- Soft luminous cloud canopy behind towers -->
      <path d="M-21,-7 C-25,-7 -27,-10 -26,-13.5 C-25.2,-16.5 -22,-18 -18.5,-17.5 C-16,-22.5 -9,-25 -3.5,-22 C1,-25.5 9.5,-24.5 13,-19.2 C18,-19.8 23,-16.5 23,-11.5 C23,-8.5 20.5,-7 17.5,-7 Z"
            fill="#FFFFFF" stroke="#0F172A" stroke-width="1.75" stroke-linejoin="round"/>
      <!-- Left sleek amber-gold skyscraper -->
      <rect x="-19" y="-11" width="17" height="33" rx="2.5" fill="url(#icoGold)" stroke="#0F172A" stroke-width="1.85"/>
      <rect x="-15.5" y="-6.5" width="4" height="4" rx="0.7" fill="#FFFFFF"/>
      <rect x="-9.5" y="-6.5" width="4" height="4" rx="0.7" fill="#FFFFFF"/>
      <rect x="-15.5" y="0" width="4" height="4" rx="0.7" fill="#FFFFFF"/>
      <rect x="-9.5" y="0" width="4" height="4" rx="0.7" fill="#FEF3C7"/>
      <rect x="-15.5" y="6.5" width="4" height="4" rx="0.7" fill="#FFFFFF"/>
      <rect x="-9.5" y="6.5" width="4" height="4" rx="0.7" fill="#FFFFFF"/>
      <rect x="-13.5" y="14.5" width="6" height="7.5" rx="0.8" fill="#78350F"/>
      <!-- Right taller cobalt glass tower -->
      <rect x="0" y="-16" width="19" height="38" rx="2.5" fill="url(#icoDomeBlue)" stroke="#0F172A" stroke-width="1.9"/>
      <line x1="3" y1="-13" x2="3" y2="19" stroke="#FFFFFF" stroke-opacity="0.32" stroke-width="2.0"/>
      <rect x="4" y="-10.5" width="4.5" height="4.2" rx="0.7" fill="#E0F2FE"/>
      <rect x="11" y="-10.5" width="4.5" height="4.2" rx="0.7" fill="#E0F2FE"/>
      <rect x="4" y="-3.5" width="4.5" height="4.2" rx="0.7" fill="#38BDF8"/>
      <rect x="11" y="-3.5" width="4.5" height="4.2" rx="0.7" fill="#E0F2FE"/>
      <rect x="4" y="3.5" width="4.5" height="4.2" rx="0.7" fill="#E0F2FE"/>
      <rect x="11" y="3.5" width="4.5" height="4.2" rx="0.7" fill="#FDE047"/>
      <rect x="6.5" y="13" width="6.5" height="9" rx="0.8" fill="#1E3A8A"/>
      <!-- Ground line -->
      <line x1="-25" y1="22" x2="25" y2="22" stroke="#0F172A" stroke-width="2.0" stroke-linecap="round"/>
    </g>"""


def icon_integrators(cx: float, cy: float, s: float = 1.0) -> str:
    """Precision compass-gear emblem crossed by a bold upward launch arrow."""
    g_d = gear_path(8, 20.5, 16.0, tooth_frac=0.45, taper=0.09)
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <ellipse cx="0" cy="27.5" rx="25" ry="5.5" fill="#FCD34D" fill-opacity="0.45"/>
      <circle cx="0" cy="-1" r="29.5" fill="url(#icoHaloAmber)" stroke="#FDE68A" stroke-width="1.2"/>
      <!-- Precision amber gear ring -->
      <path d="{g_d}" fill="url(#icoGold)" stroke="#0F172A" stroke-width="1.9" stroke-linejoin="round" transform="translate(-1, 2)"/>
      <circle cx="-1" cy="2" r="12.2" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.6"/>
      <!-- Compass rose crosshair -->
      <line x1="-1" y1="-8.5" x2="-1" y2="12.5" stroke="#CBD5E1" stroke-width="1.2"/>
      <line x1="-11.5" y1="2" x2="9.5" y2="2" stroke="#CBD5E1" stroke-width="1.2"/>
      <!-- Inner slate center dial -->
      <circle cx="-1" cy="2" r="7.2" fill="#FEF3C7" stroke="#D97706" stroke-width="1.2"/>
      <!-- Bold sweeping emerald-cobalt upward launch arrow -->
      <path d="M-12,13 L13,-12" stroke="#0F172A" stroke-width="6.4" stroke-linecap="round"/>
      <path d="M-12,13 L13,-12" stroke="url(#icoLaunch)" stroke-width="3.6" stroke-linecap="round"/>
      <polygon points="18,-17 15,-4 5,-14" fill="#10B981" stroke="#0F172A" stroke-width="1.8" stroke-linejoin="round"/>
      <circle cx="-12" cy="13" r="3.4" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.6"/>
    </g>"""


# ---------------------------------------------------------------------------
# SVG / HTML Builder
# ---------------------------------------------------------------------------

def build_html(reg: Registry) -> str:
    # Dynamic dataset stats
    total_entities = len(reg.ecosystem["entities"])
    total_standards = len(reg.standards["standards"])
    total_oss = len(reg.toolkit["tools"])
    total_citations = len(reg.citations)

    cnt_research = reg.count_district("academia-research", "testbeds-networks")
    cnt_ot = reg.count_district("ot-adopters")
    cnt_it = reg.count_district("it-enablers")
    cnt_si = reg.count_district("consultants-integrators")
    cnt_l4 = cnt_research + cnt_ot + cnt_it + cnt_si

    cnt_ds_mx = reg.count_district("manufacturing-x-dataspaces")
    cnt_ds_sib = reg.count_district("sibling-dataspaces")
    cnt_ds_total = cnt_ds_mx + cnt_ds_sib  # MX + sibling dataspaces (Transfer-X sits in testbeds-networks)
    cnt_ds_more = cnt_ds_total - 4         # dataspaces beyond the 4 featured hubs

    # Sanity-assert expected Layer 4 sums
    n_l4_data = sum(1 for e in reg.ecosystem["entities"] if e["layer"] == "4-ecosystem-apps")
    # ponytail: only the derived check; layout capacity is checked by eye on each render
    assert cnt_l4 == n_l4_data, f"Layer 4 district sum {cnt_l4} != layer field count {n_l4_data}"

    # Resolve all inline citations dynamically via Registry.cite() — NEVER hardcoded!
    c_pol = reg.cite("gov-org-erlass-2025", "gov-pi40")
    c_eu = reg.cite("eu-battery-reg-2023", "eu-espr-2024")
    c_std = reg.cite("sem-eclass-releases", "std-iec-63278-1")

    c_found = reg.cite("gov-zvei-idta-founding")
    c_idta = reg.cite("gov-idta-members", "spec-idta-01001")
    c_opc = reg.cite("std-iec-62541-1", "std-opc-30270")

    c_create = reg.cite("tool-aascw", "tool-aaspe-explorer")
    c_val = reg.cite("tool-aas-test-engines")
    c_host = reg.cite("tool-basyx-site", "tool-faaast-gh")
    c_view = reg.cite("tool-mnestix-gh")

    c_edc = reg.cite("tool-edc", "tool-tractusx-dtr")
    c_proto = reg.cite("bb-dcp-spec", "bb-dsp-spec", "bb-gaia-x")

    c_catena = reg.cite("ds-catena-x")
    c_factory = reg.cite("ds-factory-x")
    c_aero = reg.cite("ds-aerospace-x")
    c_energy = reg.cite("ds-energy-data-x")

    c_hcdp = reg.cite("ds-hcdp")
    c_mds = reg.cite("ds-mds")
    c_rox = reg.cite("ds-rox")
    c_furn = reg.cite("ds-furniture-x")
    c_trans = reg.cite("ds-transfer-x")

    c_life = reg.cite("std-iec-62890")

    # Coordinate constants (1080 x 1350)
    mx = 50.0     # main architecture left edge
    mw = 922.0    # main architecture width (x = 50..972)
    mcx = 511.0   # main horizontal center

    cx_chev = 988.0
    cw_chev = 76.0

    # Tier vertical bands
    t1_y, t1_h = 128.0, 166.0   # 128..294
    t2_y, t2_h = 348.0, 160.0   # 348..508
    t3_y, t3_h = 562.0, 174.0   # 562..736
    # Woven multi-strand exchange loop: 736..824 (88px)
    t4_y, t4_h = 824.0, 188.0   # 824..1012
    t5_y, t5_h = 1068.0, 168.0  # 1068..1236

    # Tier 1 card centers (3 separate floating cards, w=294, gap=20)
    t1_xs = [50.0, 364.0, 678.0]
    t1_w = 294.0
    t1_cxs = [x + t1_w / 2 for x in t1_xs]  # 197, 511, 825

    # Tier 3 card centers (4 workflow cards, w=204, arrow gap=26)
    t3_w = 204.0
    t3_gap = 26.0
    t3_xs = [64.0 + i * (t3_w + t3_gap) for i in range(4)]
    t3_cxs = [x + t3_w / 2 for x in t3_xs]  # 166, 396, 626, 856

    # Tier 4 & 5 card centers (4 wide blocks, w=212, gap=15)
    t4_w = 212.0
    t4_gap = 15.0
    t4_xs = [64.0 + i * (t4_w + t4_gap) for i in range(4)]
    t4_cxs = [x + t4_w / 2 for x in t4_xs]  # 170, 397, 624, 851

    # Graceful ByteByteGo-inspired curved Bézier flow paths
    # Tier 1 -> Hub 1 (511, 348)
    p_t1_0 = f"M {t1_cxs[0]:.1f},{t1_y + t1_h:.1f} C {t1_cxs[0] - 46:.1f},{t1_y + t1_h + 36:.1f} {mcx - 102:.1f},{t2_y - 36:.1f} {mcx:.1f},{t2_y:.1f}"
    p_t1_1 = f"M {t1_cxs[1]:.1f},{t1_y + t1_h:.1f} L {mcx:.1f},{t2_y:.1f}"
    p_t1_2 = f"M {t1_cxs[2]:.1f},{t1_y + t1_h:.1f} C {t1_cxs[2] + 46:.1f},{t1_y + t1_h + 36:.1f} {mcx + 102:.1f},{t2_y - 36:.1f} {mcx:.1f},{t2_y:.1f}"

    # Hub 2 (511, 508) -> Tier 3 (4 port pins at y=562)
    p_t2_0 = f"M {mcx:.1f},{t2_y + t2_h:.1f} C {mcx - 95:.1f},{t2_y + t2_h + 36:.1f} {t3_cxs[0] - 52:.1f},{t3_y - 34:.1f} {t3_cxs[0]:.1f},{t3_y:.1f}"
    p_t2_1 = f"M {mcx:.1f},{t2_y + t2_h:.1f} C {mcx - 32:.1f},{t2_y + t2_h + 26:.1f} {t3_cxs[1] - 12:.1f},{t3_y - 26:.1f} {t3_cxs[1]:.1f},{t3_y:.1f}"
    p_t2_2 = f"M {mcx:.1f},{t2_y + t2_h:.1f} C {mcx + 32:.1f},{t2_y + t2_h + 26:.1f} {t3_cxs[2] + 12:.1f},{t3_y - 26:.1f} {t3_cxs[2]:.1f},{t3_y:.1f}"
    p_t2_3 = f"M {mcx:.1f},{t2_y + t2_h:.1f} C {mcx + 95:.1f},{t2_y + t2_h + 36:.1f} {t3_cxs[3] + 52:.1f},{t3_y - 34:.1f} {t3_cxs[3]:.1f},{t3_y:.1f}"

    # Woven Multi-Strand Exchange Loop between Hub 3 (511, 736) <-> Hub 4 (511, 824)
    w_top = t3_y + t3_h   # 736
    w_bot = t4_y          # 824
    # Downward strands (left & inner-left)
    p_w_dl_out = f"M {mcx:.1f},{w_top:.1f} C {mcx - 94:.1f},{w_top + 10:.1f} {mcx - 94:.1f},{w_bot - 10:.1f} {mcx:.1f},{w_bot:.1f}"
    p_w_dl_in  = f"M {mcx:.1f},{w_top:.1f} C {mcx - 50:.1f},{w_top + 14:.1f} {mcx - 50:.1f},{w_bot - 14:.1f} {mcx:.1f},{w_bot:.1f}"
    # Upward strands (right & inner-right)
    p_w_ur_out = f"M {mcx:.1f},{w_bot:.1f} C {mcx + 94:.1f},{w_bot - 10:.1f} {mcx + 94:.1f},{w_top + 10:.1f} {mcx:.1f},{w_top:.1f}"
    p_w_ur_in  = f"M {mcx:.1f},{w_bot:.1f} C {mcx + 50:.1f},{w_bot - 14:.1f} {mcx + 50:.1f},{w_top + 14:.1f} {mcx:.1f},{w_top:.1f}"
    # S-braid crossing strands
    p_w_braid_d = f"M {mcx:.1f},{w_top:.1f} C {mcx + 28:.1f},{w_top + 28:.1f} {mcx - 28:.1f},{w_bot - 28:.1f} {mcx:.1f},{w_bot:.1f}"
    p_w_braid_u = f"M {mcx:.1f},{w_bot:.1f} C {mcx - 28:.1f},{w_bot - 28:.1f} {mcx + 28:.1f},{w_top + 28:.1f} {mcx:.1f},{w_top:.1f}"

    # Hub 5 (511, 1012) -> Tier 5 (4 port pins at y=1068)
    p_t4_0 = f"M {mcx:.1f},{t4_y + t4_h:.1f} C {mcx - 96:.1f},{t4_y + t4_h + 38:.1f} {t4_cxs[0] - 54:.1f},{t5_y - 36:.1f} {t4_cxs[0]:.1f},{t5_y:.1f}"
    p_t4_1 = f"M {mcx:.1f},{t4_y + t4_h:.1f} C {mcx - 32:.1f},{t4_y + t4_h + 28:.1f} {t4_cxs[1] - 12:.1f},{t5_y - 28:.1f} {t4_cxs[1]:.1f},{t5_y:.1f}"
    p_t4_2 = f"M {mcx:.1f},{t4_y + t4_h:.1f} C {mcx + 32:.1f},{t4_y + t4_h + 28:.1f} {t4_cxs[2] + 12:.1f},{t5_y - 28:.1f} {t4_cxs[2]:.1f},{t5_y:.1f}"
    p_t4_3 = f"M {mcx:.1f},{t4_y + t4_h:.1f} C {mcx + 96:.1f},{t4_y + t4_h + 38:.1f} {t4_cxs[3] + 54:.1f},{t5_y - 36:.1f} {t4_cxs[3]:.1f},{t5_y:.1f}"

    # Left-edge IEC 62890 Lifecycle Feedback Return Arc (Tier 5 left edge -> Tier 2 left edge)
    p_life = "M 50,1152 C 25,1152 24,1136 24,1112 L 24,468 C 24,444 25,428 45,428"

    # Build Footer Citation Key dynamically (3 clean balanced rows covering 100% of used_keys!)
    used_sorted = sorted(reg.used_keys, key=lambda k: reg.key_to_num[k])
    n_cits = len(used_sorted)
    r1 = math.ceil(n_cits / 3)
    r2 = math.ceil((n_cits - r1) / 2)
    rows = [
        used_sorted[:r1],
        used_sorted[r1 : r1 + r2],
        used_sorted[r1 + r2 :],
    ]
    footer_rows_svg = []
    row_ys = [1296.5, 1309.5, 1322.5]
    for ry, rkeys in zip(row_ys, rows):
        spans = []
        for idx_k, k in enumerate(rkeys):
            num = reg.key_to_num[k]
            lbl = esc(reg.short_label(k))
            sep = '<tspan fill="#CBD5E1"> · </tspan>' if idx_k > 0 else ""
            spans.append(
                f'{sep}<tspan font-family="{FONT_MONO}" font-weight="700" fill="#1E293B">[{num}]</tspan>'
                f'<tspan fill="#334155"> {lbl}</tspan>'
            )
        footer_rows_svg.append(
            f'<text x="557" y="{ry:.1f}" text-anchor="middle" font-family="{FONT_SANS}" '
            f'font-size="8.65" font-weight="500">{"".join(spans)}</text>'
        )

    # Inline animated chevron arrows inside Tier 3 (Create -> Validate -> Host -> View)
    t3_arrows_svg = []
    for i in range(3):
        ax = t3_xs[i] + t3_w + t3_gap / 2.0
        ay = 657.0
        t3_arrows_svg.append(f"""
        <g transform="translate({ax:.1f},{ay:.1f})">
          <circle r="11.0" fill="#FFFFFF" stroke="#A7F3D0" stroke-width="1.2"/>
          <path class="t3-chev" data-seq="{i * 2}" d="M-4.6,-5.2 L0.8,0 L-4.6,5.2"
                fill="none" stroke="#059669" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
          <path class="t3-chev" data-seq="{i * 2 + 1}" d="M0.4,-5.2 L5.8,0 L0.4,5.2"
                fill="none" stroke="#10B981" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
        </g>""")

    # Small glowing bead packet helper (static initial pos updated deterministically by JS)
    def packet_svg(path_id: str, cycles: int, offset: float, color: str, halo: str, r: float = 4.4) -> str:
        return (
            f'<g class="packet" data-path="{path_id}" data-cycles="{cycles}" data-offset="{offset:.4f}">'
            f'<circle r="{r * 2.15:.1f}" fill="{halo}" fill-opacity="0.34"/>'
            f'<circle r="{r:.1f}" fill="#FFFFFF" stroke="{color}" stroke-width="2.0"/>'
            f'<circle r="{r * 0.42:.1f}" fill="{color}"/>'
            f"</g>"
        )

    # Right-edge 5 vertical stage chevrons
    chevrons_svg = "".join([
        render_stage_chevron(0, cx_chev, t1_y, cw_chev, t1_h, "GOVERN", "gradChevBlue", "#BFDBFE", "#3B82F6", "1"),
        render_stage_chevron(1, cx_chev, t2_y, cw_chev, t2_h, "STANDARDIZE", "gradChevRose", "#FECDD3", "#F43F5E", "2"),
        render_stage_chevron(2, cx_chev, t3_y, cw_chev, t3_h, "BUILD", "gradChevMint", "#A7F3D0", "#10B981", "3"),
        render_stage_chevron(3, cx_chev, t4_y, cw_chev, t4_h, "EXCHANGE", "gradChevViolet", "#DDD6FE", "#8B5CF6", "4"),
        render_stage_chevron(4, cx_chev, t5_y, cw_chev, t5_h, "ADOPT", "gradChevAmber", "#FDE68A", "#F59E0B", "5"),
    ])

    # Tier 1 cards data
    t1_cards = [
        (
            t1_xs[0], "German Policy", c_pol, "2025 RENAME",
            "BMWE · BMFTR · BMDS", "Plattform Industrie 4.0",
            icon_german_policy(t1_cxs[0], 216, 1.04),
        ),
        (
            t1_xs[1], "EU Digital Laws", c_eu, "6 JTC 24 ENs",
            "ESPR / DPP · Battery Reg", "Data Act · EU CRA",
            icon_eu_laws(t1_cxs[1], 215, 1.07),
        ),
        (
            t1_xs[2], "Core Standards", c_std, "RAMI 4.0 · IRDI",
            "IEC 63278 · ISO 23247", "RAMI 4.0 · ECLASS 17",
            icon_core_standards(t1_cxs[2], 215, 1.07),
        ),
    ]
    t1_svg = []
    for x0, title, cite_txt, pill_txt, sub1, sub2, ico in t1_cards:
        cx_c = x0 + t1_w / 2.0
        t1_svg.append(f"""
        <g filter="url(#shadowTier)">
          <rect x="{x0:.1f}" y="{t1_y:.1f}" width="{t1_w:.1f}" height="{t1_h:.1f}" rx="19"
                fill="url(#gradTierBlue)" stroke="#2563EB" stroke-width="2.2"/>
          <!-- Crisp top inner specular sheen -->
          <path d="M{x0 + 19:.1f},{t1_y + 1.8:.1f} L{x0 + t1_w - 19:.1f},{t1_y + 1.8:.1f}"
                stroke="#FFFFFF" stroke-width="2.2" stroke-opacity="0.88" stroke-linecap="round"/>
        </g>
        {render_tag_pill(pill_txt, x0 + 12, t1_y + 10, "#FFFFFF", "#1D4ED8", "#93C5FD", font_size=8.0, pad_x=6.5)}
        {render_cite_badge(cite_txt, x0 + t1_w - 12, t1_y + 10, "#DBEAFE", "#1E40AF", "#93C5FD", font_size=9.2)}
        <text x="{cx_c:.1f}" y="{t1_y + 45.5:.1f}" text-anchor="middle"
              font-family="{FONT_DISPLAY}" font-size="22.0" font-weight="800" letter-spacing="-0.3" fill="#0B1324">{esc(title)}</text>
        {ico}
        <text x="{cx_c:.1f}" y="{t1_y + 137.5:.1f}" text-anchor="middle"
              font-family="{FONT_SANS}" font-size="13.5" font-weight="700" fill="#1E293B">{esc(sub1)}</text>
        <text x="{cx_c:.1f}" y="{t1_y + 154.5:.1f}" text-anchor="middle"
              font-family="{FONT_SANS}" font-size="12.5" font-weight="500" fill="#475569">{esc(sub2)}</text>
        <!-- Bottom blue port pin -->
        <circle cx="{cx_c:.1f}" cy="{t1_y + t1_h:.1f}" r="7.5" fill="#2563EB" stroke="#FFFFFF" stroke-width="2.6"/>
        """)

    # Tier 3 workflow cards data
    t3_cards = [
        (t3_xs[0], "Create & SDK", c_create, None, "Eclipse AASPE", "AAS Core · AAS4J", icon_create_sdk(t3_cxs[0], 635, 1.02)),
        (t3_xs[1], "Validate", c_val, "PRE-DEPLOY", "aas-test-engines", "58 SMT checks", icon_validate(t3_cxs[1], 635, 1.02)),
        (t3_xs[2], "Host Server", c_host, None, "Eclipse BaSyx v2", "FA³ST Service", icon_host_server(t3_cxs[2], 635, 1.02)),
        (t3_xs[3], "View & Browse", c_view, None, "Eclipse Mnestix", "BaSyx Web UI", icon_view_browse(t3_cxs[3], 635, 1.02)),
    ]
    t3_svg = []
    for i, (x0, title, cite_txt, pill_txt, sub1, sub2, ico) in enumerate(t3_cards):
        cx_c = x0 + t3_w / 2.0
        border_c = "#059669" if pill_txt else "#A7F3D0"
        border_w = "1.7" if pill_txt else "1.25"
        card_fill = "#FFFFFF" if pill_txt else "rgba(255,255,255,0.86)"
        left_tag = (
            render_tag_pill(pill_txt, x0 + 8.5, 596, "#059669", "#FFFFFF", "#047857", font_size=7.5, pad_x=5.6)
            if pill_txt
            else (
                f'<circle cx="{x0 + 18.5:.1f}" cy="604.5" r="8.8" fill="#D1FAE5" stroke="#6EE7B7" stroke-width="1.0"/>'
                f'<text x="{x0 + 18.5:.1f}" y="608.0" text-anchor="middle" font-family="{FONT_NUM}" font-size="10.2" font-weight="700" fill="#065F46">0{i + 1}</text>'
            )
        )
        t3_svg.append(f"""
        <rect x="{x0:.1f}" y="588.5" width="{t3_w:.1f}" height="129.5" rx="14"
              fill="{card_fill}" stroke="{border_c}" stroke-width="{border_w}" filter="url(#shadowSub)"/>
        {left_tag}
        {render_cite_badge(cite_txt, x0 + t3_w - 8.5, 596, "#D1FAE5", "#065F46", "#6EE7B7", font_size=8.9)}
        {ico}
        <text x="{cx_c:.1f}" y="683" text-anchor="middle"
              font-family="{FONT_DISPLAY}" font-size="19.5" font-weight="800" letter-spacing="-0.25" fill="#0B1324">{esc(title)}</text>
        <text x="{cx_c:.1f}" y="699.5" text-anchor="middle"
              font-family="{FONT_SANS}" font-size="12.7" font-weight="700" fill="#1E293B">{esc(sub1)}</text>
        <text x="{cx_c:.1f}" y="713.5" text-anchor="middle"
              font-family="{FONT_SANS}" font-size="11.8" font-weight="500" fill="#475569">{esc(sub2)}</text>
        """)

    # Tier 4 dataspace hub cards data
    t4_cards = [
        (t4_xs[0], "Catena-X", c_catena, True, "Automotive", "1,069 active orgs", icon_catena_x(t4_cxs[0], 893, 1.00)),
        (t4_xs[1], "Factory-X", c_factory, False, "Production", "~€153M lighthouse", icon_factory_x(t4_cxs[1], 893, 1.00)),
        (t4_xs[2], "Aerospace-X", c_aero, False, "Aviation", "~€56M lighthouse", icon_aerospace_x(t4_cxs[2], 893, 1.00)),
        (t4_xs[3], "energy data-X", c_energy, False, "Power Grid · ~€9.5M", f"+{cnt_ds_more} spaces in repo", icon_energy_x(t4_cxs[3], 893, 1.00)),
    ]
    t4_svg = []
    for x0, title, cite_txt, is_live, sub1, sub2, ico in t4_cards:
        cx_c = x0 + t4_w / 2.0
        if is_live:
            badge_l = render_tag_pill("LIVE", x0 + 9, 858, "#ECFDF5", "#047857", "#10B981", dot_color="#10B981", dot_class="live-dot", font_size=8.2, pad_x=6.0)
            card_stroke, card_sw, card_fill = "#10B981", "2.0", "#FFFFFF"
            sub1_col = "#047857"
            cite_bg, cite_fg, cite_bd = "#D1FAE5", "#065F46", "#6EE7B7"
        else:
            badge_l = render_tag_pill("◆ '26", x0 + 9, 858, "#F5F3FF", "#5B21B6", "#C4B5FD", font_size=8.1, pad_x=5.8)
            card_stroke, card_sw, card_fill = "#C4B5FD", "1.25", "rgba(255,255,255,0.86)"
            sub1_col = "#5B21B6"
            cite_bg, cite_fg, cite_bd = "#EDE9FE", "#5B21B6", "#C4B5FD"
        title_sz = 19.0 if len(title) >= 12 else 20.0
        t4_svg.append(f"""
        <rect x="{x0:.1f}" y="850" width="{t4_w:.1f}" height="122" rx="14"
              fill="{card_fill}" stroke="{card_stroke}" stroke-width="{card_sw}" filter="url(#shadowSub)"/>
        {badge_l}
        {render_cite_badge(cite_txt, x0 + t4_w - 9, 858, cite_bg, cite_fg, cite_bd, font_size=9.0)}
        {ico}
        <text x="{cx_c:.1f}" y="938" text-anchor="middle"
              font-family="{FONT_DISPLAY}" font-size="{title_sz:.1f}" font-weight="800" letter-spacing="-0.25" fill="#0B1324">{esc(title)}</text>
        <text x="{cx_c:.1f}" y="953.5" text-anchor="middle"
              font-family="{FONT_SANS}" font-size="12.5" font-weight="700" fill="{sub1_col}">{esc(sub1)}</text>
        <text x="{cx_c:.1f}" y="967.2" text-anchor="middle"
              font-family="{FONT_SANS}" font-size="11.7" font-weight="500" fill="#475569">{esc(sub2)}</text>
        """)

    # Tier 5 ecosystem & applications cards data (counts verified dynamically!)
    t5_cards = [
        (t4_xs[0], "Research", str(cnt_research), None, "Fraunhofer · RWTH", "ARENA2036 · TUM", icon_research(t4_cxs[0], 1139, 1.03)),
        (t4_xs[1], "OT Hardware", str(cnt_ot), None, "Festo · Bosch* · Siemens*", "SICK · TRUMPF · HARTING", icon_ot_hardware(t4_cxs[1], 1139, 1.03)),
        (t4_xs[2], "IT Enablers", str(cnt_it), None, "SAP · Microsoft · XITASO", "Cumulocity · sovity", icon_it_enablers(t4_cxs[2], 1139, 1.03)),
        (t4_xs[3], "Integrators", str(cnt_si), "NEW · C-05", "Accenture · Capgemini", "MHP · msg · Deloitte", icon_integrators(t4_cxs[3], 1139, 1.03)),
    ]
    t5_svg = []
    for x0, title, count_str, pill_txt, sub1, sub2, ico in t5_cards:
        cx_c = x0 + t4_w / 2.0
        left_tag = (
            render_tag_pill(pill_txt, x0 + 9, 1104, "#FEF3C7", "#92400E", "#F59E0B", font_size=7.6, pad_x=5.5)
            if pill_txt
            else ""
        )
        # Bold jewel-amber count pill badge top-right
        bw = 32.0 if len(count_str) >= 2 else 25.0
        bx = x0 + t4_w - 9 - bw
        t5_svg.append(f"""
        <rect x="{x0:.1f}" y="1096" width="{t4_w:.1f}" height="127" rx="14"
              fill="rgba(255,255,255,0.88)" stroke="#FCD34D" stroke-width="1.35" filter="url(#shadowSub)"/>
        {left_tag}
        <rect x="{bx:.1f}" y="1102.5" width="{bw:.1f}" height="20.5" rx="10.2" fill="url(#gradCountAmber)" stroke="#B45309" stroke-width="0.9"/>
        <text x="{bx + bw / 2:.1f}" y="1117.0" text-anchor="middle"
              font-family="{FONT_NUM}" font-size="13.4" font-weight="700" fill="#FFFFFF">{count_str}</text>
        {ico}
        <text x="{cx_c:.1f}" y="1186.5" text-anchor="middle"
              font-family="{FONT_DISPLAY}" font-size="19.6" font-weight="800" letter-spacing="-0.25" fill="#0B1324">{esc(title)}</text>
        <text x="{cx_c:.1f}" y="1203.0" text-anchor="middle"
              font-family="{FONT_SANS}" font-size="12.2" font-weight="700" fill="#1E293B">{esc(sub1)}</text>
        <text x="{cx_c:.1f}" y="1217.5" text-anchor="middle"
              font-family="{FONT_SANS}" font-size="11.5" font-weight="500" fill="#475569">{esc(sub2)}</text>
        """)

    svg_doc = f"""<svg id="poster" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <defs>
    <!-- Faint architectural daylight dot grid (100% static -> zero GIF boiling!) -->
    <pattern id="dotGrid" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="12" cy="12" r="1.05" fill="#CBD5E1" fill-opacity="0.38"/>
    </pattern>

    <!-- Soft studio layered shadows -->
    <filter id="shadowTier" x="-6%" y="-12%" width="112%" height="132%">
      <feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#0F172A" flood-opacity="0.08"/>
      <feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#0F172A" flood-opacity="0.045"/>
    </filter>
    <filter id="shadowCard" x="-12%" y="-8%" width="128%" height="122%">
      <feDropShadow dx="0" dy="5" stdDeviation="6" flood-color="#0F172A" flood-opacity="0.11"/>
    </filter>
    <filter id="shadowSub" x="-6%" y="-8%" width="112%" height="122%">
      <feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#0F172A" flood-opacity="0.055"/>
    </filter>
    <filter id="shadowHeroCard" x="-8%" y="-12%" width="116%" height="132%">
      <feDropShadow dx="0" dy="6" stdDeviation="8" flood-color="#E11D48" flood-opacity="0.16"/>
      <feDropShadow dx="0" dy="2" stdDeviation="2.5" flood-color="#0F172A" flood-opacity="0.06"/>
    </filter>
    <filter id="shadowHub" x="-40%" y="-40%" width="180%" height="180%">
      <feDropShadow dx="0" dy="2.5" stdDeviation="2.5" flood-color="#0F172A" flood-opacity="0.18"/>
    </filter>
    <filter id="shadowPill" x="-8%" y="-20%" width="116%" height="155%">
      <feDropShadow dx="0" dy="4" stdDeviation="5" flood-color="#0F172A" flood-opacity="0.075"/>
    </filter>

    <!-- Top jewel rainbow ribbon & header accent -->
    <linearGradient id="topRibbon" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#2563EB"/>
      <stop offset="25%" stop-color="#E11D48"/>
      <stop offset="50%" stop-color="#059669"/>
      <stop offset="75%" stop-color="#7C3AED"/>
      <stop offset="100%" stop-color="#D97706"/>
    </linearGradient>
    <linearGradient id="heroBar" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#10B981"/>
      <stop offset="55%" stop-color="#06B6D4"/>
      <stop offset="100%" stop-color="#2563EB"/>
    </linearGradient>

    <!-- Canvas soft daylight glow (clean 2-stop radial, subtle so Bayer stays velvety) -->
    <radialGradient id="bgGlow" cx="50%" cy="38%" r="60%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.90"/>
      <stop offset="65%" stop-color="#F3F6FB" stop-opacity="0.25"/>
      <stop offset="100%" stop-color="#E9EFF8" stop-opacity="0.0"/>
    </radialGradient>

    <!-- 5 Jewel-Toned Tier Container Fills -->
    <linearGradient id="gradTierBlue" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#F0F7FF"/>
      <stop offset="100%" stop-color="#E2EFFE"/>
    </linearGradient>
    <linearGradient id="gradTierRose" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FFF5F7"/>
      <stop offset="100%" stop-color="#FFE6EC"/>
    </linearGradient>
    <linearGradient id="gradTierMint" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#EFFDF6"/>
      <stop offset="100%" stop-color="#DFF8EC"/>
    </linearGradient>
    <linearGradient id="gradTierViolet" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#F6F3FF"/>
      <stop offset="100%" stop-color="#EAE2FF"/>
    </linearGradient>
    <linearGradient id="gradTierAmber" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FFFBF0"/>
      <stop offset="100%" stop-color="#FFF2CF"/>
    </linearGradient>

    <!-- 5 Right-Edge Vertical Stage Chevron Gradients -->
    <linearGradient id="gradChevBlue" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#1E3A8A"/>
      <stop offset="50%" stop-color="#2563EB"/>
      <stop offset="100%" stop-color="#1D4ED8"/>
    </linearGradient>
    <linearGradient id="gradChevRose" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#881337"/>
      <stop offset="50%" stop-color="#E11D48"/>
      <stop offset="100%" stop-color="#BE123C"/>
    </linearGradient>
    <linearGradient id="gradChevMint" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#064E3B"/>
      <stop offset="50%" stop-color="#059669"/>
      <stop offset="100%" stop-color="#047857"/>
    </linearGradient>
    <linearGradient id="gradChevViolet" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#4C1D95"/>
      <stop offset="50%" stop-color="#7C3AED"/>
      <stop offset="100%" stop-color="#6D28D9"/>
    </linearGradient>
    <linearGradient id="gradChevAmber" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#78350F"/>
      <stop offset="50%" stop-color="#D97706"/>
      <stop offset="100%" stop-color="#B45309"/>
    </linearGradient>
    <linearGradient id="gradChevSheen" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.48"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>

    <!-- Pipe gradients -->
    <linearGradient id="gradPipeV2A" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#7C3AED"/>
      <stop offset="100%" stop-color="#D97706"/>
    </linearGradient>
    <linearGradient id="gradPipeM2V" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#059669"/>
      <stop offset="50%" stop-color="#0EA5E9"/>
      <stop offset="100%" stop-color="#7C3AED"/>
    </linearGradient>
    <linearGradient id="gradLifeArc" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" stop-color="#D97706"/>
      <stop offset="50%" stop-color="#7C3AED"/>
      <stop offset="100%" stop-color="#E11D48"/>
    </linearGradient>
    <linearGradient id="gradCountAmber" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#F59E0B"/>
      <stop offset="100%" stop-color="#D97706"/>
    </linearGradient>

    <!-- Hub jewel cores -->
    <radialGradient id="coreBlue" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#93C5FD"/><stop offset="100%" stop-color="#1D4ED8"/>
    </radialGradient>
    <radialGradient id="coreRose" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#FDA4AF"/><stop offset="100%" stop-color="#BE123C"/>
    </radialGradient>
    <radialGradient id="coreMint" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#6EE7B7"/><stop offset="100%" stop-color="#047857"/>
    </radialGradient>
    <radialGradient id="coreViolet" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#C4B5FD"/><stop offset="100%" stop-color="#6D28D9"/>
    </radialGradient>
    <radialGradient id="coreAmber" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#FDE68A"/><stop offset="100%" stop-color="#B45309"/>
    </radialGradient>

    <!-- Bespoke Studio Icon Gradients -->
    <radialGradient id="icoHaloBlue" cx="40%" cy="30%" r="70%">
      <stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#DBEAFE"/>
    </radialGradient>
    <radialGradient id="icoHaloRose" cx="40%" cy="30%" r="70%">
      <stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#FFE4E6"/>
    </radialGradient>
    <radialGradient id="icoHaloMint" cx="40%" cy="30%" r="70%">
      <stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#D1FAE5"/>
    </radialGradient>
    <radialGradient id="icoHaloCatena" cx="40%" cy="30%" r="70%">
      <stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#CCFBF1"/>
    </radialGradient>
    <radialGradient id="icoHaloViolet" cx="40%" cy="30%" r="70%">
      <stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#EDE9FE"/>
    </radialGradient>
    <radialGradient id="icoHaloAmber" cx="40%" cy="30%" r="70%">
      <stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#FEF3C7"/>
    </radialGradient>
    <radialGradient id="icoAasHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#FDA4AF" stop-opacity="0.55"/>
      <stop offset="70%" stop-color="#FFE4E6" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#FFE4E6" stop-opacity="0"/>
    </radialGradient>

    <linearGradient id="icoDomeBlue" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#60A5FA"/><stop offset="55%" stop-color="#2563EB"/><stop offset="100%" stop-color="#1E40AF"/>
    </linearGradient>
    <linearGradient id="icoEuBlue" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#1D4ED8"/><stop offset="100%" stop-color="#1E3A8A"/>
    </linearGradient>
    <linearGradient id="icoCubeTop" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#BFDBFE"/>
    </linearGradient>
    <linearGradient id="icoGold" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FDE047"/><stop offset="55%" stop-color="#F59E0B"/><stop offset="100%" stop-color="#D97706"/>
    </linearGradient>
    <linearGradient id="icoAmberCard" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FDE68A"/><stop offset="100%" stop-color="#F59E0B"/>
    </linearGradient>
    <linearGradient id="icoMarble" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#E2E8F0"/>
    </linearGradient>
    <linearGradient id="icoRose" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FB7185"/><stop offset="55%" stop-color="#E11D48"/><stop offset="100%" stop-color="#9F1239"/>
    </linearGradient>
    <linearGradient id="icoAasLight" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFE4E6"/><stop offset="100%" stop-color="#FDA4AF"/>
    </linearGradient>
    <linearGradient id="icoAasMid" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#F43F5E"/><stop offset="100%" stop-color="#BE123C"/>
    </linearGradient>
    <linearGradient id="icoAasDark" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#BE123C"/><stop offset="100%" stop-color="#881337"/>
    </linearGradient>
    <linearGradient id="icoMint" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#34D399"/><stop offset="55%" stop-color="#059669"/><stop offset="100%" stop-color="#047857"/>
    </linearGradient>
    <linearGradient id="icoMintLight" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#6EE7B7"/><stop offset="100%" stop-color="#10B981"/>
    </linearGradient>
    <linearGradient id="icoSlate" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#475569"/><stop offset="100%" stop-color="#1E293B"/>
    </linearGradient>
    <linearGradient id="icoSlateLight" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#E2E8F0"/><stop offset="100%" stop-color="#CBD5E1"/>
    </linearGradient>
    <radialGradient id="icoLens" cx="35%" cy="30%" r="70%">
      <stop offset="0%" stop-color="#E0F2FE"/><stop offset="65%" stop-color="#38BDF8"/><stop offset="100%" stop-color="#0284C7"/>
    </radialGradient>
    <linearGradient id="icoEvBody" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#34D399"/><stop offset="55%" stop-color="#059669"/><stop offset="100%" stop-color="#0F766E"/>
    </linearGradient>
    <linearGradient id="icoViolet" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#A78BFA"/><stop offset="55%" stop-color="#7C3AED"/><stop offset="100%" stop-color="#5B21B6"/>
    </linearGradient>
    <linearGradient id="icoVioletLight" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#DDD6FE"/><stop offset="100%" stop-color="#8B5CF6"/>
    </linearGradient>
    <linearGradient id="icoNacelle" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#F8FAFC"/><stop offset="55%" stop-color="#CBD5E1"/><stop offset="100%" stop-color="#64748B"/>
    </linearGradient>
    <linearGradient id="icoBlade" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#E2E8F0"/><stop offset="100%" stop-color="#64748B"/>
    </linearGradient>
    <linearGradient id="icoLaunch" x1="0%" y1="100%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#2563EB"/><stop offset="100%" stop-color="#10B981"/>
    </linearGradient>
  </defs>

  <!-- =================================================================== -->
  <!-- 1. LUMINOUS STUDIO DAYLIGHT CANVAS (100% STATIC)                    -->
  <!-- =================================================================== -->
  <rect width="{W}" height="{H}" fill="#F3F6FB"/>
  <rect width="{W}" height="{H}" fill="url(#bgGlow)"/>
  <rect width="{W}" height="{H}" fill="url(#dotGrid)"/>
  <!-- Top 6px multi-hue jewel accent ribbon -->
  <rect x="0" y="0" width="{W}" height="6" fill="url(#topRibbon)"/>
  <!-- Bottom crisp 4px jewel accent bar -->
  <rect x="0" y="{H - 4}" width="{W}" height="4" fill="url(#topRibbon)" fill-opacity="0.85"/>

  <!-- =================================================================== -->
  <!-- 2. EDITORIAL HEADER BAND                                            -->
  <!-- =================================================================== -->
  <g id="header">
    <!-- Iconic emerald-teal vertical rounded accent pill (homage to reference!) -->
    <rect x="50" y="25" width="12" height="68" rx="6" fill="url(#heroBar)"/>
    <!-- Hero Title (44.5px Heavy #0B1324 — razor sharp even at 400px phone width!) -->
    <text x="76" y="65" font-family="{FONT_DISPLAY}" font-size="44.5" font-weight="800"
          letter-spacing="-0.85" fill="#0B1324">German Digital Twin Ecosystem</text>
    <!-- Crisp subtitle -->
    <text x="76" y="91" font-family="{FONT_SANS}" font-size="15.2" font-weight="500"
          letter-spacing="0.1" fill="#475569">Federated Industrial Architecture  ·  Open Standards  ·  <tspan font-weight="700" fill="#1E293B">{total_citations} Verified Citations</tspan></text>

    <!-- Sleek top-right v2.0 · DEC 2026 live badge pill -->
    <g filter="url(#shadowPill)">
      <rect x="854" y="29" width="210" height="40" rx="20" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.4"/>
      <circle class="hdr-live-ring" cx="878" cy="49" r="5" fill="none" stroke="#10B981" stroke-width="1.8" opacity="0.65"/>
      <circle cx="878" cy="49" r="4.6" fill="#10B981"/>
      <text x="971" y="53.3" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.6" font-weight="700"
            letter-spacing="0.15" fill="#0F172A"><tspan fill="#059669">LIVE</tspan><tspan font-family="{FONT_SANS}" fill="#94A3B8"> · </tspan>v2.0<tspan font-family="{FONT_SANS}" fill="#94A3B8"> · </tspan>DEC 2026</text>
    </g>
    <text x="1062" y="88" text-anchor="end" font-family="{FONT_MONO}" font-size="9.0" font-weight="600"
          letter-spacing="0.8" fill="#64748B">AAS v3.2 · MANUFACTURING-X</text>

    <!-- Delicate architectural rule -->
    <line x1="50" y1="107" x2="1064" y2="107" stroke="#CBD5E1" stroke-width="1.0" stroke-opacity="0.75"/>
  </g>

  <!-- =================================================================== -->
  <!-- 3. LEFT-EDGE LIFECYCLE FEEDBACK RETURN ARC (IEC 62890)              -->
  <!-- =================================================================== -->
  <g id="lifecycle-arc">
    <!-- Soft outer glow rail -->
    <path d="{p_life}" fill="none" stroke="url(#gradLifeArc)" stroke-width="6.5" stroke-opacity="0.14" stroke-linecap="round"/>
    <!-- Base crisp rail -->
    <path d="{p_life}" fill="none" stroke="url(#gradLifeArc)" stroke-width="2.2" stroke-opacity="0.45" stroke-linecap="round"/>
    <!-- Animated upward marching-ants dash -->
    <path id="path-life" class="march" data-period="18" data-cycles="10" data-dir="1"
          d="{p_life}" fill="none" stroke="url(#gradLifeArc)" stroke-width="2.4"
          stroke-dasharray="7 11" stroke-linecap="round"/>
    <!-- Departure pin on Tier 5 left edge -->
    <circle cx="50" cy="1152" r="5.5" fill="#D97706" stroke="#FFFFFF" stroke-width="2.0"/>
    <!-- Crisp arrowhead entering Tier 2 left edge -->
    <polygon points="50,428 40,422.5 40,433.5" fill="#E11D48"/>
    <!-- 2 climbing glowing telemetry orbs (rendered behind vertical pill label) -->
    <g class="life-orb" data-offset="0.0">
      <circle class="life-orb-halo" r="9.5" fill="#D97706" fill-opacity="0.36"/>
      <circle class="life-orb-ring" r="4.6" fill="#FFFFFF" stroke="#D97706" stroke-width="2.0"/>
      <circle class="life-orb-core" r="2.0" fill="#D97706"/>
    </g>
    <g class="life-orb" data-offset="0.5">
      <circle class="life-orb-halo" r="9.5" fill="#E11D48" fill-opacity="0.36"/>
      <circle class="life-orb-ring" r="4.6" fill="#FFFFFF" stroke="#E11D48" stroke-width="2.0"/>
      <circle class="life-orb-core" r="2.0" fill="#E11D48"/>
    </g>
    <!-- Clean rotated vertical label pill sitting smoothly over arc -->
    <g transform="translate(24, 790) rotate(-90)">
      <rect x="-136" y="-11" width="272" height="22" rx="11" fill="#FFFFFF" fill-opacity="0.94" stroke="#FDA4AF" stroke-width="1.2"/>
      <text x="0" y="3.3" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.9" font-weight="700"
            letter-spacing="0.5" fill="#881337">IEC 62890 <tspan font-family="{FONT_SANS}" fill="#E11D48">·</tspan> INSTANCE <tspan font-family="{FONT_SANS}" font-size="10.2" font-weight="800" fill="#E11D48">→</tspan> TYPE {esc(c_life)}</text>
    </g>
  </g>

  <!-- =================================================================== -->
  <!-- 4. INTER-TIER CURVED BÉZIER FLOW PIPES & WOVEN EXCHANGE LOOP        -->
  <!-- =================================================================== -->
  <g id="flow-pipes">
    <!-- 4A. Tier 1 -> Hub 1 (3 Sky-Cobalt Bézier splines) -->
    <g>
      <path d="{p_t1_0}" fill="none" stroke="#2563EB" stroke-width="6.5" stroke-opacity="0.11" stroke-linecap="round"/>
      <path d="{p_t1_1}" fill="none" stroke="#2563EB" stroke-width="6.5" stroke-opacity="0.11" stroke-linecap="round"/>
      <path d="{p_t1_2}" fill="none" stroke="#2563EB" stroke-width="6.5" stroke-opacity="0.11" stroke-linecap="round"/>
      <path d="{p_t1_0}" fill="none" stroke="#1D4ED8" stroke-width="2.5" stroke-opacity="0.45"/>
      <path d="{p_t1_1}" fill="none" stroke="#1D4ED8" stroke-width="2.5" stroke-opacity="0.45"/>
      <path d="{p_t1_2}" fill="none" stroke="#1D4ED8" stroke-width="2.5" stroke-opacity="0.45"/>
      <path id="p-t1-0" class="march" data-period="18" data-cycles="5" data-dir="1" d="{p_t1_0}" fill="none" stroke="#3B82F6" stroke-width="2.6" stroke-dasharray="7 11" stroke-linecap="round"/>
      <path id="p-t1-1" class="march" data-period="18" data-cycles="3" data-dir="1" d="{p_t1_1}" fill="none" stroke="#3B82F6" stroke-width="2.6" stroke-dasharray="7 11" stroke-linecap="round"/>
      <path id="p-t1-2" class="march" data-period="18" data-cycles="5" data-dir="1" d="{p_t1_2}" fill="none" stroke="#3B82F6" stroke-width="2.6" stroke-dasharray="7 11" stroke-linecap="round"/>
    </g>

    <!-- 4B. Hub 2 -> Tier 3 (4 Coral-Rose Bézier splines) -->
    <g>
      <path d="{p_t2_0}" fill="none" stroke="#E11D48" stroke-width="6.5" stroke-opacity="0.11" stroke-linecap="round"/>
      <path d="{p_t2_1}" fill="none" stroke="#E11D48" stroke-width="6.5" stroke-opacity="0.11" stroke-linecap="round"/>
      <path d="{p_t2_2}" fill="none" stroke="#E11D48" stroke-width="6.5" stroke-opacity="0.11" stroke-linecap="round"/>
      <path d="{p_t2_3}" fill="none" stroke="#E11D48" stroke-width="6.5" stroke-opacity="0.11" stroke-linecap="round"/>
      <path d="{p_t2_0}" fill="none" stroke="#BE123C" stroke-width="2.4" stroke-opacity="0.44"/>
      <path d="{p_t2_1}" fill="none" stroke="#BE123C" stroke-width="2.4" stroke-opacity="0.44"/>
      <path d="{p_t2_2}" fill="none" stroke="#BE123C" stroke-width="2.4" stroke-opacity="0.44"/>
      <path d="{p_t2_3}" fill="none" stroke="#BE123C" stroke-width="2.4" stroke-opacity="0.44"/>
      <path id="p-t2-0" class="march" data-period="18" data-cycles="5" data-dir="1" d="{p_t2_0}" fill="none" stroke="#F43F5E" stroke-width="2.5" stroke-dasharray="7 11" stroke-linecap="round"/>
      <path id="p-t2-1" class="march" data-period="18" data-cycles="4" data-dir="1" d="{p_t2_1}" fill="none" stroke="#F43F5E" stroke-width="2.5" stroke-dasharray="7 11" stroke-linecap="round"/>
      <path id="p-t2-2" class="march" data-period="18" data-cycles="4" data-dir="1" d="{p_t2_2}" fill="none" stroke="#F43F5E" stroke-width="2.5" stroke-dasharray="7 11" stroke-linecap="round"/>
      <path id="p-t2-3" class="march" data-period="18" data-cycles="5" data-dir="1" d="{p_t2_3}" fill="none" stroke="#F43F5E" stroke-width="2.5" stroke-dasharray="7 11" stroke-linecap="round"/>
    </g>

    <!-- 4C. Iconic Woven Multi-Strand Exchange Loop (Tier 3 <-> Tier 4) -->
    <g id="woven-loop">
      <!-- Subtle circular luminous aura behind woven loop -->
      <ellipse cx="{mcx:.1f}" cy="{(w_top + w_bot) / 2:.1f}" rx="86" ry="42" fill="#E0F2FE" fill-opacity="0.38"/>
      <!-- Delicate leader lines to flanking protocol pills -->
      <line x1="406" y1="780" x2="438" y2="780" stroke="#059669" stroke-width="1.6" stroke-dasharray="3 3" stroke-opacity="0.65"/>
      <circle cx="439" cy="780" r="3.2" fill="#059669"/>
      <line x1="584" y1="780" x2="616" y2="780" stroke="#7C3AED" stroke-width="1.6" stroke-dasharray="3 3" stroke-opacity="0.65"/>
      <circle cx="583" cy="780" r="3.2" fill="#7C3AED"/>

      <!-- Center vertical spine -->
      <line x1="{mcx:.1f}" y1="{w_top:.1f}" x2="{mcx:.1f}" y2="{w_bot:.1f}" stroke="url(#gradPipeM2V)" stroke-width="2.2" stroke-opacity="0.55"/>

      <!-- Glow halos for intersecting loops -->
      <path d="{p_w_dl_out}" fill="none" stroke="#0EA5E9" stroke-width="6" stroke-opacity="0.14"/>
      <path d="{p_w_ur_out}" fill="none" stroke="#7C3AED" stroke-width="6" stroke-opacity="0.14"/>
      <path d="{p_w_dl_in}" fill="none" stroke="#059669" stroke-width="5" stroke-opacity="0.14"/>
      <path d="{p_w_ur_in}" fill="none" stroke="#06B6D4" stroke-width="5" stroke-opacity="0.14"/>

      <!-- Crisp base ellipses & cross-braid strands -->
      <path d="{p_w_dl_out}" fill="none" stroke="#0284C7" stroke-width="2.3" stroke-opacity="0.52"/>
      <path d="{p_w_ur_out}" fill="none" stroke="#6D28D9" stroke-width="2.3" stroke-opacity="0.52"/>
      <path d="{p_w_dl_in}" fill="none" stroke="#059669" stroke-width="2.2" stroke-opacity="0.55"/>
      <path d="{p_w_ur_in}" fill="none" stroke="#0891B2" stroke-width="2.2" stroke-opacity="0.55"/>
      <path d="{p_w_braid_d}" fill="none" stroke="#10B981" stroke-width="1.6" stroke-opacity="0.45"/>
      <path d="{p_w_braid_u}" fill="none" stroke="#8B5CF6" stroke-width="1.6" stroke-opacity="0.45"/>

      <!-- Marching-ants animated strands (left/braid-d DOWN, right/braid-u UP) -->
      <path id="p-w-dl-out" class="march" data-period="16" data-cycles="4" data-dir="1" d="{p_w_dl_out}" fill="none" stroke="#38BDF8" stroke-width="2.4" stroke-dasharray="6 10" stroke-linecap="round"/>
      <path id="p-w-dl-in" class="march" data-period="16" data-cycles="3" data-dir="1" d="{p_w_dl_in}" fill="none" stroke="#10B981" stroke-width="2.3" stroke-dasharray="6 10" stroke-linecap="round"/>
      <path id="p-w-ur-out" class="march" data-period="16" data-cycles="4" data-dir="1" d="{p_w_ur_out}" fill="none" stroke="#8B5CF6" stroke-width="2.4" stroke-dasharray="6 10" stroke-linecap="round"/>
      <path id="p-w-ur-in" class="march" data-period="16" data-cycles="3" data-dir="1" d="{p_w_ur_in}" fill="none" stroke="#06B6D4" stroke-width="2.3" stroke-dasharray="6 10" stroke-linecap="round"/>
      <path id="p-w-bd" d="{p_w_braid_d}" fill="none" stroke="none"/>
      <path id="p-w-bu" d="{p_w_braid_u}" fill="none" stroke="none"/>

      <!-- Bidirectional micro labels flanking loop (crisp sans arrows!) -->
      <rect x="336" y="739.5" width="84" height="14.5" rx="7.2" fill="#ECFDF5" stroke="#A7F3D0" stroke-width="0.8"/>
      <text x="378" y="749.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.9" font-weight="700" fill="#047857"><tspan font-family="{FONT_SANS}" font-size="9.4" font-weight="800">↓</tspan> AAS / SMT</text>
      <rect x="602" y="739.5" width="114" height="14.5" rx="7.2" fill="#F5F3FF" stroke="#DDD6FE" stroke-width="0.8"/>
      <text x="659" y="749.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.9" font-weight="700" fill="#5B21B6"><tspan font-family="{FONT_SANS}" font-size="9.4" font-weight="800">↑</tspan> SOVEREIGN DATA</text>

      <!-- Left airy protocol pill: Eclipse EDC · Tractus-X -->
      <g filter="url(#shadowPill)">
        <rect x="116" y="757" width="290" height="46" rx="23" fill="#FFFFFF" stroke="#10B981" stroke-width="1.8"/>
        <circle cx="141" cy="780" r="13.5" fill="#D1FAE5" stroke="#059669" stroke-width="1.3"/>
        <!-- Mini plug/connector glyph -->
        <path d="M135.5,780 L146.5,780 M142.5,775.8 L146.8,780 L142.5,784.2" fill="none" stroke="#047857" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="135.5" cy="780" r="2.2" fill="#047857"/>
        <text x="163" y="776.5" font-family="{FONT_DISPLAY}" font-size="14.2" font-weight="800" fill="#0B1324">Eclipse EDC · Tractus-X</text>
        <text x="163" y="792.2" font-family="{FONT_MONO}" font-size="9.6" font-weight="600" fill="#047857">Connectors &amp; DTR  {esc(c_edc)}</text>
      </g>

      <!-- Right airy protocol pill: DSP · DCP · Gaia-X 3.0 -->
      <g filter="url(#shadowPill)">
        <rect x="616" y="757" width="290" height="46" rx="23" fill="#FFFFFF" stroke="#8B5CF6" stroke-width="1.8"/>
        <circle cx="641" cy="780" r="13.5" fill="#EDE9FE" stroke="#7C3AED" stroke-width="1.3"/>
        <!-- Mini trust shield glyph -->
        <path d="M641,772.5 L647.5,775.2 L647.5,780.5 C647.5,784.2 644.6,786.8 641,788 C637.4,786.8 634.5,784.2 634.5,780.5 L634.5,775.2 Z"
              fill="#7C3AED" stroke="#4C1D95" stroke-width="1.0" stroke-linejoin="round"/>
        <path d="M638.4,780.2 L640.3,782.1 L643.8,778.3" fill="none" stroke="#FFFFFF" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
        <text x="663" y="776.5" font-family="{FONT_DISPLAY}" font-size="14.2" font-weight="800" fill="#0B1324">DSP · DCP · Gaia-X 3.0</text>
        <text x="663" y="792.2" font-family="{FONT_MONO}" font-size="9.6" font-weight="600" fill="#6D28D9">Trust Protocols  {esc(c_proto)}</text>
      </g>
    </g>

    <!-- 4D. Hub 5 -> Tier 5 (4 Violet->Amber Bézier splines) -->
    <g>
      <path d="{p_t4_0}" fill="none" stroke="url(#gradPipeV2A)" stroke-width="6.5" stroke-opacity="0.11" stroke-linecap="round"/>
      <path d="{p_t4_1}" fill="none" stroke="url(#gradPipeV2A)" stroke-width="6.5" stroke-opacity="0.11" stroke-linecap="round"/>
      <path d="{p_t4_2}" fill="none" stroke="url(#gradPipeV2A)" stroke-width="6.5" stroke-opacity="0.11" stroke-linecap="round"/>
      <path d="{p_t4_3}" fill="none" stroke="url(#gradPipeV2A)" stroke-width="6.5" stroke-opacity="0.11" stroke-linecap="round"/>
      <path d="{p_t4_0}" fill="none" stroke="url(#gradPipeV2A)" stroke-width="2.4" stroke-opacity="0.48"/>
      <path d="{p_t4_1}" fill="none" stroke="url(#gradPipeV2A)" stroke-width="2.4" stroke-opacity="0.48"/>
      <path d="{p_t4_2}" fill="none" stroke="url(#gradPipeV2A)" stroke-width="2.4" stroke-opacity="0.48"/>
      <path d="{p_t4_3}" fill="none" stroke="url(#gradPipeV2A)" stroke-width="2.4" stroke-opacity="0.48"/>
      <path id="p-t4-0" class="march" data-period="18" data-cycles="5" data-dir="1" d="{p_t4_0}" fill="none" stroke="#F59E0B" stroke-width="2.4" stroke-dasharray="7 11" stroke-linecap="round"/>
      <path id="p-t4-1" class="march" data-period="18" data-cycles="4" data-dir="1" d="{p_t4_1}" fill="none" stroke="#F59E0B" stroke-width="2.4" stroke-dasharray="7 11" stroke-linecap="round"/>
      <path id="p-t4-2" class="march" data-period="18" data-cycles="4" data-dir="1" d="{p_t4_2}" fill="none" stroke="#F59E0B" stroke-width="2.4" stroke-dasharray="7 11" stroke-linecap="round"/>
      <path id="p-t4-3" class="march" data-period="18" data-cycles="5" data-dir="1" d="{p_t4_3}" fill="none" stroke="#F59E0B" stroke-width="2.4" stroke-dasharray="7 11" stroke-linecap="round"/>
    </g>
  </g>

  <!-- =================================================================== -->
  <!-- 5. TIER 1 — POLICY, LAWS & STANDARDS (Sky Cobalt)                   -->
  <!-- =================================================================== -->
  <g id="tier-1">
    <text x="54" y="121" font-family="{FONT_MONO}" font-size="9.5" font-weight="700"
          letter-spacing="1.25" fill="#1D4ED8">01 · POLICY, LAWS &amp; STANDARDS</text>
    <text x="968" y="121" text-anchor="end" font-family="{FONT_MONO}" font-size="8.6" font-weight="600"
          letter-spacing="0.6" fill="#64748B">REGULATORY &amp; SEMANTIC BEDROCK · 17 ACTORS</text>
    {"".join(t1_svg)}
  </g>

  <!-- =================================================================== -->
  <!-- 6. TIER 2 — CORE GOVERNANCE & AAS v3.2 (Coral-Rose)                 -->
  <!-- =================================================================== -->
  <g id="tier-2">
    <g filter="url(#shadowTier)">
      <rect x="{mx:.1f}" y="{t2_y:.1f}" width="{mw:.1f}" height="{t2_h:.1f}" rx="20"
            fill="url(#gradTierRose)" stroke="#E11D48" stroke-width="2.2"/>
      <path d="M{mx + 20:.1f},{t2_y + 1.8:.1f} L{mx + mw - 20:.1f},{t2_y + 1.8:.1f}"
            stroke="#FFFFFF" stroke-width="2.2" stroke-opacity="0.88" stroke-linecap="round"/>
    </g>
    <!-- Tier 2 eyebrow inside top rim (left & right of Hub 1!) -->
    <text x="68" y="366.5" font-family="{FONT_MONO}" font-size="9.3" font-weight="700"
          letter-spacing="1.2" fill="#BE123C">02 · CORE GOVERNANCE &amp; AAS v3.2</text>
    <text x="954" y="366.5" text-anchor="end" font-family="{FONT_MONO}" font-size="8.5" font-weight="600"
          letter-spacing="0.55" fill="#9F1239" fill-opacity="0.78">OPEN USER ASSOCIATION · VR 16747</text>

    <!-- 2A. Founding Bodies (left) — ends at y=488 so Hub 2 (508) clears cleanly! -->
    <rect x="64" y="373" width="276" height="115" rx="14"
          fill="rgba(255,255,255,0.80)" stroke="#FDA4AF" stroke-width="1.25" filter="url(#shadowSub)"/>
    {render_cite_badge(c_found, 331, 380.5, "#FFE4E6", "#9F1239", "#FDA4AF", font_size=9.1)}
    {icon_founding_bodies(106.5, 430.5, 1.04)}
    <text x="148" y="416.5" font-family="{FONT_DISPLAY}" font-size="19.8" font-weight="800"
          letter-spacing="-0.25" fill="#0B1324">Founding Bodies</text>
    <text x="148" y="436.0" font-family="{FONT_SANS}" font-size="13.2" font-weight="700"
          fill="#1E293B">ZVEI · VDMA · Bitkom</text>
    <text x="148" y="452.5" font-family="{FONT_SANS}" font-size="12.1" font-weight="500"
          fill="#475569">+ 20 founding companies</text>
    {render_tag_pill("23 FOUNDERS · 2020", 148, 463.5, "#FFF1F2", "#9F1239", "#FDA4AF", font_size=7.6, pad_x=6.0)}

    <!-- Subtle connecting horizontal arrows into center IDTA centerpiece -->
    <path d="M342,430.5 L353,430.5 M349.5,427.0 L353.2,430.5 L349.5,434.0" fill="none" stroke="#E11D48" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" stroke-opacity="0.78"/>
    <path d="M680,430.5 L669,430.5 M672.5,427.0 L668.8,430.5 L672.5,434.0" fill="none" stroke="#E11D48" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" stroke-opacity="0.78"/>

    <!-- 2B. IDTA & AAS v3.2 (ELEVATED FLAGSHIP CENTER CARD!) -->
    <g filter="url(#shadowHeroCard)">
      <rect x="356" y="371.5" width="310" height="116.5" rx="15"
            fill="#FFFFFF" stroke="#E11D48" stroke-width="2.2"/>
    </g>
    {render_cite_badge(c_idta, 656.5, 379.5, "#FFE4E6", "#9F1239", "#FB7185", font_size=9.1)}
    {icon_idta_aas(403.5, 430.0, 1.09)}
    <text x="448" y="416.0" font-family="{FONT_DISPLAY}" font-size="21.4" font-weight="800"
          letter-spacing="-0.3" fill="#0B1324">IDTA &amp; AAS v3.2</text>
    <text x="448" y="435.5" font-family="{FONT_SANS}" font-size="13.0" font-weight="700"
          fill="#1E293B">142 Members · 58 Templates</text>
    <text x="448" y="452.2" font-family="{FONT_SANS}" font-size="12.1" font-weight="500"
          fill="#475569">Nameplate · PCF · DPP</text>
    {render_tag_pill("CORE HUB · METAMODEL", 448, 463.5, "#E11D48", "#FFFFFF", "#BE123C", font_size=7.5, pad_x=6.4)}

    <!-- 2C. OPC UA Bridge (right) -->
    <rect x="682" y="373" width="276" height="115" rx="14"
          fill="rgba(255,255,255,0.80)" stroke="#FDA4AF" stroke-width="1.25" filter="url(#shadowSub)"/>
    {render_cite_badge(c_opc, 949, 380.5, "#FFE4E6", "#9F1239", "#FDA4AF", font_size=9.0)}
    {icon_opc_bridge(724.5, 430.5, 1.04)}
    <text x="766" y="416.5" font-family="{FONT_DISPLAY}" font-size="19.8" font-weight="800"
          letter-spacing="-0.25" fill="#0B1324">OPC UA Bridge</text>
    <text x="766" y="436.0" font-family="{FONT_SANS}" font-size="13.2" font-weight="700"
          fill="#1E293B">IEC 62541 · I4AAS</text>
    <text x="766" y="452.5" font-family="{FONT_SANS}" font-size="11.8" font-weight="500"
          fill="#475569">Modeling, Security &amp; Comm</text>
    {render_tag_pill("OPC 30270 · UMATI", 766, 463.5, "#FFF1F2", "#9F1239", "#FDA4AF", font_size=7.6, pad_x=6.0)}
  </g>

  <!-- =================================================================== -->
  <!-- 7. TIER 3 — OPEN-SOURCE TOOLKIT (Mint-Emerald, C-03 Elevated!)      -->
  <!-- =================================================================== -->
  <g id="tier-3">
    <g filter="url(#shadowTier)">
      <rect x="{mx:.1f}" y="{t3_y:.1f}" width="{mw:.1f}" height="{t3_h:.1f}" rx="20"
            fill="url(#gradTierMint)" stroke="#059669" stroke-width="2.2"/>
      <path d="M{mx + 20:.1f},{t3_y + 1.8:.1f} L{mx + mw - 20:.1f},{t3_y + 1.8:.1f}"
            stroke="#FFFFFF" stroke-width="2.2" stroke-opacity="0.88" stroke-linecap="round"/>
    </g>
    <text x="68" y="581" font-family="{FONT_MONO}" font-size="9.3" font-weight="700"
          letter-spacing="1.2" fill="#047857">03 · OPEN-SOURCE TOOLKIT  ·  VALIDATE BEFORE HOST</text>
    <text x="954" y="581" text-anchor="end" font-family="{FONT_MONO}" font-size="8.5" font-weight="600"
          letter-spacing="0.55" fill="#065F46" fill-opacity="0.82">ECLIPSE DIGITAL TWIN · {total_oss} OSS REPOS · C-03</text>

    {"".join(t3_svg)}
    {"".join(t3_arrows_svg)}

    <!-- Top port pins receiving Tier 2 rose splines -->
    <circle cx="{t3_cxs[0]:.1f}" cy="{t3_y:.1f}" r="7.2" fill="#E11D48" stroke="#FFFFFF" stroke-width="2.4"/>
    <circle cx="{t3_cxs[1]:.1f}" cy="{t3_y:.1f}" r="7.2" fill="#E11D48" stroke="#FFFFFF" stroke-width="2.4"/>
    <circle cx="{t3_cxs[2]:.1f}" cy="{t3_y:.1f}" r="7.2" fill="#E11D48" stroke="#FFFFFF" stroke-width="2.4"/>
    <circle cx="{t3_cxs[3]:.1f}" cy="{t3_y:.1f}" r="7.2" fill="#E11D48" stroke="#FFFFFF" stroke-width="2.4"/>
  </g>

  <!-- =================================================================== -->
  <!-- 8. TIER 4 — SOVEREIGN DATASPACES (Royal Violet · Manufacturing-X)   -->
  <!-- =================================================================== -->
  <g id="tier-4">
    <g filter="url(#shadowTier)">
      <rect x="{mx:.1f}" y="{t4_y:.1f}" width="{mw:.1f}" height="{t4_h:.1f}" rx="20"
            fill="url(#gradTierViolet)" stroke="#7C3AED" stroke-width="2.2"/>
      <path d="M{mx + 20:.1f},{t4_y + 1.8:.1f} L{mx + mw - 20:.1f},{t4_y + 1.8:.1f}"
            stroke="#FFFFFF" stroke-width="2.2" stroke-opacity="0.88" stroke-linecap="round"/>
    </g>
    <text x="68" y="843" font-family="{FONT_MONO}" font-size="9.3" font-weight="700"
          letter-spacing="1.2" fill="#5B21B6">04 · SOVEREIGN DATASPACES  ·  MANUFACTURING-X</text>
    <text x="954" y="843" text-anchor="end" font-family="{FONT_MONO}" font-size="8.5" font-weight="600"
          letter-spacing="0.55" fill="#5B21B6" fill-opacity="0.82">EXPLICIT MATURITY TIERS · C-02</text>

    {"".join(t4_svg)}

    <!-- Dual balanced bottom micro-strips flanking Hub 5 (clean 56px center notch at x=483..539!) -->
    <rect x="64" y="979" width="419" height="22" rx="8" fill="#E4DCFF" fill-opacity="0.78" stroke="#C4B5FD" stroke-width="0.95"/>
    <text x="273.5" y="993.4" text-anchor="middle" font-family="{FONT_SANS}" font-size="10.1" font-weight="600" fill="#3B0764">
      <tspan fill="#059669" font-weight="800">●</tspan> Live Production   <tspan fill="#6D28D9" font-weight="800">◆</tspan> Initial Phase Concluded ('26)   <tspan fill="#8B5CF6">·</tspan>   <tspan font-weight="700">27 surveyed</tspan>
    </text>
    <rect x="539" y="979" width="418" height="22" rx="8" fill="#E4DCFF" fill-opacity="0.78" stroke="#C4B5FD" stroke-width="0.95"/>
    <text x="748.0" y="993.4" text-anchor="middle" font-family="{FONT_SANS}" font-size="9.7" font-weight="600" fill="#3B0764">
      <tspan font-weight="700">Also:</tspan> HCDP <tspan font-family="{FONT_MONO}" font-size="8.4" fill="#5B21B6">{esc(c_hcdp)}</tspan> · MDS <tspan font-family="{FONT_MONO}" font-size="8.4" fill="#5B21B6">{esc(c_mds)}</tspan> · RoX <tspan font-family="{FONT_MONO}" font-size="8.4" fill="#5B21B6">{esc(c_rox)}</tspan> · Furniture-X <tspan font-family="{FONT_MONO}" font-size="8.4" fill="#5B21B6">{esc(c_furn)}</tspan> · Transfer-X <tspan font-family="{FONT_MONO}" font-size="8.4" fill="#5B21B6">{esc(c_trans)}</tspan>
    </text>
  </g>

  <!-- =================================================================== -->
  <!-- 9. TIER 5 — ECOSYSTEM & APPLICATIONS (Warm Solar Amber)             -->
  <!-- =================================================================== -->
  <g id="tier-5">
    <g filter="url(#shadowTier)">
      <rect x="{mx:.1f}" y="{t5_y:.1f}" width="{mw:.1f}" height="{t5_h:.1f}" rx="20"
            fill="url(#gradTierAmber)" stroke="#D97706" stroke-width="2.2"/>
      <path d="M{mx + 20:.1f},{t5_y + 1.8:.1f} L{mx + mw - 20:.1f},{t5_y + 1.8:.1f}"
            stroke="#FFFFFF" stroke-width="2.2" stroke-opacity="0.88" stroke-linecap="round"/>
    </g>
    <text x="68" y="1087" font-family="{FONT_MONO}" font-size="9.3" font-weight="700"
          letter-spacing="1.2" fill="#B45309">05 · ECOSYSTEM &amp; APPLICATIONS</text>
    <text x="954" y="1087" text-anchor="end" font-family="{FONT_MONO}" font-size="8.5" font-weight="600"
          letter-spacing="0.55" fill="#92400E" fill-opacity="0.82">{cnt_l4} VERIFIED ACTORS  ·  *DUAL OT+IT</text>

    {"".join(t5_svg)}

    <!-- Top port pins receiving Tier 4 violet->amber splines -->
    <circle cx="{t4_cxs[0]:.1f}" cy="{t5_y:.1f}" r="7.2" fill="#D97706" stroke="#FFFFFF" stroke-width="2.4"/>
    <circle cx="{t4_cxs[1]:.1f}" cy="{t5_y:.1f}" r="7.2" fill="#D97706" stroke="#FFFFFF" stroke-width="2.4"/>
    <circle cx="{t4_cxs[2]:.1f}" cy="{t5_y:.1f}" r="7.2" fill="#D97706" stroke="#FFFFFF" stroke-width="2.4"/>
    <circle cx="{t4_cxs[3]:.1f}" cy="{t5_y:.1f}" r="7.2" fill="#D97706" stroke="#FFFFFF" stroke-width="2.4"/>
  </g>

  <!-- =================================================================== -->
  <!-- 10. ANIMATED GLOWING DATA PACKETS (OVER PIPES, UNDER JUNCTION HUBS) -->
  <!-- =================================================================== -->
  <g id="packets">
    <!-- Tier 1 -> Hub 1 -->
    {packet_svg("p-t1-0", 1, 0.08, "#2563EB", "#60A5FA", 4.3)}
    {packet_svg("p-t1-0", 1, 0.58, "#2563EB", "#60A5FA", 3.9)}
    {packet_svg("p-t1-1", 2, 0.30, "#2563EB", "#60A5FA", 4.3)}
    {packet_svg("p-t1-2", 1, 0.24, "#2563EB", "#60A5FA", 4.3)}
    {packet_svg("p-t1-2", 1, 0.74, "#2563EB", "#60A5FA", 3.9)}

    <!-- Hub 2 -> Tier 3 -->
    {packet_svg("p-t2-0", 1, 0.05, "#E11D48", "#FB7185", 4.2)}
    {packet_svg("p-t2-0", 1, 0.55, "#E11D48", "#FB7185", 3.8)}
    {packet_svg("p-t2-1", 1, 0.28, "#E11D48", "#FB7185", 4.2)}
    {packet_svg("p-t2-2", 1, 0.44, "#E11D48", "#FB7185", 4.2)}
    {packet_svg("p-t2-3", 1, 0.16, "#E11D48", "#FB7185", 4.2)}
    {packet_svg("p-t2-3", 1, 0.66, "#E11D48", "#FB7185", 3.8)}

    <!-- Woven Multi-Strand Exchange Loop (BOTH down & up!) -->
    {packet_svg("p-w-dl-out", 1, 0.10, "#0284C7", "#38BDF8", 4.4)}
    {packet_svg("p-w-dl-out", 1, 0.60, "#0284C7", "#38BDF8", 3.8)}
    {packet_svg("p-w-dl-in", 1, 0.35, "#059669", "#34D399", 4.1)}
    {packet_svg("p-w-ur-out", 1, 0.22, "#7C3AED", "#A78BFA", 4.4)}
    {packet_svg("p-w-ur-out", 1, 0.72, "#7C3AED", "#A78BFA", 3.8)}
    {packet_svg("p-w-ur-in", 1, 0.48, "#0891B2", "#22D3EE", 4.1)}
    {packet_svg("p-w-bd", 2, 0.15, "#10B981", "#6EE7B7", 3.4)}
    {packet_svg("p-w-bu", 2, 0.65, "#8B5CF6", "#C4B5FD", 3.4)}

    <!-- Hub 5 -> Tier 5 -->
    {packet_svg("p-t4-0", 1, 0.12, "#D97706", "#FBBF24", 4.2)}
    {packet_svg("p-t4-0", 1, 0.62, "#7C3AED", "#A78BFA", 3.8)}
    {packet_svg("p-t4-1", 1, 0.34, "#D97706", "#FBBF24", 4.2)}
    {packet_svg("p-t4-2", 1, 0.50, "#D97706", "#FBBF24", 4.2)}
    {packet_svg("p-t4-3", 1, 0.20, "#D97706", "#FBBF24", 4.2)}
    {packet_svg("p-t4-3", 1, 0.70, "#7C3AED", "#A78BFA", 3.8)}
  </g>

  <!-- =================================================================== -->
  <!-- 11. ROTATING MECHANICAL JUNCTION HUBS (EXACT 8-TOOTH SYMMETRY!)     -->
  <!-- =================================================================== -->
  <g id="junction-hubs">
    {render_junction_hub("hub-1", mcx, t2_y, "#2563EB", "coreBlue", direction=1, radius=15.5)}
    {render_junction_hub("hub-2", mcx, t2_y + t2_h, "#E11D48", "coreRose", direction=-1, radius=15.5)}
    {render_junction_hub("hub-3", mcx, t3_y + t3_h, "#059669", "coreMint", direction=1, radius=15.5)}
    {render_junction_hub("hub-4", mcx, t4_y, "#7C3AED", "coreViolet", direction=-1, radius=15.5)}
    {render_junction_hub("hub-5", mcx, t4_y + t4_h, "#D97706", "coreAmber", direction=1, radius=15.5)}
  </g>

  <!-- =================================================================== -->
  <!-- 12. RIGHT-EDGE VERTICAL STAGE CHEVRONS (1..5)                       -->
  <!-- =================================================================== -->
  <g id="stage-chevrons">
    {chevrons_svg}
  </g>

  <!-- =================================================================== -->
  <!-- 13. ULTRA-CLEAN FOOTER STRIP (METRICS + 100% SYNCED CITATION KEY)   -->
  <!-- =================================================================== -->
  <g id="footer">
    <g filter="url(#shadowSub)">
      <rect x="50" y="1249" width="1014" height="90" rx="14" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.3"/>
      <path d="M50,1263 A14,14 0 0 1 64,1249 L1050,1249 A14,14 0 0 1 1064,1263 L1064,1282 L50,1282 Z" fill="#F8FAFC"/>
      <line x1="50" y1="1282" x2="1064" y2="1282" stroke="#E2E8F0" stroke-width="1.0"/>
    </g>

    <!-- Bold compact metric bar -->
    <text x="557" y="1270.0" text-anchor="middle" font-family="{FONT_SANS}" font-size="12.0" font-weight="600" fill="#334155">
      <tspan fill="#2563EB">●</tspan> <tspan font-family="{FONT_NUM}" font-size="13.8" font-weight="700" fill="#0B1324">{total_entities}</tspan> Entities
      <tspan fill="#CBD5E1">   ·   </tspan>
      <tspan fill="#E11D48">●</tspan> <tspan font-family="{FONT_NUM}" font-size="13.8" font-weight="700" fill="#0B1324">{total_standards}</tspan> Standards &amp; Laws
      <tspan fill="#CBD5E1">   ·   </tspan>
      <tspan fill="#059669">●</tspan> <tspan font-family="{FONT_NUM}" font-size="13.8" font-weight="700" fill="#0B1324">58</tspan> IDTA Templates
      <tspan fill="#CBD5E1">   ·   </tspan>
      <tspan fill="#7C3AED">●</tspan> <tspan font-family="{FONT_NUM}" font-size="13.8" font-weight="700" fill="#0B1324">{total_oss}</tspan> OSS Repos
      <tspan fill="#CBD5E1">   ·   </tspan>
      <tspan fill="#D97706">●</tspan> <tspan font-family="{FONT_NUM}" font-size="13.8" font-weight="700" fill="#0B1324">{total_citations}</tspan> Verified Citations
      <tspan fill="#CBD5E1">   ·   </tspan>
      <tspan font-size="11.0" fill="#475569">*Dual OT+IT</tspan>
    </text>

    <!-- Complete inline citation key (100% synced 1:1 with poster body & REFERENCES.md) -->
    <g id="footer-citations">
      {"".join(footer_rows_svg)}
    </g>

    <!-- Subtle repository & license credit -->
    <text x="557" y="1334.0" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.9" font-weight="600"
          letter-spacing="0.3" fill="#64748B">Full BibTeX &amp; CITATION.cff in repository (citations/REFERENCES.md)  ·  Verified 2026-12-05  ·  © 2026 Hadi Jannatabadi  ·  github.com/hadijannat/german-digital-twin-ecosystem  ·  CC BY 4.0</text>
  </g>
</svg>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=1080, initial-scale=1"/>
<title>German Digital Twin Ecosystem (v2.0 · Dec 2026) — 4:5 Editorial Animated Poster</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {W}px;
    height: {H}px;
    overflow: hidden;
    background: #F3F6FB;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
    text-rendering: geometricPrecision;
  }}
  svg#poster {{
    display: block;
    width: {W}px;
    height: {H}px;
    shape-rendering: geometricPrecision;
  }}
</style>
</head>
<body>
{svg_doc}
<script>
(() => {{
  const TAU = Math.PI * 2;
  const LOOP_MS = {int(LOOP_SECONDS * 1000)};

  // Cache animated DOM elements & SVG path lengths once
  const marches = Array.from(document.querySelectorAll('.march')).map(el => ({{
    el,
    period: parseFloat(el.dataset.period || '18'),
    cycles: parseFloat(el.dataset.cycles || '4'),
    dir: parseFloat(el.dataset.dir || '1'),
  }}));

  const packets = Array.from(document.querySelectorAll('.packet')).map(el => {{
    const pathEl = document.getElementById(el.dataset.path);
    return {{
      el,
      pathEl,
      len: pathEl ? pathEl.getTotalLength() : 0,
      cycles: parseFloat(el.dataset.cycles || '1'),
      offset: parseFloat(el.dataset.offset || '0'),
    }};
  }});

  const hubs = Array.from(document.querySelectorAll('.hub-gear')).map(el => ({{
    el,
    dir: parseFloat(el.dataset.dir || '1'),
    deg: parseFloat(el.dataset.deg || '90'),
  }}));

  const meshGears = Array.from(document.querySelectorAll('.mesh-gear')).map(el => ({{
    el,
    deg: parseFloat(el.dataset.deg || '45'),
    base: parseFloat(el.dataset.base || '0'),
  }}));

  const turboFans = Array.from(document.querySelectorAll('.turbo-fan')).map(el => ({{
    el,
    deg: parseFloat(el.dataset.deg || '90'),
  }}));

  const t3Chevs = Array.from(document.querySelectorAll('.t3-chev')).map(el => ({{
    el,
    seq: parseFloat(el.dataset.seq || '0'),
  }}));

  const chevSheens = Array.from(document.querySelectorAll('.chev-sheen')).map(el => {{
    const idx = parseInt(el.dataset.idx || '0', 10);
    const parent = el.closest('.stage-chevron');
    const poly = parent ? parent.querySelector('polygon') : null;
    const bb = poly ? poly.getBBox() : {{ y: 0, height: 170 }};
    return {{ el, idx, y0: bb.y, h: bb.height }};
  }});

  const chevGlows = Array.from(document.querySelectorAll('.chev-glow')).map(el => ({{
    el,
    idx: parseInt(el.dataset.idx || '0', 10),
  }}));

  const lifePath = document.getElementById('path-life');
  const lifeLen = lifePath ? lifePath.getTotalLength() : 0;
  const lifeOrbs = Array.from(document.querySelectorAll('.life-orb')).map(el => ({{
    el,
    halo: el.querySelector('.life-orb-halo'),
    ring: el.querySelector('.life-orb-ring'),
    core: el.querySelector('.life-orb-core'),
    offset: parseFloat(el.dataset.offset || '0'),
  }}));

  const hdrLiveRing = document.querySelector('.hdr-live-ring');
  const liveRings = Array.from(document.querySelectorAll('.live-ring'));
  const euStars = document.querySelector('.eu-stars');
  const aasHalo = document.querySelector('.aas-halo');
  const aasRing = document.querySelector('.aas-ring');
  const aasGlint = document.querySelector('.aas-glint');
  const bridgeDot = document.querySelector('.bridge-dot');
  const bridgeDotHalo = document.querySelector('.bridge-dot-halo');
  const valRipple = document.querySelector('.val-ripple');
  const srvLeds = Array.from(document.querySelectorAll('.srv-led')).map(el => ({{
    el,
    phase: parseFloat(el.dataset.phase || '0'),
  }}));
  const evRadar1 = document.querySelector('.ev-radar-1');
  const evRadar2 = document.querySelector('.ev-radar-2');
  const robotArm = document.querySelector('.robot-arm');
  const robotNodeHalo = document.querySelector('.robot-node-halo');
  const energyWaves = document.querySelector('.energy-waves');
  const atomElectron = document.querySelector('.atom-electron');

  function lerpColor(a, b, t) {{
    const r = Math.round(a[0] + (b[0] - a[0]) * t);
    const g = Math.round(a[1] + (b[1] - a[1]) * t);
    const bl = Math.round(a[2] + (b[2] - a[2]) * t);
    return `rgb(${{r}},${{g}},${{bl}})`;
  }}

  const COL_AMBER = [217, 119, 6];
  const COL_VIOLET = [124, 58, 237];
  const COL_ROSE = [225, 29, 72];

  function lifeColor(u) {{
    return u < 0.5
      ? lerpColor(COL_AMBER, COL_VIOLET, u * 2)
      : lerpColor(COL_VIOLET, COL_ROSE, (u - 0.5) * 2);
  }}

  function setPhase(rawP) {{
    // Exact wrap to [0, 1) — guarantees f(1) === f(0) pixel-for-pixel!
    const p = ((rawP % 1) + 1) % 1;

    // 1. Marching-ants dashed flow lines (exact integer cycles * period)
    for (const m of marches) {{
      const off = -m.dir * m.period * m.cycles * p;
      m.el.setAttribute('stroke-dashoffset', off.toFixed(3));
    }}

    // 2. Glowing pearl data packets along every curved spline & woven loop
    for (const pk of packets) {{
      if (!pk.pathEl || pk.len <= 0) continue;
      const u = ((p * pk.cycles + pk.offset) % 1 + 1) % 1;
      const pt = pk.pathEl.getPointAtLength(u * pk.len);
      // Soft fade-in/out strictly at junction hub entry/exit (0..0.06 and 0.94..1.0)
      const edge = Math.min(u / 0.07, (1 - u) / 0.07, 1);
      pk.el.setAttribute('transform', `translate(${{pt.x.toFixed(2)}},${{pt.y.toFixed(2)}})`);
      pk.el.setAttribute('opacity', edge.toFixed(3));
    }}

    // 3. Rotating mechanical 8-tooth junction hubs (+-90 deg exact symmetry)
    for (const h of hubs) {{
      const ang = h.dir * h.deg * p;
      h.el.setAttribute('transform', `rotate(${{ang.toFixed(3)}})`);
    }}

    // 4. Founding Bodies interlocking meshed gears (8:6 exact ratio!)
    for (const g of meshGears) {{
      const ang = g.base + g.deg * p;
      g.el.setAttribute('transform', `rotate(${{ang.toFixed(3)}})`);
    }}

    // 5. Aerospace-X 8-blade turbofan (+90 deg exact 2-blade pitch)
    for (const tf of turboFans) {{
      tf.el.setAttribute('transform', `rotate(${{(tf.deg * p).toFixed(3)}})`);
    }}

    // 6. Tier 3 inline sequential chevron pulse (Create -> Validate -> Host -> View)
    for (const ch of t3Chevs) {{
      const wave = 0.5 + 0.5 * Math.sin(TAU * (p * 2 - ch.seq * 0.13));
      const op = 0.32 + 0.68 * Math.pow(wave, 1.8);
      ch.el.setAttribute('stroke-opacity', op.toFixed(3));
    }}

    // 7. Right-edge vertical stage chevron cascading sheen wave (1 -> 2 -> 3 -> 4 -> 5)
    for (const sh of chevSheens) {{
      // Window of width 0.28 sweeping sequentially down the 5 stages
      const start = sh.idx * 0.18;
      let d = p - start;
      if (d < -0.5) d += 1;
      if (d > 0.5) d -= 1;
      const win = 0.24;
      if (d >= 0 && d <= win) {{
        const u = d / win;
        const yPos = sh.y0 - 44 + u * (sh.h + 88);
        const op = Math.sin(u * Math.PI) * 0.72;
        sh.el.setAttribute('y', yPos.toFixed(2));
        sh.el.setAttribute('opacity', op.toFixed(3));
      }} else {{
        sh.el.setAttribute('opacity', '0');
      }}
    }}
    for (const gl of chevGlows) {{
      const center = gl.idx * 0.18 + 0.12;
      let d = Math.abs(p - center);
      if (d > 0.5) d = 1 - d;
      const glow = d < 0.16 ? Math.pow(Math.cos((d / 0.16) * (Math.PI / 2)), 2) * 0.62 : 0;
      gl.el.setAttribute('stroke-opacity', glow.toFixed(3));
    }}

    // 8. Left-edge IEC 62890 lifecycle return telemetry orbs (Instance -> Type)
    if (lifePath && lifeLen > 0) {{
      for (const lo of lifeOrbs) {{
        const u = ((p + lo.offset) % 1 + 1) % 1;
        const pt = lifePath.getPointAtLength(u * lifeLen);
        const col = lifeColor(u);
        const edge = Math.min(u / 0.04, (1 - u) / 0.04, 1);
        lo.el.setAttribute('transform', `translate(${{pt.x.toFixed(2)}},${{pt.y.toFixed(2)}})`);
        lo.el.setAttribute('opacity', edge.toFixed(3));
        lo.halo.setAttribute('fill', col);
        lo.ring.setAttribute('stroke', col);
        lo.core.setAttribute('fill', col);
      }}
    }}

    // 9. Header & Catena-X LIVE pulsing halo rings (cycles = 2, C1-continuous fade-in & fade-out!)
    const u2 = (p * 2) % 1;
    const ringEnv = Math.min(u2 / 0.14, 1) * (1 - u2);
    if (hdrLiveRing) {{
      hdrLiveRing.setAttribute('r', (4.8 + u2 * 6.5).toFixed(2));
      hdrLiveRing.setAttribute('opacity', (ringEnv * 0.85).toFixed(3));
    }}
    for (const lr of liveRings) {{
      lr.setAttribute('r', (3.1 + u2 * 4.5).toFixed(2));
      lr.setAttribute('opacity', (ringEnv * 0.88).toFixed(3));
    }}

    // 10. Subtle bespoke icon micro-animations (all exact periodic harmonics)
    const s2 = 0.5 + 0.5 * Math.sin(TAU * p * 2);
    if (euStars) {{
      euStars.setAttribute('opacity', (0.78 + 0.22 * s2).toFixed(3));
    }}
    if (aasHalo) {{
      aasHalo.setAttribute('r', (27.5 + 3.2 * s2).toFixed(2));
      aasHalo.setAttribute('opacity', (0.65 + 0.30 * s2).toFixed(3));
    }}
    if (aasRing) {{
      aasRing.setAttribute('transform', `scale(${{(0.97 + 0.05 * s2).toFixed(3)}})`);
    }}
    if (aasGlint) {{
      const gSc = 0.72 + 0.45 * Math.pow(s2, 2);
      aasGlint.setAttribute('transform', `translate(-11,-15) scale(${{gSc.toFixed(3)}})`);
      aasGlint.setAttribute('opacity', (0.52 + 0.48 * s2).toFixed(3));
    }}
    if (bridgeDot && bridgeDotHalo) {{
      const bx = Math.sin(TAU * p * 2) * 21.5;
      bridgeDot.setAttribute('cx', bx.toFixed(2));
      bridgeDotHalo.setAttribute('cx', bx.toFixed(2));
    }}
    if (valRipple) {{
      const sc = 1.0 + u2 * 0.24;
      valRipple.setAttribute('transform', `scale(${{sc.toFixed(3)}})`);
      valRipple.setAttribute('opacity', (ringEnv * 0.78).toFixed(3));
    }}
    for (const led of srvLeds) {{
      const lv = 0.5 + 0.5 * Math.sin(TAU * (p * 3 + led.phase));
      led.el.setAttribute('opacity', (0.35 + 0.65 * lv).toFixed(3));
    }}
    if (evRadar1 && evRadar2) {{
      const r1 = 0.5 + 0.5 * Math.sin(TAU * p * 2);
      const r2 = 0.5 + 0.5 * Math.sin(TAU * (p * 2 - 0.22));
      evRadar1.setAttribute('opacity', (0.25 + 0.75 * r1).toFixed(3));
      evRadar2.setAttribute('opacity', (0.18 + 0.82 * r2).toFixed(3));
    }}
    if (robotArm) {{
      const nod = Math.sin(TAU * p) * 2.8;
      robotArm.setAttribute('transform', `rotate(${{nod.toFixed(2)}})`);
    }}
    if (robotNodeHalo) {{
      robotNodeHalo.setAttribute('r', (6.2 + 2.6 * s2).toFixed(2));
      robotNodeHalo.setAttribute('fill-opacity', (0.24 + 0.30 * s2).toFixed(3));
    }}
    if (energyWaves) {{
      const ew = 0.32 + 0.68 * (0.5 + 0.5 * Math.sin(TAU * p * 2 + 0.8));
      energyWaves.setAttribute('opacity', ew.toFixed(3));
    }}
    if (atomElectron) {{
      const ang = TAU * p;
      const ex = 10.5 * Math.cos(ang);
      const ey = 4.4 * Math.sin(ang);
      const rad = 30 * Math.PI / 180;
      const rx = ex * Math.cos(rad) - ey * Math.sin(rad);
      const ry = ex * Math.sin(rad) + ey * Math.cos(rad);
      atomElectron.setAttribute('cx', rx.toFixed(2));
      atomElectron.setAttribute('cy', ry.toFixed(2));
    }}
  }}

  window.setPhase = setPhase;

  // Check ?t=<phase> for deterministic static / frame capture mode
  const params = new URLSearchParams(window.location.search);
  if (params.has('t')) {{
    const tVal = parseFloat(params.get('t'));
    setPhase(Number.isFinite(tVal) ? tVal : 0);
  }} else {{
    const t0 = performance.now();
    function tick(now) {{
      setPhase(((now - t0) % LOOP_MS) / LOOP_MS);
      requestAnimationFrame(tick);
    }}
    setPhase(0);
    requestAnimationFrame(tick);
  }}
}})();
</script>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Strict Citation Verification (Body <-> Footer <-> REFERENCES.md 1:1)
# ---------------------------------------------------------------------------

def verify_citations(html_text: str, md_map: dict[int, str], reg: Registry) -> None:
    m_svg = re.search(r"<svg\b.*</svg>", html_text, flags=re.S)
    if not m_svg:
        raise ValueError("Missing <svg> block in editorial-4x5.html")
    svg_part = m_svg.group(0)

    m_foot = re.search(r'<g id="footer-citations">.*?</g>', svg_part, flags=re.S)
    if not m_foot:
        raise ValueError("Missing footer-citations group")
    foot_part = m_foot.group(0)
    body_part = svg_part.replace(foot_part, "")

    found_body = {int(n) for n in re.findall(r"\[(\d+)\]", body_part)}
    found_foot = {int(n) for n in re.findall(r"\[(\d+)\]", foot_part)}
    found_all = found_body | found_foot
    expected = {reg.key_to_num[k] for k in reg.used_keys}

    bad = sorted(n for n in found_all if n not in md_map)
    if bad:
        raise ValueError(f"Out-of-range citation indices: {bad}")
    if found_body != found_foot:
        only_body = sorted(found_body - found_foot)
        only_foot = sorted(found_foot - found_body)
        raise ValueError(f"Body/Footer citation mismatch! Missing from footer={only_body}, orphan in footer={only_foot}")
    if found_all != expected:
        raise ValueError(
            f"Unregistered={sorted(found_all - expected)}, unused={sorted(expected - found_all)}"
        )

    print(
        f"  [OK] Citations synced 1:1: {len(found_body)} unique inline [N] in body == footer == REFERENCES.md "
        f"(0 orphans, 0 missing; range [{min(found_body)}]..[{max(found_body)}])"
    )


# ---------------------------------------------------------------------------
# Playwright Headless Frame Capture & FFmpeg Two-Pass Encoding
# ---------------------------------------------------------------------------

def launch_browser(p: Any) -> Any:
    chrome = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    try:
        return p.chromium.launch(headless=True)
    except Exception:
        if chrome.exists():
            return p.chromium.launch(headless=True, executable_path=str(chrome))
        raise


def encode_gif_two_pass(
    src_pattern: str,
    fps: int,
    width: int,
    height: int,
    out_path: Path,
    stats_mode: str = "full",
    bayer_scale: int = 3,
    max_colors: int = 256,
) -> int:
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        pal_path = Path(tf.name)
    try:
        vf_base = f"scale={width}:{height}:flags=lanczos"
        cmd_pal = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-framerate", str(fps), "-i", src_pattern,
            "-vf", f"{vf_base},palettegen=max_colors={max_colors}:stats_mode={stats_mode}:reserve_transparent=0",
            str(pal_path),
        ]
        subprocess.run(cmd_pal, check=True)
        cmd_gif = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-framerate", str(fps), "-i", src_pattern,
            "-i", str(pal_path),
            "-lavfi", f"{vf_base}[x];[x][1:v]paletteuse=dither=bayer:bayer_scale={bayer_scale}:diff_mode=rectangle",
            "-gifflags", "+transdiff",
            "-loop", "0",
            str(out_path),
        ]
        subprocess.run(cmd_gif, check=True)
        return out_path.stat().st_size
    finally:
        pal_path.unlink(missing_ok=True)


def render_media(still_only: bool = False) -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = launch_browser(p)

        # 1. Export 2x retina static still (2160x2700) at peak balanced phase t=0.25
        ctx_2x = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=2)
        page_2x = ctx_2x.new_page()
        page_2x.goto(f"{OUT_HTML.as_uri()}?t={STILL_PHASE}", wait_until="load")
        page_2x.wait_for_timeout(180)
        page_2x.screenshot(path=str(OUT_PNG), type="png")
        ctx_2x.close()
        print(f"  [OK] 2x still PNG: {OUT_PNG.name} ({OUT_PNG.stat().st_size:,} bytes, {W * 2}x{H * 2})")

        if still_only:
            browser.close()
            return

        # 2. Capture exact periodic 1080x1350 frames into /tmp working dir
        tmp_dir = Path(tempfile.mkdtemp(prefix="dt_editorial_"))
        gif_dir = tmp_dir / "gif"
        mp4_dir = tmp_dir / "mp4"
        gif_dir.mkdir()
        mp4_dir.mkdir()
        try:
            ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
            page = ctx.new_page()
            page.goto(f"{OUT_HTML.as_uri()}?t=0", wait_until="load")
            page.wait_for_timeout(160)

            # Reuse shared exact phases between 80-frame (GIF) and 120-frame (MP4) grids
            # LCM(80, 120) = 240 -> 40 frames are identical!
            cache: dict[int, Path] = {}

            print(f"  Capturing {MP4_UNIQUE_FRAMES} exact {W}x{H} frames for {MP4_FPS} fps MP4...")
            for i in range(MP4_UNIQUE_FRAMES):
                tick = i * 2
                p_val = i / MP4_UNIQUE_FRAMES
                out_f = mp4_dir / f"frame_{i:04d}.png"
                page.evaluate("p => window.setPhase(p)", p_val)
                page.screenshot(path=str(out_f), type="png")
                cache[tick] = out_f

            print(f"  Capturing {GIF_FRAMES} exact {W}x{H} frames for {GIF_FPS} fps GIF (reusing 40 cached)...")
            for j in range(GIF_FRAMES):
                tick = j * 3
                out_f = gif_dir / f"frame_{j:04d}.png"
                if tick in cache:
                    shutil.copy2(cache[tick], out_f)
                else:
                    p_val = j / GIF_FRAMES
                    page.evaluate("p => window.setPhase(p)", p_val)
                    page.screenshot(path=str(out_f), type="png")

            ctx.close()
            browser.close()

            if not shutil.which("ffmpeg"):
                raise RuntimeError("ffmpeg not found on PATH; cannot encode GIF/MP4.")

            # 3. Encode 1080x1350 30 fps 12.000s MP4 (3x 120-frame 4.0s seamless loop, CRF 17, GOP=120)
            print(f"  Encoding {W}x{H} {MP4_FPS} fps 12.000s MP4 (libx264 -crf 17 -g {MP4_UNIQUE_FRAMES} +faststart)...")
            subprocess.run([
                "ffmpeg", "-y", "-loglevel", "error",
                "-stream_loop", str(MP4_LOOPS - 1),
                "-framerate", str(MP4_FPS),
                "-i", str(mp4_dir / "frame_%04d.png"),
                "-c:v", "libx264", "-preset", "slow", "-crf", "17",
                "-g", str(MP4_UNIQUE_FRAMES), "-keyint_min", str(MP4_UNIQUE_FRAMES), "-sc_threshold", "0",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(OUT_MP4),
            ], check=True)
            print(f"  [OK] MP4: {OUT_MP4.name} ({OUT_MP4.stat().st_size:,} bytes, {OUT_MP4.stat().st_size / 1e6:.2f} MB)")

            # 4. Encode 1080x1350 20 fps 4.000s seamless GIF (two-pass palette, stats_mode=full, target <= 4.0 MB)
            # Note: max_colors<=255 keeps 1 free palette slot for +transdiff inter-frame compression!
            gif_pat = str(gif_dir / "frame_%04d.png")
            print(f"  Encoding {W}x{H} {GIF_FPS} fps 4.000s GIF (two-pass stats_mode=full, bayer)...")
            profiles = [
                (255, 3),
                (255, 4),
                (240, 3),
                (224, 4),
                (192, 4),
                (160, 5),
            ]
            best_sz = None
            for colors, bscale in profiles:
                sz = encode_gif_two_pass(
                    gif_pat, GIF_FPS, W, H, OUT_GIF,
                    stats_mode="full", bayer_scale=bscale, max_colors=colors,
                )
                print(f"    profile max_colors={colors}, bayer_scale={bscale} -> {sz:,} bytes ({sz / 1e6:.2f} MB)")
                best_sz = sz
                if sz <= 4_000_000:
                    break
            # Optional lossless gifsicle pass if available and still > 4.0 MB
            if best_sz and best_sz > 4_000_000 and shutil.which("gifsicle"):
                opt_path = tmp_dir / "opt.gif"
                subprocess.run(["gifsicle", "-O3", str(OUT_GIF), "-o", str(opt_path)], check=True)
                if opt_path.stat().st_size < best_sz:
                    shutil.move(str(opt_path), str(OUT_GIF))
                    best_sz = OUT_GIF.stat().st_size
                    print(f"    gifsicle -O3 -> {best_sz:,} bytes ({best_sz / 1e6:.2f} MB)")
            print(f"  [OK] GIF: {OUT_GIF.name} ({best_sz:,} bytes, {best_sz / 1e6:.2f} MB)")
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            print("  [OK] Cleaned up /tmp frame directory")


def cleanup_pycache() -> None:
    pc = REPO_ROOT / "scripts" / "__pycache__"
    if pc.exists():
        shutil.rmtree(pc, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Render 4:5 portrait editorial animated poster.")
    parser.add_argument("--html-only", action="store_true", help="Generate HTML only")
    parser.add_argument("--still-only", action="store_true", help="Generate HTML + 2x retina PNG only")
    args = parser.parse_args()

    print("== German Digital Twin Ecosystem — 4:5 Editorial Animated Poster (v2.0) ==")
    reg = Registry()
    md_map = reg.verify_against_references_md()
    print(f"  [OK] Registry loaded: {len(reg.citations)} citations verified against REFERENCES.md")

    html_text = build_html(reg)
    verify_citations(html_text, md_map, reg)

    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html_text, encoding="utf-8")
    print(f"  [OK] HTML written: {OUT_HTML.relative_to(REPO_ROOT)} ({OUT_HTML.stat().st_size:,} bytes)")

    if not args.html_only:
        render_media(still_only=args.still_only)

    cleanup_pycache()
    print("== Done ==")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
