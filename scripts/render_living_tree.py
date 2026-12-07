#!/usr/bin/env python3
"""Render the Solarpunk 'Living Tree' 4:5 Portrait Animated Poster (v2.0).

Maps the German Digital Twin Ecosystem onto `assets/poster/base-living-tree.jpg`
(100% text-free 3D-painterly Solarpunk Living Tree):
  Roots & Bed (Govern) -> Spiraling Emerald OSS Vine (Build)
  -> Glass Pavilion & Arched Bridge (Standardize)
  -> 4 Aqua-Veined Primary Boughs (Exchange / Manufacturing-X)
  -> Sunlit 4-Cluster Canopy (Adopt / 84 Actors)
  -> Circular Water / Pollen Feedback Arc (IEC 62890).

Reads live canonical JSON data from `data/*.json`, validates every inline `[N]`
citation 1:1 against `citations/REFERENCES.md` (body == footer == REFERENCES.md,
0 orphans, 0 missing), emits standalone live `assets/poster/living-tree-4x5.html`
with deterministic `window.setPhase(p)` / `?t=p`, then captures Playwright frames
and encodes:

  - assets/poster/living-tree-4x5.html                            (1080x1350 live SVG/JS)
  - assets/german-digital-twin-ecosystem-2026-living-tree.png     (2160x2700 2x still @ t=0.25)
  - assets/german-digital-twin-ecosystem-2026-living-tree.gif     (1080x1350, 20 fps, 4.000s, 80f, loop=0)
  - assets/german-digital-twin-ecosystem-2026-living-tree.mp4     (1080x1350, 30 fps, 12.000s, 3x 4.0s loop)

Usage:
  python3 scripts/render_living_tree.py               # Build HTML + PNG + GIF + MP4
  python3 scripts/render_living_tree.py --still-only  # Build HTML + 2x retina PNG only
  python3 scripts/render_living_tree.py --html-only   # Build HTML only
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

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
CITATIONS_MD = REPO_ROOT / "citations" / "REFERENCES.md"

BASE_ART = REPO_ROOT / "assets" / "poster" / "base-living-tree.jpg"
OUT_HTML = REPO_ROOT / "assets" / "poster" / "living-tree-4x5.html"
OUT_PNG = REPO_ROOT / "assets" / "german-digital-twin-ecosystem-2026-living-tree.png"
OUT_GIF = REPO_ROOT / "assets" / "german-digital-twin-ecosystem-2026-living-tree.gif"
OUT_MP4 = REPO_ROOT / "assets" / "german-digital-twin-ecosystem-2026-living-tree.mp4"

# Canvas dimensions (4:5 portrait — LinkedIn mobile-first)
W = 1080
H = 1350

# Exact calibrated placement of base-living-tree.jpg (896x1200, aspect 0.7467)
ART_X = 137.0
ART_Y = 130.0
ART_W = 806.0
ART_H = 1080.0

# Exact periodic animation loop parameters (4.000 s base cycle)
LOOP_SECONDS = 4.0
GIF_FPS = 20
GIF_FRAMES = int(LOOP_SECONDS * GIF_FPS)          # 80 exact frames
MP4_FPS = 30
MP4_UNIQUE_FRAMES = int(LOOP_SECONDS * MP4_FPS)   # 120 exact frames
MP4_LOOPS = 3                                     # 360 frames = 12.000 s
STILL_PHASE = 0.25

# Distinctive offline macOS studio typography stacks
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
        self.citations: list[dict[str, Any]] = sorted(cits, key=lambda c: c["key"].lower())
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
            "bb-dsp-spec": "DSP",
            "bb-gaia-x": "Gaia-X 3.0",
            "ds-aerospace-x": "Aerospace-X",
            "ds-catena-x": "Catena-X",
            "ds-energy-data-x": "energy data-X",
            "ds-factory-x": "Factory-X",
            "ds-hcdp": "HCDP Pool",
            "ds-mds": "MDS (LIVE)",
            "ds-rox": "RoX Robotics",
            "ds-transfer-x": "Transfer-X",
            "eu-battery-reg-2023": "Battery Reg.",
            "eu-espr-2024": "ESPR / DPP",
            "gov-idta-members": "IDTA Members",
            "gov-org-erlass-2025": "Cabinet '25",
            "gov-pi40": "Plattform I4.0",
            "gov-zvei-idta-founding": "IDTA Founding",
            "sem-eclass-releases": "ECLASS 17.0",
            "spec-idta-01001": "AAS v3.2 Meta",
            "spec-idta-02006-pdf": "Nameplate 02006",
            "spec-idta-02023-pdf": "PCF 02023",
            "spec-idta-02035-2-pdf": "Battery 02035",
            "spec-idta-submodels-repo": "IDTA 58 SMTs",
            "std-iec-62541-1": "IEC 62541",
            "std-iec-62890": "IEC 62890",
            "std-iec-63278-1": "IEC 63278-1",
            "std-opc-30270": "OPC 30270",
            "tool-aas-test-engines": "aas-test-eng.",
            "tool-aascw": "AAS Core",
            "tool-aaspe-explorer": "AASPE",
            "tool-basyx-site": "BaSyx v2",
            "tool-eclipse-dt": "Eclipse DT",
            "tool-edc": "Eclipse EDC",
            "tool-faaast-gh": "FA³ST",
            "tool-mnestix-gh": "Mnestix",
        }
        if key in overrides:
            return overrides[key]
        t = self.key_to_cit[key].get("title", key)
        return t[:16] + ("…" if len(t) > 16 else "")


# ---------------------------------------------------------------------------
# Compact Studio Mini-Icons (centered on 0,0, nominal r=18..22)
# Crisp #0F172A outlines + multi-stop gradient depth + specular shine
# ---------------------------------------------------------------------------

def gear_path(teeth: int, r_out: float, r_root: float) -> str:
    pts: list[str] = []
    step = 2.0 * math.pi / teeth
    for i in range(teeth):
        a0 = i * step
        for ang, rad in (
            (a0, r_root),
            (a0 + step * 0.10, r_out),
            (a0 + step * 0.36, r_out),
            (a0 + step * 0.46, r_root),
        ):
            pts.append(f"{'M' if not pts else 'L'}{rad * math.cos(ang):.2f},{rad * math.sin(ang):.2f}")
    pts.append("Z")
    return " ".join(pts)


def mini_research(cx: float, cy: float, s: float = 0.62) -> str:
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <circle r="29" fill="url(#haloMint)" stroke="#6EE7B7" stroke-width="1.6"/>
      <g transform="translate(13,-14)">
        <ellipse rx="9.5" ry="4" fill="none" stroke="#0284C7" stroke-width="1.4" transform="rotate(30)"/>
        <ellipse rx="9.5" ry="4" fill="none" stroke="#059669" stroke-width="1.4" transform="rotate(-30)"/>
        <circle r="2.4" fill="#0EA5E9" stroke="#0F172A" stroke-width="0.9"/>
      </g>
      <path d="M-14,1 C-14,-11 -8,-17 0,-17 C8,-17 14,-11 14,1 Z" fill="url(#gLens)" stroke="#0F172A" stroke-width="2.1"/>
      <rect x="-22" y="1" width="44" height="20" rx="2.5" fill="#FFFFFF" stroke="#0F172A" stroke-width="2.1"/>
      <rect x="-22" y="1" width="44" height="5.5" fill="url(#gMint)" stroke="#0F172A" stroke-width="1.8"/>
      <rect x="-17.5" y="9.5" width="7.5" height="8" rx="1" fill="#38BDF8" stroke="#0F172A" stroke-width="1.4"/>
      <rect x="10" y="9.5" width="7.5" height="8" rx="1" fill="#38BDF8" stroke="#0F172A" stroke-width="1.4"/>
      <path d="M-5,21 L-5,12 A5,5 0 0 1 5,12 L5,21 Z" fill="#047857" stroke="#0F172A" stroke-width="1.6"/>
    </g>"""


def mini_ot_hardware(cx: float, cy: float, s: float = 0.62) -> str:
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <circle r="29" fill="url(#haloAmber)" stroke="#FCD34D" stroke-width="1.6"/>
      <rect x="-19" y="-20" width="7" height="20" rx="1.4" fill="#475569" stroke="#0F172A" stroke-width="1.9"/>
      <rect x="-19" y="-15.5" width="7" height="3.2" fill="#F59E0B"/>
      <path d="M-22,20 L-22,-2 L-10,-10 L-10,-2 L3,-10 L3,-2 L16,-10 L16,20 Z" fill="url(#gGold)" stroke="#0F172A" stroke-width="2.1" stroke-linejoin="round"/>
      <rect x="-17" y="3" width="6.5" height="5.5" rx="1" fill="#38BDF8" stroke="#0F172A" stroke-width="1.3"/>
      <rect x="-7" y="3" width="6.5" height="5.5" rx="1" fill="#38BDF8" stroke="#0F172A" stroke-width="1.3"/>
      <rect x="-15" y="12" width="12" height="8" rx="1" fill="#334155" stroke="#0F172A" stroke-width="1.4"/>
      <g transform="translate(14,12)">
        <rect x="-9.5" y="-9.5" width="19" height="19" rx="3" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.9"/>
        <rect x="-6.5" y="-6.5" width="4.8" height="4.8" fill="none" stroke="#0F172A" stroke-width="1.5"/>
        <rect x="1.7" y="-6.5" width="4.8" height="4.8" fill="none" stroke="#0F172A" stroke-width="1.5"/>
        <rect x="-6.5" y="1.7" width="4.8" height="4.8" fill="none" stroke="#0F172A" stroke-width="1.5"/>
        <rect x="2" y="2" width="3.8" height="3.8" fill="#D97706"/>
      </g>
    </g>"""


def mini_it_enablers(cx: float, cy: float, s: float = 0.62) -> str:
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <circle r="29" fill="url(#haloViolet)" stroke="#C4B5FD" stroke-width="1.6"/>
      <path d="M-19,-6 C-23,-6 -25,-9 -24,-12 C-23,-15 -20,-16.5 -16.5,-16 C-14,-21 -7,-23 -2,-20 C3,-23 11,-21.5 14,-16.5 C19,-17 23,-13.5 22,-9 C21.5,-7 19,-6 16,-6 Z"
            fill="#FFFFFF" stroke="#0F172A" stroke-width="1.9"/>
      <rect x="-18" y="-9" width="16" height="30" rx="2.5" fill="url(#gViolet)" stroke="#0F172A" stroke-width="2.0"/>
      <rect x="-14" y="-4" width="3.6" height="3.6" fill="#FFFFFF"/><rect x="-8.5" y="-4" width="3.6" height="3.6" fill="#FFFFFF"/>
      <rect x="-14" y="3" width="3.6" height="3.6" fill="#FFFFFF"/><rect x="-8.5" y="3" width="3.6" height="3.6" fill="#FDE047"/>
      <rect x="0" y="-14" width="18" height="35" rx="2.5" fill="url(#gBlue)" stroke="#0F172A" stroke-width="2.0"/>
      <rect x="4" y="-8.5" width="4" height="4" fill="#E0F2FE"/><rect x="10.5" y="-8.5" width="4" height="4" fill="#E0F2FE"/>
      <rect x="4" y="-1.5" width="4" height="4" fill="#38BDF8"/><rect x="10.5" y="-1.5" width="4" height="4" fill="#E0F2FE"/>
      <rect x="4" y="5.5" width="4" height="4" fill="#E0F2FE"/><rect x="10.5" y="5.5" width="4" height="4" fill="#FDE047"/>
    </g>"""


def mini_integrators(cx: float, cy: float, s: float = 0.62) -> str:
    gd = gear_path(8, 19.5, 15.0)
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <circle r="29" fill="url(#haloCoral)" stroke="#FDBA74" stroke-width="1.6"/>
      <path d="{gd}" fill="url(#gCoral)" stroke="#0F172A" stroke-width="2.0" stroke-linejoin="round" transform="translate(-1,2)"/>
      <circle cx="-1" cy="2" r="11" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.7"/>
      <path d="M-11,12 L12,-11" stroke="#0F172A" stroke-width="6.5" stroke-linecap="round"/>
      <path d="M-11,12 L12,-11" stroke="#10B981" stroke-width="3.6" stroke-linecap="round"/>
      <polygon points="17,-16 14,-3 4,-13" fill="#10B981" stroke="#0F172A" stroke-width="1.9" stroke-linejoin="round"/>
    </g>"""


def mini_catena(cx: float, cy: float, s: float = 0.56) -> str:
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <circle r="29" fill="url(#haloMint)" stroke="#6EE7B7" stroke-width="1.7"/>
      <path class="ev-radar-1" d="M-9,-14 A12,12 0 0 1 9,-14" fill="none" stroke="#059669" stroke-width="2.4" stroke-linecap="round"/>
      <path class="ev-radar-2" d="M-15,-19 A20,20 0 0 1 15,-19" fill="none" stroke="#10B981" stroke-width="2.1" stroke-linecap="round"/>
      <path d="M-24,11 L-24,6 C-24,2.5 -20,0.5 -15,-0.5 L-7.5,-7.5 C-4,-10 4,-10 8.5,-7.5 L16,-0.5 C21,0.5 25,3 25,7 L25,11 C25,13 23.5,14.5 21,14.5 L-21,14.5 C-23,14.5 -24,13 -24,11 Z"
            fill="url(#gMint)" stroke="#0F172A" stroke-width="2.1" stroke-linejoin="round"/>
      <path d="M-11,-0.2 L-5.5,-5.5 C-3,-7 3,-7 6.5,-5.5 L12,-0.2 Z" fill="#E0F2FE" stroke="#0F172A" stroke-width="1.5"/>
      <rect x="20" y="3.5" width="4.5" height="3.2" rx="1" fill="#FDE047"/>
      <circle cx="-13.5" cy="14.5" r="6" fill="#1E293B" stroke="#0F172A" stroke-width="1.9"/>
      <circle cx="-13.5" cy="14.5" r="2.4" fill="#E2E8F0"/>
      <circle cx="13.5" cy="14.5" r="6" fill="#1E293B" stroke="#0F172A" stroke-width="1.9"/>
      <circle cx="13.5" cy="14.5" r="2.4" fill="#E2E8F0"/>
    </g>"""


def mini_factory(cx: float, cy: float, s: float = 0.56) -> str:
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <circle r="29" fill="url(#haloCyan)" stroke="#67E8F9" stroke-width="1.7"/>
      <rect x="-20" y="16" width="24" height="6" rx="2" fill="#334155" stroke="#0F172A" stroke-width="1.9"/>
      <path d="M-11,16 L-15,-5 L-6,-8 L-2,16 Z" fill="url(#gBlue)" stroke="#0F172A" stroke-width="1.9" stroke-linejoin="round"/>
      <path d="M-11,-7 L16,-14 L18,-6 L-8,1 Z" fill="#0891B2" stroke="#0F172A" stroke-width="1.9" stroke-linejoin="round"/>
      <circle cx="-11" cy="-6" r="5" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.8"/>
      <circle cx="16" cy="-10" r="4.2" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.7"/>
      <path d="M14,-5 L10,3 L12,9 M18,-5 L22,3 L20,9" fill="none" stroke="#0F172A" stroke-width="2.2" stroke-linecap="round"/>
      <circle cx="16" cy="7" r="4.5" fill="#38BDF8" stroke="#0F172A" stroke-width="1.5"/>
    </g>"""


def mini_aero(cx: float, cy: float, s: float = 0.56) -> str:
    blades = "".join(
        f'<path d="M0,0 C4,-5 5.5,-11 2,-16.5 L-2.5,-16.5 C-1,-10 -2,-5 0,0 Z" fill="#CBD5E1" stroke="#0F172A" stroke-width="1.0" transform="rotate({i * 45})"/>'
        for i in range(8)
    )
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <circle r="29" fill="url(#haloCyan)" stroke="#67E8F9" stroke-width="1.7"/>
      <circle r="21" fill="#E2E8F0" stroke="#0F172A" stroke-width="2.1"/>
      <circle r="16.5" fill="#0F172A"/>
      <g class="turbo-fan">{blades}</g>
      <circle r="5.5" fill="url(#gBlue)" stroke="#0F172A" stroke-width="1.6"/>
      <circle cx="-1.5" cy="-1.5" r="1.6" fill="#FFFFFF"/>
    </g>"""


def mini_energy(cx: float, cy: float, s: float = 0.56) -> str:
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <circle r="29" fill="url(#haloCyan)" stroke="#67E8F9" stroke-width="1.7"/>
      <polygon points="-16,-10 0,-14.5 16,-10 13,-6.5 -13,-6.5" fill="#0E7490" stroke="#0F172A" stroke-width="1.7"/>
      <polygon points="-19,0 0,-4.5 19,0 15,3.5 -15,3.5" fill="#0891B2" stroke="#0F172A" stroke-width="1.7"/>
      <path d="M-12.5,21 L-3.5,-20 L3.5,-20 L12.5,21" fill="none" stroke="#0F172A" stroke-width="2.6" stroke-linejoin="round"/>
      <line x1="-10" y1="12" x2="10" y2="12" stroke="#0F172A" stroke-width="1.8"/>
      <path d="M1.5,-6 L-4.5,2.5 L0.2,2.5 L-2,11 L5.2,1 L0.4,1 Z" fill="#FDE047" stroke="#0F172A" stroke-width="1.3" stroke-linejoin="round"/>
    </g>"""


def mini_aas(cx: float, cy: float, s: float = 0.72) -> str:
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <circle r="29" fill="url(#haloRose)" stroke="#FDA4AF" stroke-width="1.6"/>
      <polygon points="0,-23 20,-8 20,8 0,23 -20,8 -20,-8" fill="#FFF1F2" stroke="#0F172A" stroke-width="2.1" stroke-linejoin="round"/>
      <polygon points="0,-23 -20,-8 0,-1" fill="#FDA4AF" stroke="#0F172A" stroke-width="1.4" stroke-linejoin="round"/>
      <polygon points="0,-23 20,-8 0,-1" fill="url(#gRose)" stroke="#0F172A" stroke-width="1.4" stroke-linejoin="round"/>
      <polygon points="-20,-8 0,-1 0,23 -20,8" fill="#E11D48" stroke="#0F172A" stroke-width="1.4" stroke-linejoin="round"/>
      <polygon points="20,-8 0,-1 0,23 20,8" fill="#9F1239" stroke="#0F172A" stroke-width="1.4" stroke-linejoin="round"/>
      <polygon points="0,-10 9,-1 0,8 -9,-1" fill="#FFFFFF" stroke="#BE123C" stroke-width="1.3"/>
      <polygon points="0,-6 5,-1 0,4 -5,-1" fill="#38BDF8"/>
    </g>"""


def mini_bridge(cx: float, cy: float, s: float = 0.66) -> str:
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <circle r="29" fill="url(#haloAmber)" stroke="#FCD34D" stroke-width="1.6"/>
      <path d="M-21,17 Q-10,14 0,17 T21,17" fill="none" stroke="#38BDF8" stroke-width="2.2" stroke-linecap="round"/>
      <path d="M-25,7 Q-18,-2 -13,-14 Q0,9 13,-14 Q18,-2 25,7" fill="none" stroke="#B45309" stroke-width="2.4" stroke-linecap="round"/>
      <rect x="-16" y="-16" width="5.6" height="29" rx="1.4" fill="url(#gGold)" stroke="#0F172A" stroke-width="1.8"/>
      <rect x="10.4" y="-16" width="5.6" height="29" rx="1.4" fill="url(#gGold)" stroke="#0F172A" stroke-width="1.8"/>
      <circle cx="-13.2" cy="-18" r="2.6" fill="#FDE047" stroke="#0F172A" stroke-width="1.2"/>
      <circle cx="13.2" cy="-18" r="2.6" fill="#FDE047" stroke="#0F172A" stroke-width="1.2"/>
      <rect x="-26" y="8" width="52" height="5.5" rx="2.2" fill="#1E293B" stroke="#0F172A" stroke-width="1.8"/>
      <line x1="-22" y1="10.8" x2="22" y2="10.8" stroke="#38BDF8" stroke-width="1.6" stroke-dasharray="4 3"/>
    </g>"""


def mini_policy(cx: float, cy: float, s: float = 0.78) -> str:
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <circle r="29" fill="url(#haloBlue)" stroke="#93C5FD" stroke-width="1.5"/>
      <line x1="0" y1="-26" x2="0" y2="-19" stroke="#0F172A" stroke-width="1.9"/>
      <rect x="0" y="-26" width="10" height="2.1" fill="#0F172A"/>
      <rect x="0" y="-23.9" width="10" height="2.1" fill="#DC2626"/>
      <rect x="0" y="-21.8" width="10" height="2.1" fill="#FACC15"/>
      <path d="M-15,-4 C-15,-14 -8,-20 0,-20 C8,-20 15,-14 15,-4 Z" fill="url(#gBlue)" stroke="#0F172A" stroke-width="1.9"/>
      <path d="M-8,-4 C-8,-12 -4,-19 0,-20 C4,-19 8,-12 8,-4" fill="none" stroke="#FFFFFF" stroke-width="1.1" stroke-opacity="0.7"/>
      <polygon points="-22,-1 0,-8 22,-1" fill="url(#gGold)" stroke="#0F172A" stroke-width="1.8" stroke-linejoin="round"/>
      <rect x="-20" y="-1" width="40" height="19" fill="#1E3A8A"/>
      <rect x="-17" y="1" width="4.8" height="17" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.4"/>
      <rect x="-6.5" y="1" width="4.8" height="17" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.4"/>
      <rect x="1.7" y="1" width="4.8" height="17" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.4"/>
      <rect x="12.2" y="1" width="4.8" height="17" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.4"/>
      <rect x="-24" y="18" width="48" height="4.8" rx="1.5" fill="#CBD5E1" stroke="#0F172A" stroke-width="1.8"/>
    </g>"""


def mini_eu(cx: float, cy: float, s: float = 0.78) -> str:
    stars = "".join(
        f'<circle cx="{11.0 * math.cos(i * math.pi / 6):.1f}" cy="{-1.5 + 11.0 * math.sin(i * math.pi / 6):.1f}" r="1.7" fill="#FDE047"/>'
        for i in range(12)
    )
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <circle r="29" fill="url(#haloBlue)" stroke="#93C5FD" stroke-width="1.5"/>
      <path d="M0,-24 L21,-17 L21,-1 C21,12 12,20.5 0,25 C-12,20.5 -21,12 -21,-1 L-21,-17 Z" fill="url(#gGold)" stroke="#0F172A" stroke-width="2.0" stroke-linejoin="round"/>
      <path d="M0,-20 L17,-14 L17,-1.5 C17,9 9.5,16.5 0,20.5 C-9.5,16.5 -17,9 -17,-1.5 L-17,-14 Z" fill="#1E3A8A" stroke="#0F172A" stroke-width="1.2"/>
      {stars}
      <rect x="-4.8" y="-6.2" width="9.6" height="9" rx="1.8" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.2"/>
      <line x1="-2.5" y1="-3" x2="2.5" y2="-3" stroke="#1D4ED8" stroke-width="1.5"/>
      <circle cx="14" cy="13" r="6.5" fill="#10B981" stroke="#0F172A" stroke-width="1.6"/>
      <path d="M11,13 L13.2,15.2 L17,11" fill="none" stroke="#FFFFFF" stroke-width="2.0" stroke-linecap="round"/>
    </g>"""


def mini_standards(cx: float, cy: float, s: float = 0.78) -> str:
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">
      <circle r="29" fill="url(#haloBlue)" stroke="#93C5FD" stroke-width="1.5"/>
      <polygon points="0,3 21,12 0,21 -21,12" fill="#1E40AF" stroke="#0F172A" stroke-width="1.8" stroke-linejoin="round"/>
      <polygon points="-21,12 0,21 0,25.5 -21,16.5" fill="#1E3A8A" stroke="#0F172A" stroke-width="1.5"/>
      <polygon points="21,12 0,21 0,25.5 21,16.5" fill="#2563EB" stroke="#0F172A" stroke-width="1.5"/>
      <polygon points="0,-7.5 21,1.5 0,10.5 -21,1.5" fill="#06B6D4" stroke="#0F172A" stroke-width="1.8" stroke-linejoin="round"/>
      <polygon points="-21,1.5 0,10.5 0,14.5 -21,5.5" fill="#0E7490" stroke="#0F172A" stroke-width="1.5"/>
      <polygon points="21,1.5 0,10.5 0,14.5 21,5.5" fill="#0891B2" stroke="#0F172A" stroke-width="1.5"/>
      <polygon points="0,-19 21,-10 0,-1 -21,-10" fill="#EFF6FF" stroke="#0F172A" stroke-width="1.9" stroke-linejoin="round"/>
      <polygon points="-21,-10 0,-1 0,3 -21,-6" fill="#3B82F6" stroke="#0F172A" stroke-width="1.5"/>
      <polygon points="21,-10 0,-1 0,3 21,-6" fill="#60A5FA" stroke="#0F172A" stroke-width="1.5"/>
      <circle cx="0" cy="-19" r="2.6" fill="#FDE047" stroke="#0F172A" stroke-width="1.2"/>
    </g>"""


# ---------------------------------------------------------------------------
# UI Helpers (Minimal Botanical Tags, Frosted Cards, Citation Chips)
# ---------------------------------------------------------------------------

def zone_tag(x: float, y: float, num: str, label: str, accent: str, bg: str = "rgba(8,29,36,0.82)") -> str:
    txt = f"{num} · {label}"
    w = len(txt) * 5.45 + 16
    return f"""
    <g>
      <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="17" rx="8.5" fill="{bg}" stroke="{accent}" stroke-width="1.1" stroke-opacity="0.88"/>
      <circle cx="{x + 8.5:.1f}" cy="{y + 8.5:.1f}" r="2.7" fill="{accent}"/>
      <text x="{x + 15:.1f}" y="{y + 11.4:.1f}" font-family="{FONT_MONO}" font-size="7.7" font-weight="700" letter-spacing="0.45" fill="#F1F5F9">{esc(txt)}</text>
    </g>"""


def cite_chip(txt: str, x_right: float, y_top: float, bg: str, fg: str, bd: str, fsz: float = 8.4) -> str:
    w = max(22.0, len(txt) * (fsz * 0.625) + 8.0)
    h = 15.0
    x = x_right - w
    return f"""
    <g>
      <rect x="{x:.1f}" y="{y_top:.1f}" width="{w:.1f}" height="{h:.1f}" rx="4.5" fill="{bg}" stroke="{bd}" stroke-width="0.85"/>
      <text x="{x + w / 2:.1f}" y="{y_top + 10.4:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="{fsz:.1f}" font-weight="700" fill="{fg}">{esc(txt)}</text>
    </g>"""


def leader_line(d: str, color: str, pin_x: float, pin_y: float, pin_r: float = 4.4) -> str:
    return f"""
    <g>
      <path d="{d}" fill="none" stroke="#081A20" stroke-width="3.4" stroke-opacity="0.40" stroke-linecap="round"/>
      <path d="{d}" fill="none" stroke="{color}" stroke-width="1.75" stroke-dasharray="3.5 3.5" stroke-linecap="round" stroke-opacity="0.92"/>
      <circle cx="{pin_x:.1f}" cy="{pin_y:.1f}" r="{pin_r + 3.2:.1f}" fill="{color}" fill-opacity="0.28"/>
      <circle cx="{pin_x:.1f}" cy="{pin_y:.1f}" r="{pin_r:.1f}" fill="{color}" stroke="#FFFFFF" stroke-width="1.8"/>
    </g>"""


def orb_svg(path_id: str, cycles: int, offset: float, core: str, halo: str, r: float = 3.8, cls: str = "orb") -> str:
    return (
        f'<g class="{cls}" data-path="{path_id}" data-cycles="{cycles}" data-offset="{offset:.4f}">'
        f'<circle r="{r * 2.4:.1f}" fill="{halo}" fill-opacity="0.34"/>'
        f'<circle r="{r * 1.15:.1f}" fill="#FFFFFF" fill-opacity="0.96"/>'
        f'<circle r="{r * 0.65:.1f}" fill="{core}"/>'
        f"</g>"
    )


# ---------------------------------------------------------------------------
# Build Standalone Living-Tree 4:5 HTML/SVG/JS
# ---------------------------------------------------------------------------

def build_html(reg: Registry) -> str:
    total_entities = len(reg.ecosystem["entities"])
    total_standards = len(reg.standards["standards"])
    total_oss = len(reg.toolkit["tools"])
    total_citations = len(reg.citations)

    cnt_research = reg.count_district("academia-research", "testbeds-networks")
    cnt_ot = reg.count_district("ot-adopters")
    cnt_it = reg.count_district("it-enablers")
    cnt_si = reg.count_district("consultants-integrators")
    cnt_l4 = cnt_research + cnt_ot + cnt_it + cnt_si
    cnt_ds_total = reg.count_district("manufacturing-x-dataspaces", "sibling-dataspaces")
    cnt_ds_more = cnt_ds_total - 4  # total - 4 featured; surveyed = total + Transfer-X (testbeds-networks)

    assert cnt_l4 == 84, f"Expected 84 L4 entities, got {cnt_l4}"
    assert total_entities == 151, f"Expected 151 entities, got {total_entities}"
    assert cnt_ds_total == 27, f"Expected 27 L3 dataspaces, got {cnt_ds_total}"

    # Dynamically resolved citations (NEVER hardcoded!)
    c_pol = reg.cite("gov-org-erlass-2025", "gov-pi40")
    c_eu = reg.cite("eu-battery-reg-2023", "eu-espr-2024")
    c_std = reg.cite("sem-eclass-releases", "std-iec-63278-1")

    c_idta = reg.cite("gov-idta-members", "spec-idta-01001")
    c_found = reg.cite("gov-zvei-idta-founding")
    c_opc = reg.cite("std-iec-62541-1", "std-opc-30270")

    c_edt = reg.cite("tool-eclipse-dt")
    c_create = reg.cite("tool-aascw", "tool-aaspe-explorer")
    c_val = reg.cite("tool-aas-test-engines")
    c_host = reg.cite("tool-basyx-site", "tool-faaast-gh")
    c_view = reg.cite("tool-mnestix-gh")

    c_smts = reg.cite("spec-idta-submodels-repo")
    c_02006 = reg.cite("spec-idta-02006-pdf")
    c_02023 = reg.cite("spec-idta-02023-pdf")
    c_02035 = reg.cite("spec-idta-02035-2-pdf")

    c_catena = reg.cite("ds-catena-x")
    c_factory = reg.cite("ds-factory-x")
    c_aero = reg.cite("ds-aerospace-x")
    c_energy = reg.cite("ds-energy-data-x")
    c_fork = reg.cite("bb-dcp-spec", "bb-dsp-spec", "bb-gaia-x", "tool-edc")

    c_hcdp = reg.cite("ds-hcdp")
    c_mds = reg.cite("ds-mds")
    c_rox = reg.cite("ds-rox")
    c_trans = reg.cite("ds-transfer-x")

    c_life = reg.cite("std-iec-62890")

    # -----------------------------------------------------------------------
    # Calibrated Anatomical Paths directly hugging base-living-tree.jpg pixels
    # Image bounds: x=137..943 (w=806), y=130..1210 (h=1080)
    # -----------------------------------------------------------------------
    # 1. Exposed glowing sapphire & amber roots inside cutaway slate island (bottom -> mossy rim)
    p_root_1 = "M 374,1008 C 384,974 402,952 434,922"
    p_root_2 = "M 426,1044 C 414,998 418,960 456,920"
    p_root_3 = "M 498,1054 C 524,1008 552,966 574,918"
    p_root_4 = "M 562,1054 C 588,1004 596,956 584,916"
    p_root_5 = "M 624,1048 C 670,998 670,956 638,916"
    p_root_6 = "M 684,1012 C 696,972 686,942 666,916"

    # Subtle glowing nutrient feeds from the 3 bottom grounded cards UP into the exposed roots
    p_feed_l = "M 193,1138 C 193,1084 352,1074 404,1022"
    p_feed_c = "M 537,1138 L 537,1066"
    p_feed_r = "M 881,1138 C 881,1084 720,1074 662,1024"

    # 2. Spiraling glowing emerald-mint OSS vine wrapping S-curved trunk (calibrated to bright mint pixels!)
    p_vine_low = "M 648,874 C 632,848 566,854 550,818"
    p_vine_main = (
        "M 604,812 C 600,782 528,770 462,757 "
        "C 402,745 384,724 396,696"
    )
    p_vine_top = "M 472,704 C 446,684 422,664 416,642 C 414,626 426,612 438,604"

    # 3. Arched cable-stayed footbridge deck (pavilion right terrace -> lantern post)
    p_bridge = "M 616,743 Q 704,724 774,743"
    # Measured crystal & lantern centroids
    CRYSTAL_X, CRYSTAL_Y = 546.2, 710.2
    LANTERN_X, LANTERN_Y = 774.0, 726.6
    # Measured glowing water ripple center
    WATER_X, WATER_Y = 540.0, 1102.0

    # 4. Four painted aqua-veined primary boughs (trunk fork -> 4 lush canopy clusters)
    p_bough_1 = "M 454,606 C 468,572 470,548 424,528 C 378,506 346,496 298,488"
    p_bough_2 = "M 464,602 C 498,572 522,542 510,506 C 500,482 486,466 476,448"
    p_bough_3 = "M 476,600 C 524,578 574,552 604,508 C 618,486 616,466 610,448"
    p_bough_4 = "M 488,602 C 556,576 638,572 698,538 C 742,514 768,504 804,494"

    # 5. Circular Nutrient / Telemetry Return Cycle (IEC 62890, far-right outer arc: Canopy -> Roots!)
    p_cycle = "M 1044,242 C 1063,242 1062,262 1062,286 L 1062,1154 C 1062,1178 1062,1190 1048,1190"

    # 6. Drifting golden pollen / sunlit fireflies around canopy & mist (16 deterministic closed orbits!)
    fireflies = [
        (214, 304, 7, 5, 0.00, 1, "#FDE68A", 2.3),
        (292, 266, 6, 8, 0.14, 1, "#FDE047", 2.0),
        (366, 224, 9, 5, 0.28, 1, "#FEF08A", 2.4),
        (536, 206, 8, 6, 0.42, 1, "#FDE047", 2.6),
        (606, 232, 7, 7, 0.56, 1, "#A7F3D0", 2.1),
        (718, 266, 8, 6, 0.70, 1, "#DDD6FE", 2.2),
        (792, 314, 6, 8, 0.84, 1, "#FDBA74", 2.1),
        (874, 344, 7, 5, 0.19, 1, "#FDE68A", 2.2),
        (316, 566, 8, 6, 0.33, 1, "#6EE7B7", 2.2),
        (348, 646, 6, 9, 0.49, 1, "#67E8F9", 2.0),
        (356, 782, 7, 6, 0.64, 1, "#34D399", 2.3),
        (716, 586, 8, 5, 0.77, 1, "#67E8F9", 2.1),
        (742, 668, 6, 7, 0.91, 1, "#FDE68A", 2.0),
        (704, 804, 7, 6, 0.08, 1, "#6EE7B7", 2.1),
        (324, 948, 5, 8, 0.52, 1, "#93C5FD", 1.9),
        (728, 956, 6, 7, 0.26, 1, "#FDE68A", 1.9),
    ]
    fireflies_svg = "".join(
        f'<g class="firefly" data-bx="{bx}" data-by="{by}" data-rx="{rx}" data-ry="{ry}" data-ph="{ph:.2f}" data-dir="{dr}">'
        f'<circle r="{rad * 2.5:.1f}" fill="{col}" fill-opacity="0.28"/>'
        f'<circle r="{rad:.1f}" fill="{col}"/>'
        f"</g>"
        for bx, by, rx, ry, ph, dr, col, rad in fireflies
    )

    # -----------------------------------------------------------------------
    # Zone 5 — 4 Canopy Cards (Graceful Cathedral Crown Arch!)
    # -----------------------------------------------------------------------
    def canopy_card(
        x: float, y: float, w: float, h: float,
        title: str, count_str: str, accent: str, accent_dark: str,
        sub1: str, sub2: str, icon_svg: str, extra_pill: str | None = None,
    ) -> str:
        bw = 30.0 if len(count_str) >= 2 else 23.0
        bx = x + w - 10 - bw
        pill = (
            f'<rect x="{bx - 39:.1f}" y="{y + 10.5:.1f}" width="35" height="14.5" rx="7.2" fill="#FFF1F2" stroke="#FDA4AF" stroke-width="0.9"/>'
            f'<text x="{bx - 21.5:.1f}" y="{y + 20.4:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.3" font-weight="700" fill="#BE123C">{esc(extra_pill)}</text>'
            if extra_pill
            else ""
        )
        return f"""
        <g filter="url(#shadowFloat)">
          <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="14"
                fill="rgba(248,251,252,0.94)" stroke="{accent}" stroke-width="1.85"/>
          <path d="M{x + 14:.1f},{y:.1f} L{x + w - 14:.1f},{y:.1f}" stroke="{accent}" stroke-width="4.2" stroke-linecap="round"/>
          {icon_svg}
          {pill}
          <rect x="{bx:.1f}" y="{y + 8.5:.1f}" width="{bw:.1f}" height="19" rx="9.5" fill="{accent}" stroke="{accent_dark}" stroke-width="0.8"/>
          <text x="{bx + bw / 2:.1f}" y="{y + 22.0:.1f}" text-anchor="middle" font-family="{FONT_NUM}" font-size="12.6" font-weight="700" fill="#FFFFFF">{count_str}</text>
          <text x="{x + 54:.1f}" y="{y + 32.0:.1f}" font-family="{FONT_DISPLAY}" font-size="17.2" font-weight="800" letter-spacing="-0.25" fill="#0B1324">{esc(title)}</text>
          <text x="{x + 54:.1f}" y="{y + 50.5:.1f}" font-family="{FONT_SANS}" font-size="11.6" font-weight="700" fill="#1E293B">{esc(sub1)}</text>
          <text x="{x + 54:.1f}" y="{y + 66.0:.1f}" font-family="{FONT_SANS}" font-size="10.9" font-weight="500" fill="#475569">{esc(sub2)}</text>
        </g>"""

    canopy_svg = "".join([
        # Leader lines anchored directly onto the 4 lush painted foliage clusters
        leader_line("M 178,274 C 214,310 248,332 282,360", "#34D399", 282, 360, 4.5),
        leader_line("M 432,192 C 448,216 460,232 468,249", "#FBBF24", 468, 249, 4.5),
        leader_line("M 664,192 C 658,242 652,270 648,302", "#A78BFA", 648, 302, 4.5),
        leader_line("M 902,274 C 868,314 834,348 806,384", "#FB923C", 806, 384, 4.5),
        canopy_card(24, 196, 238, 78, "Research", str(cnt_research), "#059669", "#065F46",
                    "Fraunhofer · RWTH", "ARENA2036 · TUM", mini_research(52, 236, 0.62)),
        canopy_card(278, 114, 250, 78, "OT Hardware", str(cnt_ot), "#D97706", "#92400E",
                    "Festo · Bosch* · Siemens*", "SICK · TRUMPF · HARTING", mini_ot_hardware(306, 154, 0.62)),
        canopy_card(548, 114, 250, 78, "IT Enablers", str(cnt_it), "#7C3AED", "#5B21B6",
                    "SAP · Microsoft · XITASO", "Cumulocity · sovity", mini_it_enablers(576, 154, 0.62)),
        canopy_card(814, 196, 230, 78, "Integrators", str(cnt_si), "#EA580C", "#9A3412",
                    "Accenture · Capgemini", "MHP · msg · Deloitte", mini_integrators(841, 236, 0.60), extra_pill="C-05"),
    ])

    # -----------------------------------------------------------------------
    # Zone 4 — 4 Branch Dataspace Cards (Manufacturing-X) + Fork Tag
    # -----------------------------------------------------------------------
    def branch_card(
        x: float, y: float, w: float, h: float,
        title: str, cite_txt: str, is_live: bool,
        sub1: str, sub2: str, icon_svg: str,
    ) -> str:
        rim = "#10B981" if is_live else "#0EA5E9"
        cite_bg, cite_fg, cite_bd = ("#D1FAE5", "#065F46", "#6EE7B7") if is_live else ("#E0F2FE", "#075985", "#7DD3FC")
        if is_live:
            status = f"""
              <rect x="{x + 51:.1f}" y="{y + 44.5:.1f}" width="46" height="14.5" rx="7.2" fill="#ECFDF5" stroke="#10B981" stroke-width="1.0"/>
              <circle class="live-ring" cx="{x + 60.5:.1f}" cy="{y + 51.8:.1f}" r="2.8" fill="none" stroke="#10B981" stroke-width="1.4" opacity="0.6"/>
              <circle cx="{x + 60.5:.1f}" cy="{y + 51.8:.1f}" r="2.8" fill="#10B981"/>
              <text x="{x + 67.5:.1f}" y="{y + 54.6:.1f}" font-family="{FONT_MONO}" font-size="7.4" font-weight="800" fill="#047857">LIVE</text>
              <text x="{x + 103:.1f}" y="{y + 54.8:.1f}" font-family="{FONT_SANS}" font-size="10.9" font-weight="600" fill="#047857">{esc(sub2)}</text>"""
        else:
            status = f"""
              <rect x="{x + 51:.1f}" y="{y + 44.5:.1f}" width="38" height="14.5" rx="7.2" fill="#F0F9FF" stroke="#7DD3FC" stroke-width="0.9"/>
              <text x="{x + 70.0:.1f}" y="{y + 54.4:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.3" font-weight="700" fill="#0369A1">◆ '26</text>
              <text x="{x + 95:.1f}" y="{y + 54.8:.1f}" font-family="{FONT_SANS}" font-size="10.9" font-weight="600" fill="#475569">{esc(sub2)}</text>"""
        title_fs = 15.8 if len(title) >= 12 else 16.6
        return f"""
        <g>
          <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="13"
                fill="rgba(248,251,252,0.94)" stroke="{rim}" stroke-width="1.8" filter="url(#shadowFloat)"/>
          <rect x="{x:.1f}" y="{y + 10:.1f}" width="4.2" height="{h - 20:.1f}" rx="2.1" fill="{rim}"/>
          {icon_svg}
          {cite_chip(cite_txt, x + w - 8.5, y + 7.5, cite_bg, cite_fg, cite_bd, fsz=8.2)}
          <text x="{x + 51:.1f}" y="{y + 24.5:.1f}" font-family="{FONT_DISPLAY}" font-size="{title_fs:.1f}" font-weight="800" letter-spacing="-0.2" fill="#0B1324">{esc(title)}</text>
          <text x="{x + 51:.1f}" y="{y + 39.5:.1f}" font-family="{FONT_SANS}" font-size="11.3" font-weight="700" fill="#1E293B">{esc(sub1)}</text>
          {status}
        </g>"""

    branches_svg = "".join([
        # Leader pins anchored directly onto each of the 4 painted aqua-veined primary boughs (zero crossings!)
        leader_line("M 268,554 C 316,544 342,528 370,514", "#34D399", 370, 514, 4.3),
        leader_line("M 268,628 C 362,612 442,576 504,524", "#38BDF8", 504, 524, 4.1),
        leader_line("M 796,548 C 728,518 656,506 604,496", "#38BDF8", 604, 496, 4.1),
        leader_line("M 796,628 C 760,602 732,570 712,540", "#38BDF8", 712, 540, 4.3),
        branch_card(24, 530, 244, 65, "Catena-X", c_catena, True,
                    "Automotive", "1,069 active orgs", mini_catena(49, 562.5, 0.56)),
        branch_card(24, 604, 244, 65, "Factory-X", c_factory, False,
                    "Production", "~€153M lighthouse", mini_factory(49, 636.5, 0.56)),
        branch_card(796, 530, 244, 65, "Aerospace-X", c_aero, False,
                    "Aviation", "~€56M lighthouse", mini_aero(821, 562.5, 0.56)),
        branch_card(796, 604, 244, 65, "energy data-X", c_energy, False,
                    "Power Grid · ~€9.5M", f"+{cnt_ds_more} spaces", mini_energy(821, 636.5, 0.56)),
        # Fork protocol translucent dark-teal glass pill hovering in calm glowing aqua sky right of roof!
        leader_line("M 594,616 C 562,608 542,592 528,576", "#5EEAD4", 528, 576, 3.6),
        f"""<g filter="url(#shadowSoft)">
          <rect x="594" y="598" width="184" height="36" rx="18" fill="rgba(8,31,39,0.88)" stroke="#5EEAD4" stroke-width="1.35"/>
          <text x="686" y="613.2" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="10.2" font-weight="800" letter-spacing="0.2" fill="#ECFEFF">EDC · DSP · DCP · Gaia-X 3.0</text>
          <text x="686" y="626.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.8" font-weight="700" fill="#6EE7B7">{esc(c_fork)}</text>
        </g>""",
    ])

    # -----------------------------------------------------------------------
    # Zone 3 — Heartwood Pavilion Cards (IDTA & AAS v3.2 + OPC UA Bridge)
    # -----------------------------------------------------------------------
    heartwood_svg = f"""
      <!-- Leader from IDTA card to left pane of warm glowing glass pavilion (leaves blue crystal 100% clear!) -->
      {leader_line("M 318,742 C 378,732 426,718 468,712", "#FB7185", 468, 712, 4.6)}
      <!-- Leader from OPC UA card straight to glowing right footbridge lantern perch -->
      {leader_line("M 796,742 C 786,737 780,733 774,727", "#FBBF24", 774, 727, 4.2)}

      <!-- Left Flagship Pavilion Card: IDTA & AAS v3.2 -->
      <g filter="url(#shadowHero)">
        <rect x="24" y="700" width="294" height="104" rx="15"
              fill="rgba(255,252,252,0.96)" stroke="#E11D48" stroke-width="2.1"/>
        <rect x="24" y="712" width="4.8" height="80" rx="2.4" fill="url(#gRose)"/>
        {mini_aas(59, 752, 0.72)}
        {cite_chip(c_idta, 309, 707, "#FFE4E6", "#9F1239", "#FDA4AF", fsz=8.2)}
        <text x="92" y="736" font-family="{FONT_DISPLAY}" font-size="18.0" font-weight="800" letter-spacing="-0.3" fill="#0B1324">IDTA &amp; AAS v3.2</text>
        <text x="92" y="754.5" font-family="{FONT_SANS}" font-size="12.0" font-weight="700" fill="#1E293B">142 Members · 58 Templates</text>
        <text x="92" y="770.5" font-family="{FONT_SANS}" font-size="11.0" font-weight="500" fill="#475569">ZVEI · VDMA · Bitkom (+20) <tspan font-family="{FONT_MONO}" font-size="8.6" font-weight="700" fill="#9F1239">{esc(c_found)}</tspan></text>
        <rect x="92" y="780.0" width="136" height="16.0" rx="8.0" fill="#E11D48"/>
        <text x="160" y="791.0" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.4" font-weight="700" letter-spacing="0.3" fill="#FFFFFF">HEART HUB · VR 16747</text>
      </g>

      <!-- Right Footbridge Card: OPC UA Bridge -->
      <g filter="url(#shadowFloat)">
        <rect x="792" y="700" width="248" height="104" rx="15"
              fill="rgba(255,252,247,0.95)" stroke="#D97706" stroke-width="2.0"/>
        <rect x="1035.2" y="712" width="4.8" height="80" rx="2.4" fill="url(#gGold)"/>
        {mini_bridge(822, 752, 0.62)}
        {cite_chip(c_opc, 1029, 706.5, "#FEF3C7", "#92400E", "#FCD34D", fsz=7.9)}
        <text x="850" y="737.5" font-family="{FONT_DISPLAY}" font-size="16.8" font-weight="800" letter-spacing="-0.25" fill="#0B1324">OPC UA Bridge</text>
        <text x="850" y="755.5" font-family="{FONT_SANS}" font-size="12.0" font-weight="700" fill="#1E293B">IEC 62541 · I4AAS</text>
        <text x="850" y="771.0" font-family="{FONT_SANS}" font-size="10.7" font-weight="500" fill="#475569">Modeling, Security &amp; Comm</text>
        <rect x="850" y="780.0" width="114" height="16.0" rx="8.0" fill="#FEF3C7" stroke="#F59E0B" stroke-width="0.9"/>
        <text x="907" y="791.0" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.4" font-weight="700" fill="#92400E">OPC 30270 · UMATI</text>
      </g>"""

    # -----------------------------------------------------------------------
    # Zone 2 — Sap & Vines (OSS Stack Card LEFT + Submodels & Maturity RIGHT)
    # -----------------------------------------------------------------------
    oss_steps = [
        ("1", "Create", "AASPE · AAS Core", c_create, False),
        ("2", "Validate", "aas-test-engines", c_val, True),
        ("3", "Host", "BaSyx v2 · FA³ST", c_host, False),
        ("4", "View", "Mnestix · Web UI", c_view, False),
    ]
    oss_rows_svg = []
    for idx_s, (num, stitle, ssub, scite, is_val) in enumerate(oss_steps):
        ry = 876 + idx_s * 40.5
        row_bg = "#ECFDF5" if is_val else "#FFFFFF"
        row_bd = "#059669" if is_val else "#A7F3D0"
        pre_tag = (
            f'<rect x="148" y="{ry + 5.5:.1f}" width="60" height="12.5" rx="6.2" fill="#059669"/>'
            f'<text x="178" y="{ry + 14.2:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.4" font-weight="700" fill="#FFFFFF">PRE-DEPLOY</text>'
            if is_val else ""
        )
        arrow_dn = (
            f'<path d="M51,{ry + 33.8:.1f} L51,{ry + 38.6:.1f} M48.2,{ry + 36.2:.1f} L51,{ry + 39.2:.1f} L53.8,{ry + 36.2:.1f}" '
            f'fill="none" stroke="#059669" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
            if idx_s < 3 else ""
        )
        oss_rows_svg.append(f"""
          <g class="oss-step" data-idx="{idx_s}">
            <rect class="oss-row-bg" x="35" y="{ry:.1f}" width="276" height="33.5" rx="9"
                  fill="{row_bg}" stroke="{row_bd}" stroke-width="{'1.5' if is_val else '1.0'}"/>
            <circle cx="51" cy="{ry + 16.8:.1f}" r="9.5" fill="{'url(#gMint)' if is_val else '#D1FAE5'}" stroke="#059669" stroke-width="1.1"/>
            <text x="51" y="{ry + 20.6:.1f}" text-anchor="middle" font-family="{FONT_NUM}" font-size="11.5" font-weight="700" fill="{'#FFFFFF' if is_val else '#065F46'}">{num}</text>
            <text x="68" y="{ry + 15.2:.1f}" font-family="{FONT_DISPLAY}" font-size="13.4" font-weight="800" fill="#0B1324">{esc(stitle)}</text>
            {pre_tag}
            <text x="68" y="{ry + 27.8:.1f}" font-family="{FONT_SANS}" font-size="10.4" font-weight="600" fill="#334155">{esc(ssub)}</text>
            {cite_chip(scite, 305, ry + 9.2, "#D1FAE5", "#065F46", "#6EE7B7", fsz=7.7)}
          </g>
          {arrow_dn}""")

    submodel_rows = [
        ("Nameplate", "IDTA 02006", c_02006, "#34D399"),
        ("Carbon Footprint", "IDTA 02023", c_02023, "#FBBF24"),
        ("Battery Passport", "IDTA 02035", c_02035, "#38BDF8"),
        ("Product Passport", "IDTA 02099-1", c_smts, "#A78BFA"),
    ]
    smt_svg = []
    for idx_m, (mname, mcode, mcite, mcol) in enumerate(submodel_rows):
        my = 877 + idx_m * 24.5
        smt_svg.append(f"""
          <rect x="762" y="{my:.1f}" width="265" height="20.5" rx="6" fill="rgba(255,255,255,0.065)" stroke="rgba(148,163,184,0.18)" stroke-width="0.75"/>
          <circle cx="772.5" cy="{my + 10.2:.1f}" r="3.1" fill="{mcol}"/>
          <text x="781" y="{my + 13.7:.1f}" font-family="{FONT_SANS}" font-size="10.7" font-weight="700" fill="#F8FAFC">{esc(mname)}</text>
          <text x="980" y="{my + 13.5:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="8.4" font-weight="600" fill="#CBD5E1">{esc(mcode)}</text>
          <text x="1021" y="{my + 13.5:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="7.9" font-weight="700" fill="#6EE7B7">{esc(mcite)}</text>""")

    vines_svg = f"""
      <!-- Leaders anchoring Open-Source Stack straight to painted spiraling emerald vine & moss base -->
      {leader_line("M 322,876 C 362,848 386,796 406,746", "#34D399", 406, 746, 4.3)}
      {leader_line("M 322,920 C 378,904 424,878 468,856", "#10B981", 468, 856, 3.8)}
      <!-- Subtle leader from Key Submodels right card to lower trunk base -->
      {leader_line("M 750,892 C 708,882 678,874 648,872", "#5EEAD4", 648, 872, 3.8)}

      <!-- Left Mint-Emerald Card: Open-Source Stack (C-03, Validate BEFORE Host!) -->
      <g>
        <rect x="24" y="838" width="298" height="207" rx="15"
              fill="rgba(244,253,249,0.95)" stroke="#059669" stroke-width="2.0" filter="url(#shadowFloat)"/>
        <path d="M38,838 L308,838" stroke="#059669" stroke-width="4.2" stroke-linecap="round"/>
        <text x="36" y="859" font-family="{FONT_DISPLAY}" font-size="16.4" font-weight="800" letter-spacing="-0.2" fill="#0B1324">Open-Source Stack</text>
        <text x="36" y="870.5" font-family="{FONT_MONO}" font-size="7.3" font-weight="700" letter-spacing="0.25" fill="#047857">ECLIPSE DIGITAL TWIN · C-03 · {total_oss} REPOS</text>
        {cite_chip(c_edt, 311, 846, "#D1FAE5", "#065F46", "#6EE7B7", fsz=7.9)}
        {"".join(oss_rows_svg)}
      </g>

      <!-- Right Dark-Teal Glass Balance Card: Key Submodels & Sibling Dataspaces -->
      <g filter="url(#shadowFloat)">
        <rect x="750" y="838" width="290" height="207" rx="15"
              fill="rgba(9,32,40,0.90)" stroke="#5EEAD4" stroke-width="1.5" stroke-opacity="0.72"/>
        <path d="M764,838 L1026,838" stroke="#2DD4BF" stroke-width="3.6" stroke-linecap="round"/>
        <text x="762" y="859" font-family="{FONT_DISPLAY}" font-size="16.2" font-weight="800" letter-spacing="-0.2" fill="#F8FAFC">Key Submodels</text>
        <text x="762" y="870.5" font-family="{FONT_MONO}" font-size="7.2" font-weight="700" letter-spacing="0.3" fill="#99F6E4">PUBLISHED IDTA TEMPLATES · 58 IDs</text>
        {cite_chip(c_smts, 1028, 846, "rgba(16,185,129,0.22)", "#A7F3D0", "#34D399", fsz=7.9)}
        {"".join(smt_svg)}

        <!-- Divider -->
        <line x1="762" y1="981" x2="1028" y2="981" stroke="#5EEAD4" stroke-opacity="0.26" stroke-width="1.0"/>
        <text x="762" y="996" font-family="{FONT_MONO}" font-size="7.7" font-weight="700" letter-spacing="0.35" fill="#99F6E4">DATASPACE MATURITY · {cnt_ds_total + 1} SURVEYED</text>
        <text x="762" y="1012" font-family="{FONT_SANS}" font-size="10.2" font-weight="600" fill="#E2E8F0">
          <tspan fill="#34D399" font-weight="800">●</tspan> Live Production    <tspan fill="#38BDF8" font-weight="800">◆</tspan> Phase 1 Ended ('26)
        </text>
        <text x="762" y="1027" font-family="{FONT_SANS}" font-size="9.6" font-weight="600" fill="#CBD5E1">
          HCDP <tspan font-family="{FONT_MONO}" font-size="8.0" fill="#6EE7B7">{esc(c_hcdp)}</tspan>  ·  MDS <tspan font-family="{FONT_MONO}" font-size="8.0" fill="#6EE7B7">{esc(c_mds)}</tspan>
        </text>
        <text x="762" y="1039.5" font-family="{FONT_SANS}" font-size="9.6" font-weight="600" fill="#CBD5E1">
          RoX <tspan font-family="{FONT_MONO}" font-size="8.0" fill="#6EE7B7">{esc(c_rox)}</tspan>  ·  Transfer-X <tspan font-family="{FONT_MONO}" font-size="8.0" fill="#6EE7B7">{esc(c_trans)}</tspan>
        </text>
      </g>"""

    # -----------------------------------------------------------------------
    # Zone 1 — 3 Grounded Frosted Bottom Root Cards (Policy, EU Laws, Standards)
    # -----------------------------------------------------------------------
    def root_card(
        x: float, title: str, cite_txt: str, tag_txt: str,
        sub1: str, sub2: str, icon_svg: str, accent: str,
    ) -> str:
        w, h, y = 326.0, 102.0, 1140.0
        cx_c = x + w / 2.0
        tag_w = len(tag_txt) * 4.8 + 12.0
        return f"""
        <g filter="url(#shadowFloat)">
          <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="15"
                fill="rgba(246,250,255,0.95)" stroke="{accent}" stroke-width="2.0"/>
          <path d="M{x + 15:.1f},{y:.1f} L{x + w - 15:.1f},{y:.1f}" stroke="{accent}" stroke-width="4.2" stroke-linecap="round"/>
          {icon_svg}
          {cite_chip(cite_txt, x + w - 11, y + 10, "#DBEAFE", "#1E40AF", "#93C5FD", fsz=8.4)}
          <text x="{x + 74:.1f}" y="{y + 37.5:.1f}" font-family="{FONT_DISPLAY}" font-size="18.6" font-weight="800" letter-spacing="-0.25" fill="#0B1324">{esc(title)}</text>
          <text x="{x + 74:.1f}" y="{y + 57.0:.1f}" font-family="{FONT_SANS}" font-size="12.6" font-weight="700" fill="#1E293B">{esc(sub1)}</text>
          <text x="{x + 74:.1f}" y="{y + 73.5:.1f}" font-family="{FONT_SANS}" font-size="11.6" font-weight="500" fill="#475569">{esc(sub2)}</text>
          <rect x="{x + 74:.1f}" y="{y + 80.5:.1f}" width="{tag_w:.1f}" height="15.0" rx="7.5" fill="#EFF6FF" stroke="#93C5FD" stroke-width="0.9"/>
          <text x="{x + 74 + tag_w / 2:.1f}" y="{y + 90.6:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.3" font-weight="700" fill="#1D4ED8">{esc(tag_txt)}</text>
          <!-- Top glowing port pin where root vein connects -->
          <circle cx="{cx_c:.1f}" cy="{y:.1f}" r="5.5" fill="{accent}" stroke="#FFFFFF" stroke-width="2.0"/>
        </g>"""

    roots_cards_svg = "".join([
        root_card(30, "German Policy", c_pol, "2025 RENAME", "BMWE · BMFTR · BMDS",
                  "Plattform Industrie 4.0", mini_policy(67, 1191, 0.78), "#2563EB"),
        root_card(374, "EU Digital Laws", c_eu, "6 JTC 24 ENs", "ESPR / DPP · Battery Reg",
                  "Data Act · EU CRA", mini_eu(411, 1191, 0.78), "#1D4ED8"),
        root_card(718, "Core Standards", c_std, "RAMI 4.0 · IRDI", "IEC 63278 · ISO 23247",
                  "RAMI 4.0 · ECLASS 17", mini_standards(755, 1191, 0.78), "#0284C7"),
    ])

    # -----------------------------------------------------------------------
    # Ultra-Clean Footer Citation Key (100% synced dynamically with used_keys!)
    # -----------------------------------------------------------------------
    used_sorted = sorted(reg.used_keys, key=lambda k: reg.key_to_num[k])
    n_cits = len(used_sorted)
    r1 = math.ceil(n_cits / 3)
    r2 = math.ceil((n_cits - r1) / 2)
    rows = [used_sorted[:r1], used_sorted[r1 : r1 + r2], used_sorted[r1 + r2 :]]
    footer_rows_svg = []
    for ry, rkeys in zip((1301.5, 1314.0, 1326.5), rows):
        spans = []
        for idx_k, k in enumerate(rkeys):
            num = reg.key_to_num[k]
            lbl = esc(reg.short_label(k))
            sep = '<tspan fill="#334155"> · </tspan>' if idx_k > 0 else ""
            spans.append(
                f'{sep}<tspan font-family="{FONT_MONO}" font-weight="700" fill="#A7F3D0">[{num}]</tspan>'
                f'<tspan fill="#CBD5E1"> {lbl}</tspan>'
            )
        footer_rows_svg.append(
            f'<text x="540" y="{ry:.1f}" text-anchor="middle" font-family="{FONT_SANS}" '
            f'font-size="8.4" font-weight="500">{"".join(spans)}</text>'
        )

    svg_doc = f"""<svg id="poster" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <defs>
    <!-- Seamless vertical sky-to-water gradient matched stop-for-stop to base-living-tree.jpg edges! -->
    <linearGradient id="bgSky" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%"   stop-color="#142833"/>
      <stop offset="9.6%" stop-color="#1E3541"/>
      <stop offset="25%"  stop-color="#24414A"/>
      <stop offset="42%"  stop-color="#2E4C55"/>
      <stop offset="50%"  stop-color="#2F4D56"/>
      <stop offset="65%"  stop-color="#203A46"/>
      <stop offset="81%"  stop-color="#142D34"/>
      <stop offset="90%"  stop-color="#11232A"/>
      <stop offset="100%" stop-color="#09171D"/>
    </linearGradient>

    <!-- Smooth feathered top & bottom dark-teal vignettes (zero hard band edge!) -->
    <linearGradient id="vigTop" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%"   stop-color="#091820" stop-opacity="0.46"/>
      <stop offset="55%"  stop-color="#0B1B23" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#0B1B23" stop-opacity="0.0"/>
    </linearGradient>
    <linearGradient id="vigBot" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%"   stop-color="#061217" stop-opacity="0.0"/>
      <stop offset="50%"  stop-color="#061217" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#050F14" stop-opacity="0.62"/>
    </linearGradient>

    <!-- Soft side-edge & top/bottom horizontal/vertical feather masks (ZERO visible rectangle seam!) -->
    <linearGradient id="fadeX" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%"   stop-color="#000000"/>
      <stop offset="10%"  stop-color="#FFFFFF"/>
      <stop offset="90%"  stop-color="#FFFFFF"/>
      <stop offset="100%" stop-color="#000000"/>
    </linearGradient>
    <linearGradient id="fadeY" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%"   stop-color="#000000"/>
      <stop offset="7%"   stop-color="#FFFFFF"/>
      <stop offset="91%"  stop-color="#FFFFFF"/>
      <stop offset="100%" stop-color="#000000"/>
    </linearGradient>
    <mask id="artFeatherMask" maskUnits="userSpaceOnUse" x="{ART_X:.0f}" y="{ART_Y:.0f}" width="{ART_W:.0f}" height="{ART_H:.0f}">
      <rect x="{ART_X:.0f}" y="{ART_Y:.0f}" width="{ART_W:.0f}" height="{ART_H:.0f}" fill="url(#fadeX)"/>
      <rect x="{ART_X:.0f}" y="{ART_Y:.0f}" width="{ART_W:.0f}" height="{ART_H:.0f}" fill="url(#fadeY)" style="mix-blend-mode:multiply"/>
    </mask>

    <!-- Top Solarpunk Jewel Ribbon & Hero Bar -->
    <linearGradient id="topRibbon" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%"   stop-color="#10B981"/>
      <stop offset="28%"  stop-color="#38BDF8"/>
      <stop offset="54%"  stop-color="#FBBF24"/>
      <stop offset="78%"  stop-color="#A78BFA"/>
      <stop offset="100%" stop-color="#FB7185"/>
    </linearGradient>
    <linearGradient id="heroBar" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%"   stop-color="#34D399"/>
      <stop offset="55%"  stop-color="#38BDF8"/>
      <stop offset="100%" stop-color="#FBBF24"/>
    </linearGradient>
    <linearGradient id="gradRule" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%"   stop-color="#34D399" stop-opacity="0.55"/>
      <stop offset="50%"  stop-color="#5EEAD4" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#FBBF24" stop-opacity="0.45"/>
    </linearGradient>
    <linearGradient id="gradCycle" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%"   stop-color="#FB923C"/>
      <stop offset="45%"  stop-color="#FBBF24"/>
      <stop offset="100%" stop-color="#38BDF8"/>
    </linearGradient>

    <!-- Radial volumetric glows for crystal, pavilion & lantern -->
    <radialGradient id="crystalGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%"   stop-color="#E0F2FE" stop-opacity="0.95"/>
      <stop offset="32%"  stop-color="#38BDF8" stop-opacity="0.55"/>
      <stop offset="70%"  stop-color="#0EA5E9" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#0EA5E9" stop-opacity="0.0"/>
    </radialGradient>
    <radialGradient id="pavWarmGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%"   stop-color="#FEF08A" stop-opacity="0.34"/>
      <stop offset="65%"  stop-color="#F59E0B" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#F59E0B" stop-opacity="0.0"/>
    </radialGradient>
    <radialGradient id="lanternGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%"   stop-color="#FFFBEB" stop-opacity="0.95"/>
      <stop offset="35%"  stop-color="#FDE047" stop-opacity="0.60"/>
      <stop offset="75%"  stop-color="#F59E0B" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#F59E0B" stop-opacity="0.0"/>
    </radialGradient>

    <!-- Soft shadows for floating cards -->
    <filter id="shadowFloat" x="-8%" y="-12%" width="116%" height="134%">
      <feDropShadow dx="0" dy="8" stdDeviation="9" flood-color="#020B0E" flood-opacity="0.38"/>
      <feDropShadow dx="0" dy="2" stdDeviation="2.5" flood-color="#020B0E" flood-opacity="0.22"/>
    </filter>
    <filter id="shadowHero" x="-8%" y="-12%" width="116%" height="136%">
      <feDropShadow dx="0" dy="9" stdDeviation="11" flood-color="#020B0E" flood-opacity="0.44"/>
      <feDropShadow dx="0" dy="0" stdDeviation="5" flood-color="#FB7185" flood-opacity="0.22"/>
    </filter>
    <filter id="shadowSoft" x="-10%" y="-18%" width="120%" height="145%">
      <feDropShadow dx="0" dy="4" stdDeviation="5" flood-color="#020B0E" flood-opacity="0.34"/>
    </filter>
    <filter id="titleShadow" x="-4%" y="-15%" width="108%" height="145%">
      <feDropShadow dx="0" dy="2" stdDeviation="4" flood-color="#031015" flood-opacity="0.55"/>
    </filter>

    <!-- Mini-icon gradients -->
    <radialGradient id="haloMint" cx="38%" cy="30%" r="72%"><stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#D1FAE5"/></radialGradient>
    <radialGradient id="haloAmber" cx="38%" cy="30%" r="72%"><stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#FEF3C7"/></radialGradient>
    <radialGradient id="haloViolet" cx="38%" cy="30%" r="72%"><stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#EDE9FE"/></radialGradient>
    <radialGradient id="haloCoral" cx="38%" cy="30%" r="72%"><stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#FFEDD5"/></radialGradient>
    <radialGradient id="haloCyan" cx="38%" cy="30%" r="72%"><stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#CFFAFE"/></radialGradient>
    <radialGradient id="haloRose" cx="38%" cy="30%" r="72%"><stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#FFE4E6"/></radialGradient>
    <radialGradient id="haloBlue" cx="38%" cy="30%" r="72%"><stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#DBEAFE"/></radialGradient>
    <radialGradient id="gLens" cx="35%" cy="30%" r="70%"><stop offset="0%" stop-color="#E0F2FE"/><stop offset="100%" stop-color="#0284C7"/></radialGradient>
    <linearGradient id="gMint" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#34D399"/><stop offset="100%" stop-color="#047857"/></linearGradient>
    <linearGradient id="gGold" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#FDE047"/><stop offset="55%" stop-color="#F59E0B"/><stop offset="100%" stop-color="#D97706"/></linearGradient>
    <linearGradient id="gViolet" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#A78BFA"/><stop offset="100%" stop-color="#5B21B6"/></linearGradient>
    <linearGradient id="gBlue" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#60A5FA"/><stop offset="100%" stop-color="#1D4ED8"/></linearGradient>
    <linearGradient id="gCoral" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#FDBA74"/><stop offset="100%" stop-color="#EA580C"/></linearGradient>
    <linearGradient id="gRose" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#FB7185"/><stop offset="100%" stop-color="#BE123C"/></linearGradient>
  </defs>

  <!-- =================================================================== -->
  <!-- 1. SEAMLESS DEEP-TEAL STUDIO BACKDROP + FEATHERED TREE ART (STATIC) -->
  <!-- =================================================================== -->
  <rect width="{W}" height="{H}" fill="url(#bgSky)"/>
  <!-- Smooth gradient top/bottom edge vignettes (100% static, zero hard line!) -->
  <rect x="0" y="0" width="{W}" height="210" fill="url(#vigTop)"/>
  <rect x="0" y="1090" width="{W}" height="260" fill="url(#vigBot)"/>

  <!-- Feathered 3D-painterly Solarpunk Living Tree illustration (100% text-free) -->
  <g mask="url(#artFeatherMask)">
    <image href="base-living-tree.jpg" x="{ART_X:.0f}" y="{ART_Y:.0f}" width="{ART_W:.0f}" height="{ART_H:.0f}" preserveAspectRatio="xMidYMid slice"/>
  </g>

  <!-- Crisp top 5px & bottom 3px jewel accent ribbons -->
  <rect x="0" y="0" width="{W}" height="5" fill="url(#topRibbon)"/>
  <rect x="0" y="{H - 3}" width="{W}" height="3" fill="url(#topRibbon)" fill-opacity="0.80"/>

  <!-- =================================================================== -->
  <!-- 2. ANIMATED BIOLUMINESCENT TREE OVERLAYS (CALIBRATED TO ARTWORK!)   -->
  <!-- =================================================================== -->
  <!-- 2A. Rippling Luminous Water Base (3 concentric expanding ellipses) -->
  <g id="anim-water">
    <ellipse class="water-ring" data-offset="0.00" cx="{WATER_X:.1f}" cy="{WATER_Y:.1f}" rx="85" ry="12" fill="none" stroke="#67E8F9" stroke-width="1.8" opacity="0.0"/>
    <ellipse class="water-ring" data-offset="0.33" cx="{WATER_X:.1f}" cy="{WATER_Y:.1f}" rx="85" ry="12" fill="none" stroke="#5EEAD4" stroke-width="1.6" opacity="0.0"/>
    <ellipse class="water-ring" data-offset="0.67" cx="{WATER_X:.1f}" cy="{WATER_Y:.1f}" rx="85" ry="12" fill="none" stroke="#A5F3FC" stroke-width="1.5" opacity="0.0"/>
  </g>

  <!-- 2B. Root Card Feeds + Bioluminescent Exposed Root Nutrients -->
  <g id="anim-roots">
    <!-- Subtle nutrient veins linking the 3 bottom cards up into exposed roots -->
    <path d="{p_feed_l}" fill="none" stroke="#38BDF8" stroke-width="4.5" stroke-opacity="0.14"/>
    <path d="{p_feed_c}" fill="none" stroke="#FBBF24" stroke-width="4.5" stroke-opacity="0.14"/>
    <path d="{p_feed_r}" fill="none" stroke="#38BDF8" stroke-width="4.5" stroke-opacity="0.14"/>
    <path id="pf-l" class="march" data-period="16" data-cycles="4" data-dir="1" d="{p_feed_l}" fill="none" stroke="#60A5FA" stroke-width="1.9" stroke-dasharray="5 11" stroke-linecap="round" stroke-opacity="0.78"/>
    <path id="pf-c" class="march" data-period="16" data-cycles="3" data-dir="1" d="{p_feed_c}" fill="none" stroke="#FDE047" stroke-width="1.9" stroke-dasharray="5 11" stroke-linecap="round" stroke-opacity="0.78"/>
    <path id="pf-r" class="march" data-period="16" data-cycles="4" data-dir="1" d="{p_feed_r}" fill="none" stroke="#38BDF8" stroke-width="1.9" stroke-dasharray="5 11" stroke-linecap="round" stroke-opacity="0.78"/>

    <!-- Glowing exposed root veins climbing cutaway slate island -->
    <path id="pr-1" class="march" data-period="14" data-cycles="4" data-dir="1" d="{p_root_1}" fill="none" stroke="#60A5FA" stroke-width="2.0" stroke-dasharray="5 9" stroke-linecap="round" stroke-opacity="0.72"/>
    <path id="pr-2" class="march" data-period="14" data-cycles="4" data-dir="1" d="{p_root_2}" fill="none" stroke="#93C5FD" stroke-width="2.0" stroke-dasharray="5 9" stroke-linecap="round" stroke-opacity="0.72"/>
    <path id="pr-3" class="march" data-period="14" data-cycles="4" data-dir="1" d="{p_root_3}" fill="none" stroke="#FBBF24" stroke-width="2.0" stroke-dasharray="5 9" stroke-linecap="round" stroke-opacity="0.74"/>
    <path id="pr-4" class="march" data-period="14" data-cycles="4" data-dir="1" d="{p_root_4}" fill="none" stroke="#60A5FA" stroke-width="2.0" stroke-dasharray="5 9" stroke-linecap="round" stroke-opacity="0.72"/>
    <path id="pr-5" class="march" data-period="14" data-cycles="4" data-dir="1" d="{p_root_5}" fill="none" stroke="#FDE047" stroke-width="2.1" stroke-dasharray="5 9" stroke-linecap="round" stroke-opacity="0.78"/>
    <path id="pr-6" class="march" data-period="14" data-cycles="3" data-dir="1" d="{p_root_6}" fill="none" stroke="#60A5FA" stroke-width="1.8" stroke-dasharray="4 10" stroke-linecap="round" stroke-opacity="0.68"/>

    <!-- Climbing root nutrient pearls -->
    {orb_svg("pf-l", 1, 0.12, "#38BDF8", "#60A5FA", 3.3)}
    {orb_svg("pf-c", 2, 0.45, "#FBBF24", "#FDE047", 3.1)}
    {orb_svg("pf-r", 1, 0.68, "#38BDF8", "#67E8F9", 3.3)}
    {orb_svg("pr-1", 1, 0.05, "#60A5FA", "#93C5FD", 2.9)}
    {orb_svg("pr-2", 1, 0.40, "#38BDF8", "#93C5FD", 3.1)}
    {orb_svg("pr-3", 1, 0.22, "#F59E0B", "#FDE047", 3.1)}
    {orb_svg("pr-4", 1, 0.72, "#60A5FA", "#93C5FD", 2.9)}
    {orb_svg("pr-5", 1, 0.54, "#F59E0B", "#FDE047", 3.2)}
    {orb_svg("pr-6", 1, 0.86, "#38BDF8", "#93C5FD", 2.7)}
  </g>

  <!-- 2C. Spiraling Emerald-Mint OSS Vine Sap -->
  <g id="anim-vine">
    <path d="{p_vine_low}"  fill="none" stroke="#34D399" stroke-width="6.5" stroke-opacity="0.18" stroke-linecap="round"/>
    <path d="{p_vine_main}" fill="none" stroke="#34D399" stroke-width="7.0" stroke-opacity="0.22" stroke-linecap="round"/>
    <path d="{p_vine_top}"  fill="none" stroke="#34D399" stroke-width="6.0" stroke-opacity="0.18" stroke-linecap="round"/>
    <path id="pv-low"  class="march" data-period="14" data-cycles="4" data-dir="1" d="{p_vine_low}"  fill="none" stroke="#A7F3D0" stroke-width="2.3" stroke-dasharray="6 8" stroke-linecap="round" stroke-opacity="0.88"/>
    <path id="pv-main" class="march" data-period="14" data-cycles="5" data-dir="1" d="{p_vine_main}" fill="none" stroke="#A7F3D0" stroke-width="2.5" stroke-dasharray="6 8" stroke-linecap="round" stroke-opacity="0.92"/>
    <path id="pv-top"  class="march" data-period="14" data-cycles="4" data-dir="1" d="{p_vine_top}"  fill="none" stroke="#A7F3D0" stroke-width="2.2" stroke-dasharray="5 9" stroke-linecap="round" stroke-opacity="0.88"/>
    {orb_svg("pv-low",  1, 0.15, "#10B981", "#6EE7B7", 3.6)}
    {orb_svg("pv-main", 1, 0.08, "#10B981", "#6EE7B7", 4.1)}
    {orb_svg("pv-main", 1, 0.58, "#059669", "#A7F3D0", 3.5)}
    {orb_svg("pv-top",  1, 0.35, "#10B981", "#6EE7B7", 3.6)}
  </g>

  <!-- 2D. Four Aqua-Veined Primary Bough Sovereign Flows (Manufacturing-X) -->
  <g id="anim-boughs">
    <path d="{p_bough_1}" fill="none" stroke="#22D3EE" stroke-width="5.8" stroke-opacity="0.18" stroke-linecap="round"/>
    <path d="{p_bough_2}" fill="none" stroke="#22D3EE" stroke-width="5.8" stroke-opacity="0.18" stroke-linecap="round"/>
    <path d="{p_bough_3}" fill="none" stroke="#22D3EE" stroke-width="5.8" stroke-opacity="0.18" stroke-linecap="round"/>
    <path d="{p_bough_4}" fill="none" stroke="#22D3EE" stroke-width="5.8" stroke-opacity="0.18" stroke-linecap="round"/>
    <path id="pb-1" class="march" data-period="16" data-cycles="4" data-dir="1" d="{p_bough_1}" fill="none" stroke="#A5F3FC" stroke-width="2.2" stroke-dasharray="6 10" stroke-linecap="round" stroke-opacity="0.88"/>
    <path id="pb-2" class="march" data-period="16" data-cycles="4" data-dir="1" d="{p_bough_2}" fill="none" stroke="#A5F3FC" stroke-width="2.2" stroke-dasharray="6 10" stroke-linecap="round" stroke-opacity="0.88"/>
    <path id="pb-3" class="march" data-period="16" data-cycles="4" data-dir="1" d="{p_bough_3}" fill="none" stroke="#A5F3FC" stroke-width="2.2" stroke-dasharray="6 10" stroke-linecap="round" stroke-opacity="0.88"/>
    <path id="pb-4" class="march" data-period="16" data-cycles="5" data-dir="1" d="{p_bough_4}" fill="none" stroke="#A5F3FC" stroke-width="2.2" stroke-dasharray="6 10" stroke-linecap="round" stroke-opacity="0.88"/>
    <!-- Bright cyan-white traveling orbs climbing all 4 branches -->
    {orb_svg("pb-1", 1, 0.06, "#10B981", "#6EE7B7", 4.0)}
    {orb_svg("pb-1", 1, 0.56, "#06B6D4", "#67E8F9", 3.4)}
    {orb_svg("pb-2", 1, 0.24, "#0EA5E9", "#7DD3FC", 3.8)}
    {orb_svg("pb-2", 1, 0.74, "#FBBF24", "#FDE047", 3.3)}
    {orb_svg("pb-3", 1, 0.38, "#06B6D4", "#A5F3FC", 3.8)}
    {orb_svg("pb-3", 1, 0.88, "#A78BFA", "#DDD6FE", 3.3)}
    {orb_svg("pb-4", 1, 0.16, "#0EA5E9", "#67E8F9", 4.0)}
    {orb_svg("pb-4", 1, 0.66, "#06B6D4", "#A5F3FC", 3.4)}
  </g>

  <!-- 2E. Breathing Glass Pavilion, Hovering AAS Crystal & Orbiting Sparkles -->
  <g id="anim-pavilion">
    <!-- Subtle warm golden interior shimmer behind panes -->
    <ellipse class="pav-warm" cx="{CRYSTAL_X:.1f}" cy="{CRYSTAL_Y - 2:.1f}" rx="44" ry="30" fill="url(#pavWarmGlow)" opacity="0.65"/>
    <!-- Luminous sky-blue volumetric breathing halo right on hovering crystal -->
    <circle class="crys-halo" cx="{CRYSTAL_X:.1f}" cy="{CRYSTAL_Y:.1f}" r="22" fill="url(#crystalGlow)" opacity="0.72"/>
    <!-- Specular diamond glint on crystal upper facet -->
    <g class="crys-glint" transform="translate({CRYSTAL_X - 4:.1f},{CRYSTAL_Y - 9:.1f})">
      <path d="M0,-6.5 L1.4,-1.4 L6.5,0 L1.4,1.4 L0,6.5 L-1.4,1.4 L-6.5,0 L-1.4,-1.4 Z" fill="#FFFFFF"/>
    </g>
    <!-- 2 tiny orbiting crystal sparkles -->
    <circle class="crys-spark" data-rx="15" data-ry="6.5" data-rot="-22" data-off="0.0" cx="{CRYSTAL_X:.1f}" cy="{CRYSTAL_Y:.1f}" r="2.2" fill="#E0F2FE"/>
    <circle class="crys-spark" data-rx="14" data-ry="6.0" data-rot="26"  data-off="0.5" cx="{CRYSTAL_X:.1f}" cy="{CRYSTAL_Y:.1f}" r="2.0" fill="#FEF08A"/>
  </g>

  <!-- 2F. Arched Cable-Stayed Footbridge Flow & Twinkling Lantern Perch -->
  <g id="anim-bridge">
    <path d="{p_bridge}" fill="none" stroke="#FBBF24" stroke-width="5.2" stroke-opacity="0.20" stroke-linecap="round"/>
    <path id="p-bridge" class="march" data-period="12" data-cycles="5" data-dir="1" d="{p_bridge}" fill="none" stroke="#FEF08A" stroke-width="1.9" stroke-dasharray="4 8" stroke-linecap="round" stroke-opacity="0.90"/>
    <!-- Bidirectional traveling light orb gliding back & forth along deck -->
    <g class="bridge-orb">
      <circle r="8.5" fill="#FDE047" fill-opacity="0.38"/>
      <circle r="3.8" fill="#FFFFFF" stroke="#F59E0B" stroke-width="1.5"/>
    </g>
    <!-- Soft twinkling lantern halo at exact perch tip -->
    <circle class="lantern-halo" cx="{LANTERN_X:.1f}" cy="{LANTERN_Y:.1f}" r="14" fill="url(#lanternGlow)" opacity="0.75"/>
  </g>

  <!-- 2G. Drifting Golden Pollen & Sunlit Fireflies (16 closed periodic orbits) -->
  <g id="anim-fireflies">
    {fireflies_svg}
  </g>

  <!-- =================================================================== -->
  <!-- 3. RIGHT-EDGE CIRCULAR TELEMETRY / NUTRIENT RETURN ARC (IEC 62890)  -->
  <!-- =================================================================== -->
  <g id="circular-return">
    <path d="{p_cycle}" fill="none" stroke="url(#gradCycle)" stroke-width="5.5" stroke-opacity="0.16" stroke-linecap="round"/>
    <path d="{p_cycle}" fill="none" stroke="url(#gradCycle)" stroke-width="1.9" stroke-opacity="0.45" stroke-linecap="round"/>
    <path id="p-cycle" class="march" data-period="18" data-cycles="10" data-dir="1" d="{p_cycle}"
          fill="none" stroke="url(#gradCycle)" stroke-width="2.1" stroke-dasharray="6 12" stroke-linecap="round"/>
    <!-- Downward entry arrowhead pointing into Roots tier -->
    <polygon points="1044,1190 1053,1184.5 1053,1195.5" fill="#38BDF8"/>
    <!-- 3 softly glowing falling golden dewdrop orbs -->
    {orb_svg("p-cycle", 1, 0.00, "#FBBF24", "#FDE68A", 3.9)}
    {orb_svg("p-cycle", 1, 0.33, "#FDE047", "#FBBF24", 3.6)}
    {orb_svg("p-cycle", 1, 0.67, "#38BDF8", "#7DD3FC", 3.8)}
    <!-- Crisp vertical rotated label pill sitting smoothly over arc -->
    <g transform="translate(1061, 690) rotate(90)">
      <rect x="-148" y="-10" width="296" height="20" rx="10" fill="rgba(7,26,33,0.92)" stroke="#FBBF24" stroke-width="1.05" stroke-opacity="0.78"/>
      <text x="0" y="3.2" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.0" font-weight="700"
            letter-spacing="0.4" fill="#FEF3C7">LIVE OPS &amp; CIRCULAR DPP <tspan font-family="{FONT_SANS}" font-size="9.5" font-weight="800" fill="#FBBF24">→</tspan> ROOTS <tspan fill="#6EE7B7">{esc(c_life)}</tspan></text>
    </g>
  </g>

  <!-- =================================================================== -->
  <!-- 4. TOP EDITORIAL HEADER BAND                                        -->
  <!-- =================================================================== -->
  <g id="header">
    <rect x="26" y="23" width="11" height="64" rx="5.5" fill="url(#heroBar)"/>
    <text x="50" y="60" font-family="{FONT_DISPLAY}" font-size="41.5" font-weight="800"
          letter-spacing="-0.75" fill="#F8FAFC" filter="url(#titleShadow)">German Digital Twin Ecosystem</text>
    <text x="50" y="84.5" font-family="{FONT_SANS}" font-size="14.5" font-weight="500"
          letter-spacing="0.15" fill="#BCE5E8">A Living Federated Architecture  ·  From Standards Roots to Industry Canopy</text>

    <!-- Top-right frosted LIVING v2.0 badge (filter on static rect only so ring pulse never repaints shadow!) -->
    <g>
      <rect x="814" y="26" width="234" height="38" rx="19" fill="rgba(8,30,38,0.78)" stroke="#34D399" stroke-width="1.35" stroke-opacity="0.72" filter="url(#shadowSoft)"/>
      <circle class="hdr-live-ring" cx="836" cy="45" r="4.6" fill="none" stroke="#34D399" stroke-width="1.7" opacity="0.65"/>
      <circle cx="836" cy="45" r="4.3" fill="#34D399"/>
      <text x="941" y="49.2" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.2" font-weight="700"
            letter-spacing="0.2" fill="#F8FAFC"><tspan fill="#6EE7B7">LIVING</tspan> v2.0<tspan font-family="{FONT_SANS}" fill="#5EEAD4"> · </tspan>DEC 2026</text>
    </g>
    <text x="1046" y="82" text-anchor="end" font-family="{FONT_MONO}" font-size="8.8" font-weight="700"
          letter-spacing="0.7" fill="#99F6E4">{total_citations} VERIFIED CITATIONS</text>

    <line x1="26" y1="100" x2="1048" y2="100" stroke="url(#gradRule)" stroke-width="1.15"/>
  </g>

  <!-- =================================================================== -->
  <!-- 5. ULTRA-MINIMAL LEFT BOTANICAL ANATOMY TAGS (ZERO SIDEBAR!)        -->
  <!-- =================================================================== -->
  <g id="botanical-tags">
    {zone_tag(24, 174, "5", "CANOPY · ADOPT", "#34D399")}
    {zone_tag(24, 508, "4", "BRANCHES · EXCHANGE", "#38BDF8")}
    {zone_tag(24, 678, "3", "HEARTWOOD · STANDARDIZE", "#FB7185")}
    {zone_tag(24, 816, "2", "SAP & VINES · BUILD", "#10B981")}
    {zone_tag(30, 1118, "1", "ROOTS & BED · GOVERN", "#60A5FA")}
  </g>

  <!-- =================================================================== -->
  <!-- 6. FLOATING FROSTED CARDS (5 LIVING ZONES, 100% READABLE AT 400PX!) -->
  <!-- =================================================================== -->
  <g id="zone-canopy">{canopy_svg}</g>
  <g id="zone-branches">{branches_svg}</g>
  <g id="zone-heartwood">{heartwood_svg}</g>
  <g id="zone-vines">{vines_svg}</g>
  <g id="zone-roots">{roots_cards_svg}</g>

  <!-- =================================================================== -->
  <!-- 7. ULTRA-CLEAN DARK FROSTED FOOTER STRIP (100% SYNCED CITATION KEY) -->
  <!-- =================================================================== -->
  <g id="footer">
    <rect x="24" y="1256" width="1032" height="86" rx="13" fill="rgba(7,24,30,0.92)" stroke="#5EEAD4" stroke-width="1.05" stroke-opacity="0.30"/>
    <line x1="24" y1="1287" x2="1056" y2="1287" stroke="#5EEAD4" stroke-opacity="0.18" stroke-width="0.9"/>

    <!-- Metric summary bar -->
    <text x="540" y="1276.0" text-anchor="middle" font-family="{FONT_SANS}" font-size="11.9" font-weight="600" fill="#CBD5E1">
      <tspan fill="#34D399">●</tspan> <tspan font-family="{FONT_NUM}" font-size="13.6" font-weight="700" fill="#F8FAFC">{total_entities}</tspan> Entities
      <tspan fill="#475569">   ·   </tspan>
      <tspan fill="#60A5FA">●</tspan> <tspan font-family="{FONT_NUM}" font-size="13.6" font-weight="700" fill="#F8FAFC">{total_standards}</tspan> Standards &amp; Laws
      <tspan fill="#475569">   ·   </tspan>
      <tspan fill="#FB7185">●</tspan> <tspan font-family="{FONT_NUM}" font-size="13.6" font-weight="700" fill="#F8FAFC">58</tspan> IDTA Templates
      <tspan fill="#475569">   ·   </tspan>
      <tspan fill="#10B981">●</tspan> <tspan font-family="{FONT_NUM}" font-size="13.6" font-weight="700" fill="#F8FAFC">{total_oss}</tspan> OSS Repos
      <tspan fill="#475569">   ·   </tspan>
      <tspan fill="#FBBF24">●</tspan> <tspan font-family="{FONT_NUM}" font-size="13.6" font-weight="700" fill="#F8FAFC">{total_citations}</tspan> Verified Citations
      <tspan fill="#475569">   ·   </tspan>
      <tspan font-size="10.8" fill="#94A3B8">*Dual OT+IT</tspan>
    </text>

    <!-- 100% synced citation key -->
    <g id="footer-citations">
      {"".join(footer_rows_svg)}
    </g>

    <text x="540" y="1337.2" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.5" font-weight="600"
          letter-spacing="0.3" fill="#94A3B8">© 2026 Hadi Jannatabadi  ·  github.com/hadijannat/german-digital-twin-ecosystem  ·  CC BY 4.0  ·  BibTeX &amp; CITATION.cff in repo  ·  Verified 2026-12-05</text>
  </g>
</svg>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=1080, initial-scale=1"/>
<title>German Digital Twin Ecosystem (v2.0 · Dec 2026) — Living Tree 4:5 Animated Poster</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {W}px;
    height: {H}px;
    overflow: hidden;
    background: #09171D;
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
  const CX = {CRYSTAL_X:.1f}, CY = {CRYSTAL_Y:.1f};

  const marches = Array.from(document.querySelectorAll('.march')).map(el => ({{
    el,
    period: parseFloat(el.dataset.period || '16'),
    cycles: parseFloat(el.dataset.cycles || '4'),
    dir: parseFloat(el.dataset.dir || '1'),
  }}));

  const orbs = Array.from(document.querySelectorAll('.orb')).map(el => {{
    const pathEl = document.getElementById(el.dataset.path);
    return {{
      el,
      pathEl,
      len: pathEl ? pathEl.getTotalLength() : 0,
      cycles: parseFloat(el.dataset.cycles || '1'),
      offset: parseFloat(el.dataset.offset || '0'),
    }};
  }});

  const bridgePath = document.getElementById('p-bridge');
  const bridgeLen = bridgePath ? bridgePath.getTotalLength() : 0;
  const bridgeOrb = document.querySelector('.bridge-orb');

  const waterRings = Array.from(document.querySelectorAll('.water-ring')).map(el => ({{
    el,
    offset: parseFloat(el.dataset.offset || '0'),
  }}));

  const fireflies = Array.from(document.querySelectorAll('.firefly')).map(el => ({{
    el,
    bx: parseFloat(el.dataset.bx),
    by: parseFloat(el.dataset.by),
    rx: parseFloat(el.dataset.rx),
    ry: parseFloat(el.dataset.ry),
    ph: parseFloat(el.dataset.ph),
    dir: parseFloat(el.dataset.dir || '1'),
  }}));

  const crysSparks = Array.from(document.querySelectorAll('.crys-spark')).map(el => ({{
    el,
    rx: parseFloat(el.dataset.rx),
    ry: parseFloat(el.dataset.ry),
    rot: parseFloat(el.dataset.rot) * Math.PI / 180,
    off: parseFloat(el.dataset.off),
  }}));

  const ossSteps = Array.from(document.querySelectorAll('.oss-step')).map(el => ({{
    idx: parseInt(el.dataset.idx || '0', 10),
    bg: el.querySelector('.oss-row-bg'),
  }}));

  const crysHalo = document.querySelector('.crys-halo');
  const crysGlint = document.querySelector('.crys-glint');
  const pavWarm = document.querySelector('.pav-warm');
  const lanternHalo = document.querySelector('.lantern-halo');
  const hdrLiveRing = document.querySelector('.hdr-live-ring');
  const liveRings = Array.from(document.querySelectorAll('.live-ring'));
  const evRadar1 = document.querySelector('.ev-radar-1');
  const evRadar2 = document.querySelector('.ev-radar-2');
  const turboFans = Array.from(document.querySelectorAll('.turbo-fan'));

  function setPhase(rawP) {{
    const p = ((rawP % 1) + 1) % 1;
    const s2 = 0.5 + 0.5 * Math.sin(TAU * p * 2);
    const s3 = 0.5 + 0.5 * Math.sin(TAU * p * 3 + 0.6);

    // 1. Marching-ants bioluminescent pulses (roots, vine, boughs, bridge, circular arc)
    for (const m of marches) {{
      m.el.setAttribute('stroke-dashoffset', (-m.dir * m.period * m.cycles * p).toFixed(3));
    }}

    // 2. Traveling luminous data / sap / nutrient / dewdrop pearls (smooth entry/exit fade)
    for (const o of orbs) {{
      if (!o.pathEl || o.len <= 0) continue;
      const u = ((p * o.cycles + o.offset) % 1 + 1) % 1;
      const pt = o.pathEl.getPointAtLength(u * o.len);
      const edge = Math.min(u / 0.10, (1 - u) / 0.10, 1);
      o.el.setAttribute('transform', `translate(${{pt.x.toFixed(2)}},${{pt.y.toFixed(2)}})`);
      o.el.setAttribute('opacity', edge.toFixed(3));
    }}

    // 3. Breathing glass pavilion & hovering sky-blue crystal (AAS v3.2)
    if (crysHalo) {{
      crysHalo.setAttribute('r', (19.5 + 5.2 * s2).toFixed(2));
      crysHalo.setAttribute('opacity', (0.58 + 0.34 * s2).toFixed(3));
    }}
    if (pavWarm) {{
      pavWarm.setAttribute('opacity', (0.44 + 0.32 * s2).toFixed(3));
    }}
    if (crysGlint) {{
      const gs = 0.58 + 0.56 * Math.pow(s2, 2);
      crysGlint.setAttribute('transform', `translate(${{(CX - 4).toFixed(1)}},${{(CY - 9).toFixed(1)}}) scale(${{gs.toFixed(3)}})`);
      crysGlint.setAttribute('opacity', (0.42 + 0.58 * s2).toFixed(3));
    }}
    for (const sp of crysSparks) {{
      const a = TAU * (p + sp.off);
      const lx = sp.rx * Math.cos(a);
      const ly = sp.ry * Math.sin(a);
      const sx = CX + lx * Math.cos(sp.rot) - ly * Math.sin(sp.rot);
      const sy = CY + lx * Math.sin(sp.rot) + ly * Math.cos(sp.rot);
      const op = 0.30 + 0.70 * (0.5 + 0.5 * Math.sin(a));
      sp.el.setAttribute('cx', sx.toFixed(2));
      sp.el.setAttribute('cy', sy.toFixed(2));
      sp.el.setAttribute('opacity', op.toFixed(3));
    }}

    // 4. Bidirectional glowing orb across painted cable-stayed footbridge + twinkling lantern
    if (bridgePath && bridgeOrb && bridgeLen > 0) {{
      const bu = 0.04 + 0.92 * (0.5 - 0.5 * Math.cos(TAU * p * 2));
      const bpt = bridgePath.getPointAtLength(bu * bridgeLen);
      bridgeOrb.setAttribute('transform', `translate(${{bpt.x.toFixed(2)}},${{bpt.y.toFixed(2)}})`);
    }}
    if (lanternHalo) {{
      lanternHalo.setAttribute('r', (11.5 + 4.5 * s3).toFixed(2));
      lanternHalo.setAttribute('opacity', (0.56 + 0.38 * s3).toFixed(3));
    }}

    // 5. Rippling luminous concentric water base ellipses (C1-continuous fade!)
    for (const wr of waterRings) {{
      const u = ((p + wr.offset) % 1 + 1) % 1;
      const rx = 56 + u * 138;
      const ry = 8.5 + u * 21.5;
      const env = Math.sin(u * Math.PI) * (1 - u * 0.45);
      wr.el.setAttribute('rx', rx.toFixed(2));
      wr.el.setAttribute('ry', ry.toFixed(2));
      wr.el.setAttribute('opacity', (env * 0.62).toFixed(3));
    }}

    // 6. Drifting golden pollen / sunlit fireflies (closed periodic Lissajous loops)
    for (const f of fireflies) {{
      const a = TAU * (p + f.ph) * f.dir;
      const x = f.bx + f.rx * Math.cos(a);
      const y = f.by + f.ry * Math.sin(a * 2) * 0.55 + f.ry * 0.45 * Math.sin(a);
      const op = 0.25 + 0.72 * (0.5 + 0.5 * Math.sin(TAU * (p * 2 + f.ph)));
      f.el.setAttribute('transform', `translate(${{x.toFixed(2)}},${{y.toFixed(2)}})`);
      f.el.setAttribute('opacity', op.toFixed(3));
    }}

    // 7. Synchronized subtle highlight wave stepping 1 Create -> 2 Validate -> 3 Host -> 4 View
    for (const st of ossSteps) {{
      if (!st.bg) continue;
      const center = st.idx * 0.25 + 0.125;
      let d = Math.abs(p - center);
      if (d > 0.5) d = 1 - d;
      const act = d < 0.16 ? Math.pow(Math.cos((d / 0.16) * (Math.PI / 2)), 2) : 0;
      const baseSw = st.idx === 1 ? 1.5 : 1.0;
      st.bg.setAttribute('stroke-width', (baseSw + act * 1.15).toFixed(2));
      if (st.idx !== 1) {{
        st.bg.setAttribute('stroke', act > 0.35 ? '#059669' : '#A7F3D0');
      }}
    }}

    // 8. LIVE badge C1-continuous pulse halos + Catena-X EV radar + Aerospace-X turbofan
    const u2 = (p * 2) % 1;
    const env2 = Math.min(u2 / 0.14, 1) * (1 - u2);
    if (hdrLiveRing) {{
      hdrLiveRing.setAttribute('r', (4.5 + u2 * 6.2).toFixed(2));
      hdrLiveRing.setAttribute('opacity', (env2 * 0.85).toFixed(3));
    }}
    for (const lr of liveRings) {{
      lr.setAttribute('r', (2.8 + u2 * 4.2).toFixed(2));
      lr.setAttribute('opacity', (env2 * 0.88).toFixed(3));
    }}
    if (evRadar1 && evRadar2) {{
      evRadar1.setAttribute('opacity', (0.28 + 0.72 * (0.5 + 0.5 * Math.sin(TAU * p * 2))).toFixed(3));
      evRadar2.setAttribute('opacity', (0.20 + 0.80 * (0.5 + 0.5 * Math.sin(TAU * (p * 2 - 0.22)))).toFixed(3));
    }}
    for (const tf of turboFans) {{
      tf.setAttribute('transform', `rotate(${{(90 * p).toFixed(2)}})`);
    }}
  }}

  window.setPhase = setPhase;

  const params = new URLSearchParams(window.location.search);
  if (params.has('t')) {{
    const tv = parseFloat(params.get('t'));
    setPhase(Number.isFinite(tv) ? tv : 0);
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
# Strict Citation Verification (Body == Footer == REFERENCES.md 1:1)
# ---------------------------------------------------------------------------

def verify_citations(html_text: str, md_map: dict[int, str], reg: Registry) -> None:
    m_svg = re.search(r"<svg\b.*</svg>", html_text, flags=re.S)
    if not m_svg:
        raise ValueError("Missing <svg> block in living-tree-4x5.html")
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
        raise ValueError(
            f"Body/Footer mismatch! Missing in footer={sorted(found_body - found_foot)}, "
            f"orphan in footer={sorted(found_foot - found_body)}"
        )
    if found_all != expected:
        raise ValueError(
            f"Unregistered={sorted(found_all - expected)}, unused={sorted(expected - found_all)}"
        )

    # Guard against historical v1 errata
    forbidden = ("02024", "02010", "0200b", "54134", "End-to-End. IoT", "Transport Layer")
    for bad_tok in forbidden:
        if bad_tok in svg_part:
            raise ValueError(f"Forbidden v1 erratum token detected in SVG: {bad_tok!r}")

    print(
        f"  [OK] Citations synced 1:1: {len(found_body)} unique inline [N] in body == footer == REFERENCES.md "
        f"(0 orphans, 0 missing; range [{min(found_body)}]..[{max(found_body)}])"
    )


# ---------------------------------------------------------------------------
# Headless Playwright Frame Capture & Two-Pass FFmpeg Encoding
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
    max_colors: int = 255,
) -> int:
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        pal_path = Path(tf.name)
    try:
        vf_base = f"scale={width}:{height}:flags=lanczos"
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-framerate", str(fps), "-i", src_pattern,
            "-vf", f"{vf_base},palettegen=max_colors={max_colors}:stats_mode={stats_mode}:reserve_transparent=0",
            str(pal_path),
        ], check=True)
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-framerate", str(fps), "-i", src_pattern,
            "-i", str(pal_path),
            "-lavfi", f"{vf_base}[x];[x][1:v]paletteuse=dither=bayer:bayer_scale={bayer_scale}:diff_mode=rectangle",
            "-gifflags", "+transdiff",
            "-loop", "0",
            str(out_path),
        ], check=True)
        return out_path.stat().st_size
    finally:
        pal_path.unlink(missing_ok=True)


def render_media(still_only: bool = False) -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = launch_browser(p)

        # 1. 2x retina portrait still (2160x2700) at peak phase t=0.25
        ctx_2x = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=2)
        page_2x = ctx_2x.new_page()
        page_2x.goto(f"{OUT_HTML.as_uri()}?t={STILL_PHASE}", wait_until="load")
        page_2x.wait_for_timeout(200)
        page_2x.screenshot(path=str(OUT_PNG), type="png")
        ctx_2x.close()
        print(f"  [OK] 2x still PNG: {OUT_PNG.name} ({OUT_PNG.stat().st_size:,} bytes, {W * 2}x{H * 2})")

        if still_only:
            browser.close()
            return

        # 2. Capture exact periodic 1080x1350 frames into /tmp working directory
        tmp_dir = Path(tempfile.mkdtemp(prefix="dt_tree_"))
        gif_dir = tmp_dir / "gif"
        mp4_dir = tmp_dir / "mp4"
        gif_dir.mkdir()
        mp4_dir.mkdir()
        try:
            ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
            page = ctx.new_page()
            page.goto(f"{OUT_HTML.as_uri()}?t=0", wait_until="load")
            page.wait_for_timeout(180)

            # Reuse 40 identical exact frames across LCM(80, 120) = 240 tick grid
            cache: dict[int, Path] = {}

            print(f"  Capturing {MP4_UNIQUE_FRAMES} exact {W}x{H} frames for {MP4_FPS} fps MP4...")
            for i in range(MP4_UNIQUE_FRAMES):
                tick = i * 2
                out_f = mp4_dir / f"frame_{i:04d}.png"
                page.evaluate("p => window.setPhase(p)", i / MP4_UNIQUE_FRAMES)
                page.screenshot(path=str(out_f), type="png")
                cache[tick] = out_f

            print(f"  Capturing {GIF_FRAMES} exact {W}x{H} frames for {GIF_FPS} fps GIF (reusing 40 cached)...")
            for j in range(GIF_FRAMES):
                tick = j * 3
                out_f = gif_dir / f"frame_{j:04d}.png"
                if tick in cache:
                    shutil.copy2(cache[tick], out_f)
                else:
                    page.evaluate("p => window.setPhase(p)", j / GIF_FRAMES)
                    page.screenshot(path=str(out_f), type="png")

            ctx.close()
            browser.close()

            if not shutil.which("ffmpeg"):
                raise RuntimeError("ffmpeg not found on PATH.")

            # 3. Encode 1080x1350 30 fps 12.000s MP4 (3x 120f seamless loops, CRF 17, GOP=120, +faststart)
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

            # 4. Encode 1080x1350 20 fps 4.000s seamless GIF (target <= 4.5-5.0 MB, zero boiling!)
            # Note: max_colors<=255 leaves 1 palette slot free for +transdiff static-pixel compression!
            gif_pat = str(gif_dir / "frame_%04d.png")
            print(f"  Encoding {W}x{H} {GIF_FPS} fps 4.000s GIF (two-pass stats_mode=full, bayer)...")
            profiles = [
                (255, 3),
                (255, 4),
                (224, 4),
                (192, 4),
                (160, 5),
                (128, 5),
            ]
            best_sz = None
            for colors, bscale in profiles:
                sz = encode_gif_two_pass(
                    gif_pat, GIF_FPS, W, H, OUT_GIF,
                    stats_mode="full", bayer_scale=bscale, max_colors=colors,
                )
                print(f"    profile max_colors={colors}, bayer_scale={bscale} -> {sz:,} bytes ({sz / 1e6:.2f} MB)")
                best_sz = sz
                if sz <= 4_500_000:
                    break
            if best_sz and best_sz > 4_800_000 and shutil.which("gifsicle"):
                opt_p = tmp_dir / "opt.gif"
                subprocess.run(["gifsicle", "-O3", str(OUT_GIF), "-o", str(opt_p)], check=True)
                if opt_p.stat().st_size < best_sz:
                    shutil.move(str(opt_p), str(OUT_GIF))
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
    parser = argparse.ArgumentParser(description="Render 4:5 Solarpunk Living Tree animated poster.")
    parser.add_argument("--html-only", action="store_true", help="Generate HTML only")
    parser.add_argument("--still-only", action="store_true", help="Generate HTML + 2x still PNG only")
    args = parser.parse_args()

    if not BASE_ART.exists():
        raise FileNotFoundError(f"Missing base artwork: {BASE_ART}")

    print("== German Digital Twin Ecosystem — Living Tree 4:5 Animated Poster (v2.0) ==")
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
